"""PEP-3333 WSGI adapter for Shadowverse: Worlds Beyond tabletop, Deck Builder & Online PvP.

Runs natively under Namecheap Stellar cPanel (CloudLinux Phusion Passenger),
Gunicorn, uWSGI, or any standard WSGI host with ZERO external pip dependencies.
"""
from __future__ import annotations

import hmac
import json
import mimetypes
import os
import urllib.parse
from http import HTTPStatus
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

from byd_sim.data import OFFICIAL_DIR, Craft, normalize_lang
from byd_sim.decks import encode_deck_code
from byd_sim.server import (
    WEB_DIR,
    _AUTH_GATE_HTML,
    _HEX_HASH_RE,
    _UNSET,
    ServerRuntime,
    _get_card_image,
    _localize_decks_list,
    _localize_state_payload,
    _sanitize_room_id,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


def _status_line(code: int) -> str:
    try:
        phrase = HTTPStatus(code).phrase
    except ValueError:
        phrase = "OK"
    return f"{code} {phrase}"


def create_wsgi_app(
    runtime: Optional[ServerRuntime] = None,
    *,
    card_assets_dir: Optional[Path] = None,
) -> Callable[[dict[str, Any], Callable[..., Any]], Iterable[bytes]]:
    rt = runtime or ServerRuntime()

    assets_dir_env = os.environ.get("CARD_ASSETS_DIR", "").strip()
    if card_assets_dir is not None:
        assets_root: Optional[Path] = Path(card_assets_dir).resolve()
    elif assets_dir_env:
        assets_root = Path(assets_dir_env).resolve()
    else:
        default_cand = ROOT_DIR / "card_assets"
        assets_root = default_cand.resolve() if default_cand.is_dir() else None

    def _resp(
        start_response: Callable[..., Any],
        raw: bytes,
        content_type: str,
        *,
        status: int = 200,
        cache_control: str = "no-store",
        extra_headers: Optional[list[tuple[str, str]]] = None,
    ) -> list[bytes]:
        headers: list[tuple[str, str]] = [
            ("Content-Type", content_type),
            ("Content-Length", str(len(raw))),
            ("Cache-Control", cache_control),
        ]
        if extra_headers:
            headers.extend(extra_headers)
        start_response(_status_line(status), headers)
        return [raw]

    def _json_resp(
        start_response: Callable[..., Any],
        obj: Any,
        *,
        status: int = 200,
        extra_headers: Optional[list[tuple[str, str]]] = None,
    ) -> list[bytes]:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        return _resp(start_response, raw, "application/json; charset=utf-8", status=status, extra_headers=extra_headers)

    def _read_json(environ: dict[str, Any]) -> dict[str, Any]:
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
        except ValueError:
            length = 0
        body = environ["wsgi.input"].read(length) if length > 0 else b"{}"
        return json.loads(body.decode("utf-8")) if body else {}

    def _room_id(environ: dict[str, Any], qs: dict[str, list[str]], body: Optional[dict[str, Any]] = None) -> str:
        if qs.get("room"):
            return _sanitize_room_id(qs["room"][0])
        if environ.get("HTTP_X_ROOM_ID"):
            return _sanitize_room_id(environ["HTTP_X_ROOM_ID"])
        if body and body.get("room_id"):
            return _sanitize_room_id(str(body["room_id"]))
        return "default"

    def _player_token(environ: dict[str, Any], qs: dict[str, list[str]], body: Optional[dict[str, Any]] = None) -> str:
        if qs.get("token"):
            return str(qs["token"][0])
        if body and body.get("token"):
            return str(body["token"])
        return str(environ.get("HTTP_X_PLAYER_TOKEN") or "")

    def application(environ: dict[str, Any], start_response: Callable[..., Any]) -> Iterable[bytes]:
        method = (environ.get("REQUEST_METHOD") or "GET").upper()
        path = environ.get("PATH_INFO") or "/"
        qs = urllib.parse.parse_qs(environ.get("QUERY_STRING") or "")
        cookie_hdr = environ.get("HTTP_COOKIE")

        if method == "GET" and path == "/healthz":
            return _json_resp(start_response, {"ok": True, "rooms": rt.room_count(), "cloud_mode": rt.cloud_mode})

        # Optional private password gate
        if path not in ("/healthz", "/api/auth/login") and not rt.is_authorized(cookie_hdr):
            if path.startswith("/api/"):
                return _json_resp(start_response, {"error": "需要访问口令"}, status=401)
            return _resp(start_response, _AUTH_GATE_HTML, "text/html; charset=utf-8", status=401)

        if method in ("GET", "HEAD"):
            lang = normalize_lang((qs.get("lang") or ["chs"])[0])

            if path == "/api/config":
                return _json_resp(start_response, rt.config_payload(lang))
            if path == "/api/pvp/status":
                pin = (qs.get("pin") or [""])[0]
                tok = _player_token(environ, qs)
                return _json_resp(start_response, rt.pvp_status(pin, tok))
            if path == "/api/state":
                sess = rt.get_room(_room_id(environ, qs))
                tok = _player_token(environ, qs)
                vseat = sess.seat_for_token(tok) if sess.pvp_mode else None
                return _json_resp(start_response, _localize_state_payload(sess.get_state(viewer_seat=vseat), lang))
            if path == "/api/cards":
                raw = rt.get_catalog_bytes(lang)
                return _resp(start_response, raw, "application/json; charset=utf-8", cache_control="public, max-age=300")
            if path == "/api/decks":
                return _json_resp(start_response, {"decks": _localize_decks_list(rt.deck_store.list_decks(), lang)})
            if path.startswith("/api/decks/"):
                deck_id = urllib.parse.unquote(path[len("/api/decks/"):]).strip("/")
                d = rt.deck_store.get_deck(deck_id)
                if d is None:
                    return _json_resp(start_response, {"error": "未找到牌组"}, status=404)
                return _json_resp(start_response, {"deck": _localize_decks_list([d], lang)[0]})

            if path.startswith("/card_assets/") and assets_root is not None:
                rel = path[len("/card_assets/"):].lstrip("/")
                fp = (assets_root / rel).resolve()
                if str(fp).startswith(str(assets_root)) and fp.is_file():
                    ct, _ = mimetypes.guess_type(str(fp))
                    raw = fp.read_bytes()
                    return _resp(
                        start_response,
                        b"" if method == "HEAD" else raw,
                        ct or "image/webp",
                        cache_control="public, max-age=2592000",
                    )
                return _resp(start_response, b"Not Found", "text/plain; charset=utf-8", status=404)

            if path.startswith("/api/card_img/"):
                try:
                    bid = int(path.rsplit("/", 1)[-1])
                except ValueError:
                    return _resp(start_response, b"Bad Request", "text/plain; charset=utf-8", status=400)
                variant = (qs.get("variant") or ["card"])[0]
                style_raw = (qs.get("style") or [None])[0]
                style_idx = int(style_raw) if (style_raw is not None and style_raw.isdigit()) else None

                if rt.card_img_base_url:
                    cd = rt.repo_for_lang(lang).maybe_get(bid)
                    cdn_url = cd.r2_asset_url(
                        rt.card_img_base_url,
                        variant=variant,
                        style_index=style_idx,
                        ext=rt.card_img_ext,
                        lang=lang,
                    ) if cd else None
                    if cdn_url:
                        start_response(
                            _status_line(302),
                            [("Location", cdn_url), ("Cache-Control", "public, max-age=86400"), ("Content-Length", "0")],
                        )
                        return [b""]

                raw, ct = _get_card_image(bid, rt.repo, variant=variant, style_index=style_idx, lang=lang)
                return _resp(
                    start_response,
                    b"" if method == "HEAD" else raw,
                    ct,
                    cache_control="public, max-age=86400",
                )

            if path.startswith("/api/official_img/"):
                parts = path[len("/api/official_img/"):].split("/")
                if len(parts) == 2 and parts[0] in ("card", "list") and parts[1].endswith(".png"):
                    h = parts[1][:-4]
                    if _HEX_HASH_RE.match(h):
                        if rt.card_img_base_url:
                            cdn_url = f"{rt.card_img_base_url}/{parts[0]}/{h}.{rt.card_img_ext}"
                            start_response(
                                _status_line(302),
                                [("Location", cdn_url), ("Cache-Control", "public, max-age=86400"), ("Content-Length", "0")],
                            )
                            return [b""]
                        fp = (OFFICIAL_DIR / "images" / "chs" / parts[0] / f"{h}.png").resolve()
                        if str(fp).startswith(str(OFFICIAL_DIR.resolve())) and fp.is_file():
                            return _resp(start_response, fp.read_bytes(), "image/png", cache_control="public, max-age=86400")
                return _resp(start_response, b"Not Found", "text/plain; charset=utf-8", status=404)

            # Static files from byd_sim/web/
            if path in ("/", ""):
                rel = "index.html" if qs.get("room") else "home.html"
            elif path in ("/battle", "/battle/"):
                rel = "index.html"
            elif path in ("/cards", "/cards/", "/deck/cardslist", "/deck/cardslist/", "/cardslist", "/cardslist/"):
                rel = "cards.html"
            elif path in ("/deck", "/deck/", "/deck/build", "/deck/build/", "/deck/search", "/deck/search/"):
                rel = "deck.html"
            else:
                rel = path.lstrip("/")

            fp = (WEB_DIR / rel).resolve()
            if not str(fp).startswith(str(WEB_DIR.resolve())) or not fp.is_file():
                return _resp(start_response, b"Not Found", "text/plain; charset=utf-8", status=404)
            ct, _ = mimetypes.guess_type(str(fp))
            suf = fp.suffix.lower()
            if suf == ".mp4":
                ct = "video/mp4"
            elif suf == ".webp":
                ct = "image/webp"
            elif suf == ".woff2":
                ct = "font/woff2"
            elif suf == ".woff":
                ct = "font/woff"
            elif suf == ".svg":
                ct = "image/svg+xml"
            raw = fp.read_bytes()
            ct_full = (ct or "application/octet-stream") + (
                "; charset=utf-8" if (ct or "").startswith("text/") or ct == "application/javascript" else ""
            )
            cc = "public, max-age=604800" if rel.startswith(("assets/", "official/")) else "no-store"
            return _resp(start_response, b"" if method == "HEAD" else raw, ct_full, cache_control=cc)

        if method == "POST":
            try:
                body = _read_json(environ)
                if path == "/api/auth/login":
                    pw = str(body.get("password") or "")
                    if not rt.access_password or hmac.compare_digest(pw, rt.access_password):
                        tok = rt.auth_token()
                        hdrs = [("Set-Cookie", f"byd_auth={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000")]
                        return _json_resp(start_response, {"ok": True}, extra_headers=hdrs)
                    return _json_resp(start_response, {"error": "口令不正确"}, status=401)

                lang = normalize_lang((qs.get("lang") or [body.get("lang") or "chs"])[0])

                if path == "/api/pvp/join":
                    res = rt.pvp_join(
                        body.get("pin", ""),
                        body.get("token", ""),
                        body.get("deck_id", "portal_puppet_artifact"),
                        deck_inline=body.get("deck"),
                    )
                    return _json_resp(start_response, res)
                if path == "/api/pvp/cancel":
                    return _json_resp(start_response, rt.pvp_cancel(body.get("pin", ""), body.get("token", "")))
                if path == "/api/pvp/leave":
                    return _json_resp(start_response, rt.pvp_leave(body.get("room_id", ""), body.get("token", "")))
                if path == "/api/rooms":
                    rid = rt.create_room_id()
                    sess = rt.get_room(rid)
                    if (
                        body.get("deck0_id")
                        or body.get("deck0")
                        or body.get("deck1_id")
                        or body.get("deck1")
                        or ("ai_seat" in body)
                    ):
                        st = sess.new_game(
                            body.get("deck0_id", "portal_puppet_artifact"),
                            body.get("deck1_id", "sword_midrange"),
                            int(body["seed"]) if body.get("seed") is not None else None,
                            deck0_inline=body.get("deck0"),
                            deck1_inline=body.get("deck1"),
                            ai_seat=body.get("ai_seat", _UNSET),
                            ai_level=body.get("ai_level"),
                        )
                        return _json_resp(start_response, {"room_id": rid, "state": _localize_state_payload(st, lang)})
                    return _json_resp(start_response, {"room_id": rid, "state": _localize_state_payload(sess.get_state(), lang)})
                if path == "/api/action":
                    sess = rt.get_room(_room_id(environ, qs, body))
                    tok = _player_token(environ, qs, body)
                    return _json_resp(start_response, _localize_state_payload(sess.apply_action(body, token=tok), lang))
                if path == "/api/ai_step":
                    sess = rt.get_room(_room_id(environ, qs, body))
                    return _json_resp(start_response, _localize_state_payload(sess.step_ai(), lang))
                if path == "/api/new_game":
                    sess = rt.get_room(_room_id(environ, qs, body))
                    st = sess.new_game(
                        body.get("deck0_id", "portal_puppet_artifact"),
                        body.get("deck1_id", "sword_midrange"),
                        int(body["seed"]) if body.get("seed") is not None else None,
                        deck0_inline=body.get("deck0"),
                        deck1_inline=body.get("deck1"),
                        ai_seat=body.get("ai_seat", _UNSET),
                        ai_level=body.get("ai_level"),
                    )
                    return _json_resp(start_response, _localize_state_payload(st, lang))
                if path == "/api/undo":
                    sess = rt.get_room(_room_id(environ, qs, body))
                    return _json_resp(start_response, _localize_state_payload(sess.undo(), lang))
                if path == "/api/decks":
                    saved = rt.deck_store.save_deck(
                        name=body.get("name", ""),
                        craft=body.get("craft", "PORTAL"),
                        battle_format=body.get("format", "rotation"),
                        cards=body.get("cards") or [],
                        deck_id=body.get("id") or None,
                        cover_card_id=body.get("cover_card_id"),
                    )
                    return _json_resp(
                        start_response,
                        {"deck": _localize_decks_list([saved], lang)[0], "decks": _localize_decks_list(rt.deck_store.list_decks(), lang)},
                    )
                if path == "/api/decks/delete":
                    rt.deck_store.delete_deck(str(body.get("id") or ""))
                    return _json_resp(start_response, {"ok": True, "decks": _localize_decks_list(rt.deck_store.list_decks(), lang)})
                if path == "/api/decks/duplicate":
                    dup = rt.deck_store.duplicate_deck(str(body.get("source_id") or ""), new_name=body.get("name"))
                    return _json_resp(
                        start_response,
                        {"deck": _localize_decks_list([dup], lang)[0], "decks": _localize_decks_list(rt.deck_store.list_decks(), lang)},
                    )
                if path == "/api/decks/encode":
                    code = encode_deck_code(
                        Craft[str(body.get("craft", "PORTAL")).upper()],
                        str(body.get("format", "rotation")),
                        [int(x) for x in (body.get("cards") or [])],
                        rt.repo,
                    )
                    return _json_resp(start_response, {"deck_code": code})
                if path == "/api/decks/decode":
                    decoded = rt.deck_store.decode_any_code(str(body.get("code") or ""))
                    return _json_resp(start_response, {"decoded": decoded})
                return _resp(start_response, b"Not Found", "text/plain; charset=utf-8", status=404)
            except PermissionError as exc:
                return _json_resp(start_response, {"error": str(exc)}, status=403)
            except Exception as exc:
                return _json_resp(start_response, {"error": str(exc)}, status=400)

        if method == "DELETE":
            try:
                if path.startswith("/api/decks/"):
                    deck_id = urllib.parse.unquote(path[len("/api/decks/"):]).strip("/")
                    rt.deck_store.delete_deck(deck_id)
                    return _json_resp(start_response, {"ok": True, "decks": rt.deck_store.list_decks()})
                return _resp(start_response, b"Not Found", "text/plain; charset=utf-8", status=404)
            except Exception as exc:
                return _json_resp(start_response, {"error": str(exc)}, status=400)

        return _resp(start_response, b"Method Not Allowed", "text/plain; charset=utf-8", status=405)

    return application
