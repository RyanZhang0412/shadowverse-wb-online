"""Persistent saved-deck storage, validation, and deck-code encoding for Shadowverse: Worlds Beyond.

Supports:
  - Saving, updating, duplicating, and deleting custom decks in `byd_sim/saved_decks.json`
  - Built-in preset decks (read-only templates that can be played or copied into My Decks)
  - Official BYD deck rules:
      * Formats: `rotation` (指定系列), `unlimited` (无限制), `basic` (基础系列)
      * Craft restriction: selected craft + Neutral only (no tokens)
      * Copy limit: up to `deck_enabled_num` (3) copies per card
      * Draft saving (<40 or >40 cards -> `is_draft=True`, 暂时保存牌组)
      * Battle-ready validation (exact 40 cards, valid craft/format/copies)
  - Dual Deck Code system:
      * 4-character alphanumeric local quick code (e.g. `A7K2`, matching official 4-char UX)
      * Portable self-contained code (`BYD1-...`) encoding craft + format + card counts
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import threading
import time
import urllib.parse
import uuid
import zlib
from collections import Counter
from pathlib import Path
from typing import Any, Optional

import byd_sim.cards as cards_mod
from byd_sim.data import CRAFT_CN, CardRepository, Craft

DEFAULT_STORE_PATH = Path(__file__).resolve().parent / "saved_decks.json"

VALID_FORMATS = ("rotation", "unlimited", "basic")
FORMAT_CN = {
    "rotation": "指定系列",
    "unlimited": "无限制",
    "basic": "基础系列",
}
FORMAT_TO_INT = {"rotation": 1, "unlimited": 2, "basic": 3}
INT_TO_FORMAT = {1: "rotation", 2: "unlimited", 3: "basic"}

PLAYABLE_CRAFTS = (
    Craft.FOREST,
    Craft.SWORD,
    Craft.RUNE,
    Craft.DRAGON,
    Craft.ABYSS,
    Craft.HAVEN,
    Craft.PORTAL,
)

_SHORT_CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def _make_short_code(seed_str: str, used: set[str]) -> str:
    """Deterministic 4-char unambiguous uppercase code (like official 4-char deck code)."""
    nonce = 0
    while True:
        digest = hashlib.sha256(f"{seed_str}:{nonce}".encode("utf-8")).digest()
        chars = [_SHORT_CODE_ALPHABET[digest[i] % len(_SHORT_CODE_ALPHABET)] for i in range(4)]
        code = "".join(chars)
        if code not in used:
            return code
        nonce += 1


def normalize_card_list(cards: list[int], repo: CardRepository) -> list[int]:
    """Return deck card IDs sorted in official cost -> craft -> base_id order."""
    def _key(bid: int) -> tuple[int, int, int]:
        cd = repo.maybe_get(bid)
        if cd is None:
            return (99, 99, bid)
        return (cd.cost, 0 if cd.craft != Craft.NEUTRAL else 1, bid)

    return sorted((int(x) for x in cards), key=_key)


def validate_deck(
    *,
    craft: Craft,
    battle_format: str,
    cards: list[int],
    repo: CardRepository,
    require_complete_40: bool = False,
) -> list[str]:
    """Validate deck legality against official BYD construction rules. Returns list of error messages."""
    errors: list[str] = []
    if craft not in PLAYABLE_CRAFTS:
        errors.append(f"不支持的主职业：{craft.name}")
    if battle_format not in VALID_FORMATS:
        errors.append(f"不支持的对战形式：{battle_format}")

    counts = Counter(int(x) for x in cards)
    group_counts: Counter[int] = Counter()
    group_meta: dict[int, tuple[str, int]] = {}
    for bid, qty in counts.items():
        cd = repo.maybe_get(bid)
        if cd is None:
            errors.append(f"未知卡牌 ID：{bid}")
            continue
        if not cd.is_deck_legal:
            errors.append(f"『{cd.name}』不可编入牌组（衍生卡或非构筑卡）")
            continue
        if cd.craft not in (craft, Craft.NEUTRAL):
            errors.append(f"『{cd.name}』属于{cd.craft_cn}，不可编入{CRAFT_CN.get(craft, craft.name)}牌组")
        if battle_format == "rotation" and not cd.is_include_rotation:
            errors.append(f"『{cd.name}』不属于指定系列")
        elif battle_format == "basic" and cd.card_set_id != 10000:
            errors.append(f"『{cd.name}』不属于基础系列")
        gid = cd.reprint_group_id or cd.base_id
        group_counts[gid] += qty
        group_meta[gid] = (cd.name, max(1, cd.deck_enabled_num))

    for gid, total_qty in group_counts.items():
        gname, max_copies = group_meta[gid]
        if total_qty > max_copies:
            errors.append(f"『{gname}』超过同名上限（{total_qty}/{max_copies}）")

    if require_complete_40 and len(cards) != 40:
        errors.append(f"对战牌组必须恰好 40 张（当前 {len(cards)} 张）")
    return errors


def encode_deck_code(craft: Craft, battle_format: str, cards: list[int], repo: CardRepository) -> str:
    """Encode a deck into a compact, portable `BYD1-...` deck code string."""
    counts = Counter(int(x) for x in cards)
    ordered = sorted(counts.items(), key=lambda kv: kv[0])
    payload_obj = {
        "v": 1,
        "c": int(craft),
        "f": FORMAT_TO_INT.get(battle_format, 2),
        "d": [[bid, qty] for bid, qty in ordered],
    }
    raw = json.dumps(payload_obj, separators=(",", ":")).encode("utf-8")
    comp = zlib.compress(raw, level=9)
    b64 = base64.urlsafe_b64encode(comp).decode("ascii").rstrip("=")
    return f"BYD1-{b64}"


def decode_portable_deck_code(code: str, repo: CardRepository) -> dict[str, Any]:
    """Decode a `BYD1-...` portable deck code string."""
    cleaned = code.strip()
    if not cleaned.upper().startswith("BYD1-"):
        raise ValueError("牌组代码格式无效（需为 4 位本地代码或 BYD1-... 便携代码）")
    b64 = cleaned[5:].strip()
    pad = "=" * ((4 - len(b64) % 4) % 4)
    try:
        comp = base64.urlsafe_b64decode((b64 + pad).encode("ascii"))
        obj = json.loads(zlib.decompress(comp).decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"无法解析牌组代码：{exc}") from exc

    if not isinstance(obj, dict) or obj.get("v") != 1:
        raise ValueError("不支持的牌组代码版本")
    craft_int = int(obj.get("c", 0))
    if craft_int not in Craft._value2member_map_ or Craft(craft_int) not in PLAYABLE_CRAFTS:
        raise ValueError("牌组代码包含无效职业")
    craft = Craft(craft_int)
    battle_format = INT_TO_FORMAT.get(int(obj.get("f", 2)), "unlimited")

    cards: list[int] = []
    for item in obj.get("d") or []:
        if not (isinstance(item, list) and len(item) == 2):
            raise ValueError("牌组代码卡牌项损坏")
        bid, qty = int(item[0]), int(item[1])
        if qty <= 0 or qty > 3:
            raise ValueError(f"卡牌 {bid} 张数异常：{qty}")
        if repo.maybe_get(bid) is None:
            raise ValueError(f"牌组代码包含未知卡牌：{bid}")
        cards.extend([bid] * qty)

    cards = normalize_card_list(cards, repo)
    errs = validate_deck(craft=craft, battle_format=battle_format, cards=cards, repo=repo, require_complete_40=False)
    if errs:
        raise ValueError("；".join(errs[:3]))
    return {
        "craft": craft.name,
        "format": battle_format,
        "cards": cards,
    }


OFFICIAL_QR_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
_OFFICIAL_QR_CHAR_MAP = {ch: idx for idx, ch in enumerate(OFFICIAL_QR_ALPHABET)}
_OFFICIAL_QR_HASH_RE = re.compile(
    r"(?<![A-Za-z0-9\-_.])([1-9]\.[1-7](?:\.[0-9A-Za-z\-_]{4}){1,40})(?![A-Za-z0-9\-_.])"
)
_LANG_URL_SEG = {"chs": "chs", "en": "en", "ja": "ja", "cht": "cht"}


def encode_official_qr_hash(craft: Craft, battle_format: str, cards: list[int]) -> str:
    """Encode a deck into official SVWB ``hash=format.class.c0.c1...`` format."""
    fmt_id = FORMAT_TO_INT.get(battle_format, 1)
    tokens: list[str] = []
    for raw_bid in cards:
        n = int(raw_bid)
        if n < 0 or n >= 64**4:
            raise ValueError(f"卡牌 ID 超出 4 位官方 64 进制范围：{raw_bid}")
        tokens.append("".join(OFFICIAL_QR_ALPHABET[(n >> sh) & 63] for sh in (18, 12, 6, 0)))
    return f"{fmt_id}.{int(craft)}." + ".".join(tokens) if tokens else f"{fmt_id}.{int(craft)}"


def encode_official_share_url(
    craft: Craft,
    battle_format: str,
    cards: list[int],
    lang: str = "chs",
) -> str:
    """Build an official ``shadowverse-wb.com/.../deck/detail/?hash=...`` share URL."""
    seg = _LANG_URL_SEG.get(lang, "chs")
    h = encode_official_qr_hash(craft, battle_format, cards)
    return f"https://shadowverse-wb.com/{seg}/deck/detail/?hash={h}"


def extract_official_qr_hash(raw: str) -> Optional[str]:
    """Extract an official SVWB ``<fmt>.<class>.<4-char>...`` hash from a URL, query, or bare string."""
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    if "hash=" in cleaned:
        try:
            parsed = urllib.parse.urlsplit(cleaned)
            for qpart in (parsed.query, parsed.fragment):
                if not qpart:
                    continue
                qs = urllib.parse.parse_qs(qpart)
                for val in qs.get("hash") or ():
                    v = val.strip()
                    m_exact = _OFFICIAL_QR_HASH_RE.fullmatch(v)
                    if m_exact:
                        return m_exact.group(1)
        except Exception:
            pass
    m = _OFFICIAL_QR_HASH_RE.search(cleaned)
    return m.group(1) if m else None


def decode_official_qr_hash(raw: str, repo: CardRepository) -> dict[str, Any]:
    """Decode an official SVWB share URL or hash string and enforce swb-core rule coverage."""
    from byd_sim.swb_adapter import swb_card_ids

    h = extract_official_qr_hash(raw)
    if not h:
        raise ValueError("无法识别官方卡组分享链接或二维码 hash")

    segs = h.split(".")
    if len(segs) < 3:
        raise ValueError("官方卡组 hash 缺少卡牌段")
    fmt_id = int(segs[0])
    cls_id = int(segs[1])
    if cls_id not in Craft._value2member_map_ or Craft(cls_id) not in PLAYABLE_CRAFTS:
        raise ValueError(f"官方卡组包含无效职业编号：{cls_id}")
    craft = Craft(cls_id)
    battle_format = INT_TO_FORMAT.get(fmt_id, "rotation" if fmt_id == 1 else "unlimited")

    cards: list[int] = []
    for tok in segs[2:]:
        if len(tok) != 4:
            raise ValueError(f"官方卡组卡牌编码长度异常：{tok}")
        val = 0
        for ch in tok:
            digit = _OFFICIAL_QR_CHAR_MAP.get(ch)
            if digit is None:
                raise ValueError(f"官方卡组卡牌编码含非法字符：{tok}")
            val = (val << 6) | digit
        cards.append(val)

    # Rule Coverage Gate (mirrors SWB-RL audit_official_deck)
    swb_ids = swb_card_ids()
    for bid in cards:
        cd = repo.maybe_get(bid)
        if cd is None:
            raise ValueError(f"官方二维码含未知新弹卡牌 ID：{bid}（rule_not_covered:{bid}）")
        if swb_ids and bid not in swb_ids:
            raise ValueError(f"引擎尚未精确覆盖卡牌『{cd.name}』({bid})（rule_not_exact:{bid}）")

    norm_cards = normalize_card_list(cards, repo)
    errs = validate_deck(
        craft=craft,
        battle_format=battle_format,
        cards=norm_cards,
        repo=repo,
        require_complete_40=False,
    )
    if errs and battle_format == "rotation":
        errs_unlim = validate_deck(
            craft=craft,
            battle_format="unlimited",
            cards=norm_cards,
            repo=repo,
            require_complete_40=False,
        )
        if not errs_unlim:
            battle_format = "unlimited"
            errs = []
    if errs:
        raise ValueError("；".join(errs[:3]))

    return {
        "source": "official_qr",
        "craft": craft.name,
        "format": battle_format,
        "cards": norm_cards,
        "trainable": len(norm_cards) == 40,
        "official_hash": h,
    }


def _pick_default_cover(cards: list[int], repo: CardRepository) -> Optional[int]:
    if not cards:
        return None
    best = None
    for bid in cards:
        cd = repo.maybe_get(bid)
        if cd is None:
            continue
        score = (cd.rarity, cd.cost, 1 if cd.craft != Craft.NEUTRAL else 0, bid)
        if best is None or score > best[0]:
            best = (score, bid)
    return best[1] if best else cards[0]


class DeckStore:
    """Thread-safe persistent store for user-built decks + built-in presets."""

    def __init__(self, repo: CardRepository, store_path: Path = DEFAULT_STORE_PATH) -> None:
        self.repo = repo
        self.store_path = store_path
        self.lock = threading.Lock()
        self._user_decks: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.store_path.exists():
            self._user_decks = {}
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            items = raw.get("decks") if isinstance(raw, dict) else raw
            loaded: dict[str, dict[str, Any]] = {}
            if isinstance(items, list):
                for row in items:
                    if isinstance(row, dict) and row.get("id"):
                        loaded[str(row["id"])] = row
            self._user_decks = loaded
        except Exception:
            self._user_decks = {}

    def _persist(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.store_path.with_suffix(".tmp")
        payload = {"version": 1, "decks": list(self._user_decks.values())}
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.store_path)

    def _used_short_codes(self) -> set[str]:
        used = {str(d.get("short_code", "")).upper() for d in self._user_decks.values() if d.get("short_code")}
        for pid in cards_mod.PRESET_DECKS:
            used.add(_make_short_code(f"preset:{pid}", set()))
        return used

    def _enrich_record(self, rec: dict[str, Any], *, is_preset: bool) -> dict[str, Any]:
        craft = Craft[rec["craft"]] if isinstance(rec["craft"], str) else Craft(rec["craft"])
        cards = normalize_card_list(rec["cards"], self.repo)
        battle_format = rec.get("format") or "unlimited"
        cover = rec.get("cover_card_id")
        if cover is None or int(cover) not in set(cards):
            cover = _pick_default_cover(cards, self.repo)
        counts = Counter(cards)
        type_counts = {"FOLLOWER": 0, "SPELL": 0, "AMULET": 0}
        cost_curve = [0] * 8  # <1 (0-1), 2, 3, 4, 5, 6, 7, 8+
        for bid in cards:
            cd = self.repo.maybe_get(bid)
            if not cd:
                continue
            if cd.card_type.name == "FOLLOWER":
                type_counts["FOLLOWER"] += 1
            elif cd.card_type.name == "SPELL":
                type_counts["SPELL"] += 1
            else:
                type_counts["AMULET"] += 1
            bucket = 0 if cd.cost <= 1 else (7 if cd.cost >= 8 else cd.cost - 1)
            cost_curve[bucket] += 1

        errs_40 = validate_deck(
            craft=craft,
            battle_format=battle_format,
            cards=cards,
            repo=self.repo,
            require_complete_40=True,
        )
        return {
            "id": rec["id"],
            "name": rec["name"],
            "craft": craft.name,
            "craft_id": int(craft),
            "craft_cn": CRAFT_CN.get(craft, craft.name),
            "format": battle_format,
            "format_cn": FORMAT_CN.get(battle_format, battle_format),
            "cards": cards,
            "counts": {str(k): v for k, v in counts.items()},
            "count": len(cards),
            "cover_card_id": cover,
            "is_draft": len(cards) != 40,
            "battle_ready": len(errs_40) == 0,
            "validation_errors": errs_40,
            "is_preset": is_preset,
            "short_code": rec.get("short_code") or _make_short_code(f"{'preset' if is_preset else 'usr'}:{rec['id']}", set()),
            "deck_code": encode_deck_code(craft, battle_format, cards, self.repo),
            "official_hash": encode_official_qr_hash(craft, battle_format, cards) if cards else "",
            "official_url": encode_official_share_url(craft, battle_format, cards) if cards else "",
            "cost_curve": cost_curve,
            "type_counts": type_counts,
            "created_at": rec.get("created_at", 0),
            "updated_at": rec.get("updated_at", 0),
        }

    def _preset_records(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for pid, d in cards_mod.PRESET_DECKS.items():
            all_rot = all(
                (self.repo.maybe_get(bid) is not None and self.repo.get(bid).is_include_rotation)
                for bid in d["cards"]
            )
            rec = {
                "id": pid,
                "name": d["name"],
                "craft": d["craft"].name,
                "format": "rotation" if all_rot else "unlimited",
                "cards": list(d["cards"]),
                "cover_card_id": _pick_default_cover(d["cards"], self.repo),
                "short_code": _make_short_code(f"preset:{pid}", set()),
                "created_at": 0,
                "updated_at": 0,
            }
            out.append(self._enrich_record(rec, is_preset=True))
        return out

    def list_decks(self) -> list[dict[str, Any]]:
        with self.lock:
            user_list = [
                self._enrich_record(rec, is_preset=False)
                for rec in sorted(self._user_decks.values(), key=lambda r: -float(r.get("updated_at", 0)))
            ]
            return user_list + self._preset_records()

    def get_deck(self, deck_id: str) -> Optional[dict[str, Any]]:
        with self.lock:
            if deck_id in self._user_decks:
                return self._enrich_record(self._user_decks[deck_id], is_preset=False)
            for p in self._preset_records():
                if p["id"] == deck_id:
                    return p
            return None

    def save_deck(
        self,
        *,
        name: str,
        craft: str,
        battle_format: str,
        cards: list[int],
        deck_id: Optional[str] = None,
        cover_card_id: Optional[int] = None,
    ) -> dict[str, Any]:
        clean_name = (name or "").strip()[:24]
        if not clean_name:
            clean_name = "未命名牌组"
        try:
            craft_enum = Craft[craft.upper()] if isinstance(craft, str) else Craft(int(craft))
        except Exception as exc:
            raise ValueError(f"无效职业：{craft}") from exc
        if battle_format not in VALID_FORMATS:
            raise ValueError(f"无效形式：{battle_format}")

        norm_cards = normalize_card_list([int(x) for x in cards], self.repo)
        # Validate card legality (craft, format, max copies); allow saving drafts (<40 or >40) like official BYD!
        errs = validate_deck(
            craft=craft_enum,
            battle_format=battle_format,
            cards=norm_cards,
            repo=self.repo,
            require_complete_40=False,
        )
        if errs:
            raise ValueError("；".join(errs[:3]))

        now = time.time()
        with self.lock:
            if deck_id and deck_id in cards_mod.PRESET_DECKS:
                raise ValueError("内置预设牌组不可覆盖，请复制后保存为新牌组")

            if deck_id and deck_id in self._user_decks:
                existing = self._user_decks[deck_id]
                short_code = existing.get("short_code") or _make_short_code(deck_id, self._used_short_codes())
                created_at = existing.get("created_at", now)
                final_id = deck_id
            else:
                final_id = f"usr_{uuid.uuid4().hex[:10]}"
                short_code = _make_short_code(final_id, self._used_short_codes())
                created_at = now

            cover = int(cover_card_id) if (cover_card_id is not None and int(cover_card_id) in set(norm_cards)) else _pick_default_cover(norm_cards, self.repo)
            rec = {
                "id": final_id,
                "name": clean_name,
                "craft": craft_enum.name,
                "format": battle_format,
                "cards": norm_cards,
                "cover_card_id": cover,
                "short_code": short_code,
                "created_at": created_at,
                "updated_at": now,
            }
            self._user_decks[final_id] = rec
            self._persist()
            return self._enrich_record(rec, is_preset=False)

    def delete_deck(self, deck_id: str) -> bool:
        with self.lock:
            if deck_id in cards_mod.PRESET_DECKS:
                raise ValueError("内置预设牌组不可删除")
            if deck_id not in self._user_decks:
                raise ValueError("未找到指定牌组")
            del self._user_decks[deck_id]
            self._persist()
            return True

    def duplicate_deck(self, source_id: str, new_name: Optional[str] = None) -> dict[str, Any]:
        src = self.get_deck(source_id)
        if src is None:
            raise ValueError("未找到要复制的牌组")
        base_name = (new_name or f"{src['name']} 副本").strip()[:24]
        return self.save_deck(
            name=base_name,
            craft=src["craft"],
            battle_format=src["format"],
            cards=list(src["cards"]),
            cover_card_id=src.get("cover_card_id"),
        )

    def decode_any_code(self, code: str) -> dict[str, Any]:
        cleaned = (code or "").strip()
        if not cleaned:
            raise ValueError("请输入牌组代码")
        upper = cleaned.upper()
        # 1. Check 4-char local quick code against saved decks & presets
        if len(upper) == 4:
            for d in self.list_decks():
                if str(d.get("short_code", "")).upper() == upper:
                    return {
                        "source": "local_code",
                        "name": d["name"],
                        "craft": d["craft"],
                        "format": d["format"],
                        "cards": list(d["cards"]),
                        "cover_card_id": d.get("cover_card_id"),
                        "short_code": d["short_code"],
                    }
            raise ValueError(f"未找到本地 4 位牌组代码『{upper}』")
        # 2. Official SVWB share URL or hash (shadowverse-wb.com / 163.com / 1.4.dhqm...)
        if extract_official_qr_hash(cleaned):
            decoded_qr = decode_official_qr_hash(cleaned, self.repo)
            cr = Craft[decoded_qr["craft"]]
            fmt = decoded_qr["format"]
            cr_cards = decoded_qr["cards"]
            return {
                "source": "official_qr",
                "name": f"导入牌组 ({CRAFT_CN.get(cr, cr.name)})",
                "craft": decoded_qr["craft"],
                "format": fmt,
                "cards": cr_cards,
                "cover_card_id": _pick_default_cover(cr_cards, self.repo),
                "trainable": decoded_qr["trainable"],
                "official_hash": decoded_qr["official_hash"],
                "official_url": encode_official_share_url(cr, fmt, cr_cards),
            }
        # 3. Portable BYD1-... code
        decoded = decode_portable_deck_code(cleaned, self.repo)
        return {
            "source": "portable_code",
            "name": f"导入牌组 ({CRAFT_CN.get(Craft[decoded['craft']], decoded['craft'])})",
            "craft": decoded["craft"],
            "format": decoded["format"],
            "cards": decoded["cards"],
            "cover_card_id": _pick_default_cover(decoded["cards"], self.repo),
        }
