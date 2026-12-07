"""Zero-dependency HTTP server for Shadowverse: Worlds Beyond tabletop & Deck Builder.

Runs identically in two modes:
  1. Local offline desktop mode (`python -m byd_sim.server --port 8765`):
     Serves local `official_cards/images/chs/` PNGs and persists decks to `saved_decks.json`.
  2. Cloud Run stateless mode (`PORT=8080`, `CARD_IMG_BASE_URL=https://img.xuangallery.me`):
     - Binds `0.0.0.0:$PORT` with `/healthz` probe
     - Isolates concurrent players into separate rooms via `RoomManager` (`?room=<id>`)
     - Accepts inline custom decks from browser `localStorage` in `/api/new_game`
     - Serves card images directly from Cloudflare R2 CDN (zero Cloud Run egress!)
     - Supports optional private passcode gate via `ACCESS_PASSWORD` env var
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import threading
import time
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional

from byd_sim.core import Action, ActionType, BydEngine, is_card_implemented, Phase
from byd_sim.swb_adapter import SwbMatchEngine, is_swb_available, swb_card_ids
from byd_sim.data import (
    CRAFT_LABELS,
    LANG_IMG_FOLDER,
    OFFICIAL_DIR,
    CardRepository,
    Craft,
    normalize_lang,
)
from byd_sim.decks import (
    FORMAT_CN,
    PLAYABLE_CRAFTS,
    DeckStore,
    encode_deck_code,
    encode_official_qr_hash,
    encode_official_share_url,
    normalize_card_list,
    validate_deck,
)
from byd_sim.state_store import SqliteStateStore

FORMAT_LABELS: dict[str, dict[str, str]] = {
    "chs": {"rotation": "指定系列", "unlimited": "无限制", "basic": "基础系列"},
    "en": {"rotation": "Rotation", "unlimited": "Unlimited", "basic": "Basic"},
    "ja": {"rotation": "ローテーション", "unlimited": "アンリミテッド", "basic": "ベーシック"},
}

PRESET_NAME_LABELS: dict[str, dict[str, str]] = {
    "chs": {
        "portal_puppet_artifact": "超越者 · 人偶造物",
        "sword_midrange": "皇家护卫 · 中速疾驰",
        "haven_amulet_control": "主教 · 圣堂护符",
        "qr_forest": "精灵 · 国际服比赛构筑",
        "qr_sword": "皇家护卫 · 国际服比赛构筑",
        "qr_rune": "巫师 · 国际服比赛构筑",
        "qr_dragon": "龙族 · 国际服比赛构筑",
        "qr_abyss": "梦魇 · 国际服比赛构筑",
        "qr_portal_lishenna": "超越者 · 破坏里榭娜",
        "qr_portal_myuu": "超越者 · 造物巴力",
    },
    "en": {
        "portal_puppet_artifact": "Portalcraft · Puppet Artifact",
        "sword_midrange": "Swordcraft · Midrange Storm",
        "haven_amulet_control": "Havencraft · Sanctum Amulets",
        "qr_forest": "Forestcraft · Tournament QR",
        "qr_sword": "Swordcraft · Tournament QR",
        "qr_rune": "Runecraft · Tournament QR",
        "qr_dragon": "Dragoncraft · Tournament QR",
        "qr_abyss": "Abysscraft · Tournament QR",
        "qr_portal_lishenna": "Portalcraft · Destruction Lishenna",
        "qr_portal_myuu": "Portalcraft · Artifact Resonance",
    },
    "ja": {
        "portal_puppet_artifact": "ネメシス・人形AF",
        "sword_midrange": "ロイヤル・ミッドレンジ",
        "haven_amulet_control": "ビショップ・聖堂アミュレット",
        "qr_forest": "エルフ・大会構築QR",
        "qr_sword": "ロイヤル・大会構築QR",
        "qr_rune": "ウィッチ・大会構築QR",
        "qr_dragon": "ドラゴン・大会構築QR",
        "qr_abyss": "ナイトメア・大会構築QR",
        "qr_portal_lishenna": "ネメシス・破壊リーシェナ",
        "qr_portal_myuu": "ネメシス・AF共鳴",
    },
}

_UNSET = object()

KEYWORD_LABELS: dict[str, dict[str, str]] = {
    "chs": {
        "WARD": "守护", "STORM": "疾驰", "RUSH": "突进", "BANE": "毁灭",
        "AMBUSH": "潜行", "DRAIN": "虹吸", "BARRIER": "屏障", "AURA": "灵气",
        "INTIMIDATE": "威慑", "LURE_ONLY": "强制吸引", "EARTH_SIGIL": "土之印", "EVIDENCE": "证据",
    },
    "en": {
        "WARD": "Ward", "STORM": "Storm", "RUSH": "Rush", "BANE": "Bane",
        "AMBUSH": "Ambush", "DRAIN": "Drain", "BARRIER": "Barrier", "AURA": "Aura",
        "INTIMIDATE": "Intimidate", "LURE_ONLY": "Must Target", "EARTH_SIGIL": "Earth Sigil", "EVIDENCE": "Evidence",
    },
    "ja": {
        "WARD": "守護", "STORM": "疾走", "RUSH": "突進", "BANE": "必殺",
        "AMBUSH": "潜伏", "DRAIN": "ドレイン", "BARRIER": "バリア", "AURA": "オーラ",
        "INTIMIDATE": "威圧", "LURE_ONLY": "能力強制選択", "EARTH_SIGIL": "土の印", "EVIDENCE": "証拠",
    },
}

WEB_DIR = Path(__file__).resolve().parent / "web"
CACHE_DIR = Path(__file__).resolve().parent / "cache" / "cards"
_HEX_HASH_RE = re.compile(r"^[0-9a-f]{16,64}$")
_ROOM_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,36}$")
_PIN_RE = re.compile(r"^\d{6}$")

MAX_ROOMS = 200
ROOM_TTL_SECONDS = 6 * 3600
PVP_LOBBY_TTL = 600


def _sanitize_room_id(raw: Optional[str]) -> str:
    s = (raw or "").strip()
    if s and _ROOM_ID_RE.match(s):
        return s
    return "default"


_COSMETIC_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,24}$")


def _sanitize_cosmetics(raw: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    if not isinstance(raw, dict):
        return out
    for k in ("leader_id", "sleeve_id", "emblem_id"):
        v = str(raw.get(k) or "").strip()
        if v and _COSMETIC_ID_RE.match(v):
            out[k] = v
    return out


class GameSession:
    """Thread-safe single-room hotseat session with Undo history & custom DeckStore."""

    def __init__(
        self,
        deck_store_path: Optional[Path] = None,
        *,
        repo: Optional[CardRepository] = None,
        deck_store: Optional[DeckStore] = None,
        room_id: str = "default",
        pvp_mode: bool = False,
        pvp_tokens: Optional[dict[int, str]] = None,
        state_store: Optional[SqliteStateStore] = None,
        skip_initial_engine: bool = False,
        ai_seat: Optional[int] = None,
        ai_level: str = "master",
        backend: str = "auto",
    ) -> None:
        self.lock = threading.Lock()
        self.room_id = room_id
        self.pvp_mode = pvp_mode
        self.pvp_tokens: dict[int, str] = dict(pvp_tokens or {})
        self.ai_seat: Optional[int] = int(ai_seat) if (not pvp_mode and ai_seat in (0, 1)) else None
        self.ai_level: str = str(ai_level or "master")
        self.backend: str = str(backend or "auto")
        self.state_store = state_store
        self.repo = repo or CardRepository.default()
        if deck_store is not None:
            self.deck_store = deck_store
        elif deck_store_path is not None:
            self.deck_store = DeckStore(self.repo, store_path=deck_store_path)
        else:
            self.deck_store = DeckStore(self.repo)
        self.history: list[Any] = []
        self.deck0_id = "portal_puppet_artifact"
        self.deck1_id = "sword_midrange"
        self.cosmetics: dict[int, dict[str, str]] = {0: {}, 1: {}}
        self.last_active = time.time()
        self.engine = None if skip_initial_engine else self._create_engine(self.deck0_id, self.deck1_id, seed=None)
        self._cards_catalog_bytes: Optional[bytes] = None

    def _persist(self) -> None:
        if self.state_store is not None and self.engine is not None:
            self.state_store.save_room(
                room_id=self.room_id,
                pvp_mode=self.pvp_mode,
                pvp_tokens=self.pvp_tokens,
                deck0_id=self.deck0_id,
                deck1_id=self.deck1_id,
                engine=self.engine,
                history=self.history,
                ai_seat=self.ai_seat,
                ai_level=self.ai_level,
            )

    def seat_for_token(self, token: Optional[str]) -> Optional[int]:
        if not self.pvp_mode or not token:
            return None
        for seat, tok in self.pvp_tokens.items():
            if tok and hmac.compare_digest(tok, token):
                return seat
        return None

    def _resolve_inline_deck(self, inline: dict[str, Any]) -> dict[str, Any]:
        name = str(inline.get("name") or "自建牌组").strip()[:24] or "自建牌组"
        craft_raw = str(inline.get("craft") or "PORTAL").upper()
        try:
            craft_enum = Craft[craft_raw]
        except Exception as exc:
            raise ValueError(f"无效职业：{craft_raw}") from exc
        battle_fmt = str(inline.get("format") or "unlimited")
        cards = normalize_card_list([int(x) for x in (inline.get("cards") or [])], self.repo)
        errs = validate_deck(
            craft=craft_enum,
            battle_format=battle_fmt,
            cards=cards,
            repo=self.repo,
            require_complete_40=True,
        )
        if errs:
            raise ValueError(f"『{name}』不可对战：" + "；".join(errs[:2]))
        return {
            "id": str(inline.get("id") or f"inline_{secrets.token_hex(4)}"),
            "name": name,
            "craft": craft_enum.name,
            "format": battle_fmt,
            "cards": cards,
            "battle_ready": True,
        }

    def _resolve_battle_deck(
        self,
        deck_id: str,
        fallback_id: str,
        inline: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        if isinstance(inline, dict) and inline.get("cards"):
            return self._resolve_inline_deck(inline)
        d = self.deck_store.get_deck(deck_id)
        if d is None:
            d = self.deck_store.get_deck(fallback_id)
        if d is None:
            raise ValueError(f"未找到卡组：{deck_id}")
        if not d.get("battle_ready"):
            errs = d.get("validation_errors") or [f"牌组『{d['name']}』未满 40 张，无法用于对战"]
            raise ValueError(f"『{d['name']}』不可对战：" + "；".join(errs[:2]))
        return d

    def _create_engine(
        self,
        deck0_id: str,
        deck1_id: str,
        seed: Optional[int],
        *,
        deck0_inline: Optional[dict[str, Any]] = None,
        deck1_inline: Optional[dict[str, Any]] = None,
    ) -> Any:
        d0 = self._resolve_battle_deck(deck0_id, "portal_puppet_artifact", inline=deck0_inline)
        d1 = self._resolve_battle_deck(deck1_id, "sword_midrange", inline=deck1_inline)
        use_swb = self.backend == "swb_core" or (self.backend == "auto" and is_swb_available())
        if use_swb:
            return SwbMatchEngine(
                list(d0["cards"]),
                list(d1["cards"]),
                craft0=Craft[d0["craft"]],
                craft1=Craft[d1["craft"]],
                name0=f"P1 先手 · {d0['name']}",
                name1=f"P2 后手 · {d1['name']}",
                seed=seed,
                repo=self.repo,
            )
        return BydEngine(
            list(d0["cards"]),
            list(d1["cards"]),
            craft0=Craft[d0["craft"]],
            craft1=Craft[d1["craft"]],
            name0=f"P1 先手 · {d0['name']}",
            name1=f"P2 后手 · {d1['name']}",
            seed=seed,
            repo=self.repo,
        )

    def new_game(
        self,
        deck0_id: str,
        deck1_id: str,
        seed: Optional[int] = None,
        *,
        deck0_inline: Optional[dict[str, Any]] = None,
        deck1_inline: Optional[dict[str, Any]] = None,
        ai_seat: Any = _UNSET,
        ai_level: Optional[str] = None,
        cosmetics0: Optional[dict[str, Any]] = None,
        cosmetics1: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        with self.lock:
            d0 = self._resolve_battle_deck(deck0_id, "portal_puppet_artifact", inline=deck0_inline)
            d1 = self._resolve_battle_deck(deck1_id, "sword_midrange", inline=deck1_inline)
            self.deck0_id = d0["id"]
            self.deck1_id = d1["id"]
            if ai_seat is not _UNSET:
                self.ai_seat = int(ai_seat) if (not self.pvp_mode and ai_seat in (0, 1)) else None
            if ai_level is not None:
                self.ai_level = str(ai_level or "master")
            if cosmetics0 is not None:
                self.cosmetics[0] = _sanitize_cosmetics(cosmetics0)
            if cosmetics1 is not None:
                self.cosmetics[1] = _sanitize_cosmetics(cosmetics1)
            self.history.clear()
            self.engine = self._create_engine(
                self.deck0_id,
                self.deck1_id,
                seed,
                deck0_inline=deck0_inline,
                deck1_inline=deck1_inline,
            )
            self.last_active = time.time()
            self._persist()
            return self._payload()

    def get_state(self, viewer_seat: Optional[int] = None) -> dict[str, Any]:
        with self.lock:
            self.last_active = time.time()
            return self._payload(viewer_seat=viewer_seat)

    def apply_action(self, action_dict: dict[str, Any], *, token: Optional[str] = None) -> dict[str, Any]:
        with self.lock:
            viewer_seat: Optional[int] = None
            if self.pvp_mode:
                viewer_seat = self.seat_for_token(token)
                if viewer_seat is None:
                    raise PermissionError("无权操作该联机对局")
                req_player = int(action_dict.get("player", -1))
                if req_player != viewer_seat:
                    raise PermissionError("当前无法操控对手回合")
                cur_state = self.engine.to_dict()
                cur_phase = cur_state.get("phase")
                if cur_phase == "MULLIGAN":
                    actor = int(cur_state.get("mulligan_player", -1))
                elif cur_phase == "AWAITING_CHOICE":
                    pc = cur_state.get("pending_choice") or {}
                    actor = int(pc.get("player_index", cur_state.get("decision_player", -1)))
                else:
                    actor = int(cur_state.get("decision_player", cur_state.get("active_player", -1)))
                if actor != viewer_seat:
                    raise PermissionError("当前不是你的操作回合")
            action = Action.from_dict(action_dict)
            if action.action_type == ActionType.CANCEL_CHOICE:
                self.engine.step(action)
                if not self.pvp_mode and hasattr(self.engine, "command_log"):
                    while (
                        self.history
                        and hasattr(self.history[-1], "command_log")
                        and len(self.history[-1].command_log) >= len(self.engine.command_log)
                    ):
                        self.history.pop()
                self.last_active = time.time()
                self._persist()
                return self._payload(viewer_seat=viewer_seat)
            snap = self.engine.clone()
            self.engine.step(action)
            if not self.pvp_mode:
                self.history.append(snap)
                if len(self.history) > 120:
                    self.history.pop(0)
            self.last_active = time.time()
            self._persist()
            if self.pvp_mode and self.engine.state.phase == Phase.GAME_OVER and self.state_store is not None:
                self.state_store.delete_lobby_by_room(self.room_id)
            return self._payload(viewer_seat=viewer_seat)

    def step_ai(self) -> dict[str, Any]:
        with self.lock:
            if self.pvp_mode:
                raise PermissionError("线上真人联机模式不支持 AI 操作")
            snap = self.engine.clone()
            if hasattr(self.engine, "step_ai"):
                ai_info = self.engine.step_ai(level=self.ai_level)
            else:
                legal = self.engine.legal_actions()
                if not legal:
                    raise ValueError("当前无合法 AI 动作")
                self.engine.step(legal[0])
                ai_info = {"command": legal[0].to_dict(), "all_lethal": False}
            self.history.append(snap)
            if len(self.history) > 120:
                self.history.pop(0)
            self.last_active = time.time()
            self._persist()
            out = self._payload()
            out["ai_info"] = ai_info
            return out

    def forfeit(self, seat: int) -> dict[str, Any]:
        with self.lock:
            if hasattr(self.engine, "forfeit"):
                self.engine.forfeit(seat)
            else:
                st = self.engine.state
                if st.phase != Phase.GAME_OVER:
                    st.phase = Phase.GAME_OVER
                    st.winner = 1 - seat
                    st.win_reason = f"P{seat + 1} 已退出对局"
                    st.step_count += 1
                    self.engine._log("GAME_OVER", f"P{seat + 1} 退出对局，P{2 - seat} 获胜！")
            self.last_active = time.time()
            self._persist()
            return self._payload(viewer_seat=seat)

    def set_cosmetics(
        self,
        seat: Optional[int],
        cosmetics: dict[str, Any],
        *,
        token: Optional[str] = None,
    ) -> dict[str, Any]:
        with self.lock:
            viewer_seat: Optional[int] = None
            target_seat = 0 if seat is None else int(seat)
            if self.pvp_mode:
                viewer_seat = self.seat_for_token(token)
                if viewer_seat is None:
                    raise PermissionError("无权修改该联机对局外观")
                target_seat = viewer_seat
            if target_seat not in (0, 1):
                raise ValueError("无效座位编号")
            self.cosmetics[target_seat] = _sanitize_cosmetics(cosmetics)
            self.engine.state.step_count += 1
            self.last_active = time.time()
            return self._payload(viewer_seat=viewer_seat)

    def undo(self) -> dict[str, Any]:
        with self.lock:
            if self.pvp_mode:
                raise PermissionError("线上真人联机模式不支持撤回")
            if not self.history:
                raise ValueError("没有可撤回的步骤")
            if self.ai_seat in (0, 1):
                # Pop back to the previous decision owned by the human player
                picked = self.history.pop()
                while self.history:
                    dp = (
                        picked.state.mulligan_player
                        if picked.state.phase == Phase.MULLIGAN
                        else (picked.to_dict().get("decision_player", picked.state.active_player) if hasattr(picked, "command_log") else picked.state.active_player)
                    )
                    if dp != self.ai_seat:
                        break
                    picked = self.history.pop()
                self.engine = picked
            else:
                self.engine = self.history.pop()
            self.last_active = time.time()
            self._persist()
            return self._payload()

    def get_cards_catalog_bytes(self) -> bytes:
        """Build and cache the Deck Builder card catalog JSON payload."""
        if self._cards_catalog_bytes is not None:
            return self._cards_catalog_bytes
        self._cards_catalog_bytes = build_cards_catalog_bytes(self.repo)
        return self._cards_catalog_bytes

    def _payload(self, viewer_seat: Optional[int] = None) -> dict[str, Any]:
        data = self.engine.to_dict()
        rb_actor = data.pop("_choice_rollback_actor", None)
        data["can_cancel_choice"] = bool(data.get("can_cancel_choice")) and (not self.pvp_mode or viewer_seat == rb_actor)
        data["can_undo"] = (not self.pvp_mode) and (len(self.history) > 0)
        data["deck0_id"] = self.deck0_id
        data["deck1_id"] = self.deck1_id
        data["room_id"] = self.room_id
        data["pvp_mode"] = self.pvp_mode
        data["viewer_seat"] = viewer_seat
        data["ai_seat"] = self.ai_seat
        data["ai_level"] = self.ai_level
        for p in data.get("players") or []:
            pid = int(p.get("player_id", -1))
            p["cosmetics"] = dict(self.cosmetics.get(pid, {}))
        if self.pvp_mode:
            for p in data.get("players") or []:
                pid = int(p.get("player_id", -1))
                if viewer_seat is None or pid != viewer_seat:
                    p["hand"] = [{"hidden": True, "instance_id": c.get("instance_id", i)} for i, c in enumerate(p.get("hand") or [])]
            if viewer_seat in (0, 1):
                data["legal_actions"] = [a for a in (data.get("legal_actions") or []) if int(a.get("player", -1)) == viewer_seat]
                if data.get("active_player") != viewer_seat:
                    data["fusible_options"] = []
            else:
                data["legal_actions"] = []
                data["fusible_options"] = []
            if isinstance(data.get("pending_choice"), dict):
                pc = data["pending_choice"]
                pc_actor = int(pc.get("player_index", -1))
                if viewer_seat is None or pc_actor != viewer_seat:
                    pc_masked = dict(pc)
                    pc_masked["options"] = []
                    pc_masked["selected_options"] = []
                    pc_masked["masked"] = True
                    data["pending_choice"] = pc_masked
        return data


def build_cards_catalog_bytes(repo: CardRepository) -> bytes:
    lang = repo.lang
    swb_ids = swb_card_ids() if is_swb_available() else set()
    deck_cards = [
        c.to_summary(scripted=(c.base_id in swb_ids) or is_card_implemented(c.base_id, repo))
        for c in repo.deck_legal_cards(craft=None, battle_format="unlimited")
    ]
    tokens = {
        str(c.base_id): c.to_summary(scripted=(c.base_id in swb_ids) or is_card_implemented(c.base_id, repo))
        for c in repo.all_cards()
        if c.in_official_pool and c.is_token
    }
    sets_ordered = [
        {"id": int(k), "name": v}
        for k, v in sorted(repo.card_set_names.items(), key=lambda kv: -int(kv[0]))
    ]
    tribes_ordered = [
        {"id": int(k), "name": v}
        for k, v in sorted(repo.tribe_names.items(), key=lambda kv: int(kv[0]))
    ]
    skills_ordered = [
        {"id": int(k), "name": v}
        for k, v in sorted(repo.skill_names.items(), key=lambda kv: int(kv[0]))
    ]
    craft_map = CRAFT_LABELS.get(lang, CRAFT_LABELS["chs"])
    fmt_map = FORMAT_LABELS.get(lang, FORMAT_LABELS["chs"])
    crafts_ordered = [
        {"id": int(cr), "code": cr.name, "name": craft_map[cr]}
        for cr in PLAYABLE_CRAFTS
    ]
    formats_ordered = [
        {"id": fid, "name": fmt_map[fid]}
        for fid in ("rotation", "unlimited", "basic")
    ]
    payload = {
        "lang": lang,
        "total": len(deck_cards),
        "cards": deck_cards,
        "tokens": tokens,
        "card_sets": sets_ordered,
        "tribes": tribes_ordered,
        "skills": skills_ordered,
        "crafts": crafts_ordered,
        "formats": formats_ordered,
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _localize_decks_list(decks: list[dict[str, Any]], lang: str) -> list[dict[str, Any]]:
    norm = normalize_lang(lang)
    craft_map = CRAFT_LABELS.get(norm, CRAFT_LABELS["chs"])
    fmt_map = FORMAT_LABELS.get(norm, FORMAT_LABELS["chs"])
    preset_map = PRESET_NAME_LABELS.get(norm, PRESET_NAME_LABELS["chs"])
    out: list[dict[str, Any]] = []
    for d in decks:
        row = dict(d)
        try:
            row["craft_cn"] = craft_map[Craft[d["craft"]]]
        except Exception:
            pass
        row["format_cn"] = fmt_map.get(d.get("format", "unlimited"), d.get("format_cn", ""))
        if d.get("is_preset") and d["id"] in preset_map:
            row["name"] = preset_map[d["id"]]
        out.append(row)
    return out


def _localize_state_payload(payload: dict[str, Any], lang: str) -> dict[str, Any]:
    norm = normalize_lang(lang)
    if norm == "chs":
        return payload
    repo = CardRepository.for_lang(norm)
    kw_map = KEYWORD_LABELS.get(norm, KEYWORD_LABELS["chs"])
    preset_map = PRESET_NAME_LABELS.get(norm, PRESET_NAME_LABELS["chs"])
    chs_preset_to_id = {v: k for k, v in PRESET_NAME_LABELS["chs"].items()}
    seat_prefix = {
        "en": ("P1 1st · ", "P2 2nd · "),
        "ja": ("P1 先攻 · ", "P2 後攻 · "),
    }.get(norm, ("P1 先手 · ", "P2 后手 · "))
    out = dict(payload)
    players_out = []
    for p in payload.get("players") or []:
        p2 = dict(p)
        raw_name = str(p.get("name") or "")
        pid = int(p.get("player_id", 0))
        stripped = re.sub(r"^P\d\s*(?:先手|后手)\s*·\s*", "", raw_name)
        if stripped in chs_preset_to_id:
            stripped = preset_map.get(chs_preset_to_id[stripped], stripped)
        p2["name"] = f"{seat_prefix[0 if pid == 0 else 1]}{stripped}"
        for zone in ("hand", "board"):
            z_out = []
            for card in p.get(zone) or []:
                if card.get("hidden"):
                    z_out.append(dict(card))
                    continue
                c2 = dict(card)
                cd = repo.maybe_get(int(card["base_id"]))
                if cd:
                    c2["name"] = cd.name
                    c2["skill_text"] = cd.skill_text
                    c2["tribe_names"] = cd.tribe_names
                c2["keywords_cn"] = [kw_map.get(k, k) for k in (card.get("keywords") or [])]
                z_out.append(c2)
            p2[zone] = z_out
        for z_lbl in ("crests", "faiths"):
            items = []
            for it in p.get(z_lbl) or []:
                it2 = dict(it)
                cd = repo.maybe_get(int(it["base_id"]))
                if cd:
                    it2["name"] = cd.name
                    it2["description"] = cd.skill_text
                items.append(it2)
            p2[z_lbl] = items
        players_out.append(p2)
    out["players"] = players_out
    if payload.get("fusible_options"):
        f_out = []
        for opt in payload["fusible_options"]:
            o2 = dict(opt)
            cd = repo.maybe_get(int(opt["host_base_id"]))
            if cd:
                o2["host_name"] = cd.name
            f_out.append(o2)
        out["fusible_options"] = f_out
    if payload.get("events"):
        ev_out = []
        for ev in payload["events"]:
            e2 = dict(ev)
            if e2.get("base_id") is not None:
                cd = repo.maybe_get(int(e2["base_id"]))
                if cd:
                    e2["card_name"] = cd.name
            ev_out.append(e2)
        out["events"] = ev_out
    if isinstance(payload.get("pending_choice"), dict):
        pc = dict(payload["pending_choice"])
        opts_out = []
        for opt in pc.get("options") or ():
            o2 = dict(opt)
            if o2.get("base_id") is not None:
                cd = repo.maybe_get(int(o2["base_id"]))
                if cd:
                    o2["card_name"] = cd.name
                    o2["skill_text"] = cd.skill_text
                    if o2.get("entity_id") is not None:
                        o2["label"] = cd.name
            opts_out.append(o2)
        pc["options"] = opts_out
        out["pending_choice"] = pc
    return out


class ServerRuntime:
    """Shared multi-room server runtime holding CardRepository, DeckStore, R2 config & auth."""

    def __init__(
        self,
        *,
        deck_store_path: Optional[Path] = None,
        state_db_path: Optional[Path] = None,
        card_img_base_url: Optional[str] = None,
        card_img_ext: Optional[str] = None,
        access_password: Optional[str] = None,
        cloud_mode: Optional[bool] = None,
    ) -> None:
        self.repo = CardRepository.default()
        self.deck_store = DeckStore(self.repo, store_path=deck_store_path) if deck_store_path else DeckStore(self.repo)
        env_db = os.environ.get("BYD_STATE_DB", "").strip()
        resolved_db = state_db_path if state_db_path is not None else (Path(env_db) if env_db else None)
        self.state_store: Optional[SqliteStateStore] = SqliteStateStore(resolved_db) if resolved_db else None
        self.card_img_base_url = (
            card_img_base_url if card_img_base_url is not None else os.environ.get("CARD_IMG_BASE_URL", "")
        ).strip().rstrip("/")
        self.card_img_ext = (
            card_img_ext if card_img_ext is not None else os.environ.get("CARD_IMG_EXT", "webp")
        ).strip().lstrip(".") or "webp"
        self.access_password = (
            access_password if access_password is not None else os.environ.get("ACCESS_PASSWORD", "")
        ).strip()
        self.cloud_mode = cloud_mode if cloud_mode is not None else bool(os.environ.get("K_SERVICE") or os.environ.get("CLOUD_MODE"))

        self._rooms_lock = threading.Lock()
        self._rooms: dict[str, GameSession] = {}
        self._pvp_lock = threading.Lock()
        self._pvp_lobbies: dict[str, dict[str, Any]] = {}
        self._catalog_bytes_by_lang: dict[str, bytes] = {}
        self._img_map_by_lang: dict[str, dict[str, dict[str, str]]] = {}

    def _purge_stale_pvp_lobbies(self) -> None:
        if self.state_store is not None:
            self.state_store.purge_lobbies(PVP_LOBBY_TTL)
            return
        now = time.time()
        stale = [
            pin for pin, lob in self._pvp_lobbies.items()
            if (now - lob["created_at"]) > PVP_LOBBY_TTL
        ]
        for pin in stale:
            del self._pvp_lobbies[pin]

    def _load_lobby(self, pin: str) -> Optional[dict[str, Any]]:
        if self.state_store is not None:
            return self.state_store.get_lobby(pin)
        return self._pvp_lobbies.get(pin)

    def _save_lobby(self, lob: dict[str, Any]) -> None:
        if self.state_store is not None:
            self.state_store.upsert_lobby(lob)
        else:
            self._pvp_lobbies[lob["pin"]] = lob

    def _remove_lobby(self, pin: str) -> None:
        if self.state_store is not None:
            self.state_store.delete_lobby(pin)
        else:
            self._pvp_lobbies.pop(pin, None)

    def pvp_join(
        self,
        pin: str,
        token: str,
        deck_id: str,
        deck_inline: Optional[dict[str, Any]] = None,
        cosmetics: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        pin_s = str(pin or "").strip()
        if not _PIN_RE.match(pin_s):
            raise ValueError("请输入 6 位数字 PIN 码")
        tok = str(token or "").strip() or ("p_" + secrets.token_hex(6))
        probe = self.get_room("default")
        probe._resolve_battle_deck(deck_id or "portal_puppet_artifact", "portal_puppet_artifact", inline=deck_inline)

        with self._pvp_lock:
            self._purge_stale_pvp_lobbies()
            lob = self._load_lobby(pin_s)
            if lob is not None and lob["status"] == "MATCHED":
                if hmac.compare_digest(lob["host_token"], tok):
                    return {"status": "MATCHED", "pin": pin_s, "room_id": lob["room_id"], "seat": 0, "token": tok}
                if lob.get("guest_token") and hmac.compare_digest(lob["guest_token"], tok):
                    return {"status": "MATCHED", "pin": pin_s, "room_id": lob["room_id"], "seat": 1, "token": tok}
                raise ValueError("该 6 位 PIN 已被其他对局占用，请换一个 6 位数字 PIN")

            if lob is None or hmac.compare_digest(lob["host_token"], tok):
                self._save_lobby(
                    {
                        "pin": pin_s,
                        "status": "WAITING",
                        "created_at": time.time(),
                        "host_token": tok,
                        "host_deck_id": deck_id or "portal_puppet_artifact",
                        "host_deck_inline": deck_inline,
                        "host_cosmetics": _sanitize_cosmetics(cosmetics),
                        "room_id": None,
                        "guest_token": None,
                    }
                )
                return {"status": "WAITING", "pin": pin_s, "seat": 0, "token": tok}

            # Second player arrived with matching 6-digit PIN -> Create isolated PvP room!
            rid = "pvp_" + secrets.token_hex(4)
            sess = GameSession(
                repo=self.repo,
                deck_store=self.deck_store,
                room_id=rid,
                pvp_mode=True,
                pvp_tokens={0: lob["host_token"], 1: tok},
                state_store=self.state_store,
            )
            sess.new_game(
                lob["host_deck_id"],
                deck_id or "sword_midrange",
                seed=None,
                deck0_inline=lob.get("host_deck_inline"),
                deck1_inline=deck_inline,
                cosmetics0=lob.get("host_cosmetics"),
                cosmetics1=cosmetics,
            )
            with self._rooms_lock:
                self._rooms[rid] = sess
            lob["status"] = "MATCHED"
            lob["room_id"] = rid
            lob["guest_token"] = tok
            lob["created_at"] = time.time()
            self._save_lobby(lob)
            return {"status": "MATCHED", "pin": pin_s, "room_id": rid, "seat": 1, "token": tok}

    def pvp_status(self, pin: str, token: str) -> dict[str, Any]:
        pin_s = str(pin or "").strip()
        tok = str(token or "").strip()
        with self._pvp_lock:
            self._purge_stale_pvp_lobbies()
            lob = self._load_lobby(pin_s)
            if lob is None:
                return {"status": "EXPIRED"}
            if lob["status"] == "MATCHED":
                seat = 0 if (tok and hmac.compare_digest(lob["host_token"], tok)) else (
                    1 if (tok and lob.get("guest_token") and hmac.compare_digest(lob["guest_token"], tok)) else None
                )
                return {"status": "MATCHED", "room_id": lob["room_id"], "seat": seat}
            return {"status": "WAITING", "pin": pin_s}

    def pvp_cancel(self, pin: str, token: str) -> dict[str, Any]:
        pin_s = str(pin or "").strip()
        tok = str(token or "").strip()
        with self._pvp_lock:
            lob = self._load_lobby(pin_s)
            if lob and lob["status"] == "WAITING" and tok and hmac.compare_digest(lob["host_token"], tok):
                self._remove_lobby(pin_s)
        return {"ok": True}

    def _release_pin_for_room(self, room_id: str) -> None:
        if self.state_store is not None:
            self.state_store.delete_lobby_by_room(room_id)
        with self._pvp_lock:
            to_del = [pin for pin, lob in self._pvp_lobbies.items() if lob.get("room_id") == room_id]
            for pin in to_del:
                del self._pvp_lobbies[pin]

    def pvp_leave(self, room_id: str, token: str) -> dict[str, Any]:
        rid = _sanitize_room_id(room_id)
        sess = self.get_room(rid)
        if sess.pvp_mode:
            seat = sess.seat_for_token(token)
            if seat is not None:
                sess.forfeit(seat)
                self._release_pin_for_room(rid)
        return {"ok": True}

    def get_room(self, room_id: Optional[str]) -> GameSession:
        rid = _sanitize_room_id(room_id)
        if self.state_store is not None:
            saved = self.state_store.load_room(rid, self.repo)
            if saved is not None:
                sess = GameSession(
                    repo=self.repo,
                    deck_store=self.deck_store,
                    room_id=rid,
                    pvp_mode=saved["pvp_mode"],
                    pvp_tokens=saved["pvp_tokens"],
                    state_store=self.state_store,
                    skip_initial_engine=True,
                )
                sess.deck0_id = saved["deck0_id"]
                sess.deck1_id = saved["deck1_id"]
                sess.engine = saved["engine"]
                sess.history = saved["history"]
                sess.ai_seat = saved.get("ai_seat")
                sess.ai_level = saved.get("ai_level", "master")
                sess.last_active = saved["updated_at"]
                return sess
            sess = GameSession(repo=self.repo, deck_store=self.deck_store, room_id=rid, state_store=self.state_store)
            sess._persist()
            return sess

        with self._rooms_lock:
            now = time.time()
            if len(self._rooms) >= MAX_ROOMS:
                expired = [k for k, s in self._rooms.items() if k != "default" and (now - s.last_active) > ROOM_TTL_SECONDS]
                for k in expired:
                    del self._rooms[k]
                if len(self._rooms) >= MAX_ROOMS:
                    oldest_key = min(
                        (k for k in self._rooms if k != "default"),
                        key=lambda k: self._rooms[k].last_active,
                        default=None,
                    )
                    if oldest_key:
                        del self._rooms[oldest_key]
            sess = self._rooms.get(rid)
            if sess is None:
                sess = GameSession(repo=self.repo, deck_store=self.deck_store, room_id=rid)
                self._rooms[rid] = sess
            return sess

    def create_room_id(self) -> str:
        return "r_" + secrets.token_hex(4)

    def room_count(self) -> int:
        if self.state_store is not None:
            return self.state_store.room_count()
        with self._rooms_lock:
            return len(self._rooms)

    def repo_for_lang(self, lang: str = "chs") -> CardRepository:
        return CardRepository.for_lang(normalize_lang(lang))

    def get_catalog_bytes(self, lang: str = "chs") -> bytes:
        norm = normalize_lang(lang)
        if norm not in self._catalog_bytes_by_lang:
            self._catalog_bytes_by_lang[norm] = build_cards_catalog_bytes(self.repo_for_lang(norm))
        return self._catalog_bytes_by_lang[norm]

    def get_img_map(self, lang: str = "chs") -> dict[str, dict[str, str]]:
        norm = normalize_lang(lang)
        if norm not in self._img_map_by_lang:
            repo = self.repo_for_lang(norm)
            out: dict[str, dict[str, str]] = {}
            for c in repo.all_cards():
                if not c.in_official_pool:
                    continue
                h = c.img_hashes()
                if h["card"] or h["list"]:
                    out[str(c.base_id)] = {k: v for k, v in h.items() if v}
            self._img_map_by_lang[norm] = out
        return self._img_map_by_lang[norm]

    def config_payload(self, lang: str = "chs") -> dict[str, Any]:
        norm = normalize_lang(lang)
        return {
            "lang": norm,
            "img_folder": LANG_IMG_FOLDER[norm],
            "card_img_base_url": self.card_img_base_url,
            "card_img_ext": self.card_img_ext,
            "cloud_mode": self.cloud_mode,
            "auth_required": bool(self.access_password),
            "img_map": self.get_img_map(norm) if self.card_img_base_url else {},
        }

    def auth_token(self) -> str:
        if not self.access_password:
            return ""
        return hmac.new(self.access_password.encode("utf-8"), b"byd-sim-v1-auth", hashlib.sha256).hexdigest()

    def is_authorized(self, cookie_header: Optional[str]) -> bool:
        if not self.access_password:
            return True
        if not cookie_header:
            return False
        jar = SimpleCookie()
        try:
            jar.load(cookie_header)
        except Exception:
            return False
        morsel = jar.get("byd_auth")
        if morsel is None:
            return False
        return hmac.compare_digest(morsel.value, self.auth_token())


def _render_fallback_svg(base_id: int, repo: CardRepository) -> bytes:
    cd = repo.maybe_get(base_id)
    name = cd.name if cd else str(base_id)
    craft_colors = {
        "FOREST": ("#1d4a2d", "#5fe07d"),
        "SWORD": ("#5c3d13", "#f0b935"),
        "RUNE": ("#272d6e", "#7aa2ff"),
        "DRAGON": ("#5c2813", "#ff844b"),
        "ABYSS": ("#4c183c", "#e85ba8"),
        "HAVEN": ("#4c4620", "#ffe78c"),
        "PORTAL": ("#133a5c", "#35c5f0"),
        "NEUTRAL": ("#3a3e4d", "#a6b1cc"),
    }
    bg, accent = craft_colors.get(cd.craft.name if cd else "NEUTRAL", ("#2b2d42", "#8d99ae"))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="240" height="320" viewBox="0 0 240 320">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg}"/>
      <stop offset="100%" stop-color="#0b0e18"/>
    </linearGradient>
  </defs>
  <rect width="240" height="320" rx="14" fill="url(#g)"/>
  <circle cx="120" cy="118" r="56" fill="none" stroke="{accent}" stroke-width="2.5" opacity="0.45"/>
  <circle cx="120" cy="118" r="38" fill="{accent}" opacity="0.14"/>
  <text x="120" y="126" fill="{accent}" font-family="sans-serif" font-size="22" font-weight="700" text-anchor="middle">{cd.type_cn if cd else '卡'}</text>
  <text x="120" y="235" fill="#f2f5ff" font-family="sans-serif" font-size="16" font-weight="600" text-anchor="middle">{name[:12]}</text>
  <text x="120" y="260" fill="{accent}" font-family="monospace" font-size="12" text-anchor="middle">ID {base_id}</text>
</svg>"""
    return svg.encode("utf-8")


