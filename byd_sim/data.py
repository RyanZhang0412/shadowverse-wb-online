"""Official Shadowverse: Worlds Beyond card database loader.

Primary source:
  - `official_cards/chs.json` (+ `en.json` + `image_index_chs.json`) containing all
    982 official BYD cards across 11 sets (Basic through Set 10), 87 specific effects
    (Crests, Faiths, Crystallize, Accelerate), alternate art styles, and local PNG artwork.
Secondary enrichment / fallback:
  - `_unpack/master/card_catalog.json` + `text_db.json` + `cards_latest.json`
    so legacy MasterMemory IDs (tokens/crests/story cards) remain resolvable too.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_DIR = ROOT / "official_cards"
OFFICIAL_CHS_PATH = OFFICIAL_DIR / "chs.json"
OFFICIAL_EN_PATH = OFFICIAL_DIR / "en.json"
OFFICIAL_IMG_INDEX_PATH = OFFICIAL_DIR / "image_index_chs.json"

CATALOG_PATH = ROOT / "_unpack" / "master" / "card_catalog.json"
TEXT_DB_PATH = ROOT / "_unpack" / "master" / "text_db.json"
DOTGG_PATH = ROOT / "cards_latest.json"


class Craft(IntEnum):
    NEUTRAL = 0
    FOREST = 1
    SWORD = 2
    RUNE = 3
    DRAGON = 4
    ABYSS = 5
    HAVEN = 6
    PORTAL = 7


SUPPORTED_LANGS = ("chs", "en", "ja")
LANG_IMG_FOLDER = {"chs": "chs", "en": "eng", "ja": "jpn"}


def normalize_lang(raw: Optional[str]) -> str:
    s = (raw or "chs").strip().lower()
    if s in ("zh", "zh-cn", "cn", "chs"):
        return "chs"
    if s in ("en", "eng", "en-us"):
        return "en"
    if s in ("ja", "jp", "jpn", "ja-jp"):
        return "ja"
    return "chs"


CRAFT_LABELS: dict[str, dict[Craft, str]] = {
    "chs": {
        Craft.NEUTRAL: "中立",
        Craft.FOREST: "精灵",
        Craft.SWORD: "皇家护卫",
        Craft.RUNE: "巫师",
        Craft.DRAGON: "龙族",
        Craft.ABYSS: "梦魇",
        Craft.HAVEN: "主教",
        Craft.PORTAL: "超越者",
    },
    "en": {
        Craft.NEUTRAL: "Neutral",
        Craft.FOREST: "Forestcraft",
        Craft.SWORD: "Swordcraft",
        Craft.RUNE: "Runecraft",
        Craft.DRAGON: "Dragoncraft",
        Craft.ABYSS: "Abysscraft",
        Craft.HAVEN: "Havencraft",
        Craft.PORTAL: "Portalcraft",
    },
    "ja": {
        Craft.NEUTRAL: "ニュートラル",
        Craft.FOREST: "エルフ",
        Craft.SWORD: "ロイヤル",
        Craft.RUNE: "ウィッチ",
        Craft.DRAGON: "ドラゴン",
        Craft.ABYSS: "ナイトメア",
        Craft.HAVEN: "ビショップ",
        Craft.PORTAL: "ネメシス",
    },
}

CRAFT_CN = CRAFT_LABELS["chs"]


class CardType(IntEnum):
    FOLLOWER = 1
    AMULET = 2           # Non-countdown / Engage amulet
    AMULET_COUNTDOWN = 3 # Countdown amulet
    SPELL = 4
    CREST = 5
    FAITH = 7            # 信仰（开局放入主战者区域）

    @property
    def is_amulet(self) -> bool:
        return self in (CardType.AMULET, CardType.AMULET_COUNTDOWN)


TYPE_LABELS: dict[str, dict[CardType, str]] = {
    "chs": {
        CardType.FOLLOWER: "随从",
        CardType.AMULET: "护符",
        CardType.AMULET_COUNTDOWN: "护符",
        CardType.SPELL: "法术",
        CardType.CREST: "纹章",
        CardType.FAITH: "信仰",
    },
    "en": {
        CardType.FOLLOWER: "Follower",
        CardType.AMULET: "Amulet",
        CardType.AMULET_COUNTDOWN: "Amulet",
        CardType.SPELL: "Spell",
        CardType.CREST: "Crest",
        CardType.FAITH: "Faith",
    },
    "ja": {
        CardType.FOLLOWER: "フォロワー",
        CardType.AMULET: "アミュレット",
        CardType.AMULET_COUNTDOWN: "アミュレット",
        CardType.SPELL: "スペル",
        CardType.CREST: "クレスト",
        CardType.FAITH: "信仰",
    },
}

TYPE_CN = TYPE_LABELS["chs"]

RARITY_LABELS: dict[str, dict[int, str]] = {
    "chs": {1: "铜卡", 2: "银卡", 3: "金卡", 4: "虹卡"},
    "en": {1: "Bronze", 2: "Silver", 3: "Gold", 4: "Legendary"},
    "ja": {1: "ブロンズ", 2: "シルバー", 3: "ゴールド", 4: "レジェンド"},
}

RARITY_CN = RARITY_LABELS["chs"]
RARITY_EN = RARITY_LABELS["en"]

SPECIFIC_EFFECT_TYPE_LABELS: dict[str, dict[int, str]] = {
    "chs": {1: "纹章", 2: "结晶", 3: "激奏", 4: "信仰"},
    "en": {1: "Crest", 2: "Crystallize", 3: "Accelerate", 4: "Faith"},
    "ja": {1: "クレスト", 2: "結晶", 3: "アクセラレート", 4: "信仰"},
}

SPECIFIC_EFFECT_TYPE_CN = SPECIFIC_EFFECT_TYPE_LABELS["chs"]

# Official BYD tribe table (synced with official_cards/chs.json)
TRIBE_CN: dict[int, str] = {
    0: "",
    2: "士兵",
    3: "鲁米那斯",
    4: "雷维翁",
    5: "妖精",
    6: "亡者",
    8: "土之印",
    11: "玛纳利亚",
    12: "巨像",
    13: "式神",
    14: "创造物",
    15: "人偶",
    17: "海洋",
    18: "财宝",
    19: "侵蚀者",
    20: "安纳提玛",
    21: "证据",
    99: "亡者",
}

_TAG_RE = re.compile(r"</?(?:color=[^>]+|color|b|i|ev|sev|ridx(?:=\d+)?|hr)>", re.I)
_CHANT_RE = re.compile(r"(?:吟唱|カウントダウン|Countdown)(?:</color>)?[_\s]+(\d+)", re.I)


def clean_rich_text(raw: str) -> str:
    if not raw:
        return ""
    s = raw.replace("<hr>", "\n────────\n")
    s = s.replace("<ev>", "").replace("</ev>", "")
    s = s.replace("<sev>", "").replace("</sev>", "")
    s = _TAG_RE.sub("", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def _parse_chant_count(raw_skill: str, fallback: int = 0) -> int:
    if raw_skill:
        m = _CHANT_RE.search(raw_skill)
        if m:
            return int(m.group(1))
    return fallback


def _extract_matched_skills(
    clean_text: str,
    specific_effects: tuple[dict[str, Any], ...],
    skill_names: dict[str, str],
    lang: str = "chs",
) -> tuple[str, ...]:
    """Match official BYD ability keyword filter labels against card + specific effect text."""
    combined = clean_text
    has_crest = False
    has_faith = False
    has_cryst = False
    has_accel = False
    for se in specific_effects:
        se_t = se.get("specific_effect_type")
        if se_t == 1:
            has_crest = True
        elif se_t == 2:
            has_cryst = True
        elif se_t == 3:
            has_accel = True
        elif se_t == 4:
            has_faith = True
        combined += "\n" + se.get("skill_text", "")

    combined_low = combined.lower()
    matched: list[str] = []
    for label in skill_names.values():
        if not label:
            continue
        if lang == "en":
            low = label.lower()
            if low == "crest":
                hit = has_crest or ("crest" in combined_low)
            elif low == "faith":
                hit = has_faith or ("faith" in combined_low)
            elif low == "crystallize":
                hit = has_cryst or ("crystallize" in combined_low)
            elif low == "accelerate":
                hit = has_accel or ("accelerate" in combined_low)
            else:
                hit = low in combined_low
        elif lang == "ja":
            if label == "クレスト":
                hit = has_crest or ("クレスト" in combined)
            elif label == "信仰":
                hit = has_faith or ("信仰" in combined)
            elif label == "結晶":
                hit = has_cryst or ("結晶" in combined)
            elif label == "アクセラレート":
                hit = has_accel or ("アクセラレート" in combined)
            else:
                hit = label in combined
        else:
            if label == "魔力增幅时":
                hit = ("魔力增幅" in combined)
            elif label == "纹章":
                hit = has_crest or ("纹章" in combined)
            elif label == "信仰":
                hit = has_faith or ("信仰" in combined)
            elif label == "结晶":
                hit = has_cryst or ("【结晶" in combined)
            elif label == "激奏":
                hit = has_accel or ("【激奏" in combined)
            elif label == "吟唱":
                hit = ("【吟唱" in combined)
            elif label == "土之秘术":
                hit = ("【土之秘术" in combined)
            elif label == "唤灵":
                hit = ("【唤灵" in combined)
            elif label == "爆能强化":
                hit = ("【爆能强化" in combined)
            elif label == "亡者召还":
                hit = ("【亡者召还" in combined)
            elif label == "协作":
                hit = ("【协作" in combined)
            elif label == "连击":
                hit = ("【连击" in combined)
            elif label == "奥义":
                hit = ("【奥义】" in combined)
            elif label == "解放奥义":
                hit = ("【解放奥义】" in combined)
            else:
                hit = (f"【{label}】" in combined) or (label in combined)
        if hit and label not in matched:
            matched.append(label)
    return tuple(matched)


@dataclass(frozen=True)
class CardData:
    base_id: int
    name: str
    en_name: str
    card_type: CardType
    craft: Craft
    cost: int
    atk: int
    life: int
    rarity: int
    chant_count: int = 0
    tribes: tuple[int, ...] = ()
    skill_text: str = ""
    raw_skill_text: str = ""
    related_ids: tuple[int, ...] = ()
    image_url: str = ""
    is_token: bool = False
    # Official Deck Builder / official_cards metadata
    card_set_id: int = 0
    card_set_name: str = ""
    is_include_rotation: bool = False
    deck_enabled_num: int = 3
    cv: str = ""
    illustrator: str = ""
    flavour_text: str = ""
    evo_skill_text: str = ""
    evo_flavour_text: str = ""
    has_evo: bool = False
    card_image_path: str = ""
    list_image_path: str = ""
    evo_card_image_path: str = ""
    evo_list_image_path: str = ""
    style_cards: tuple[dict[str, Any], ...] = ()
    specific_effects: tuple[dict[str, Any], ...] = ()
    specific_effect_ids: tuple[int, ...] = ()
    skill_keywords: tuple[str, ...] = ()
    in_official_pool: bool = False
    reprint_group_id: int = 0
    lang: str = "chs"
    localized_tribes: tuple[str, ...] = ()
    questions: tuple[dict[str, str], ...] = ()

    @property
    def craft_cn(self) -> str:
        return CRAFT_LABELS.get(self.lang, CRAFT_CN).get(self.craft, str(self.craft))

    @property
    def type_cn(self) -> str:
        return TYPE_LABELS.get(self.lang, TYPE_CN).get(self.card_type, str(self.card_type))

    @property
    def rarity_cn(self) -> str:
        return RARITY_LABELS.get(self.lang, RARITY_CN).get(self.rarity, str(self.rarity))

    @property
    def rarity_en(self) -> str:
        return RARITY_LABELS.get(self.lang, RARITY_EN).get(self.rarity, "Bronze")

    @property
    def tribe_names(self) -> list[str]:
        if self.localized_tribes:
            return list(self.localized_tribes)
        return [TRIBE_CN[t] for t in self.tribes if t in TRIBE_CN and TRIBE_CN[t]]

    def has_tribe(self, tribe_id: int) -> bool:
        return tribe_id in self.tribes

    @property
    def is_deck_legal(self) -> bool:
        return (
            self.in_official_pool
            and not self.is_token
            and self.card_type in (CardType.FOLLOWER, CardType.AMULET, CardType.AMULET_COUNTDOWN, CardType.SPELL)
            and self.deck_enabled_num > 0
        )

    def img_hashes(self) -> dict[str, str]:
        """Extract raw image hashes (without folder/extension) for direct CDN/R2 URLs."""
        def _stem(rel: str) -> str:
            return Path(rel).stem if rel else ""
        return {
            "card": _stem(self.card_image_path),
            "list": _stem(self.list_image_path),
            "evo": _stem(self.evo_card_image_path),
            "evo_list": _stem(self.evo_list_image_path),
        }

    def r2_asset_url(
        self,
        base_url: str,
        *,
        variant: str = "card",
        style_index: Optional[int] = None,
        ext: str = "webp",
        lang: Optional[str] = None,
    ) -> Optional[str]:
        """Resolve direct external CDN/R2 URL (e.g. https://img.xuangallery.me/card/<hash>.webp)."""
        root = base_url.rstrip("/")
        if not root:
            return None
        folder = "list" if variant in ("list", "evo_list") else "card"
        h = ""
        if style_index is not None and 0 <= style_index < len(self.style_cards):
            st = self.style_cards[style_index]
            h = (st.get("evo_hash") or st.get("hash") or "") if variant in ("evo", "evo_list") else (st.get("hash") or "")
            folder = "card"  # style cards are stored in card/
        else:
            hashes = self.img_hashes()
            if variant == "list":
                h = hashes["list"] or hashes["card"]
                folder = "list" if hashes["list"] else "card"
            elif variant == "evo":
                h = hashes["evo"] or hashes["card"]
                folder = "card"
            elif variant == "evo_list":
                h = hashes["evo_list"] or hashes["list"] or hashes["evo"] or hashes["card"]
                folder = "list" if (hashes["evo_list"] or hashes["list"]) else "card"
            else:
                h = hashes["card"]
                folder = "card"
        if not h:
            return None
        use_lang = normalize_lang(lang or self.lang)
        if use_lang == "chs":
            return f"{root}/{folder}/{h}.{ext}"
        return f"{root}/{LANG_IMG_FOLDER[use_lang]}/{folder}/{h}.{ext}"

    def to_summary(self, *, scripted: bool = False) -> dict[str, Any]:
        return {
            "base_id": self.base_id,
            "name": self.name,
            "en_name": self.en_name,
            "card_type": self.card_type.name,
            "type_cn": self.type_cn,
            "craft": self.craft.name,
            "craft_id": int(self.craft),
            "craft_cn": self.craft_cn,
            "cost": self.cost,
            "atk": self.atk,
            "life": self.life,
            "rarity": self.rarity,
            "rarity_cn": self.rarity_cn,
            "rarity_en": self.rarity_en,
            "chant_count": self.chant_count,
            "tribes": list(self.tribes),
            "tribe_names": self.tribe_names,
            "skill_text": self.skill_text,
            "evo_skill_text": self.evo_skill_text,
            "flavour_text": self.flavour_text,
            "evo_flavour_text": self.evo_flavour_text,
            "has_evo": self.has_evo,
            "cv": self.cv,
            "illustrator": self.illustrator,
            "card_set_id": self.card_set_id,
            "card_set_name": self.card_set_name,
            "is_include_rotation": self.is_include_rotation,
            "deck_enabled_num": self.deck_enabled_num,
            "is_token": self.is_token,
            "related_ids": list(self.related_ids),
            "specific_effects": list(self.specific_effects),
            "style_count": len(self.style_cards),
            "style_cards": list(self.style_cards),
            "skill_keywords": list(self.skill_keywords),
            "image_url": self.image_url,
            "img_hashes": self.img_hashes(),
            "has_local_img": bool(self.card_image_path),
            "has_list_img": bool(self.list_image_path),
            "reprint_group_id": self.reprint_group_id or self.base_id,
            "scripted": scripted,
        }


class CardRepository:
    """In-memory index of all BYD cards keyed by card_id (supports chs / en / ja)."""

    _singleton: Optional["CardRepository"] = None
    _by_lang: dict[str, "CardRepository"] = {}

    def __init__(
        self,
        cards: dict[int, CardData],
        *,
        lang: str = "chs",
        card_set_names: Optional[dict[str, str]] = None,
        tribe_names: Optional[dict[str, str]] = None,
        skill_names: Optional[dict[str, str]] = None,
    ):
        self._cards = cards
        self.lang = lang
        self.card_set_names: dict[str, str] = card_set_names or {}
        self.tribe_names: dict[str, str] = tribe_names or {str(k): v for k, v in TRIBE_CN.items() if v}
        self.skill_names: dict[str, str] = skill_names or {}

    @classmethod
    def default(cls) -> "CardRepository":
        return cls.for_lang("chs")

    @classmethod
    def for_lang(cls, lang: str = "chs") -> "CardRepository":
        norm = normalize_lang(lang)
        if norm not in cls._by_lang:
            repo = cls.load(lang=norm)
            cls._by_lang[norm] = repo
            if norm == "chs":
                cls._singleton = repo
        return cls._by_lang[norm]

    @classmethod
    def load(
        cls,
        official_chs_path: Optional[Path] = None,
        official_en_path: Path = OFFICIAL_EN_PATH,
        official_img_index_path: Optional[Path] = None,
        catalog_path: Path = CATALOG_PATH,
        text_db_path: Path = TEXT_DB_PATH,
        dotgg_path: Path = DOTGG_PATH,
        *,
        lang: str = "chs",
    ) -> "CardRepository":
        norm_lang = normalize_lang(lang)
        img_folder = LANG_IMG_FOLDER[norm_lang]
        primary_json_path = official_chs_path or (OFFICIAL_DIR / f"{norm_lang}.json")
        if not primary_json_path.exists():
            primary_json_path = OFFICIAL_CHS_PATH
            norm_lang = "chs"
            img_folder = "chs"
        primary_img_index = official_img_index_path or (OFFICIAL_DIR / f"image_index_{norm_lang}.json")
        if not primary_img_index.exists():
            primary_img_index = OFFICIAL_IMG_INDEX_PATH

        cards: dict[int, CardData] = {}
        card_set_names: dict[str, str] = {}
        tribe_names: dict[str, str] = {}
        skill_names: dict[str, str] = {}

        # 1. Load secondary MasterMemory catalog first (so official_cards overrides & upgrades it)
        text_db: dict[str, str] = {}
        if text_db_path.exists():
            text_db = json.loads(text_db_path.read_text(encoding="utf-8"))

        dotgg_by_id: dict[int, dict] = {}
        if dotgg_path.exists():
            for row in json.loads(dotgg_path.read_text(encoding="utf-8")):
                try:
                    dotgg_by_id[int(row["id"])] = row
                except (KeyError, TypeError, ValueError):
                    continue

        if catalog_path.exists():
            raw_catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            for entry in raw_catalog:
                base_id = int(entry["base_card_id"])
                raw_type = int(entry.get("type", 1))
                if raw_type == 7:
                    card_type = CardType.FAITH
                elif raw_type in (5, 6, 10, 12):
                    card_type = CardType.CREST
                elif raw_type in (1, 2, 3, 4):
                    card_type = CardType(raw_type)
                else:
                    continue
                raw_cls = int(entry.get("class", 0))
                craft = Craft(raw_cls) if raw_cls in Craft._value2member_map_ else Craft.NEUTRAL

                tk = entry.get("text_keys") or {}
                text_obj = entry.get("text") or {}
                name = text_db.get(tk.get("name", "")) or text_obj.get("name") or str(base_id)
                raw_skill = text_db.get(tk.get("skill_desc", "")) or text_obj.get("skill_desc") or ""

                dot = dotgg_by_id.get(base_id) or {}
                en_name = dot.get("name") or ""
                image_url = dot.get("image") or ""
                if not raw_skill and dot.get("skill_text"):
                    raw_skill = dot["skill_text"]

                tribes = tuple(int(t) for t in (entry.get("tribes") or []) if int(t) != 0)
                related = tuple(int(r) for r in (entry.get("related_base_card_ids") or []))
                is_token = base_id >= 90000000 or bool(dot.get("is_token"))

                cards[base_id] = CardData(
                    base_id=base_id,
                    name=en_name if (norm_lang == "en" and en_name) else name,
                    en_name=en_name,
                    card_type=card_type,
                    craft=craft,
                    cost=int(entry.get("cost", 0)),
                    atk=int(entry.get("atk", 0)),
                    life=int(entry.get("life", 0)),
                    rarity=int(entry.get("rarity", 1)),
                    chant_count=_parse_chant_count(raw_skill, int(entry.get("chant_count", 0))),
                    tribes=tribes,
                    skill_text=clean_rich_text(raw_skill),
                    raw_skill_text=raw_skill,
                    related_ids=related,
                    image_url=image_url,
                    is_token=is_token,
                    lang=norm_lang,
                )

        # 2. Load primary authoritative official_cards dataset for the requested language
        if primary_json_path.exists():
            lang_data = json.loads(primary_json_path.read_text(encoding="utf-8"))
            card_set_names = dict(lang_data.get("card_set_names") or {})
            tribe_names = {k: v for k, v in (lang_data.get("tribe_names") or {}).items() if v and v != "-"}
            skill_names = {k: v for k, v in (lang_data.get("skill_names") or {}).items() if v}
            if norm_lang == "chs":
                for k, v in tribe_names.items():
                    try:
                        TRIBE_CN[int(k)] = v
                    except ValueError:
                        pass

            en_names: dict[int, str] = {}
            if official_en_path.exists():
                en_data = json.loads(official_en_path.read_text(encoding="utf-8"))
                for cid_str, en_entry in (en_data.get("cards") or {}).items():
                    en_common = en_entry.get("common") or {}
                    try:
                        en_names[int(cid_str)] = en_common.get("name") or ""
                    except ValueError:
                        continue

            img_index: dict[str, dict[str, Optional[str]]] = {}
            if primary_img_index.exists():
                img_index = json.loads(primary_img_index.read_text(encoding="utf-8"))

            spec_info: dict[str, dict[str, Any]] = lang_data.get("specific_effect_card_info") or {}
            se_labels = SPECIFIC_EFFECT_TYPE_LABELS.get(norm_lang, SPECIFIC_EFFECT_TYPE_CN)
            token_set_label = {"chs": "衍生卡牌", "en": "Token", "ja": "トークン"}.get(norm_lang, "Token")

            for cid_str, entry in (lang_data.get("cards") or {}).items():
                common = entry.get("common") or {}
                base_id = int(common.get("card_id") or int(cid_str))
                reprint_gid = int(common.get("base_card_id") or base_id)
                raw_type = int(common.get("type", 1))
                if raw_type not in (1, 2, 3, 4):
                    continue
                card_type = CardType(raw_type)
                raw_cls = int(common.get("class", 0))
                craft = Craft(raw_cls) if raw_cls in Craft._value2member_map_ else Craft.NEUTRAL

                prev = cards.get(base_id)
                raw_skill = common.get("skill_text") or ""
                clean_skill = clean_rich_text(raw_skill)
                evo = entry.get("evo") or {}
                raw_evo_skill = evo.get("skill_text") or ""
                has_evo = bool(evo and (evo.get("card_image_hash") or raw_evo_skill))

                set_id = int(common.get("card_set_id") or 0)
                set_name = card_set_names.get(str(set_id), token_set_label if set_id == 90000 else "")
                tribes = tuple(int(t) for t in (common.get("tribes") or []) if int(t) != 0)
                loc_tribes = tuple(tribe_names[str(t)] for t in tribes if str(t) in tribe_names)
                related = tuple(int(r) for r in (entry.get("related_card_ids") or []))
                spec_ids = tuple(int(s) for s in (entry.get("specific_effect_card_ids") or []))

                spec_list: list[dict[str, Any]] = []
                for sid in spec_ids:
                    sraw = spec_info.get(str(sid))
                    if not sraw:
                        continue
                    stype = int(sraw.get("specific_effect_type") or 0)
                    s_clean = clean_rich_text(sraw.get("skill_text") or "")
                    spec_list.append({
                        "card_id": sid,
                        "specific_effect_type": stype,
                        "type_label": se_labels.get(stype, "Special"),
                        "cost": int(sraw.get("cost") or 0),
                        "skill_text": s_clean,
                    })
                    if sid not in cards and stype in (1, 4):
                        se_type = CardType.FAITH if stype == 4 else CardType.CREST
                        se_lbl = se_labels.get(stype, "Crest")
                        sep = "：" if norm_lang != "en" else ": "
                        cards[sid] = CardData(
                            base_id=sid,
                            name=f"{se_lbl}{sep}{common.get('name', str(base_id))}",
                            en_name="",
                            card_type=se_type,
                            craft=craft,
                            cost=int(sraw.get("cost") or 0),
                            atk=0,
                            life=0,
                            rarity=int(common.get("rarity", 1)),
                            chant_count=_parse_chant_count(sraw.get("skill_text") or "", 0),
                            skill_text=s_clean,
                            raw_skill_text=sraw.get("skill_text") or "",
                            is_token=True,
                            in_official_pool=True,
                            lang=norm_lang,
                        )

                im = img_index.get(str(base_id)) or {}
                card_img_p = im.get("card") or (
                    f"images/{img_folder}/card/{common['card_image_hash']}.png" if common.get("card_image_hash") else ""
                )
                list_img_p = im.get("list") or (
                    f"images/{img_folder}/list/{common['card_banner_image_hash']}.png" if common.get("card_banner_image_hash") else ""
                )
                evo_card_p = im.get("evo_card") or (
                    f"images/{img_folder}/card/{evo['card_image_hash']}.png" if evo.get("card_image_hash") else ""
                )
                evo_list_p = im.get("evo_list") or (
                    f"images/{img_folder}/list/{evo['card_banner_image_hash']}.png" if evo.get("card_banner_image_hash") else ""
                )

                styles_out: list[dict[str, Any]] = []
                for st in (entry.get("style_card_list") or []):
                    h = st.get("hash") or ""
                    if not h:
                        continue
                    styles_out.append({
                        "hash": h,
                        "evo_hash": st.get("evo_hash") or "",
                        "name": st.get("name") or "",
                        "cv": st.get("cv") or "",
                        "illustrator": st.get("illustrator") or "",
                        "flavour_text": st.get("flavour_text") or "",
                        "evo_flavour_text": st.get("evo_flavour_text") or "",
                    })

                chant = _parse_chant_count(raw_skill, prev.chant_count if prev else 0)
                if card_type == CardType.AMULET and chant > 0:
                    card_type = CardType.AMULET_COUNTDOWN

                spec_tuple = tuple(spec_list)
                kw_index = _extract_matched_skills(clean_skill, spec_tuple, skill_names, lang=norm_lang)

                cards[base_id] = CardData(
                    base_id=base_id,
                    name=common.get("name") or (prev.name if prev else str(base_id)),
                    en_name=en_names.get(base_id) or (prev.en_name if prev else ""),
                    card_type=card_type,
                    craft=craft,
                    cost=int(common.get("cost", 0)),
                    atk=int(common.get("atk", 0)),
                    life=int(common.get("life", 0)),
                    rarity=int(common.get("rarity", 1)),
                    chant_count=chant,
                    tribes=tribes,
                    skill_text=clean_skill,
                    raw_skill_text=raw_skill,
                    related_ids=related,
                    image_url=prev.image_url if prev else "",
                    is_token=bool(common.get("is_token", base_id >= 90000000)),
                    card_set_id=set_id,
                    card_set_name=set_name,
                    is_include_rotation=bool(common.get("is_include_rotation", False)),
                    deck_enabled_num=int(common.get("deck_enabled_num", 3)),
                    cv=common.get("cv") or "",
                    illustrator=common.get("illustrator") or "",
                    flavour_text=common.get("flavour_text") or "",
                    evo_skill_text=clean_rich_text(raw_evo_skill),
                    evo_flavour_text=evo.get("flavour_text") or "",
                    has_evo=has_evo,
                    card_image_path=card_img_p,
                    list_image_path=list_img_p,
                    evo_card_image_path=evo_card_p,
                    evo_list_image_path=evo_list_p,
                    style_cards=tuple(styles_out),
                    specific_effects=spec_tuple,
                    specific_effect_ids=spec_ids,
                    skill_keywords=kw_index,
                    in_official_pool=True,
                    reprint_group_id=reprint_gid,
                    lang=norm_lang,
                    localized_tribes=loc_tribes,
                    questions=tuple(
                        {
                            "question": str(q.get("question") or ""),
                            "answer": str(q.get("answer") or ""),
                        }
                        for q in (common.get("questions") or [])
                        if isinstance(q, dict)
                    ),
                )

        return cls(
            cards,
            lang=norm_lang,
            card_set_names=card_set_names,
            tribe_names=tribe_names,
            skill_names=skill_names,
        )

    def get(self, base_id: int) -> CardData:
        if base_id not in self._cards:
            raise KeyError(f"Unknown base_card_id: {base_id}")
        return self._cards[base_id]

    def maybe_get(self, base_id: int) -> Optional[CardData]:
        return self._cards.get(base_id)

    def resolve_card_by_name(
        self,
        name: str,
        *,
        context_card: Optional[CardData] = None,
    ) -> Optional[CardData]:
        """Resolve a quoted 『CardName』 using official related/specific links first, then exact pool lookup."""
        target = (name or "").strip()
        if not target:
            return None

        if context_card is not None:
            for ref_id in (*context_card.related_ids, *context_card.specific_effect_ids):
                ref = self._cards.get(ref_id)
                if ref is not None and (
                    ref.name == target
                    or ref.name.endswith("：" + target)
                    or ref.name.endswith(": " + target)
                ):
                    return ref
            if context_card.name == target:
                return context_card

        matches = [c for c in self._cards.values() if c.name == target]
        if not matches:
            return None
        matches.sort(
            key=lambda c: (
                0 if c.in_official_pool else 1,
                0 if (context_card is not None and c.craft == context_card.craft) else 1,
                0 if c.is_token else 1,
                c.base_id,
            )
        )
        return matches[0]

    def all_cards(self) -> list[CardData]:
        return list(self._cards.values())

    def deck_legal_cards(
        self,
        *,
        craft: Optional[Craft] = None,
        include_neutral: bool = True,
        include_class: bool = True,
        battle_format: str = "rotation",
    ) -> list[CardData]:
        """Return official deck-buildable cards filtered by craft & format, in official default order."""
        out: list[CardData] = []
        for c in self._cards.values():
            if not c.is_deck_legal:
                continue
            if battle_format == "rotation" and not c.is_include_rotation:
                continue
            if battle_format == "basic" and c.card_set_id != 10000:
                continue
            if craft is not None:
                allowed_class = (c.craft == craft and include_class)
                allowed_neutral = (c.craft == Craft.NEUTRAL and include_neutral)
                if not (allowed_class or allowed_neutral):
                    continue
            out.append(c)
        # Official BYD ordering: cost ascending, then class before neutral (or neutral after class), rarity, card_id
        out.sort(key=lambda c: (c.cost, 0 if c.craft != Craft.NEUTRAL else 1, c.base_id))
        return out

    def __len__(self) -> int:
        return len(self._cards)