def _get_card_image(
    base_id: int,
    repo: CardRepository,
    *,
    variant: str = "card",
    style_index: Optional[int] = None,
    lang: Optional[str] = None,
) -> tuple[bytes, str]:
    use_repo = CardRepository.for_lang(lang) if lang else repo
    img_folder = LANG_IMG_FOLDER.get(use_repo.lang, "chs")
    cd = use_repo.maybe_get(base_id)

    # 1. Prefer local official_cards PNG artwork in requested language (chs / eng / jpn)
    if cd is not None:
        rel_path = ""
        if style_index is not None and 0 <= style_index < len(cd.style_cards):
            st = cd.style_cards[style_index]
            h = st.get("evo_hash") if variant in ("evo", "evo_list") and st.get("evo_hash") else st.get("hash")
            if h:
                folder = "list" if variant in ("list", "evo_list") else "card"
                cand = OFFICIAL_DIR / "images" / img_folder / folder / f"{h}.png"
                if cand.is_file():
                    return cand.read_bytes(), "image/png"
                cand_fallback = OFFICIAL_DIR / "images" / img_folder / "card" / f"{h}.png"
                if cand_fallback.is_file():
                    return cand_fallback.read_bytes(), "image/png"

        if variant == "list":
            rel_path = cd.list_image_path or cd.card_image_path
        elif variant == "evo":
            rel_path = cd.evo_card_image_path or cd.card_image_path
        elif variant == "evo_list":
            rel_path = cd.evo_list_image_path or cd.list_image_path or cd.evo_card_image_path or cd.card_image_path
        else:
            rel_path = cd.card_image_path

        if rel_path:
            local_fp = (OFFICIAL_DIR / rel_path).resolve()
            if str(local_fp).startswith(str(OFFICIAL_DIR.resolve())) and local_fp.is_file():
                return local_fp.read_bytes(), "image/png"

    # 2. Fallback: existing webp cache or DotGG remote fetch
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f"{base_id}.webp"
    if cached.exists() and cached.stat().st_size > 128:
        return cached.read_bytes(), "image/webp"

    if cd and cd.image_url:
        try:
            req = urllib.request.Request(cd.image_url, headers={"User-Agent": "byd-local-sim/0.3"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                raw = resp.read()
                if len(raw) > 128:
                    cached.write_bytes(raw)
                    ct = resp.headers.get("Content-Type", "image/webp")
                    return raw, ct
        except Exception:
            pass
    return _render_fallback_svg(base_id, use_repo), "image/svg+xml"


_AUTH_GATE_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Shadowverse: Worlds Beyond — 访问验证</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{min-height:100vh;display:flex;align-items:center;justify-content:center;background:radial-gradient(circle at 50% 20%,#1e283b,#0c1018);color:#edf2fb;font-family:"Microsoft YaHei",system-ui,sans-serif}
.box{width:min(380px,92vw);background:#171d29;border:1.5px solid #b89a5c;border-radius:6px;padding:28px 24px;text-align:center;box-shadow:0 20px 60px rgba(0,0,0,.65)}
h1{font-size:18px;letter-spacing:2px;color:#f5e6c5;margin-bottom:6px}
p{font-size:12.5px;color:#93a0b8;margin-bottom:18px}
input{width:100%;background:#0e121a;border:1px solid rgba(196,210,232,.3);border-radius:4px;padding:10px 12px;color:#fff;font-size:14px;margin-bottom:12px}
input:focus{outline:none;border-color:#2ad1ef}
button{width:100%;background:linear-gradient(180deg,#259bb8,#146a82);border:1px solid #48d8f5;color:#fff;font-weight:700;padding:10px;border-radius:4px;cursor:pointer;font-size:14px}
.err{color:#ef4d60;font-size:12px;margin-top:10px;min-height:16px}
</style>
</head>
<body>
<div class="box">
  <h1>SHADOWVERSE: WORLDS BEYOND</h1>
  <p>私人牌桌 · 请输入访问口令</p>
  <form id="f"><input id="pw" type="password" placeholder="请输入访问口令" autofocus required/><button type="submit">进入牌桌</button></form>
  <div id="err" class="err"></div>
</div>
<script>
document.getElementById('f').onsubmit=async(e)=>{
  e.preventDefault();
  const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password:document.getElementById('pw').value})});
  if(r.ok){location.reload();}else{document.getElementById('err').textContent='口令不正确，请重试';}
};
</script>
</body>
</html>""".encode("utf-8")


def make_handler(runtime_or_session: ServerRuntime | GameSession):
    if isinstance(runtime_or_session, GameSession):
        rt = ServerRuntime(deck_store_path=runtime_or_session.deck_store.store_path)
        rt._rooms["default"] = runtime_or_session
    else:
        rt = runtime_or_session

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_bytes(
            self,
            raw: bytes,
            content_type: str,
            *,
            cache_control: str = "no-store",
            status: int = HTTPStatus.OK,
            extra_headers: Optional[list[tuple[str, str]]] = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", cache_control)
            if extra_headers:
                for k, v in extra_headers:
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _send_json(self, obj: Any, status: int = HTTPStatus.OK, extra_headers: Optional[list[tuple[str, str]]] = None) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self._send_bytes(raw, "application/json; charset=utf-8", status=status, extra_headers=extra_headers)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(body.decode("utf-8"))

        def _room_id(self, qs: dict[str, list[str]], body: Optional[dict[str, Any]] = None) -> str:
            if qs.get("room"):
                return _sanitize_room_id(qs["room"][0])
            if self.headers.get("X-Room-Id"):
                return _sanitize_room_id(self.headers.get("X-Room-Id"))
            if body and body.get("room_id"):
                return _sanitize_room_id(str(body["room_id"]))
            return "default"

        def _check_auth_or_reject(self, path: str, is_api: bool) -> bool:
            if path in ("/healthz", "/api/auth/login"):
                return True
            if rt.is_authorized(self.headers.get("Cookie")):
                return True
            if is_api:
                self._send_json({"error": "需要访问口令"}, status=HTTPStatus.UNAUTHORIZED)
            else:
                self._send_bytes(_AUTH_GATE_HTML, "text/html; charset=utf-8", status=HTTPStatus.UNAUTHORIZED)
            return False

        def do_GET(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/healthz":
                self._send_json({"ok": True, "rooms": rt.room_count(), "cloud_mode": rt.cloud_mode})
                return

            is_api = path.startswith("/api/")
            if not self._check_auth_or_reject(path, is_api=is_api):
                return

            lang = normalize_lang((qs.get("lang") or ["chs"])[0])
            if path == "/api/config":
                self._send_json(rt.config_payload(lang))
                return
            if path == "/api/pvp/status":
                pin = (qs.get("pin") or [""])[0]
                tok = (qs.get("token") or [self.headers.get("X-Player-Token") or ""])[0]
                self._send_json(rt.pvp_status(pin, tok))
                return
            if path == "/api/state":
                sess = rt.get_room(self._room_id(qs))
                tok = (qs.get("token") or [self.headers.get("X-Player-Token") or ""])[0]
                vseat = sess.seat_for_token(tok) if sess.pvp_mode else None
                self._send_json(_localize_state_payload(sess.get_state(viewer_seat=vseat), lang))
                return
            if path == "/api/cards":
                raw = rt.get_catalog_bytes(lang)
                self._send_bytes(raw, "application/json; charset=utf-8", cache_control="public, max-age=300")
                return
            if path == "/api/decks":
                self._send_json({"decks": _localize_decks_list(rt.deck_store.list_decks(), lang)})
                return
            if path.startswith("/api/decks/"):
                deck_id = urllib.parse.unquote(path[len("/api/decks/"):]).strip("/")
                d = rt.deck_store.get_deck(deck_id)
                if d is None:
                    self._send_json({"error": "未找到牌组"}, status=HTTPStatus.NOT_FOUND)
                else:
                    self._send_json({"deck": _localize_decks_list([d], lang)[0]})
                return
            if path.startswith("/api/card_img/"):
                try:
                    bid = int(path.rsplit("/", 1)[-1])
                except ValueError:
                    self.send_error(HTTPStatus.BAD_REQUEST)
                    return
                variant = (qs.get("variant") or ["card"])[0]
                style_raw = (qs.get("style") or [None])[0]
                style_idx = int(style_raw) if (style_raw is not None and style_raw.isdigit()) else None

                # Cloud Run + Cloudflare R2 CDN redirect (zero image egress through Cloud Run!)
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
                        self.send_response(HTTPStatus.FOUND)
                        self.send_header("Location", cdn_url)
                        self.send_header("Cache-Control", "public, max-age=86400")
                        self.end_headers()
                        return

                raw, ct = _get_card_image(bid, rt.repo, variant=variant, style_index=style_idx, lang=lang)
                self._send_bytes(raw, ct, cache_control="public, max-age=86400")
                return
            if path.startswith("/api/official_img/"):
                parts = path[len("/api/official_img/"):].split("/")
                if len(parts) == 2 and parts[0] in ("card", "list") and parts[1].endswith(".png"):
                    h = parts[1][:-4]
                    if _HEX_HASH_RE.match(h):
                        if rt.card_img_base_url:
                            cdn_url = f"{rt.card_img_base_url}/{parts[0]}/{h}.{rt.card_img_ext}"
                            self.send_response(HTTPStatus.FOUND)
                            self.send_header("Location", cdn_url)
                            self.send_header("Cache-Control", "public, max-age=86400")
                            self.end_headers()
                            return
                        fp = (OFFICIAL_DIR / "images" / "chs" / parts[0] / f"{h}.png").resolve()
                        if str(fp).startswith(str(OFFICIAL_DIR.resolve())) and fp.is_file():
                            self._send_bytes(fp.read_bytes(), "image/png", cache_control="public, max-age=86400")
                            return
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            if path.startswith("/wbarts/"):
                rel_w = urllib.parse.unquote(path[len("/wbarts/"):]).lstrip("/")
                root_dir = WEB_DIR.parent.parent
                wb_dist = (root_dir / "deploy" / "wbarts_dist").resolve()
                wb_raw = (root_dir / "site_assets" / "wbarts").resolve()
                candidates = [(wb_dist, (wb_dist / rel_w).resolve()), (wb_raw, (wb_raw / rel_w).resolve())]
                if rel_w.endswith(".webp"):
                    candidates.append((wb_raw, (wb_raw / (rel_w[:-5] + ".png")).resolve()))
                fp_hit: Optional[Path] = None
                for base_dir, cand in candidates:
                    if str(cand).startswith(str(base_dir)) and cand.is_file():
                        fp_hit = cand
                        break
                if fp_hit is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                suf = fp_hit.suffix.lower()
                ct = (
                    "image/webp" if suf == ".webp"
                    else "image/png" if suf == ".png"
                    else "image/svg+xml" if suf == ".svg"
                    else "application/json; charset=utf-8" if suf == ".json"
                    else (mimetypes.guess_type(str(fp_hit))[0] or "application/octet-stream")
                )
                self._send_bytes(fp_hit.read_bytes(), ct, cache_control="public, max-age=86400")
                return

            # Static files from web/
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
                self.send_error(HTTPStatus.NOT_FOUND)
                return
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
            cc = "public, max-age=604800" if rel.startswith(("official/", "assets/")) else "no-store"
            self._send_bytes(raw, ct_full, cache_control=cc)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)
            try:
                body = self._read_json()
                if path == "/api/auth/login":
                    pw = str(body.get("password") or "")
                    if not rt.access_password or hmac.compare_digest(pw, rt.access_password):
                        tok = rt.auth_token()
                        hdrs = [("Set-Cookie", f"byd_auth={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000")]
                        self._send_json({"ok": True}, extra_headers=hdrs)
                    else:
                        self._send_json({"error": "口令不正确"}, status=HTTPStatus.UNAUTHORIZED)
                    return

                if not self._check_auth_or_reject(path, is_api=True):
                    return

                lang = normalize_lang((qs.get("lang") or [body.get("lang") or "chs"])[0])
                if path == "/api/pvp/join":
                    res = rt.pvp_join(
                        body.get("pin", ""),
                        body.get("token", ""),
                        body.get("deck_id", "portal_puppet_artifact"),
                        deck_inline=body.get("deck"),
                        cosmetics=body.get("cosmetics"),
                    )
                    self._send_json(res)
                elif path == "/api/pvp/cancel":
                    self._send_json(rt.pvp_cancel(body.get("pin", ""), body.get("token", "")))
                elif path == "/api/pvp/leave":
                    self._send_json(rt.pvp_leave(body.get("room_id", ""), body.get("token", "")))
                elif path == "/api/rooms":
                    rid = rt.create_room_id()
                    sess = rt.get_room(rid)
                    if (
                        body.get("deck0_id")
                        or body.get("deck0")
                        or body.get("deck1_id")
                        or body.get("deck1")
                        or ("ai_seat" in body)
                        or ("cosmetics" in body)
                        or ("cosmetics0" in body)
                        or ("cosmetics1" in body)
                    ):
                        c0 = body.get("cosmetics0") if "cosmetics0" in body else body.get("cosmetics")
                        c1 = body.get("cosmetics1")
                        st = sess.new_game(
                            body.get("deck0_id", "portal_puppet_artifact"),
                            body.get("deck1_id", "sword_midrange"),
                            int(body["seed"]) if body.get("seed") is not None else None,
                            deck0_inline=body.get("deck0"),
                            deck1_inline=body.get("deck1"),
                            ai_seat=body.get("ai_seat", _UNSET),
                            ai_level=body.get("ai_level"),
                            cosmetics0=c0,
                            cosmetics1=c1,
                        )
                        self._send_json({"room_id": rid, "state": _localize_state_payload(st, lang)})
                    else:
                        self._send_json({"room_id": rid, "state": _localize_state_payload(sess.get_state(), lang)})
                elif path == "/api/cosmetics":
                    sess = rt.get_room(self._room_id(qs, body))
                    tok = (qs.get("token") or [body.get("token") or self.headers.get("X-Player-Token") or ""])[0]
                    c_in = body.get("cosmetics") if isinstance(body.get("cosmetics"), dict) else body
                    st = sess.set_cosmetics(body.get("seat"), c_in, token=tok)
                    self._send_json(_localize_state_payload(st, lang))
                elif path == "/api/action":
                    sess = rt.get_room(self._room_id(qs, body))
                    tok = (qs.get("token") or [body.get("token") or self.headers.get("X-Player-Token") or ""])[0]
                    self._send_json(_localize_state_payload(sess.apply_action(body, token=tok), lang))
                elif path == "/api/ai_step":
                    sess = rt.get_room(self._room_id(qs, body))
                    self._send_json(_localize_state_payload(sess.step_ai(), lang))
                elif path == "/api/new_game":
                    sess = rt.get_room(self._room_id(qs, body))
                    d0 = body.get("deck0_id", "portal_puppet_artifact")
                    d1 = body.get("deck1_id", "sword_midrange")
                    seed = body.get("seed")
                    st = sess.new_game(
                        d0,
                        d1,
                        int(seed) if seed is not None else None,
                        deck0_inline=body.get("deck0"),
                        deck1_inline=body.get("deck1"),
                        ai_seat=body.get("ai_seat", _UNSET),
                        ai_level=body.get("ai_level"),
                        cosmetics0=body.get("cosmetics0") if "cosmetics0" in body else body.get("cosmetics"),
                        cosmetics1=body.get("cosmetics1"),
                    )
                    self._send_json(_localize_state_payload(st, lang))
                elif path == "/api/undo":
                    sess = rt.get_room(self._room_id(qs, body))
                    self._send_json(_localize_state_payload(sess.undo(), lang))
                elif path == "/api/decks":
                    saved = rt.deck_store.save_deck(
                        name=body.get("name", ""),
                        craft=body.get("craft", "PORTAL"),
                        battle_format=body.get("format", "rotation"),
                        cards=body.get("cards") or [],
                        deck_id=body.get("id") or None,
                        cover_card_id=body.get("cover_card_id"),
                    )
                    self._send_json({"deck": _localize_decks_list([saved], lang)[0], "decks": _localize_decks_list(rt.deck_store.list_decks(), lang)})
                elif path == "/api/decks/delete":
                    deck_id = str(body.get("id") or "")
                    rt.deck_store.delete_deck(deck_id)
                    self._send_json({"ok": True, "decks": _localize_decks_list(rt.deck_store.list_decks(), lang)})
                elif path == "/api/decks/duplicate":
                    source_id = str(body.get("source_id") or "")
                    new_name = body.get("name")
                    dup = rt.deck_store.duplicate_deck(source_id, new_name=new_name)
                    self._send_json({"deck": _localize_decks_list([dup], lang)[0], "decks": _localize_decks_list(rt.deck_store.list_decks(), lang)})
                elif path == "/api/decks/encode":
                    craft_str = str(body.get("craft", "PORTAL")).upper()
                    battle_fmt = str(body.get("format", "rotation"))
                    cards_list = [int(x) for x in (body.get("cards") or [])]
                    cr_enum = Craft[craft_str]
                    code = encode_deck_code(cr_enum, battle_fmt, cards_list, rt.repo)
                    off_hash = encode_official_qr_hash(cr_enum, battle_fmt, cards_list) if cards_list else ""
                    off_url = encode_official_share_url(cr_enum, battle_fmt, cards_list, lang=lang) if cards_list else ""
                    self._send_json({"deck_code": code, "official_hash": off_hash, "official_url": off_url})
                elif path == "/api/decks/decode":
                    code = str(body.get("code") or "")
                    decoded = rt.deck_store.decode_any_code(code)
                    self._send_json({"decoded": decoded})
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
            except PermissionError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.FORBIDDEN)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

        def do_DELETE(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            if not self._check_auth_or_reject(path, is_api=True):
                return
            try:
                if path.startswith("/api/decks/"):
                    deck_id = urllib.parse.unquote(path[len("/api/decks/"):]).strip("/")
                    rt.deck_store.delete_deck(deck_id)
                    self._send_json({"ok": True, "decks": rt.deck_store.list_decks()})
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
            except PermissionError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.FORBIDDEN)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    return Handler


def main() -> None:
    env_port = os.environ.get("PORT")
    default_host = os.environ.get("HOST") or ("0.0.0.0" if env_port else "127.0.0.1")
    default_port = int(env_port) if env_port else 8765

    ap = argparse.ArgumentParser(description="Shadowverse: Worlds Beyond tabletop & deck builder server")
    ap.add_argument("--host", default=default_host)
    ap.add_argument("--port", type=int, default=default_port)
    args = ap.parse_args()

    runtime = ServerRuntime()
    httpd = ThreadingHTTPServer((args.host, args.port), make_handler(runtime))
    print(f"[BYD-SIM] 服务已启动 -> http://{args.host}:{args.port} (cloud_mode={runtime.cloud_mode})")
    if runtime.card_img_base_url:
        print(f"[BYD-SIM] 卡图 CDN/R2 地址 -> {runtime.card_img_base_url} (*.{runtime.card_img_ext})")
    print(f"[BYD-SIM] 牌组编辑器 -> http://{args.host}:{args.port}/deck")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[BYD-SIM] 服务已关闭")
        httpd.server_close()


if __name__ == "__main__":
    main()
