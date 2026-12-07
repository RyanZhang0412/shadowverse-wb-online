"""Deterministic Shadowverse: Worlds Beyond (BYD) core rules engine.

Implements all 79 official Cygames Battle Tips rules
(see `byd_sim/OFFICIAL_RULES_TIPS.md`):
  - Zones & Limits: 40-card deck, 20 max HP, 4-card Mulligan (replaced copies won't
    return), hand limit 9, board limit 5, Leader Area (max 5 unique Crests + Faiths),
    Cemetery rules, Victory Card (0-deck draw win).
  - Turn Resources: PP 1..10, P2 Bonus PP (T1-5 & T6+), EP=2 (P2 T4 / P1 T5),
    SEP=2 (P2 T6 / P1 T7), shared 1/turn EP/SEP lock.
  - Evolve (+2/+2, Rush) & Super-Evolve (+3/+3, Rush, 0 dmg & destroy-immune on own
    turn, 1-dmg blowback when destroying enemy follower during attack including via
    Strike/Clash abilities, counts as Evolved).
  - All Combat/Protection Keywords: Ward (negated by Ambush/Intimidate), Storm, Rush,
    Bane (triggers even at 0 ATK or damage reduced to 0 / through Barrier), Ambush
    (broken by attacking OR ability damage), Drain, Countdown, Intimidate, Aura,
    Barrier (on followers AND leaders), Effect-Destroy Immunity, Untargetable.
  - Damage Resolution Order: additive increase/decrease modifiers BEFORE set-to-value
    modifiers (Barrier/Cap/0), minimum 0.
  - All Trigger & Play Mechanics: Fanfare (play-from-hand only), Last Words (destroy
    only), Evolve, Super-Evolve, Strike (pre-combat), Clash (pre-combat both sides),
    Leave Play (not on Transform), Multi-tier Enhance (all tiers <= paid), Accelerate,
    Crystallize, Mode, Fusion (no Cemetery increase), Engage (once/turn amulet action),
    Invocation (weighted by copies, max 1/base_id, random simultaneous order).
  - All Class Mechanics: Combo (self-inclusive), Spellboost, Earth Sigil & Earth Rite
    (banish-and-sum stacking, destroy-immune & untargetable), Evidence (banish-and-sum
    stacking, untargetable), Overflow (max PP >= 7), Necromancy, Reanimate (weighted
    highest-cost destroyed <= X with Undead trait), Rally, SBA (>=10) & SSBA (>=15).
  - Exact State Transfer Rules: Copy, Transform (preserves Split Damage order, not
    Leave Play), Bounce (fresh copy), Return to Deck (hand inherits effects), Discard,
    Banish (no Cemetery/Last Words), Split Damage (earliest-played order).
"""
from __future__ import annotations

import copy
import random
import re
from dataclasses import dataclass, field
from enum import Enum, IntFlag
from typing import Any, Callable, Optional

from byd_sim.data import CardData, CardRepository, CardType, Craft

MAX_HAND = 9
MAX_BOARD = 5
MAX_CRESTS = 5
MAX_PP = 10
START_HP = 20
OPENING_HAND = 4

ID_EARTH_ESSENCE = 90031210  # 大地之魔片 (1c 土之印护符)
TRIBE_EARTH_SIGIL = 8
TRIBE_UNDEAD = 6


class Keyword(IntFlag):
    NONE = 0
    WARD = 1 << 0                          # 守护
    STORM = 1 << 1                         # 疾驰
    RUSH = 1 << 2                          # 突进
    BANE = 1 << 3                          # 毁灭
    AMBUSH = 1 << 4                        # 潜行
    BARRIER = 1 << 5                       # 屏障（抵消下一次伤害）
    AURA = 1 << 6                          # 灵气（不可被对手能力选择）
    INTIMIDATE = 1 << 7                    # 威慑（不可被对手随从攻击）
    LURE_ONLY = 1 << 8                     # 对手能力只能选择本卡牌（洛伊德）
    DRAIN = 1 << 9                         # 虹吸（攻击造成伤害时回复等量生命）
    CANT_BE_DESTROYED_BY_EFFECTS = 1 << 10 # 不可被能力破坏（含土之印）
    CANT_BE_TARGETED_BY_OPPONENT = 1 << 11 # 不可被对手能力选择（含土之印/证据）
    EARTH_SIGIL = 1 << 12                  # 土之印
    EVIDENCE = 1 << 13                     # 证据


KEYWORD_CN = {
    Keyword.WARD: "守护",
    Keyword.STORM: "疾驰",
    Keyword.RUSH: "突进",
    Keyword.BANE: "毁灭",
    Keyword.AMBUSH: "潜行",
    Keyword.DRAIN: "虹吸",
    Keyword.BARRIER: "屏障",
    Keyword.AURA: "灵气",
    Keyword.INTIMIDATE: "威慑",
    Keyword.LURE_ONLY: "强制吸引",
    Keyword.EARTH_SIGIL: "土之印",
    Keyword.EVIDENCE: "证据",
}


class Phase(str, Enum):
    MULLIGAN = "MULLIGAN"
    MAIN = "MAIN"
    GAME_OVER = "GAME_OVER"


class GameEvent(str, Enum):
    TURN_START = "TURN_START"
    TURN_END = "TURN_END"
    UNIT_ENTER = "UNIT_ENTER"
    UNIT_DESTROYED = "UNIT_DESTROYED"
    UNIT_BANISHED = "UNIT_BANISHED"
    UNIT_LEAVE_PLAY = "UNIT_LEAVE_PLAY"
    CARD_PLAYED = "CARD_PLAYED"
    ALLY_EVOLVED = "ALLY_EVOLVED"
    CARD_DRAWN = "CARD_DRAWN"
    CARD_DISCARDED = "CARD_DISCARDED"
    LEADER_HEALED = "LEADER_HEALED"
    UNIT_DAMAGED_SURVIVED = "UNIT_DAMAGED_SURVIVED"
    AMULET_ENGAGED = "AMULET_ENGAGED"
    EARTH_RITE_USED = "EARTH_RITE_USED"


@dataclass(frozen=True)
class TargetSpec:
    """Declarative target selector for play, evolve, super-evolve, and engage abilities."""
    zone: str = "none"                      # "none" | "board" | "hand"
    side: str = "enemy"                     # "enemy" | "ally" | "any"
    card_types: tuple[CardType, ...] = (CardType.FOLLOWER,)
    include_leader: bool = False
    count: int = 1
    mandatory: Optional[bool] = None        # None -> mandatory for spells/any_enemy, optional if 0 valid for follower/evo
    exclude_self: bool = False
    max_atk: Optional[int] = None
    min_atk: Optional[int] = None
    max_cost: Optional[int] = None
    tribe_id: Optional[int] = None
    require_unevolved: bool = False
    custom_filter: Optional[Callable[["BydEngine", int, "CardInstance"], bool]] = None

    def label(self) -> str:
        if self.zone == "none":
            return "none"
        if self.zone == "hand":
            return "hand_card"
        if self.side == "enemy" and self.card_types == (CardType.FOLLOWER,):
            if self.include_leader:
                return "any_enemy"
            if self.count == 2:
                return "enemy_follower_2"
            if self.max_atk is None and self.min_atk is None and self.max_cost is None and self.tribe_id is None and self.custom_filter is None:
                return "enemy_follower"
        if self.side == "ally" and self.card_types == (CardType.FOLLOWER,) and not self.exclude_self:
            if self.max_atk is None and self.min_atk is None and self.max_cost is None and self.tribe_id is None and self.custom_filter is None and not self.require_unevolved:
                return "ally_follower"
        return "custom"


def normalize_target_spec(raw: str | TargetSpec | None, *, context: str = "play") -> TargetSpec:
    if isinstance(raw, TargetSpec):
        return raw
    s = (raw or "none").strip()
    if s == "none":
        return TargetSpec(zone="none")
    if s == "enemy_follower":
        return TargetSpec(
            zone="board",
            side="enemy",
            card_types=(CardType.FOLLOWER,),
            mandatory=(True if context == "engage" else None),
        )
    if s == "ally_follower":
        return TargetSpec(
            zone="board",
            side="ally",
            card_types=(CardType.FOLLOWER,),
            mandatory=(True if context == "engage" else None),
        )
    if s == "any_enemy":
        return TargetSpec(
            zone="board",
            side="enemy",
            card_types=(CardType.FOLLOWER,),
            include_leader=True,
            mandatory=True,
        )
    if s == "enemy_follower_2":
        return TargetSpec(
            zone="board",
            side="enemy",
            card_types=(CardType.FOLLOWER,),
            count=2,
            mandatory=None,
        )
    raise ValueError(f"Unsupported target spec: {raw!r}")


def serialize_target_spec(raw: str | TargetSpec | None) -> str:
    if isinstance(raw, TargetSpec):
        return raw.label()
    return str(raw or "none")


class ActionType(str, Enum):
    MULLIGAN = "MULLIGAN"          # indices: tuple[int, ...] of hand cards to swap
    PLAY_CARD = "PLAY_CARD"        # hand_index, target_id?, mode_index?, mode_id?
    ATTACK = "ATTACK"              # source_id, target_id (-1 leader or instance_id)
    EVOLVE = "EVOLVE"              # source_id, target_id?, target_id_2?
    SUPER_EVOLVE = "SUPER_EVOLVE"  # source_id, target_id?, target_id_2?
    FUSE = "FUSE"                  # hand_index (host), indices (materials)
    ENGAGE = "ENGAGE"              # source_id (amulet on board), target_id?
    CHOOSE = "CHOOSE"              # option_id (swb_core multi-step AWAITING_CHOICE)
    CANCEL_CHOICE = "CANCEL_CHOICE"
    USE_BONUS_PP = "USE_BONUS_PP"
    CANCEL_BONUS_PP = "CANCEL_BONUS_PP"
    END_TURN = "END_TURN"


@dataclass(frozen=True)
class Action:
    action_type: ActionType
    player: int
    hand_index: Optional[int] = None
    source_id: Optional[int] = None
    target_id: Optional[int] = None      # follower instance_id, or -1 enemy leader, -2 ally leader
    target_id_2: Optional[int] = None    # for 2-target effects (e.g. Super-Evolve Sylvia)
    hand_target_index: Optional[int] = None  # selected hand card index for hand-targeted abilities
    mode_index: Optional[int] = None
    mode_id: Optional[str] = None
    option_id: Optional[str] = None
    option_ids: tuple[str, ...] = ()
    indices: tuple[int, ...] = ()        # mulligan swap indices or fusion material hand indices

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_type": self.action_type.value,
            "player": self.player,
            "hand_index": self.hand_index,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "target_id_2": self.target_id_2,
            "hand_target_index": self.hand_target_index,
            "mode_index": self.mode_index,
            "mode_id": self.mode_id,
            "option_id": self.option_id,
            "option_ids": list(self.option_ids),
            "indices": list(self.indices),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Action":
        raw_hti = d.get("hand_target_index")
        raw_mid = d.get("mode_id")
        raw_oid = d.get("option_id")
        return cls(
            action_type=ActionType(d["action_type"]),
            player=int(d["player"]),
            hand_index=d.get("hand_index"),
            source_id=d.get("source_id"),
            target_id=d.get("target_id"),
            target_id_2=d.get("target_id_2"),
            hand_target_index=int(raw_hti) if raw_hti is not None else None,
            mode_index=d.get("mode_index"),
            mode_id=str(raw_mid) if raw_mid is not None else None,
            option_id=str(raw_oid) if raw_oid is not None else None,
            option_ids=tuple(str(x) for x in (d.get("option_ids") or ())),
            indices=tuple(int(i) for i in (d.get("indices") or ())),
        )


@dataclass
class CardInstance:
    instance_id: int
    base_id: int
    owner: int
    name: str
    card_type: CardType
    craft: Craft
    cost: int
    base_cost: int
    atk: int
    life: int
    max_life: int
    tribes: tuple[int, ...] = ()
    keywords: Keyword = Keyword.NONE
    countdown: int = 0
    stack_count: int = 0                 # Earth Sigil / Evidence stack counter
    evolved: bool = False
    super_evolved: bool = False
    summoned_this_turn: bool = True
    attacks_made_this_turn: int = 0
    max_attacks_per_turn: int = 1
    engaged_this_turn: bool = False
    temp_atk_buff: int = 0
    fused_this_turn: bool = False
    fused_ids: list[int] = field(default_factory=list)
    spellboost_count: int = 0            # 魔力增幅计数
    evo_while_in_hand: int = 0           # 在手牌期间己方进化次数（用于奥义槽）
    damage_taken_delta: int = 0          # 增减受伤修正（优先于固定值结算）
    damage_taken_cap: Optional[int] = None  # 受伤固定上限（晚于增减修正结算）
    destroy_at_opp_turn_end: bool = False
    cant_play: bool = False
    cant_attack: bool = False
    temp_cant_attack_until_opp_end: bool = False
    cant_attack_leader: bool = False
    stun_turns: int = 0
    temp_cost_delta: int = 0
    spellboost_x: int = 0
    extra_last_words_face_dmg: int = 0
    triggered_once_turn: int = -1
    attached_effects: list[dict[str, Any]] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_data(cls, instance_id: int, data: CardData, owner: int) -> "CardInstance":
        kw = _default_keywords_for_card(data)
        passives = _default_passives_for_card(data)
        init_stack = 1 if (kw & (Keyword.EARTH_SIGIL | Keyword.EVIDENCE)) else 0
        return cls(
            instance_id=instance_id,
            base_id=data.base_id,
            owner=owner,
            name=data.name,
            card_type=data.card_type,
            craft=data.craft,
            cost=data.cost,
            base_cost=data.cost,
            atk=data.atk,
            life=data.life,
            max_life=data.life,
            tribes=data.tribes,
            keywords=kw,
            countdown=data.chant_count,
            stack_count=init_stack,
            max_attacks_per_turn=passives["max_attacks_per_turn"],
            cant_play=passives["cant_play"],
            cant_attack=passives["cant_attack"],
            cant_attack_leader=passives["cant_attack_leader"],
            destroy_at_opp_turn_end=passives["destroy_at_opp_turn_end"],
        )

    def transform_into(self, data: CardData) -> None:
        """Official BYD Transform: resets damage, buffs, attack/engage state; can attack next turn."""
        kw = _default_keywords_for_card(data)
        passives = _default_passives_for_card(data)
        self.base_id = data.base_id
        self.name = data.name
        self.card_type = data.card_type
        self.craft = data.craft
        self.cost = data.cost
        self.base_cost = data.cost
        self.atk = data.atk
        self.life = data.life
        self.max_life = data.life
        self.tribes = data.tribes
        self.keywords = kw
        self.countdown = data.chant_count
        self.stack_count = 1 if (kw & (Keyword.EARTH_SIGIL | Keyword.EVIDENCE)) else 0
        self.evolved = False
        self.super_evolved = False
        self.summoned_this_turn = True
        self.attacks_made_this_turn = 0
        self.max_attacks_per_turn = passives["max_attacks_per_turn"]
        self.engaged_this_turn = False
        self.temp_atk_buff = 0
        self.fused_this_turn = False
        self.fused_ids = []
        self.spellboost_count = 0
        self.evo_while_in_hand = 0
        self.damage_taken_delta = 0
        self.damage_taken_cap = None
        self.cant_play = passives["cant_play"]
        self.cant_attack = passives["cant_attack"]
        self.temp_cant_attack_until_opp_end = False
        self.cant_attack_leader = passives["cant_attack_leader"]
        self.stun_turns = 0
        self.temp_cost_delta = 0
        self.spellboost_x = 0
        self.destroy_at_opp_turn_end = passives["destroy_at_opp_turn_end"]
        self.extra_last_words_face_dmg = 0
        self.triggered_once_turn = -1
        self.attached_effects = []
        self.extra.clear()

    def add_tribe(self, tribe_id: int) -> None:
        if tribe_id not in self.tribes:
            self.tribes = self.tribes + (tribe_id,)

    def has_tribe(self, tribe_id: int) -> bool:
        return tribe_id in self.tribes

    def keyword_list(self) -> list[str]:
        return [name for kw, name in KEYWORD_CN.items() if self.keywords & kw]

    def can_attack_follower(self) -> bool:
        if self.card_type != CardType.FOLLOWER:
            return False
        if self.cant_attack or self.temp_cant_attack_until_opp_end or self.stun_turns > 0:
            return False
        if self.attacks_made_this_turn >= self.max_attacks_per_turn:
            return False
        if self.atk <= 0:
            return False
        if not self.summoned_this_turn:
            return True
        return bool(self.keywords & (Keyword.STORM | Keyword.RUSH)) or self.evolved or self.super_evolved

    def can_attack_leader(self) -> bool:
        if self.card_type != CardType.FOLLOWER:
            return False
        if self.cant_attack or self.temp_cant_attack_until_opp_end or self.cant_attack_leader or self.stun_turns > 0:
            return False
        if self.atk <= 0 or self.attacks_made_this_turn >= self.max_attacks_per_turn:
            return False
        if not self.summoned_this_turn:
            return True
        return bool(self.keywords & Keyword.STORM)

    def to_dict(self, repo: CardRepository) -> dict[str, Any]:
        cd = repo.maybe_get(self.base_id)
        from byd_sim.data import TRIBE_CN
        tribe_names = [TRIBE_CN[t] for t in self.tribes if t in TRIBE_CN and TRIBE_CN[t]]
        return {
            "instance_id": self.instance_id,
            "base_id": self.base_id,
            "owner": self.owner,
            "name": self.name,
            "card_type": self.card_type.name,
            "craft": self.craft.name,
            "cost": self.cost,
            "base_cost": self.base_cost,
            "atk": self.atk,
            "life": self.life,
            "max_life": self.max_life,
            "tribes": list(self.tribes),
            "tribe_names": tribe_names,
            "keywords": [kw.name for kw in KEYWORD_CN if self.keywords & kw],
            "keywords_cn": self.keyword_list(),
            "countdown": self.countdown,
            "stack_count": self.stack_count,
            "evolved": self.evolved,
            "super_evolved": self.super_evolved,
            "summoned_this_turn": self.summoned_this_turn,
            "attacks_made_this_turn": self.attacks_made_this_turn,
            "max_attacks_per_turn": self.max_attacks_per_turn,
            "engaged_this_turn": self.engaged_this_turn,
            "can_attack_follower": self.can_attack_follower(),
            "can_attack_leader": self.can_attack_leader(),
            "cant_play": self.cant_play,
            "cant_attack": bool(self.cant_attack or self.temp_cant_attack_until_opp_end or self.stun_turns > 0),
            "fused_this_turn": self.fused_this_turn,
            "fused_ids": list(self.fused_ids),
            "spellboost_count": self.spellboost_count,
            "spellboost_x": self.spellboost_x,
            "evo_while_in_hand": self.evo_while_in_hand,
            "destroy_at_opp_turn_end": self.destroy_at_opp_turn_end,
            "scripted": is_card_implemented(self.base_id, repo),
            "skill_text": cd.skill_text if cd else "",
            "image_url": cd.image_url if cd else "",
        }


_PASSIVE_MULTI_ATK_RE = re.compile(r"^1回合可以攻击(\d+)次。$")


def _static_body_lines(data: CardData) -> list[str]:
    """Return clean standalone lines from the card's non-evolve/non-super-evolve body."""
    raw = data.raw_skill_text or ""
    body = re.sub(r"<ev>.*?</ev>", "", raw, flags=re.S)
    body = re.sub(r"<sev>.*?</sev>", "", body, flags=re.S)
    body = body.replace("<hr>", "\n")
    out: list[str] = []
    for line in body.split("\n"):
        clean = re.sub(r"<[^>]+>", "", line).strip()
        if clean:
            out.append(clean)
    return out


def _default_passives_for_card(data: CardData) -> dict[str, Any]:
    res: dict[str, Any] = {
        "cant_play": False,
        "cant_attack": False,
        "cant_attack_leader": False,
        "destroy_at_opp_turn_end": False,
        "max_attacks_per_turn": 1,
    }
    for clean in _static_body_lines(data):
        if clean in ("无法使用", "无法使用。"):
            res["cant_play"] = True
        elif clean in ("无法攻击随从或主战者", "无法攻击随从或主战者。"):
            res["cant_attack"] = True
        elif clean in ("无法攻击主战者", "无法攻击主战者。"):
            res["cant_attack_leader"] = True
        elif clean in ("对手的回合结束时，破坏本卡牌", "对手的回合结束时，破坏本卡牌。"):
            res["destroy_at_opp_turn_end"] = True
        else:
            m = _PASSIVE_MULTI_ATK_RE.match(clean)
            if m:
                res["max_attacks_per_turn"] = max(res["max_attacks_per_turn"], int(m.group(1)))
    return res


def _default_keywords_for_card(data: CardData) -> Keyword:
    """Extract passive static keywords explicitly declared on the card's base body."""
    kw = Keyword.NONE
    for clean in _static_body_lines(data):
        if clean == "【守护】":
            kw |= Keyword.WARD
        elif clean == "【疾驰】":
            kw |= Keyword.STORM
        elif clean == "【突进】":
            kw |= Keyword.RUSH
        elif clean == "【毁灭】":
            kw |= Keyword.BANE
        elif clean == "【潜行】":
            kw |= Keyword.AMBUSH
        elif clean == "【虹吸】":
            kw |= Keyword.DRAIN
        elif clean == "【屏障】":
            kw |= Keyword.BARRIER
        elif clean == "【灵气】":
            kw |= Keyword.AURA
        elif clean == "【威慑】":
            kw |= Keyword.INTIMIDATE
        elif clean == "【土之印】":
            kw |= (Keyword.EARTH_SIGIL | Keyword.CANT_BE_DESTROYED_BY_EFFECTS | Keyword.CANT_BE_TARGETED_BY_OPPONENT)
        elif clean == "【证据】":
            kw |= (Keyword.EVIDENCE | Keyword.CANT_BE_TARGETED_BY_OPPONENT)
        elif clean in ("不会被能力破坏", "不会被能力破坏。"):
            kw |= Keyword.CANT_BE_DESTROYED_BY_EFFECTS
        elif clean in ("不会被对手的能力选择", "不会被对手的能力选择。"):
            kw |= Keyword.CANT_BE_TARGETED_BY_OPPONENT
        elif "对手能力只能选择本卡牌" in clean:
            kw |= Keyword.LURE_ONLY
    return kw


STATIC_ONLY_LINES = frozenset({
    "",
    "────────",
    "【守护】",
    "【疾驰】",
    "【突进】",
    "【毁灭】",
    "【潜行】",
    "【虹吸】",
    "【屏障】",
    "【灵气】",
    "【威慑】",
    "【土之印】",
    "【证据】",
    "不会被能力破坏",
    "不会被能力破坏。",
    "不会被对手的能力选择",
    "不会被对手的能力选择。",
    "无法攻击随从或主战者",
    "无法攻击随从或主战者。",
    "无法攻击主战者",
    "无法攻击主战者。",
    "对手的回合结束时，破坏本卡牌",
    "对手的回合结束时，破坏本卡牌。",
    "对手能力只能选择本卡牌。",
})
_STATIC_CHANT_LINE_RE = re.compile(r"^【吟唱_\d+】$")


def is_vanilla_or_static_only(cd: CardData) -> bool:
    """True only when every declared line of text is natively enforced by static keywords/passives."""
    if cd.specific_effects:
        return False
    if cd.card_type in (CardType.CREST, CardType.FAITH):
        return False
    for text in (cd.skill_text or "", cd.evo_skill_text or ""):
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if (
                line in STATIC_ONLY_LINES
                or _STATIC_CHANT_LINE_RE.match(line)
                or _PASSIVE_MULTI_ATK_RE.match(line)
            ):
                continue
            return False
    return True


def is_card_implemented(base_id: int, repo: Optional[CardRepository] = None) -> bool:
    """Return True if card behavior is completely implemented (explicit script or pure static/vanilla)."""
    if base_id in CARD_SCRIPTS or base_id in CREST_SCRIPTS or base_id in FAITH_SCRIPTS:
        return True
    if repo is None:
        return False
    cd = repo.maybe_get(base_id)
    if cd is None:
        return False
    return is_vanilla_or_static_only(cd)


def compute_damage(
    base_amount: int,
    *,
    delta_mod: int = 0,
    set_value: Optional[int] = None,
    has_barrier: bool = False,
    immune: bool = False,
) -> tuple[int, bool]:
    """Official BYD damage calculation order:
      1. Additive increase/decrease modifiers first (floored at 0)
      2. Set-to-value modifiers (e.g. cap / fixed value / Super-Evolve 0)
      3. Barrier reduces next non-zero damage to 0 and is consumed.
    Returns `(final_damage, barrier_consumed)`.
    """
    if base_amount <= 0:
        return 0, False
    if immune:
        return 0, False
    dmg = max(0, base_amount + delta_mod)
    if set_value is not None:
        dmg = max(0, min(dmg, set_value))
    if dmg > 0 and has_barrier:
        return 0, True
    return dmg, False


# ---------------------------------------------------------------------------
# Leader Area: Crests (纹章) & Faiths (信仰)
# ---------------------------------------------------------------------------

@dataclass
class CrestInstance:
    crest_id: int
    base_id: int
    owner: int
    name: str
    description: str
    art_base_id: int
    countdown: Optional[int] = None  # None = permanent crest

    def to_dict(self) -> dict[str, Any]:
        return {
            "crest_id": self.crest_id,
            "base_id": self.base_id,
            "owner": self.owner,
            "name": self.name,
            "description": self.description,
            "art_base_id": self.art_base_id,
            "countdown": self.countdown,
        }


@dataclass
class CrestScript:
    on_owner_turn_start: Optional[Callable[["BydEngine", int, CrestInstance], None]] = None
    on_owner_turn_end: Optional[Callable[["BydEngine", int, CrestInstance], None]] = None
    on_expire: Optional[Callable[["BydEngine", int, CrestInstance], None]] = None
    on_event: Optional[Callable[["BydEngine", int, CrestInstance, GameEvent, dict[str, Any]], None]] = None


CREST_SCRIPTS: dict[int, CrestScript] = {}


def register_crest(base_id: int, script: CrestScript) -> None:
    CREST_SCRIPTS[base_id] = script


def get_crest_script(base_id: int) -> CrestScript:
    return CREST_SCRIPTS.get(base_id, CrestScript())


@dataclass
class FaithInstance:
    """Official BYD Faith (信仰): starts in Leader Area with Faith value displayed bottom-right."""
    faith_id: int
    base_id: int
    owner: int
    name: str
    description: str
    art_base_id: int
    faith_value: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "faith_id": self.faith_id,
            "base_id": self.base_id,
            "owner": self.owner,
            "name": self.name,
            "description": self.description,
            "art_base_id": self.art_base_id,
            "faith_value": self.faith_value,
        }


@dataclass
class FaithScript:
    on_mode_chosen: Optional[Callable[["BydEngine", int, FaithInstance], None]] = None
    on_ally_evolve: Optional[Callable[["BydEngine", int, FaithInstance, CardInstance], None]] = None
    on_enhance_play: Optional[Callable[["BydEngine", int, FaithInstance, CardInstance], None]] = None
    on_ally_enter: Optional[Callable[["BydEngine", int, FaithInstance, CardInstance], None]] = None
    on_event: Optional[Callable[["BydEngine", int, FaithInstance, GameEvent, dict[str, Any]], None]] = None


FAITH_SCRIPTS: dict[int, FaithScript] = {}


def register_faith(base_id: int, script: FaithScript) -> None:
    FAITH_SCRIPTS[base_id] = script


def get_faith_script(base_id: int) -> FaithScript:
    return FAITH_SCRIPTS.get(base_id, FaithScript())


# ---------------------------------------------------------------------------
# Player & Game State
# ---------------------------------------------------------------------------

@dataclass
class PlayerState:
    player_id: int
    name: str
    craft: Craft
    life: int = START_HP
    max_life: int = START_HP
    pp: int = 0
    max_pp: int = 0
    ep: int = 2
    sep: int = 2
    turn_count: int = 0
    evolved_this_turn: bool = False
    bonus_pp_early_available: bool = False
    bonus_pp_late_available: bool = False
    bonus_pp_used_this_turn: bool = False
    mulligan_done: bool = False
    leader_barrier: bool = False
    leader_damage_delta: int = 0
    leader_damage_cap: Optional[int] = None
    has_victory_card: bool = False        # 牌库底亡者之王变身为胜利的卡牌
    rally_count: int = 0                  # 协作计数
    evolve_count: int = 0                 # 本局进化/超进化总次数
    destroyed_followers: list[int] = field(default_factory=list)  # 亡者召还历史
    deck: list[CardInstance] = field(default_factory=list)
    hand: list[CardInstance] = field(default_factory=list)
    board: list[CardInstance] = field(default_factory=list)
    crests: list[CrestInstance] = field(default_factory=list)
    faiths: list[FaithInstance] = field(default_factory=list)
    cemetery: list[int] = field(default_factory=list)
    cards_played_this_turn: int = 0

    def find_board(self, instance_id: int) -> Optional[CardInstance]:
        for c in self.board:
            if c.instance_id == instance_id:
                return c
        return None

    def followers(self) -> list[CardInstance]:
        return [c for c in self.board if c.card_type == CardType.FOLLOWER]

    def amulets(self) -> list[CardInstance]:
        return [c for c in self.board if c.card_type.is_amulet]

    @property
    def combo_count(self) -> int:
        return self.cards_played_this_turn

    @property
    def is_overflow(self) -> bool:
        return self.max_pp >= 7

    def total_earth_sigils(self) -> int:
        return sum(u.stack_count for u in self.board if u.keywords & Keyword.EARTH_SIGIL)

    def total_evidence(self) -> int:
        return sum(u.stack_count for u in self.board if u.keywords & Keyword.EVIDENCE)

    def can_use_bonus_pp(self) -> bool:
        if self.player_id != 1 or self.bonus_pp_used_this_turn:
            return False
        if self.pp >= MAX_PP:
            return False
        if self.turn_count <= 5:
            return self.bonus_pp_early_available
        return self.bonus_pp_early_available or self.bonus_pp_late_available

    def bonus_pp_charges_now(self) -> int:
        """Number of currently unlocked Bonus PP charges (matches Cygames server slot [13])."""
        if self.player_id != 1:
            return 0
        if self.turn_count <= 5:
            return 1 if self.bonus_pp_early_available else 0
        return (1 if self.bonus_pp_early_available else 0) + (1 if self.bonus_pp_late_available else 0)

    def evolve_unlocked(self) -> bool:
        return self.turn_count >= (5 if self.player_id == 0 else 4)

    def super_evolve_unlocked(self) -> bool:
        return self.turn_count >= (7 if self.player_id == 0 else 6)

    def can_evolve_now(self) -> bool:
        return (not self.evolved_this_turn) and self.ep > 0 and self.evolve_unlocked()

    def can_super_evolve_now(self) -> bool:
        return (not self.evolved_this_turn) and self.sep > 0 and self.super_evolve_unlocked()


@dataclass
class GameState:
    phase: Phase = Phase.MULLIGAN
    active_player: int = 0
    mulligan_player: int = 0
    winner: Optional[int] = None
    win_reason: str = ""
    players: list[PlayerState] = field(default_factory=list)
    next_instance_id: int = 1
    rng_seed: int = 42
    log: list[dict[str, Any]] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    next_event_id: int = 1
    step_count: int = 0


# ---------------------------------------------------------------------------
# Card Script Hook Interface
# ---------------------------------------------------------------------------

AttachedHandlerFn = Callable[["BydEngine", CardInstance, GameEvent, dict[str, Any], dict[str, Any]], None]
ATTACHED_EFFECT_HANDLERS: dict[str, AttachedHandlerFn] = {}


def register_attached_handler(name: str, fn: AttachedHandlerFn) -> None:
    """Register a deepcopy-safe attached effect handler referenced by string name on CardInstance."""
    ATTACHED_EFFECT_HANDLERS[name] = fn


def _att_lw_draw(eng: "BydEngine", unit: CardInstance, event: GameEvent, ctx: dict[str, Any], params: dict[str, Any]) -> None:
    if event == GameEvent.UNIT_DESTROYED and getattr(ctx.get("destroyed"), "instance_id", None) == unit.instance_id:
        eng.draw_card(unit.owner, int(params.get("count", 1)))


def _att_lw_heal(eng: "BydEngine", unit: CardInstance, event: GameEvent, ctx: dict[str, Any], params: dict[str, Any]) -> None:
    if event == GameEvent.UNIT_DESTROYED and getattr(ctx.get("destroyed"), "instance_id", None) == unit.instance_id:
        eng.heal_leader(unit.owner, int(params.get("amount", 1)))


def _att_lw_dmg_leader(eng: "BydEngine", unit: CardInstance, event: GameEvent, ctx: dict[str, Any], params: dict[str, Any]) -> None:
    if event == GameEvent.UNIT_DESTROYED and getattr(ctx.get("destroyed"), "instance_id", None) == unit.instance_id:
        eng.damage_leader(1 - unit.owner, int(params.get("amount", 1)), reason=f"『{unit.name}』谢幕曲")


def _att_lw_summon(eng: "BydEngine", unit: CardInstance, event: GameEvent, ctx: dict[str, Any], params: dict[str, Any]) -> None:
    if event == GameEvent.UNIT_DESTROYED and getattr(ctx.get("destroyed"), "instance_id", None) == unit.instance_id:
        eng.summon_token(unit.owner, int(params["base_id"]), int(params.get("count", 1)))


def _att_turn_end_destroy_self(eng: "BydEngine", unit: CardInstance, event: GameEvent, ctx: dict[str, Any], params: dict[str, Any]) -> None:
    if event == GameEvent.TURN_END and ctx.get("turn_pid") == params.get("turn_pid", unit.owner):
        eng.destroy_card(unit, reason="回合结束自毁", resolve_now=False)


def _att_turn_end_banish_self(eng: "BydEngine", unit: CardInstance, event: GameEvent, ctx: dict[str, Any], params: dict[str, Any]) -> None:
    if event == GameEvent.TURN_END and ctx.get("turn_pid") == params.get("turn_pid", unit.owner):
        eng.banish_card(unit, from_zone="board", reason="回合结束消失")


register_attached_handler("last_words_draw", _att_lw_draw)
register_attached_handler("last_words_heal_leader", _att_lw_heal)
register_attached_handler("last_words_damage_enemy_leader", _att_lw_dmg_leader)
register_attached_handler("last_words_summon", _att_lw_summon)
register_attached_handler("turn_end_destroy_self", _att_turn_end_destroy_self)
register_attached_handler("turn_end_banish_self", _att_turn_end_banish_self)


@dataclass
class CardScript:
    """Declarative metadata + Python hooks for one card's rules."""
    enhance_cost: Optional[int] = None
    enhance_costs: tuple[int, ...] = ()  # Multi-tier Enhance (e.g. (6, 9))
    # Accelerate: tuple of (cost, target_spec)
    accelerate_options: tuple[tuple[int, str | TargetSpec], ...] = ()
    # Crystallize: tuple of (cost, countdown, target_spec)
    crystallize_options: tuple[tuple[int, int, str | TargetSpec], ...] = ()
    modes: tuple[str, ...] = ()
    play_target: str | TargetSpec = "none"
    evolve_target: str | TargetSpec = "none"
    super_evolve_target: str | TargetSpec = "none"
    engage_cost: int = 0
    engage_target: str | TargetSpec = "none"
    # Optional separated hooks when card is currently in Crystallize Amulet form
    crystallize_on_last_words: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    crystallize_engage_cost: int = 0
    crystallize_engage_target: str | TargetSpec = "none"
    crystallize_on_engage: Optional[Callable[["BydEngine", int, CardInstance, Optional[int]], None]] = None
    can_play_fn: Optional[Callable[["BydEngine", int, CardInstance], bool]] = None
    can_engage_fn: Optional[Callable[["BydEngine", int, CardInstance], bool]] = None
    highlight_yellow_fn: Optional[Callable[["BydEngine", int, CardInstance], bool]] = None
    cost_delta_fn: Optional[Callable[["BydEngine", int, CardInstance], int]] = None
    on_play: Optional[Callable[["BydEngine", int, CardInstance, Optional[int], Optional[int], bool], None]] = None
    on_accelerate: Optional[Callable[["BydEngine", int, CardInstance, Optional[int], int], None]] = None
    on_crystallize: Optional[Callable[["BydEngine", int, CardInstance, Optional[int], int], None]] = None
    on_engage: Optional[Callable[["BydEngine", int, CardInstance, Optional[int]], None]] = None
    on_evolve: Optional[Callable[["BydEngine", int, CardInstance, Optional[int]], None]] = None
    on_super_evolve: Optional[Callable[["BydEngine", int, CardInstance, Optional[int], Optional[int]], None]] = None
    on_strike: Optional[Callable[["BydEngine", int, CardInstance, Optional[CardInstance]], None]] = None
    on_clash: Optional[Callable[["BydEngine", int, CardInstance, CardInstance], None]] = None
    on_last_words: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_leave_play: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_banish: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_discard: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_ally_enter: Optional[Callable[["BydEngine", int, CardInstance, CardInstance], None]] = None
    on_owner_turn_start: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_owner_turn_end: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_opp_turn_end: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_spellboost: Optional[Callable[["BydEngine", int, CardInstance], None]] = None
    on_event: Optional[Callable[["BydEngine", int, CardInstance, GameEvent, dict[str, Any]], None]] = None
    in_hand_on_event: Optional[Callable[["BydEngine", int, CardInstance, GameEvent, dict[str, Any]], None]] = None
    fusion_validator: Optional[Callable[["BydEngine", int, CardInstance, list[CardInstance]], bool]] = None
    fusion_apply: Optional[Callable[["BydEngine", int, CardInstance, list[CardInstance]], None]] = None
    invocation_timing: str = ""  # "turn_start" | "turn_end" | "on_ally_evolve"
    invocation_cond: Optional[Callable[["BydEngine", int], bool]] = None

    def all_enhance_costs(self) -> tuple[int, ...]:
        vals = set(self.enhance_costs)
        if self.enhance_cost is not None:
            vals.add(self.enhance_cost)
        return tuple(sorted(vals))


CARD_SCRIPTS: dict[int, CardScript] = {}


def register_card(base_id: int, script: CardScript) -> None:
    CARD_SCRIPTS[base_id] = script


def get_script(base_id: int) -> CardScript:
    return CARD_SCRIPTS.get(base_id, CardScript())


# ---------------------------------------------------------------------------
# Main Engine
# ---------------------------------------------------------------------------

class BydEngine:
    """Deterministic Shadowverse: Worlds Beyond rules engine."""

    last_enhance_tier: int = 0
    last_action: Optional[Action] = None

    def __init__(
        self,
        deck0: list[int],
        deck1: list[int],
        *,
        craft0: Craft = Craft.PORTAL,
        craft1: Craft = Craft.SWORD,
        name0: str = "玩家1（先手）",
        name1: str = "玩家2（后手）",
        seed: Optional[int] = None,
        repo: Optional[CardRepository] = None,
        skip_mulligan: bool = False,
        faiths0: tuple[int, ...] = (),
        faiths1: tuple[int, ...] = (),
    ):
        self.repo = repo or CardRepository.default()
        self.rng = random.Random(seed if seed is not None else random.randint(1, 10**9))
        self.last_enhance_tier: int = 0
        self.last_action: Optional[Action] = None
        self.state = GameState(
            phase=Phase.MULLIGAN,
            active_player=0,
            mulligan_player=0,
            rng_seed=seed or 0,
            players=[
                PlayerState(player_id=0, name=name0, craft=craft0),
                PlayerState(
                    player_id=1,
                    name=name1,
                    craft=craft1,
                    bonus_pp_early_available=True,
                    bonus_pp_late_available=True,
                ),
            ],
        )

        # Initialize decks; Faith cards included in deck automatically move to Leader Area at start!
        for pid, deck_ids, extra_faiths in ((0, deck0, faiths0), (1, deck1, faiths1)):
            p = self.state.players[pid]
            for fid in extra_faiths:
                self.grant_faith(pid, fid)
            for bid in deck_ids:
                cd = self.repo.get(bid)
                if cd.card_type == CardType.FAITH:
                    self.grant_faith(pid, bid)
                else:
                    p.deck.append(self._make_instance(bid, pid))
                    # Official BYD rule: cards carrying a Faith specific effect automatically
                    # place that Faith into the Leader Area at match start (unique by name).
                    for se in cd.specific_effects:
                        if se.get("specific_effect_type") == 4:
                            self.grant_faith(pid, int(se["card_id"]), art_base_id=bid)
            self.rng.shuffle(p.deck)
            for _ in range(OPENING_HAND):
                if p.deck:
                    p.hand.append(p.deck.pop(0))

        self._log("SYSTEM", f"对局开始：{name0}（{craft0.name}）vs {name1}（{craft1.name}）")
        if skip_mulligan:
            self.step(Action(ActionType.MULLIGAN, player=0, indices=()))
            self.step(Action(ActionType.MULLIGAN, player=1, indices=()))

    def clone(self) -> "BydEngine":
        dup = object.__new__(BydEngine)
        dup.repo = self.repo
        dup.rng = copy.deepcopy(self.rng)
        dup.last_enhance_tier = getattr(self, "last_enhance_tier", 0)
        dup.last_action = getattr(self, "last_action", None)
        dup.state = copy.deepcopy(self.state)
        return dup

    # ---- low-level helpers ----

    def _make_instance(self, base_id: int, owner: int) -> CardInstance:
        iid = self.state.next_instance_id
        self.state.next_instance_id += 1
        return CardInstance.from_data(iid, self.repo.get(base_id), owner)

    def _log(self, kind: str, text: str, **meta: Any) -> None:
        self.state.log.append({
            "step": self.state.step_count,
            "turn": self.state.players[self.state.active_player].turn_count,
            "active": self.state.active_player,
            "kind": kind,
            "text": text,
            **meta,
        })

    def player(self, pid: int) -> PlayerState:
        return self.state.players[pid]

    def opponent(self, pid: int) -> PlayerState:
        return self.state.players[1 - pid]

    def is_owner_turn_immune(self, unit: CardInstance) -> bool:
        """Super-Evolved followers take 0 damage and cannot be destroyed by abilities on owner's turn."""
        return unit.super_evolved and self.state.active_player == unit.owner

    # ---- SBA / SSBA Gauge (奥义 / 解放奥义) ----

    def sba_gauge(self, pid: int, card: CardInstance) -> int:
        """Official BYD formula: current turn number + allied evolves while card was in hand."""
        return self.player(pid).turn_count + card.evo_while_in_hand

    def is_sba_ready(self, pid: int, card: CardInstance) -> bool:
        return self.sba_gauge(pid, card) >= 10

    def is_ssba_ready(self, pid: int, card: CardInstance) -> bool:
        return self.sba_gauge(pid, card) >= 15

    # ---- Event Bus, Attached Effects, Dynamic Cost & Deck Helpers ----

    def attach_effect(self, unit: CardInstance, handler: str, **params: Any) -> None:
        """Attach a deepcopy-safe named trigger effect to `unit`."""
        unit.attached_effects.append({"handler": handler, "params": dict(params)})

    def _run_attached_effects(
        self,
        unit: CardInstance,
        event: GameEvent,
        ctx: dict[str, Any],
    ) -> None:
        if not unit.attached_effects:
            return
        for spec in list(unit.attached_effects):
            if self.state.phase == Phase.GAME_OVER:
                return
            fn = ATTACHED_EFFECT_HANDLERS.get(spec.get("handler", ""))
            if fn is not None:
                fn(self, unit, event, ctx, spec.get("params") or {})

    def _dispatch_event(self, event: GameEvent, **ctx: Any) -> None:
        """Broadcast `event` in official order: active player -> opponent; Faith -> Crest -> Board -> Hand."""
        if self.state.phase == Phase.GAME_OVER:
            return
        for pid in (self.state.active_player, 1 - self.state.active_player):
            if self.state.phase == Phase.GAME_OVER:
                return
            p = self.player(pid)
            for ft in list(p.faiths):
                if self.state.phase == Phase.GAME_OVER:
                    return
                fsc = get_faith_script(ft.base_id)
                if fsc.on_event:
                    fsc.on_event(self, pid, ft, event, ctx)
            for cr in list(p.crests):
                if self.state.phase == Phase.GAME_OVER:
                    return
                csc = get_crest_script(cr.base_id)
                if csc.on_event:
                    csc.on_event(self, pid, cr, event, ctx)
            for unit in list(p.board):
                if self.state.phase == Phase.GAME_OVER:
                    return
                if p.find_board(unit.instance_id) is None:
                    continue
                sc = get_script(unit.base_id)
                if sc.on_event:
                    sc.on_event(self, pid, unit, event, ctx)
                if event != GameEvent.UNIT_DESTROYED and p.find_board(unit.instance_id) is not None:
                    self._run_attached_effects(unit, event, ctx)
            for h in list(p.hand):
                if self.state.phase == Phase.GAME_OVER:
                    return
                if not any(x.instance_id == h.instance_id for x in p.hand):
                    continue
                sc = get_script(h.base_id)
                if sc.in_hand_on_event:
                    sc.in_hand_on_event(self, pid, h, event, ctx)

    def effective_card_cost(self, pid: int, card: CardInstance) -> int:
        sc = get_script(card.base_id)
        dyn = sc.cost_delta_fn(self, pid, card) if sc.cost_delta_fn else 0
        return max(0, card.cost + dyn)

    def modify_card_cost(self, card: CardInstance, delta: int, *, temporary: bool = False) -> None:
        new_cost = max(0, card.cost + delta)
        actual_delta = new_cost - card.cost
        card.cost = new_cost
        if temporary:
            card.temp_cost_delta += actual_delta

    def spellboost_hand(self, pid: int, times: int = 1) -> None:
        for _ in range(max(0, times)):
            self._trigger_spellboost_hand(pid)

    def recover_pp(self, pid: int, amount: Optional[int] = None) -> int:
        """Recover PP up to current max_pp (official ruling: never recovers Bonus PP above max_pp)."""
        p = self.player(pid)
        before = p.pp
        if amount is None:
            if p.pp < p.max_pp:
                p.pp = p.max_pp
        elif amount > 0 and p.pp < p.max_pp:
            p.pp = min(p.max_pp, p.pp + amount)
        gained = p.pp - before
        if gained > 0:
            self._log("PP", f"{p.name}回复了 {gained} 点 PP（当前 {p.pp}/{p.max_pp}）")
        return gained

    def ramp_max_pp(self, pid: int, amount: int = 1, *, recover: bool = False) -> int:
        p = self.player(pid)
        before = p.max_pp
        p.max_pp = min(MAX_PP, p.max_pp + max(0, amount))
        gained = p.max_pp - before
        if recover and gained > 0:
            p.pp = min(MAX_PP, p.pp + gained)
        if gained > 0:
            self._log("PP", f"{p.name}的能量点最大值 +{gained}（当前上限 {p.max_pp}）")
        return gained

    def set_unit_stats(self, unit: CardInstance, *, atk: Optional[int] = None, life: Optional[int] = None) -> None:
        """Set follower ATK and/or max/current life to exact values (distinct from +/- buff)."""
        if atk is not None:
            unit.atk = max(0, atk)
        if life is not None:
            v = max(0, life)
            unit.max_life = v
            unit.life = v
        self._log("BUFF", f"『{unit.name}』变为 {unit.atk}/{unit.life}")

    def replace_deck(self, pid: int, base_ids: list[int], *, shuffle: bool = True) -> None:
        p = self.player(pid)
        p.deck = [self._make_instance(bid, pid) for bid in base_ids]
        if shuffle:
            self.rng.shuffle(p.deck)
        self._log("EFFECT", f"{p.name}的牌组被替换为新的 {len(p.deck)} 张卡牌")

    # ---- Draw, Hand, Discard, Victory Card ----

    def set_victory_card(self, pid: int) -> None:
        self.player(pid).has_victory_card = True
        self._log("EFFECT", f"{self.player(pid).name}牌组底部的『亡者之王』变身为『胜利的卡牌』！")

    def draw_card(
        self,
        pid: int,
        count: int = 1,
        predicate: Optional[Callable[[CardInstance], bool]] = None,
    ) -> list[CardInstance]:
        p = self.player(pid)
        drawn: list[CardInstance] = []
        for _ in range(count):
            if self.state.phase == Phase.GAME_OVER:
                break
            if predicate is None:
                if not p.deck:
                    if p.has_victory_card:
                        self._finish_game(pid, f"{p.name}抽到了『胜利的卡牌』获得胜利！")
                    else:
                        self._finish_game(1 - pid, f"{p.name}牌库抽干败北")
                    break
                card = p.deck.pop(0)
            else:
                idx = next((i for i, c in enumerate(p.deck) if predicate(c)), None)
                if idx is None:
                    break
                card = p.deck.pop(idx)
            if len(p.hand) >= MAX_HAND:
                p.cemetery.append(card.base_id)
                self._log("BURN", f"{p.name}手牌已满，『{card.name}』被爆牌送入墓场")
            else:
                p.hand.append(card)
                drawn.append(card)
                self._dispatch_event(GameEvent.CARD_DRAWN, card=card, owner_pid=pid)
        return drawn

    def add_to_hand(self, pid: int, base_id: int, count: int = 1) -> list[CardInstance]:
        p = self.player(pid)
        added: list[CardInstance] = []
        for _ in range(count):
            card = self._make_instance(base_id, pid)
            if len(p.hand) >= MAX_HAND:
                p.cemetery.append(card.base_id)
                self._log("BURN", f"{p.name}手牌已满，衍生『{card.name}』送入墓场")
            else:
                p.hand.append(card)
                added.append(card)
                self._log("ADD_HAND", f"{p.name}将『{card.name}』加入手牌")
        return added

    def discard_card(self, pid: int, hand_index: int) -> Optional[CardInstance]:
        p = self.player(pid)
        if not (0 <= hand_index < len(p.hand)):
            return None
        card = p.hand.pop(hand_index)
        p.cemetery.append(card.base_id)
        self._log("DISCARD", f"{p.name}舍弃了『{card.name}』（墓场 +1）")
        sc = get_script(card.base_id)
        if sc.on_discard:
            sc.on_discard(self, pid, card)
        self._dispatch_event(GameEvent.CARD_DISCARDED, card=card, owner_pid=pid)
        self.resolve_deaths()
        return card

    # ---- Summon, Enter Board, Earth Sigil & Evidence Stacking ----

    def _fire_enter_triggers(self, pid: int, entered: CardInstance) -> None:
        self._fire_ally_enter(pid, entered)
        self._dispatch_event(GameEvent.UNIT_ENTER, entered=entered, owner_pid=pid)

    def _place_on_board(self, pid: int, inst: CardInstance, *, defer_enter_triggers: bool = False) -> bool:
        """Place a card onto board, handling Earth Sigil / Evidence banish-and-sum stacking."""
        p = self.player(pid)
        # Official stacking rule: if entering card is Earth Sigil (or Evidence),
        # banish all existing ones on field and sum their counts onto the new card!
        for stack_kw, label in ((Keyword.EARTH_SIGIL, "土之印"), (Keyword.EVIDENCE, "证据")):
            if inst.keywords & stack_kw:
                existing = [u for u in p.board if u.keywords & stack_kw]
                if existing:
                    total = sum(u.stack_count for u in existing)
                    for old in existing:
                        self.banish_card(old, reason=f"{label}叠层合并")
                    inst.stack_count = max(1, inst.stack_count) + total
                    self._log("STACK", f"『{inst.name}』合并原有{label}，计数变为 {inst.stack_count}")
                elif inst.stack_count <= 0:
                    inst.stack_count = 1

        if len(p.board) >= MAX_BOARD:
            return False
        inst.owner = pid
        inst.summoned_this_turn = True
        p.board.append(inst)
        if inst.card_type == CardType.FOLLOWER:
            p.rally_count += 1
        if not defer_enter_triggers:
            self._fire_enter_triggers(pid, inst)
        return True

    def summon_token(self, pid: int, base_id: int, count: int = 1) -> list[CardInstance]:
        """Generate card(s) onto field. Overflow beyond 5 does NOT enter play or Cemetery."""
        p = self.player(pid)
        summoned: list[CardInstance] = []
        for _ in range(count):
            inst = self._make_instance(base_id, pid)
            if not self._place_on_board(pid, inst):
                break
            summoned.append(inst)
            stat_txt = f"({inst.atk}/{inst.life})" if inst.card_type == CardType.FOLLOWER else ""
            self._log("SUMMON", f"{p.name}召唤了『{inst.name}』{stat_txt}")
        return summoned

    def _fire_ally_enter(self, pid: int, entered: CardInstance) -> None:
        p = self.player(pid)
        for unit in list(p.board):
            if unit.instance_id == entered.instance_id:
                continue
            sc = get_script(unit.base_id)
            if sc.on_ally_enter:
                sc.on_ally_enter(self, pid, unit, entered)
        for ft in list(p.faiths):
            fsc = get_faith_script(ft.base_id)
            if fsc.on_ally_enter:
                fsc.on_ally_enter(self, pid, ft, entered)

    # ---- Earth Sigil / Earth Rite / Evidence / Necromancy / Reanimate ----

    def add_earth_sigil(self, pid: int, amount: int = 1, *, base_id: int = ID_EARTH_ESSENCE) -> Optional[CardInstance]:
        """Official 土之印+X: increases existing Earth Sigil count by X, or summons 大地之魔片(X)."""
        if amount <= 0:
            return None
        p = self.player(pid)
        existing = next((u for u in p.board if u.keywords & Keyword.EARTH_SIGIL), None)
        if existing is not None:
            existing.stack_count += amount
            self._log("EARTH_SIGIL", f"{p.name}的『{existing.name}』土之印 +{amount}（当前 {existing.stack_count}）")
            return existing
        if len(p.board) >= MAX_BOARD:
            return None
        inst = self._make_instance(base_id, pid)
        inst.keywords |= (Keyword.EARTH_SIGIL | Keyword.CANT_BE_DESTROYED_BY_EFFECTS | Keyword.CANT_BE_TARGETED_BY_OPPONENT)
        inst.stack_count = amount
        self._place_on_board(pid, inst)
        self._log("EARTH_SIGIL", f"{p.name}召唤了『{inst.name}』（土之印 {inst.stack_count}）")
        return inst

    def consume_earth_rite(self, pid: int, amount: int) -> bool:
        """Official 土之秘术_X: consumes X Earth Sigil stack if available; destroys at 0."""
        p = self.player(pid)
        if p.total_earth_sigils() < amount:
            return False
        rem = amount
        for u in list(p.board):
            if rem <= 0:
                break
            if u.keywords & Keyword.EARTH_SIGIL:
                take = min(rem, u.stack_count)
                u.stack_count -= take
                rem -= take
                if u.stack_count <= 0:
                    # Earth Sigil reaching 0 is destroyed even though immune to ability-destroy!
                    u.extra["_marked_destroy"] = True
                    u.extra["_force_destroy"] = True
        self._log("EARTH_RITE", f"{p.name}发动【土之秘术_{amount}】")
        self.resolve_deaths()
        self._dispatch_event(GameEvent.EARTH_RITE_USED, player_id=pid, amount=amount)
        self.resolve_deaths()
        return True

    def add_evidence(self, pid: int, amount: int, *, base_id: int) -> Optional[CardInstance]:
        """Official 证据+X stacking helper."""
        if amount <= 0:
            return None
        p = self.player(pid)
        existing = next((u for u in p.board if u.keywords & Keyword.EVIDENCE), None)
        if existing is not None:
            existing.stack_count += amount
            self._log("EVIDENCE", f"{p.name}的『{existing.name}』证据 +{amount}（当前 {existing.stack_count}）")
            return existing
        if len(p.board) >= MAX_BOARD:
            return None
        inst = self._make_instance(base_id, pid)
        inst.keywords |= (Keyword.EVIDENCE | Keyword.CANT_BE_TARGETED_BY_OPPONENT)
        inst.stack_count = amount
        self._place_on_board(pid, inst)
        return inst

    def consume_evidence(self, pid: int, amount: int) -> bool:
        p = self.player(pid)
        if p.total_evidence() < amount:
            return False
        rem = amount
        for u in list(p.board):
            if rem <= 0:
                break
            if u.keywords & Keyword.EVIDENCE:
                take = min(rem, u.stack_count)
                u.stack_count -= take
                rem -= take
                if u.stack_count <= 0:
                    u.extra["_marked_destroy"] = True
                    u.extra["_force_destroy"] = True
        self.resolve_deaths()
        return True

    def consume_necromancy(self, pid: int, amount: int) -> bool:
        """Official 唤灵_X: consumes X from Cemetery if Cemetery >= X."""
        p = self.player(pid)
        if len(p.cemetery) < amount:
            return False
        del p.cemetery[:amount]
        self._log("NECROMANCY", f"{p.name}消耗 {amount} 墓场发动【唤灵_{amount}】（剩余墓场 {len(p.cemetery)}）")
        return True

    def reanimate(self, pid: int, max_cost: int) -> Optional[CardInstance]:
        """Official 亡者召还_X: summons weighted-random highest-cost destroyed follower <= X with 亡者 trait."""
        p = self.player(pid)
        if len(p.board) >= MAX_BOARD:
            return None
        candidates: list[tuple[int, int]] = []
        for bid in p.destroyed_followers:
            cd = self.repo.maybe_get(bid)
            if cd and cd.card_type == CardType.FOLLOWER and cd.cost <= max_cost:
                candidates.append((cd.cost, bid))
        if not candidates:
            return None
        best_cost = max(c for c, _ in candidates)
        pool = [bid for c, bid in candidates if c == best_cost]
        chosen_bid = self.rng.choice(pool)
        inst = self._make_instance(chosen_bid, pid)
        inst.add_tribe(TRIBE_UNDEAD)
        self._place_on_board(pid, inst)
        self._log("REANIMATE", f"{p.name}发动【亡者召还_{max_cost}】，召唤了『{inst.name}』（获得【亡者】类型）")
        return inst

    # ---- Crests (纹章) & Faiths (信仰) ----

    def grant_crest(
        self,
        pid: int,
        base_id: int,
        *,
        art_base_id: Optional[int] = None,
        countdown: Optional[int] = None,
    ) -> Optional[CrestInstance]:
        p = self.player(pid)
        cd = self.repo.maybe_get(base_id)
        existing = next((c for c in p.crests if c.base_id == base_id or (cd and c.name == cd.name)), None)
        cnt = countdown if countdown is not None else (cd.chant_count if (cd and cd.chant_count > 0) else None)
        if existing is not None:
            self._log("CREST", f"{p.name}已拥有『{existing.name}』，无法重复放置同名纹章")
            return existing
        if len(p.crests) >= MAX_CRESTS:
            self._log("CREST", f"{p.name}纹章槽已满（上限 5），未能获得纹章")
            return None
        cid = self.state.next_instance_id
        self.state.next_instance_id += 1
        crest = CrestInstance(
            crest_id=cid,
            base_id=base_id,
            owner=pid,
            name=cd.name if cd else f"纹章 {base_id}",
            description=cd.skill_text if cd else "",
            art_base_id=art_base_id or base_id,
            countdown=cnt,
        )
        p.crests.append(crest)
        cd_tag = f"（倒数 {cnt}）" if cnt is not None else ""
        self._log("CREST", f"✦ {p.name}获得了『{crest.name}』{cd_tag}")
        return crest

    def grant_faith(
        self,
        pid: int,
        base_id: int,
        *,
        art_base_id: Optional[int] = None,
        initial_value: int = 0,
    ) -> Optional[FaithInstance]:
        """Official BYD Faith (信仰): placed in Leader Area, unique by name, tracks faith_value."""
        p = self.player(pid)
        cd = self.repo.maybe_get(base_id)
        existing = next((f for f in p.faiths if f.base_id == base_id or (cd and f.name == cd.name)), None)
        if existing is not None:
            return existing
        fid = self.state.next_instance_id
        self.state.next_instance_id += 1
        faith = FaithInstance(
            faith_id=fid,
            base_id=base_id,
            owner=pid,
            name=cd.name if cd else f"信仰 {base_id}",
            description=cd.skill_text if cd else "",
            art_base_id=art_base_id or base_id,
            faith_value=initial_value,
        )
        p.faiths.append(faith)
        self._log("FAITH", f"◈ {p.name}的主战者区域配置了『{faith.name}』（信仰值 {faith.faith_value}）")
        return faith

    def add_faith_value(self, pid: int, base_id: int, delta: int = 1) -> Optional[FaithInstance]:
        p = self.player(pid)
        ft = next((f for f in p.faiths if f.base_id == base_id), None)
        if ft is None:
            return None
        ft.faith_value = max(0, ft.faith_value + delta)
        self._log("FAITH", f"{p.name}的『{ft.name}』信仰值 {delta:+d}（当前 {ft.faith_value}）")
        return ft

    # ---- State Transfer Primitives (Copy / Transform / Bounce / Return / Banish) ----

    def copy_card(self, src: CardInstance, pid: int, *, to_zone: str = "board") -> Optional[CardInstance]:
        """Official Copy: inherits damage & buffs/effects; resets attacked & engaged state."""
        p = self.player(pid)
        dup = copy.deepcopy(src)
        dup.instance_id = self.state.next_instance_id
        self.state.next_instance_id += 1
        dup.owner = pid
        dup.attacks_made_this_turn = 0
        dup.engaged_this_turn = False
        dup.summoned_this_turn = True
        dup.extra.pop("_marked_destroy", None)
        dup.extra.pop("_force_destroy", None)

        if to_zone == "board":
            if not self._place_on_board(pid, dup):
                return None
            self._log("COPY", f"{p.name}复制召唤了『{dup.name}』({dup.atk}/{dup.life})")
            return dup
        if len(p.hand) >= MAX_HAND:
            p.cemetery.append(dup.base_id)
            self._log("BURN", f"{p.name}手牌已满，复制的『{dup.name}』送入墓场")
            return None
        p.hand.append(dup)
        self._log("COPY", f"{p.name}将『{dup.name}』的复制加入手牌")
        return dup

    def transform_card(self, target: CardInstance, new_base_id: int) -> None:
        """Official Transform: resets stats/effects/attacks; does NOT fire Leave Play or Last Words;
        preserves board index for Split Damage order."""
        old_name = target.name
        target.transform_into(self.repo.get(new_base_id))
        self._log("TRANSFORM", f"『{old_name}』变身为『{target.name}』")

    def bounce_card(self, unit: CardInstance) -> Optional[CardInstance]:
        """Official Return to Hand: fires Leave Play, does NOT inherit damage/buffs; overflow -> Cemetery."""
        p = self.player(unit.owner)
        if not any(u.instance_id == unit.instance_id for u in p.board):
            return None
        p.board = [u for u in p.board if u.instance_id != unit.instance_id]
        self._fire_leave_play(unit)
        fresh = self._make_instance(unit.base_id, unit.owner)
        if len(p.hand) >= MAX_HAND:
            p.cemetery.append(fresh.base_id)
            self._log("BURN", f"{p.name}手牌已满，返回的『{fresh.name}』送入墓场")
            return None
        p.hand.append(fresh)
        self._log("BOUNCE", f"『{unit.name}』返回了{p.name}的手牌")
        return fresh

    def return_to_deck(self, card: CardInstance, *, from_zone: str = "hand") -> bool:
        """Official Return to Deck: from hand INHERITS applied effects; from board resets & fires Leave Play."""
        p = self.player(card.owner)
        if from_zone == "hand":
            idx = next((i for i, h in enumerate(p.hand) if h.instance_id == card.instance_id), None)
            if idx is None:
                return False
            moved = p.hand.pop(idx)
            p.deck.append(moved)  # Inherits applied effects!
            self.rng.shuffle(p.deck)
            self._log("TO_DECK", f"手牌『{moved.name}』返回{p.name}的牌组（保留附加效果）")
            return True
        if not any(u.instance_id == card.instance_id for u in p.board):
            return False
        p.board = [u for u in p.board if u.instance_id != card.instance_id]
        self._fire_leave_play(card)
        fresh = self._make_instance(card.base_id, card.owner)
        p.deck.append(fresh)
        self.rng.shuffle(p.deck)
        self._log("TO_DECK", f"战场『{card.name}』返回{p.name}的牌组")
        return True

    def banish_card(self, unit: CardInstance, *, from_zone: str = "board", reason: str = "") -> bool:
        """Official Banish (消失): removes without Cemetery & without Last Words; fires Leave Play & Banish."""
        p = self.player(unit.owner)
        tag = f"（{reason}）" if reason else ""
        if from_zone == "board":
            if not any(u.instance_id == unit.instance_id for u in p.board):
                return False
            p.board = [u for u in p.board if u.instance_id != unit.instance_id]
            self._log("BANISH", f"『{unit.name}』消失了{tag}")
            self._fire_leave_play(unit)
            sc = get_script(unit.base_id)
            if sc.on_banish:
                sc.on_banish(self, unit.owner, unit)
            self._dispatch_event(GameEvent.UNIT_BANISHED, banished=unit, owner_pid=unit.owner, from_zone="board")
            return True
        elif from_zone == "hand":
            before = len(p.hand)
            p.hand = [h for h in p.hand if h.instance_id != unit.instance_id]
            if len(p.hand) == before:
                return False
        elif from_zone == "deck":
            before = len(p.deck)
            p.deck = [d for d in p.deck if d.instance_id != unit.instance_id]
            if len(p.deck) == before:
                return False
        self._log("BANISH", f"『{unit.name}』消失了{tag}")
        return True

    def _fire_leave_play(self, unit: CardInstance) -> None:
        sc = get_script(unit.base_id)
        if sc.on_leave_play:
            sc.on_leave_play(self, unit.owner, unit)
        self._dispatch_event(GameEvent.UNIT_LEAVE_PLAY, unit=unit, owner_pid=unit.owner)

    # ---- Heal, Leader Barrier, Damage, Destroy, Split Damage ----

    def grant_leader_barrier(self, pid: int) -> None:
        self.player(pid).leader_barrier = True
        self._log("BARRIER", f"{self.player(pid).name}主战者获得了【屏障】")

    def heal_leader(self, pid: int, amount: int) -> int:
        if amount <= 0 or self.state.phase == Phase.GAME_OVER:
            return 0
        p = self.player(pid)
        before = p.life
        p.life = min(p.max_life, p.life + amount)
        healed = p.life - before
        if healed > 0:
            self._log("HEAL", f"{p.name}主战者回复 {healed} 点生命（{before}→{p.life}）")
        # Official ruling: healing a leader at full HP (0 actual life restored) STILL fires heal listeners!
        self._dispatch_event(GameEvent.LEADER_HEALED, healed_pid=pid, amount=amount, healed=healed)
        self.resolve_deaths()
        return healed

    def heal_follower(self, unit: CardInstance, amount: int) -> int:
        if amount <= 0 or unit.card_type != CardType.FOLLOWER:
            return 0
        before = unit.life
        unit.life = min(unit.max_life, unit.life + amount)
        healed = unit.life - before
        if healed > 0:
            self._log("HEAL", f"『{unit.name}』回复 {healed} 点生命（{before}→{unit.life}）")
        return healed

    def damage_leader(self, pid: int, amount: int, *, source_unit: Optional[CardInstance] = None, reason: str = "") -> int:
        """Deal damage to leader using official damage resolution order & Leader Barrier."""
        if amount <= 0 or self.state.phase == Phase.GAME_OVER:
            return 0
        if source_unit is not None and (source_unit.keywords & Keyword.AMBUSH):
            source_unit.keywords &= ~Keyword.AMBUSH
        p = self.player(pid)
        final, barrier_used = compute_damage(
            amount,
            delta_mod=p.leader_damage_delta,
            set_value=p.leader_damage_cap,
            has_barrier=p.leader_barrier,
            immune=False,
        )
        if barrier_used:
            p.leader_barrier = False
            self._log("BARRIER", f"{p.name}主战者的【屏障】将 {amount} 点伤害降为 0")
            return 0
        if final <= 0:
            return 0
        before = p.life
        p.life = max(0, p.life - final)
        tag = f"（{reason}）" if reason else ""
        self._log("DMG_LEADER", f"{p.name}主战者受到 {final} 点伤害{tag}（{before}→{p.life}）")
        if p.life <= 0:
            self._finish_game(1 - pid, f"{p.name}主战者生命归零")
        return final

    def damage_follower(
        self,
        unit: CardInstance,
        amount: int,
        *,
        source_bane: bool = False,
        source_unit: Optional[CardInstance] = None,
        reason: str = "",
        resolve_now: bool = True,
    ) -> int:
        """Deal damage to a follower following all official BYD Tips rules."""
        if unit.card_type != CardType.FOLLOWER:
            return 0
        if amount <= 0 and not source_bane:
            return 0
        if source_unit is not None and amount > 0 and (source_unit.keywords & Keyword.AMBUSH):
            source_unit.keywords &= ~Keyword.AMBUSH

        immune = self.is_owner_turn_immune(unit)
        if immune:
            if amount > 0:
                self._log("IMMUNE", f"超进化『{unit.name}』在己方回合受到的伤害变为 0")
            if source_bane:
                self._log("IMMUNE", f"超进化『{unit.name}』在己方回合免疫【毁灭】破坏")
            return 0

        final, barrier_used = compute_damage(
            amount,
            delta_mod=unit.damage_taken_delta,
            set_value=unit.damage_taken_cap,
            has_barrier=bool(unit.keywords & Keyword.BARRIER),
            immune=False,
        )
        if barrier_used:
            unit.keywords &= ~Keyword.BARRIER
            self._log("BARRIER", f"『{unit.name}』的【屏障】将 {amount} 点伤害降为 0")
        elif final > 0:
            unit.life = max(0, unit.life - final)
            tag = f"（{reason}）" if reason else ""
            self._log("DMG", f"『{unit.name}』受到 {final} 点伤害{tag}（剩余生命 {unit.life}）")

        # Official BYD Bane rule: triggers in combat EVEN AT 0 ATK or when reduced to 0 (e.g. Barrier)!
        if source_bane and unit.life > 0 and not unit.extra.get("_marked_destroy"):
            if not (unit.keywords & Keyword.CANT_BE_DESTROYED_BY_EFFECTS):
                unit.extra["_marked_destroy"] = True
                self._log("BANE", f"【毁灭】触发，『{unit.name}』被破坏")

        if final > 0 and unit.life > 0 and not unit.extra.get("_marked_destroy"):
            self._dispatch_event(
                GameEvent.UNIT_DAMAGED_SURVIVED,
                unit=unit,
                damage=final,
                source_unit=source_unit,
            )

        if resolve_now:
            self.resolve_deaths()
        return final

    def destroy_card(self, unit: CardInstance, *, reason: str = "", resolve_now: bool = True) -> bool:
        if unit.card_type == CardType.FOLLOWER and self.is_owner_turn_immune(unit):
            self._log("IMMUNE", f"超进化『{unit.name}』在己方回合免疫能力破坏")
            return False
        if (unit.keywords & Keyword.CANT_BE_DESTROYED_BY_EFFECTS) and not unit.extra.get("_force_destroy"):
            self._log("IMMUNE", f"『{unit.name}』不会被能力破坏")
            return False
        unit.extra["_marked_destroy"] = True
        tag = f"（{reason}）" if reason else ""
        self._log("DESTROY", f"『{unit.name}』被破坏{tag}")
        if resolve_now:
            self.resolve_deaths()
        return True

    def split_damage(
        self,
        caster_pid: int,
        total_damage: int,
        *,
        include_leader: bool = True,
        reason: str = "",
    ) -> None:
        """Official BYD Split Damage: earliest-played follower first; remainder hits leader or last follower."""
        if total_damage <= 0:
            return
        opp = self.opponent(caster_pid)
        followers = opp.followers()
        rem = total_damage
        for idx, foe in enumerate(followers):
            if rem <= 0:
                break
            is_last = idx == len(followers) - 1
            alloc = rem if (is_last and not include_leader) else min(rem, foe.life)
            if alloc > 0:
                self.damage_follower(foe, alloc, reason=reason or "分配伤害", resolve_now=False)
                rem -= alloc
        if rem > 0 and include_leader:
            self.damage_leader(1 - caster_pid, rem, reason=reason or "分配伤害")
        self.resolve_deaths()

    def buff_unit(self, unit: CardInstance, atk: int, life: int, *, temporary_atk: bool = False) -> None:
        unit.atk = max(0, unit.atk + atk)
        if temporary_atk:
            unit.temp_atk_buff += atk
        unit.max_life = max(0, unit.max_life + life)
        unit.life = max(0, min(unit.max_life, unit.life + life))
        self._log("BUFF", f"『{unit.name}』获得 {atk:+d}/{life:+d}（当前 {unit.atk}/{unit.life}）")

    def resolve_deaths(self, *, blowback_source: Optional[CardInstance] = None) -> list[CardInstance]:
        """Simultaneous death cleanup -> Cemetery + Destroyed History -> Super-Evolve blowback -> Leave Play & Last Words."""
        dead_all: list[CardInstance] = []
        while True:
            batch: list[CardInstance] = []
            for pid in (self.state.active_player, 1 - self.state.active_player):
                p = self.player(pid)
                survivors: list[CardInstance] = []
                for unit in p.board:
                    is_dead = bool(unit.extra.get("_marked_destroy")) or (
                        unit.card_type == CardType.FOLLOWER and unit.life <= 0
                    )
                    if is_dead:
                        batch.append(unit)
                        p.cemetery.append(unit.base_id)
                        if unit.card_type == CardType.FOLLOWER:
                            p.destroyed_followers.append(unit.base_id)
                    else:
                        survivors.append(unit)
                p.board = survivors
            if not batch:
                break
            dead_all.extend(batch)

            if blowback_source is not None and blowback_source.super_evolved and self.state.active_player == blowback_source.owner:
                enemy_id = 1 - blowback_source.owner
                killed_enemies = [u for u in batch if u.owner == enemy_id and u.card_type == CardType.FOLLOWER]
                for _ in killed_enemies:
                    self.damage_leader(enemy_id, 1, reason="超进化击杀弹伤")
                blowback_source = None
            if self.state.phase == Phase.GAME_OVER:
                break

            for unit in batch:
                self._fire_leave_play(unit)
                sc = get_script(unit.base_id)
                if unit.extra.get("_is_crystallize"):
                    if sc.crystallize_on_last_words:
                        sc.crystallize_on_last_words(self, unit.owner, unit)
                else:
                    if sc.on_last_words:
                        sc.on_last_words(self, unit.owner, unit)
                self._run_attached_effects(unit, GameEvent.UNIT_DESTROYED, {"destroyed": unit, "owner_pid": unit.owner})
                if unit.extra_last_words_face_dmg > 0:
                    self.damage_leader(1 - unit.owner, unit.extra_last_words_face_dmg, reason=f"『{unit.name}』谢幕曲")
                self._dispatch_event(GameEvent.UNIT_DESTROYED, destroyed=unit, owner_pid=unit.owner)
            if self.state.phase == Phase.GAME_OVER:
                break
        return dead_all

    def _finish_game(self, winner: int, reason: str) -> None:
        if self.state.phase == Phase.GAME_OVER:
            return
        self.state.phase = Phase.GAME_OVER
        self.state.winner = winner
        self.state.win_reason = reason
        self._log("GAME_OVER", f"胜负已分：{self.player(winner).name} 获胜！（{reason}）")

    # ---- Invocation (瞬念召唤) ----

    def trigger_invocations(self, pid: int, timing: str) -> list[CardInstance]:
        """Official BYD Invocation:
          - At most 1 copy per base_id enters per trigger
          - Weighted probability by copy count in deck
          - Multiple distinct invokers enter in random order while field has space
        """
        p = self.player(pid)
        if len(p.board) >= MAX_BOARD:
            return []
        by_base: dict[int, list[CardInstance]] = {}
        for card in p.deck:
            sc = get_script(card.base_id)
            if sc.invocation_timing == timing and sc.invocation_cond and sc.invocation_cond(self, pid):
                by_base.setdefault(card.base_id, []).append(card)
        if not by_base:
            return []

        # Official random simultaneous order weighted by copies in deck
        order: list[int] = []
        pool = {bid: len(cards) for bid, cards in by_base.items()}
        while pool:
            bids = list(pool.keys())
            weights = [pool[b] for b in bids]
            picked = self.rng.choices(bids, weights=weights, k=1)[0]
            order.append(picked)
            del pool[picked]

        invoked: list[CardInstance] = []
        for bid in order:
            if len(p.board) >= MAX_BOARD:
                break
            card = by_base[bid][0]
            p.deck.remove(card)
            self._place_on_board(pid, card)
            invoked.append(card)
            self._log("INVOCATION", f"✦ {p.name}发动【瞬念召唤】，『{card.name}』从牌组进入战场！")
        return invoked

    # ---- Targeting Rules (Ward + Ambush/Intimidate priority, Aura, Untargetable, Lloyd Lure) ----

    def enemy_targetable_followers(self, caster_pid: int) -> list[CardInstance]:
        opp = self.opponent(caster_pid)
        valid = [
            u for u in opp.followers()
            if not (u.keywords & (Keyword.AMBUSH | Keyword.AURA | Keyword.CANT_BE_TARGETED_BY_OPPONENT))
        ]
        lures = [u for u in valid if u.keywords & Keyword.LURE_ONLY]
        return lures if lures else valid

    def enemy_attackable_targets(self, attacker_pid: int, attacker: CardInstance) -> list[int]:
        """Official BYD Ward priority: Ambush or Intimidate negates Ward on the same follower."""
        opp = self.opponent(attacker_pid)
        targets: list[int] = []
        attackable_followers = [
            u for u in opp.followers()
            if not (u.keywords & (Keyword.AMBUSH | Keyword.INTIMIDATE))
        ]
        # Only non-Ambush, non-Intimidate Ward followers enforce Ward!
        active_wards = [u for u in attackable_followers if u.keywords & Keyword.WARD]
        if active_wards:
            return [u.instance_id for u in active_wards] if attacker.can_attack_follower() else []
        if attacker.can_attack_follower():
            targets.extend(u.instance_id for u in attackable_followers)
        if attacker.can_attack_leader():
            targets.append(-1)
        return targets

    # ---- Turn Lifecycle ----

    def _start_turn(self, pid: int) -> None:
        self.state.active_player = pid
        p = self.player(pid)
        p.turn_count += 1
        p.max_pp = min(MAX_PP, p.turn_count)
        p.pp = p.max_pp
        p.evolved_this_turn = False
        p.bonus_pp_used_this_turn = False
        p.cards_played_this_turn = 0

        for u in p.board:
            u.summoned_this_turn = False
            u.attacks_made_this_turn = 0
            u.engaged_this_turn = False
        for h in p.hand:
            h.fused_this_turn = False

        self._log("TURN_START", f"── {p.name} 第 {p.turn_count} 回合开始（PP {p.pp}/{p.max_pp}）──")

        # Countdown amulets tick down
        for u in list(p.board):
            if u.card_type == CardType.AMULET_COUNTDOWN and u.countdown > 0:
                u.countdown -= 1
                self._log("COUNTDOWN", f"『{u.name}』倒数减少至 {u.countdown}")
                if u.countdown <= 0:
                    u.extra["_force_destroy"] = True
                    self.destroy_card(u, reason="倒数归零", resolve_now=False)
        self.resolve_deaths()

        # Countdown Crests tick down (Leader Area expiry does NOT add to Cemetery)
        expired_crests: list[CrestInstance] = []
        kept_crests: list[CrestInstance] = []
        for cr in p.crests:
            if cr.countdown is not None:
                cr.countdown -= 1
                if cr.countdown <= 0:
                    expired_crests.append(cr)
                else:
                    kept_crests.append(cr)
            else:
                kept_crests.append(cr)
        p.crests = kept_crests
        for cr in expired_crests:
            self._log("CREST", f"『{cr.name}』倒数归零触发消失")
            csc = get_crest_script(cr.base_id)
            if csc.on_expire:
                csc.on_expire(self, pid, cr)
        self.resolve_deaths()

        # Owner turn-start board, crest, and event triggers
        for u in list(p.board):
            if self.state.phase == Phase.GAME_OVER:
                return
            if p.find_board(u.instance_id) is None:
                continue
            sc = get_script(u.base_id)
            if sc.on_owner_turn_start:
                sc.on_owner_turn_start(self, pid, u)
                self.resolve_deaths()
        for cr in list(p.crests):
            if self.state.phase == Phase.GAME_OVER:
                return
            csc = get_crest_script(cr.base_id)
            if csc.on_owner_turn_start:
                csc.on_owner_turn_start(self, pid, cr)
                self.resolve_deaths()
        if self.state.phase != Phase.GAME_OVER:
            self._dispatch_event(GameEvent.TURN_START, turn_pid=pid)
            self.resolve_deaths()

        # Turn-start Invocations
        if self.state.phase != Phase.GAME_OVER:
            self.trigger_invocations(pid, "turn_start")

        # Turn draw
        if self.state.phase != Phase.GAME_OVER:
            self.draw_card(pid, 1)

    def _end_turn(self, pid: int) -> None:
        p = self.player(pid)
        opp = self.opponent(pid)
        for u in list(p.board):
            if self.state.phase == Phase.GAME_OVER:
                return
            if p.find_board(u.instance_id) is None:
                continue
            sc = get_script(u.base_id)
            if sc.on_owner_turn_end:
                sc.on_owner_turn_end(self, pid, u)
                self.resolve_deaths()
                if self.state.phase == Phase.GAME_OVER:
                    return
            if u.temp_atk_buff and p.find_board(u.instance_id) is not None:
                u.atk = max(0, u.atk - u.temp_atk_buff)
                u.temp_atk_buff = 0
        for cr in list(p.crests):
            if self.state.phase == Phase.GAME_OVER:
                return
            csc = get_crest_script(cr.base_id)
            if csc.on_owner_turn_end:
                csc.on_owner_turn_end(self, pid, cr)
                self.resolve_deaths()
                if self.state.phase == Phase.GAME_OVER:
                    return
        for u in list(opp.board):
            if self.state.phase == Phase.GAME_OVER:
                return
            if opp.find_board(u.instance_id) is None:
                continue
            sc_opp = get_script(u.base_id)
            if sc_opp.on_opp_turn_end:
                sc_opp.on_opp_turn_end(self, u.owner, u)
            if u.destroy_at_opp_turn_end and opp.find_board(u.instance_id) is not None:
                self.destroy_card(u, reason="对手回合结束自毁", resolve_now=False)
        self.resolve_deaths()

        if self.state.phase != Phase.GAME_OVER:
            self._dispatch_event(GameEvent.TURN_END, turn_pid=pid)
            self.resolve_deaths()

        # Clear temporary stun / attack locks and end-of-turn hand cost deltas
        for u in p.board:
            if u.stun_turns > 0:
                u.stun_turns -= 1
            if u.temp_cant_attack_until_opp_end:
                u.temp_cant_attack_until_opp_end = False
        for h in p.hand:
            if h.temp_cost_delta != 0:
                h.cost = max(0, h.cost - h.temp_cost_delta)
                h.temp_cost_delta = 0

        if self.state.phase != Phase.GAME_OVER:
            self.trigger_invocations(pid, "turn_end")
        if self.state.phase != Phase.GAME_OVER:
            self._start_turn(1 - pid)

    # ---- Play-Mode Resolution & Target Options ----

    def _resolve_play_mode(self, pid: int, card: CardInstance) -> dict[str, Any]:
        """Determine how `card` would currently be played at player's current PP."""
        p = self.player(pid)
        sc = get_script(card.base_id)
        eff_cost = self.effective_card_cost(pid, card)
        # 1. Check Accelerate / Crystallize when PP < effective cost
        if p.pp < eff_cost:
            best_alt: Optional[dict[str, Any]] = None
            for ac_cost, ac_tgt in sc.accelerate_options:
                if ac_cost <= p.pp and (best_alt is None or ac_cost > best_alt["cost"]):
                    best_alt = {"kind": "ACCELERATE", "cost": ac_cost, "target": ac_tgt, "countdown": 0}
            for cr_cost, cr_cd, cr_tgt in sc.crystallize_options:
                if cr_cost <= p.pp and (best_alt is None or cr_cost > best_alt["cost"]):
                    best_alt = {"kind": "CRYSTALLIZE", "cost": cr_cost, "target": cr_tgt, "countdown": cr_cd}
            if best_alt is not None:
                return best_alt
            return {"kind": "UNPLAYABLE", "cost": eff_cost, "target": sc.play_target, "enhance_tier": 0}

        # 2. Check Multi-tier Enhance (highest affordable tier)
        enh_tier = 0
        pay = eff_cost
        for ec in sc.all_enhance_costs():
            if ec >= eff_cost and p.pp >= ec:
                enh_tier = ec
                pay = ec
        return {
            "kind": "ENHANCE" if enh_tier > 0 else "NORMAL",
            "cost": pay,
            "target": sc.play_target,
            "enhance_tier": enh_tier,
        }

    def _board_targets_for_spec(
        self,
        pid: int,
        spec: TargetSpec,
        *,
        source_unit: Optional[CardInstance] = None,
    ) -> list[int]:
        def _matches(u: CardInstance) -> bool:
            if spec.exclude_self and source_unit is not None and u.instance_id == source_unit.instance_id:
                return False
            type_ok = False
            for ct in spec.card_types:
                if ct == CardType.AMULET and u.card_type.is_amulet:
                    type_ok = True
                    break
                if u.card_type == ct:
                    type_ok = True
                    break
            if not type_ok:
                return False
            if spec.max_atk is not None and (u.card_type != CardType.FOLLOWER or u.atk > spec.max_atk):
                return False
            if spec.min_atk is not None and (u.card_type != CardType.FOLLOWER or u.atk < spec.min_atk):
                return False
            if spec.max_cost is not None and u.cost > spec.max_cost:
                return False
            if spec.tribe_id is not None and not u.has_tribe(spec.tribe_id):
                return False
            if spec.require_unevolved and (u.evolved or u.super_evolved):
                return False
            if spec.custom_filter is not None and not spec.custom_filter(self, pid, u):
                return False
            return True

        ids: list[int] = []
        leader_blocked = False
        if spec.side in ("enemy", "any"):
            opp = self.opponent(pid)
            unprotected = [
                u for u in opp.board
                if not (u.keywords & (Keyword.AMBUSH | Keyword.AURA | Keyword.CANT_BE_TARGETED_BY_OPPONENT))
            ]
            lures = (
                [u for u in unprotected if (u.keywords & Keyword.LURE_ONLY)]
                if (CardType.FOLLOWER in spec.card_types or spec.include_leader)
                else []
            )
            if lures:
                pool = lures
                leader_blocked = True
            else:
                pool = unprotected
            ids.extend(u.instance_id for u in pool if _matches(u))

        if spec.side in ("ally", "any"):
            p = self.player(pid)
            ids.extend(u.instance_id for u in p.board if _matches(u))

        if spec.include_leader and spec.side in ("enemy", "any") and not leader_blocked:
            ids.append(-1)
        return ids

    def _hand_targets_for_spec(
        self,
        pid: int,
        spec: TargetSpec,
        *,
        exclude_hand_index: Optional[int] = None,
    ) -> list[int]:
        p = self.player(pid)
        out: list[int] = []
        for idx, h in enumerate(p.hand):
            if exclude_hand_index is not None and idx == exclude_hand_index:
                continue
            type_ok = False
            for ct in spec.card_types:
                if ct == CardType.AMULET and h.card_type.is_amulet:
                    type_ok = True
                    break
                if h.card_type == ct:
                    type_ok = True
                    break
            if not type_ok:
                continue
            if spec.max_atk is not None and (h.card_type != CardType.FOLLOWER or h.atk > spec.max_atk):
                continue
            if spec.min_atk is not None and (h.card_type != CardType.FOLLOWER or h.atk < spec.min_atk):
                continue
            if spec.max_cost is not None and self.effective_card_cost(pid, h) > spec.max_cost:
                continue
            if spec.tribe_id is not None and not h.has_tribe(spec.tribe_id):
                continue
            if spec.require_unevolved and (h.evolved or h.super_evolved):
                continue
            if spec.custom_filter is not None and not spec.custom_filter(self, pid, h):
                continue
            out.append(idx)
        return out

    def resolve_target_options(
        self,
        pid: int,
        raw_spec: str | TargetSpec | None,
        *,
        context: str = "play",
        is_spell_play: bool = False,
        source_unit: Optional[CardInstance] = None,
        exclude_hand_index: Optional[int] = None,
    ) -> dict[str, Any]:
        spec = normalize_target_spec(raw_spec, context=context)
        if spec.zone == "none":
            return {"zone": "none", "count": 1, "strict": False, "board_ids": [], "hand_indices": []}
        strict = spec.mandatory if spec.mandatory is not None else is_spell_play
        if spec.zone == "hand":
            hand_indices = self._hand_targets_for_spec(pid, spec, exclude_hand_index=exclude_hand_index)
            return {"zone": "hand", "count": spec.count, "strict": strict, "board_ids": [], "hand_indices": hand_indices}
        board_ids = self._board_targets_for_spec(pid, spec, source_unit=source_unit)
        return {"zone": "board", "count": spec.count, "strict": strict, "board_ids": board_ids, "hand_indices": []}

    def _emit_target_actions(
        self,
        actions: list[Action],
        opts: dict[str, Any],
        *,
        action_type: ActionType,
        pid: int,
        hand_index: Optional[int] = None,
        source_id: Optional[int] = None,
        mode_index: Optional[int] = None,
    ) -> None:
        zone = opts["zone"]
        if zone == "none":
            actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, mode_index=mode_index))
            return
        if zone == "hand":
            hids = opts["hand_indices"]
            if hids:
                for hi_t in hids:
                    actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, hand_target_index=hi_t, mode_index=mode_index))
            elif not opts["strict"]:
                actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, hand_target_index=None, mode_index=mode_index))
            return
        bids = opts["board_ids"]
        if opts["count"] == 2:
            if len(bids) >= 2:
                for i in range(len(bids)):
                    for j in range(i + 1, len(bids)):
                        actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, target_id=bids[i], target_id_2=bids[j], mode_index=mode_index))
            elif len(bids) == 1:
                actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, target_id=bids[0], mode_index=mode_index))
            elif not opts["strict"]:
                actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, mode_index=mode_index))
            return
        if bids:
            for tid in bids:
                actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, target_id=tid, mode_index=mode_index))
        elif not opts["strict"]:
            actions.append(Action(action_type, player=pid, hand_index=hand_index, source_id=source_id, target_id=None, mode_index=mode_index))

    def _validate_target_selection(self, opts: dict[str, Any], action: Action) -> None:
        zone = opts["zone"]
        if zone == "none":
            return
        if zone == "hand":
            valid = set(opts["hand_indices"])
            if action.hand_target_index is not None:
                if action.hand_target_index not in valid:
                    raise ValueError("无效的手牌目标")
            else:
                if opts["strict"]:
                    raise ValueError("该卡牌必须指定手牌目标")
                if valid:
                    raise ValueError("存在可选手牌目标时必须指定目标")
            return
        valid = set(opts["board_ids"])
        if opts["count"] == 2:
            if len(valid) >= 2:
                if action.target_id not in valid or action.target_id_2 not in valid or action.target_id == action.target_id_2:
                    raise ValueError("必须指定 2 个不同的有效目标")
            elif len(valid) == 1:
                if action.target_id not in valid or action.target_id_2 is not None:
                    raise ValueError("仅有 1 个可选目标时必须选择该目标")
            else:
                if opts["strict"]:
                    raise ValueError("场上无可选目标")
                if action.target_id is not None or action.target_id_2 is not None:
                    raise ValueError("场上无可选目标")
            return
        if action.target_id is not None:
            if action.target_id not in valid:
                if action.target_id == -1 and any((u.keywords & Keyword.LURE_ONLY) for u in self.enemy_targetable_followers(action.player)):
                    raise ValueError("敌方存在强制吸引目标（如洛伊德），无法选择敌方主战者")
                raise ValueError("无效的目标")
        else:
            if opts["strict"]:
                raise ValueError("必须指定有效目标")
            if valid:
                raise ValueError("存在可选目标时必须指定目标")

    # ---- Legal Actions ----

    def legal_actions(self) -> list[Action]:
        if self.state.phase == Phase.GAME_OVER:
            return []
        if self.state.phase == Phase.MULLIGAN:
            return [Action(ActionType.MULLIGAN, player=self.state.mulligan_player, indices=())]

        pid = self.state.active_player
        p = self.player(pid)
        actions: list[Action] = []

        # 1. Bonus PP
        if p.can_use_bonus_pp():
            actions.append(Action(ActionType.USE_BONUS_PP, player=pid))

        # 2. Play cards from hand (Normal / Enhance / Accelerate / Crystallize)
        for hi, card in enumerate(p.hand):
            if card.cant_play:
                continue
            sc = get_script(card.base_id)
            if sc.can_play_fn and not sc.can_play_fn(self, pid, card):
                continue
            pm = self._resolve_play_mode(pid, card)
            if pm["kind"] == "UNPLAYABLE":
                continue
            is_spell_play = (pm["kind"] == "ACCELERATE") or (card.card_type == CardType.SPELL)
            if not is_spell_play and len(p.board) >= MAX_BOARD:
                # Exception: Earth Sigil / Evidence merges with existing stack even on full 5-card board!
                merges_existing = (
                    ((card.keywords & Keyword.EARTH_SIGIL) and p.total_earth_sigils() > 0)
                    or ((card.keywords & Keyword.EVIDENCE) and p.total_evidence() > 0)
                )
                if not merges_existing:
                    continue

            modes = list(range(len(sc.modes))) if (sc.modes and pm["kind"] in ("NORMAL", "ENHANCE")) else [None]
            opts = self.resolve_target_options(
                pid,
                pm["target"],
                context="play",
                is_spell_play=is_spell_play,
                exclude_hand_index=hi,
            )
            for m_idx in modes:
                self._emit_target_actions(
                    actions,
                    opts,
                    action_type=ActionType.PLAY_CARD,
                    pid=pid,
                    hand_index=hi,
                    mode_index=m_idx,
                )

        # 3. Engage (启动) on amulets
        for u in p.amulets():
            if u.engaged_this_turn:
                continue
            sc = get_script(u.base_id)
            is_cryst_amu = bool(u.extra.get("_is_crystallize"))
            eng_fn = sc.crystallize_on_engage if is_cryst_amu else sc.on_engage
            eng_cost = sc.crystallize_engage_cost if is_cryst_amu else sc.engage_cost
            eng_tgt = sc.crystallize_engage_target if is_cryst_amu else sc.engage_target
            if eng_fn is None:
                continue
            if p.pp < eng_cost:
                continue
            if not is_cryst_amu and sc.can_engage_fn and not sc.can_engage_fn(self, pid, u):
                continue
            opts = self.resolve_target_options(pid, eng_tgt, context="engage", source_unit=u)
            self._emit_target_actions(actions, opts, action_type=ActionType.ENGAGE, pid=pid, source_id=u.instance_id)

        # 4. Attacks
        for u in p.followers():
            for tid in self.enemy_attackable_targets(pid, u):
                actions.append(Action(ActionType.ATTACK, player=pid, source_id=u.instance_id, target_id=tid))

        # 5. Evolve & Super-Evolve
        for evo_type, allowed in (
            (ActionType.EVOLVE, p.can_evolve_now()),
            (ActionType.SUPER_EVOLVE, p.can_super_evolve_now()),
        ):
            if not allowed:
                continue
            for u in p.followers():
                if u.evolved or u.super_evolved:
                    continue
                sc = get_script(u.base_id)
                raw_t = (
                    sc.super_evolve_target
                    if (evo_type == ActionType.SUPER_EVOLVE and serialize_target_spec(sc.super_evolve_target) != "none")
                    else sc.evolve_target
                )
                opts = self.resolve_target_options(pid, raw_t, context="evolve", source_unit=u)
                self._emit_target_actions(actions, opts, action_type=evo_type, pid=pid, source_id=u.instance_id)

        # 6. End Turn
        actions.append(Action(ActionType.END_TURN, player=pid))
        return actions

    def fusible_options(self, pid: int) -> list[dict[str, Any]]:
        if self.state.phase != Phase.MAIN or pid != self.state.active_player:
            return []
        p = self.player(pid)
        out: list[dict[str, Any]] = []
        for hi, host in enumerate(p.hand):
            if host.fused_this_turn:
                continue
            sc = get_script(host.base_id)
            if not sc.fusion_validator:
                continue
            mat_indices = [
                mi for mi, m in enumerate(p.hand)
                if mi != hi and sc.fusion_validator(self, pid, host, [m])
            ]
            if mat_indices:
                out.append({
                    "host_index": hi,
                    "host_base_id": host.base_id,
                    "host_name": host.name,
                    "valid_material_indices": mat_indices,
                    "multi_select": host.base_id in (90072110, 90072120, 90073110),
                })
        return out

    # ---- Step Execution ----

    def step(self, action: Action) -> None:
        if self.state.phase == Phase.GAME_OVER:
            raise ValueError("Game is already over")

        self.state.step_count += 1
        if action.action_type == ActionType.MULLIGAN:
            self._do_mulligan(action)
            return

        if self.state.phase != Phase.MAIN:
            raise ValueError("Not in MAIN phase")
        if action.player != self.state.active_player:
            raise ValueError(f"Not player {action.player}'s turn (active={self.state.active_player})")

        if action.action_type == ActionType.USE_BONUS_PP:
            self._do_bonus_pp(action.player)
        elif action.action_type == ActionType.PLAY_CARD:
            self._do_play_card(action)
        elif action.action_type == ActionType.ENGAGE:
            self._do_engage(action)
        elif action.action_type == ActionType.ATTACK:
            self._do_attack(action)
        elif action.action_type in (ActionType.EVOLVE, ActionType.SUPER_EVOLVE):
            self._do_evolve(action)
        elif action.action_type == ActionType.FUSE:
            self._do_fuse(action)
        elif action.action_type == ActionType.END_TURN:
            self._end_turn(action.player)
        else:
            raise ValueError(f"Unsupported action: {action.action_type}")

    def _do_mulligan(self, action: Action) -> None:
        if self.state.phase != Phase.MULLIGAN:
            raise ValueError("Not in MULLIGAN phase")
        pid = action.player
        if pid != self.state.mulligan_player:
            raise ValueError(f"Waiting for player {self.state.mulligan_player} to mulligan")
        p = self.player(pid)
        swap_idxs = sorted(set(action.indices), reverse=True)
        returned: list[CardInstance] = []
        for idx in swap_idxs:
            if not (0 <= idx < len(p.hand)):
                raise ValueError(f"Invalid mulligan index {idx}")
            returned.append(p.hand.pop(idx))
        for _ in range(len(returned)):
            if p.deck:
                p.hand.append(p.deck.pop(0))
        p.deck.extend(returned)
        self.rng.shuffle(p.deck)
        p.mulligan_done = True
        self._log("MULLIGAN", f"{p.name}换牌完成（替换了 {len(returned)} 张）")

        if self.state.mulligan_player == 0:
            self.state.mulligan_player = 1
        else:
            self.state.phase = Phase.MAIN
            self._start_turn(0)

    def _do_bonus_pp(self, pid: int) -> None:
        p = self.player(pid)
        if not p.can_use_bonus_pp():
            raise ValueError("Bonus PP not available")
        if p.bonus_pp_early_available:
            p.bonus_pp_early_available = False
        else:
            p.bonus_pp_late_available = False
        p.bonus_pp_used_this_turn = True
        p.pp = min(MAX_PP, p.pp + 1)
        self._log("BONUS_PP", f"{p.name}使用额外 PP（当前 PP {p.pp}/{p.max_pp}）")

    def _trigger_spellboost_hand(self, pid: int) -> None:
        """Official BYD Spellboost: playing any Spell spellboosts every card in hand once."""
        p = self.player(pid)
        for h in p.hand:
            h.spellboost_count += 1
            sc = get_script(h.base_id)
            if sc.on_spellboost:
                sc.on_spellboost(self, pid, h)

    def _emit_event(self, kind: str, **fields: Any) -> None:
        ev = {"id": self.state.next_event_id, "type": kind, **fields}
        self.state.next_event_id += 1
        self.state.events.append(ev)
        if len(self.state.events) > 40:
            del self.state.events[:-40]

    def _do_play_card(self, action: Action) -> None:
        self.last_action = action
        pid = action.player
        p = self.player(pid)
        if action.hand_index is None or not (0 <= action.hand_index < len(p.hand)):
            raise ValueError("Invalid hand_index")
        card = p.hand[action.hand_index]
        if card.cant_play:
            raise ValueError(f"『{card.name}』无法直接使用")

        sc = get_script(card.base_id)
        if sc.can_play_fn and not sc.can_play_fn(self, pid, card):
            raise ValueError(f"『{card.name}』当前不满足使用条件")

        pm = self._resolve_play_mode(pid, card)
        if pm["kind"] == "UNPLAYABLE":
            raise ValueError(f"PP 不足（需要 {pm['cost']}，当前 {p.pp}）")

        pay_cost = pm["cost"]
        is_accel = pm["kind"] == "ACCELERATE"
        is_cryst = pm["kind"] == "CRYSTALLIZE"
        is_spell_play = is_accel or (card.card_type == CardType.SPELL)

        if not is_spell_play and len(p.board) >= MAX_BOARD:
            merges_existing = (
                ((card.keywords & Keyword.EARTH_SIGIL) and p.total_earth_sigils() > 0)
                or ((card.keywords & Keyword.EVIDENCE) and p.total_evidence() > 0)
            )
            if not merges_existing:
                raise ValueError("战场已满（上限 5 张）")

        if sc.modes and not (is_accel or is_cryst):
            if action.mode_index is None or not (0 <= action.mode_index < len(sc.modes)):
                raise ValueError("需要选择模式（Mode）")

        opts = self.resolve_target_options(
            pid,
            pm["target"],
            context="play",
            is_spell_play=is_spell_play,
            exclude_hand_index=action.hand_index,
        )
        self._validate_target_selection(opts, action)

        p.pp -= pay_cost
        p.cards_played_this_turn += 1  # Official Combo counts the card being played!
        p.hand.pop(action.hand_index)

        # Faith triggers for Mode / Enhance
        if sc.modes and action.mode_index is not None and not (is_accel or is_cryst):
            for ft in list(p.faiths):
                fsc = get_faith_script(ft.base_id)
                if fsc.on_mode_chosen:
                    fsc.on_mode_chosen(self, pid, ft)
        enhanced = pm["kind"] == "ENHANCE"
        self.last_enhance_tier = pm.get("enhance_tier", 0)
        if enhanced:
            for ft in list(p.faiths):
                fsc = get_faith_script(ft.base_id)
                if fsc.on_enhance_play:
                    fsc.on_enhance_play(self, pid, ft, card)

        if is_accel:
            self._emit_event(
                "PLAY_CARD",
                player=pid,
                base_id=card.base_id,
                card_name=card.name,
                card_type="SPELL",
                cost=pay_cost,
                instance_id=card.instance_id,
                target_id=action.target_id,
                play_mode="ACCELERATE",
            )
            self._log("PLAY", f"{p.name}【激奏 {pay_cost}】打出了『{card.name}』")
            p.cemetery.append(card.base_id)
            self._trigger_spellboost_hand(pid)
            self._dispatch_event(
                GameEvent.CARD_PLAYED,
                card=card,
                caster_pid=pid,
                paid_cost=pay_cost,
                play_mode="ACCELERATE",
                is_spell_play=True,
            )
            if sc.on_accelerate and self.state.phase != Phase.GAME_OVER:
                sc.on_accelerate(self, pid, card, action.target_id, pay_cost)
            self.resolve_deaths()
            return

        if is_cryst:
            card.card_type = CardType.AMULET_COUNTDOWN
            card.countdown = pm["countdown"]
            card.extra["_is_crystallize"] = True
            self._emit_event(
                "PLAY_CARD",
                player=pid,
                base_id=card.base_id,
                card_name=card.name,
                card_type="AMULET",
                cost=pay_cost,
                instance_id=card.instance_id,
                target_id=action.target_id,
                play_mode="CRYSTALLIZE",
            )
            self._log("PLAY", f"{p.name}【结晶 {pay_cost}】打出了『{card.name}』（吟唱 {card.countdown}）")
            self._place_on_board(pid, card, defer_enter_triggers=True)
            self._dispatch_event(
                GameEvent.CARD_PLAYED,
                card=card,
                caster_pid=pid,
                paid_cost=pay_cost,
                play_mode="CRYSTALLIZE",
                is_spell_play=False,
            )
            if sc.on_crystallize and self.state.phase != Phase.GAME_OVER:
                sc.on_crystallize(self, pid, card, action.target_id, pay_cost)
            self.resolve_deaths()
            if self.state.phase != Phase.GAME_OVER and p.find_board(card.instance_id) is not None:
                self._fire_enter_triggers(pid, card)
                self.resolve_deaths()
            return

        enh_tag = f"【爆能强化 {pay_cost}】" if enhanced else ""
        mode_tag = f"［模式：{sc.modes[action.mode_index]}］" if (sc.modes and action.mode_index is not None) else ""
        self._emit_event(
            "PLAY_CARD",
            player=pid,
            base_id=card.base_id,
            card_name=card.name,
            card_type=card.card_type.value,
            cost=pay_cost,
            instance_id=card.instance_id,
            target_id=action.target_id,
            play_mode="ENHANCE" if enhanced else "NORMAL",
        )
        self._log("PLAY", f"{p.name}打出了『{card.name}』{enh_tag}{mode_tag}（消耗 {pay_cost} PP）")

        if card.card_type == CardType.SPELL:
            p.cemetery.append(card.base_id)
            self._trigger_spellboost_hand(pid)
            self._dispatch_event(
                GameEvent.CARD_PLAYED,
                card=card,
                caster_pid=pid,
                paid_cost=pay_cost,
                play_mode=pm["kind"],
                is_spell_play=True,
            )
            if sc.on_play and self.state.phase != Phase.GAME_OVER:
                sc.on_play(self, pid, card, action.target_id, action.mode_index, enhanced)
            self.resolve_deaths()
        else:
            # Official ordering: enter zone -> CARD_PLAYED & Fanfare (e.g. banish Yurius) -> deaths -> UNIT_ENTER
            self._place_on_board(pid, card, defer_enter_triggers=True)
            self._dispatch_event(
                GameEvent.CARD_PLAYED,
                card=card,
                caster_pid=pid,
                paid_cost=pay_cost,
                play_mode=pm["kind"],
                is_spell_play=False,
            )
            if sc.on_play and self.state.phase != Phase.GAME_OVER:
                sc.on_play(self, pid, card, action.target_id, action.mode_index, enhanced)
            self.resolve_deaths()
            if self.state.phase != Phase.GAME_OVER and p.find_board(card.instance_id) is not None:
                self._fire_enter_triggers(pid, card)
                self.resolve_deaths()

    def _do_engage(self, action: Action) -> None:
        """Official BYD Engage (启动): once per turn per amulet, optional PP cost & target."""
        self.last_action = action
        pid = action.player
        p = self.player(pid)
        amulet = p.find_board(action.source_id or -999)
        if amulet is None or not amulet.card_type.is_amulet:
            raise ValueError("无效的启动护符")
        if amulet.engaged_this_turn:
            raise ValueError("该护符本回合已启动过")
        sc = get_script(amulet.base_id)
        is_cryst_amu = bool(amulet.extra.get("_is_crystallize"))
        eng_fn = sc.crystallize_on_engage if is_cryst_amu else sc.on_engage
        eng_cost = sc.crystallize_engage_cost if is_cryst_amu else sc.engage_cost
        eng_tgt = sc.crystallize_engage_target if is_cryst_amu else sc.engage_target
        if eng_fn is None:
            raise ValueError(f"『{amulet.name}』没有【启动】能力")
        if p.pp < eng_cost:
            raise ValueError(f"启动需要 {eng_cost} PP（当前 {p.pp}）")
        if not is_cryst_amu and sc.can_engage_fn and not sc.can_engage_fn(self, pid, amulet):
            raise ValueError(f"『{amulet.name}』不满足启动条件")

        opts = self.resolve_target_options(pid, eng_tgt, context="engage", source_unit=amulet)
        self._validate_target_selection(opts, action)

        p.pp -= eng_cost
        amulet.engaged_this_turn = True
        cost_tag = f"（消耗 {eng_cost} PP）" if eng_cost > 0 else ""
        self._emit_event(
            "ENGAGE",
            player=pid,
            source_id=amulet.instance_id,
            base_id=amulet.base_id,
            card_name=amulet.name,
            target_id=action.target_id,
        )
        self._log("ENGAGE", f"✦ {p.name}【启动】了『{amulet.name}』{cost_tag}")
        eng_fn(self, pid, amulet, action.target_id)
        self._dispatch_event(GameEvent.AMULET_ENGAGED, amulet=amulet, owner_pid=pid)
        self.resolve_deaths()

    def _do_attack(self, action: Action) -> None:
        pid = action.player
        p = self.player(pid)
        opp = self.opponent(pid)
        attacker = p.find_board(action.source_id or -999)
        if attacker is None or attacker.card_type != CardType.FOLLOWER:
            raise ValueError("无效的攻击者")
        legal_targets = self.enemy_attackable_targets(pid, attacker)
        if action.target_id not in legal_targets:
            raise ValueError(f"无效的攻击目标 {action.target_id}（合法：{legal_targets}）")

        attacker.attacks_made_this_turn += 1
        if attacker.keywords & Keyword.AMBUSH:
            attacker.keywords &= ~Keyword.AMBUSH
        self._emit_event(
            "ATTACK",
            player=pid,
            source_id=attacker.instance_id,
            base_id=attacker.base_id,
            card_name=attacker.name,
            target_id=action.target_id,
            super_evolved=bool(attacker.super_evolved),
        )

        # Attacking Enemy Leader
        if action.target_id == -1:
            self._log("ATTACK", f"{p.name}的『{attacker.name}』({attacker.atk}/{attacker.life}) 攻击对手主战者")
            atk_sc = get_script(attacker.base_id)
            if atk_sc.on_strike:
                atk_sc.on_strike(self, pid, attacker, None)
                self.resolve_deaths()
            if self.state.phase == Phase.GAME_OVER or p.find_board(attacker.instance_id) is None:
                return
            dealt = self.damage_leader(1 - pid, attacker.atk, source_unit=attacker, reason=f"『{attacker.name}』攻击")
            if dealt > 0 and (attacker.keywords & Keyword.DRAIN):
                self.heal_leader(pid, dealt)
            return

        # Attacking Enemy Follower
        defender = opp.find_board(action.target_id)
        if defender is None:
            raise ValueError("目标随从不存在")
        self._log("ATTACK", f"『{attacker.name}』({attacker.atk}/{attacker.life}) 攻击『{defender.name}』({defender.atk}/{defender.life})")

        # Official BYD Pre-Combat triggers: Strike (攻击时) and Clash (交战时) fire BEFORE combat damage!
        atk_sc = get_script(attacker.base_id)
        def_sc = get_script(defender.base_id)
        if atk_sc.on_strike:
            atk_sc.on_strike(self, pid, attacker, defender)
        if atk_sc.on_clash:
            atk_sc.on_clash(self, pid, attacker, defender)
        if def_sc.on_clash:
            def_sc.on_clash(self, 1 - pid, defender, attacker)
        # If Strike/Clash destroyed defender, Super-Evolve blowback STILL triggers (official BYD rule!)
        self.resolve_deaths(blowback_source=attacker)

        if self.state.phase == Phase.GAME_OVER:
            return
        if p.find_board(attacker.instance_id) is None or opp.find_board(defender.instance_id) is None:
            return

        atk_dmg = attacker.atk
        def_dmg = defender.atk
        atk_bane = bool(attacker.keywords & Keyword.BANE)
        def_bane = bool(defender.keywords & Keyword.BANE)

        dealt_to_def = self.damage_follower(defender, atk_dmg, source_bane=atk_bane, reason="战斗", resolve_now=False)
        self.damage_follower(attacker, def_dmg, source_bane=def_bane, reason="反击", resolve_now=False)
        if dealt_to_def > 0 and (attacker.keywords & Keyword.DRAIN):
            self.heal_leader(pid, dealt_to_def)
        self.resolve_deaths(blowback_source=attacker)

    def _on_allied_evolved(self, pid: int, unit: CardInstance) -> None:
        """Update evolve_count, SBA gauges in hand, Faith triggers, event listeners, and Invocations."""
        p = self.player(pid)
        p.evolve_count += 1
        for h in p.hand:
            h.evo_while_in_hand += 1
        for ft in list(p.faiths):
            fsc = get_faith_script(ft.base_id)
            if fsc.on_ally_evolve:
                fsc.on_ally_evolve(self, pid, ft, unit)
        self._dispatch_event(
            GameEvent.ALLY_EVOLVED,
            unit=unit,
            owner_pid=pid,
            is_super=bool(unit.super_evolved),
        )
        self.trigger_invocations(pid, "on_ally_evolve")

    def evolve_by_effect(self, unit: CardInstance, *, super_evolve: bool = False) -> None:
        """Evolve a follower via card effect (does not spend EP/SEP or use the once-per-turn EP lock)."""
        if unit.evolved or unit.super_evolved or unit.card_type != CardType.FOLLOWER:
            return
        pid = unit.owner
        if super_evolve:
            unit.super_evolved = True
            unit.evolved = True
            unit.atk += 3
            unit.life += 3
            unit.max_life += 3
            self._log("SUPER_EVOLVE", f"★ 效果使『{unit.name}』超进化 → {unit.atk}/{unit.life}")
        else:
            unit.evolved = True
            unit.atk += 2
            unit.life += 2
            unit.max_life += 2
            self._log("EVOLVE", f"✦ 效果使『{unit.name}』进化 → {unit.atk}/{unit.life}")
        self._on_allied_evolved(pid, unit)
        sc = get_script(unit.base_id)
        if super_evolve and sc.on_super_evolve is not None:
            sc.on_super_evolve(self, pid, unit, None, None)
        elif sc.on_evolve is not None:
            sc.on_evolve(self, pid, unit, None)
        self.resolve_deaths()

    def _do_evolve(self, action: Action) -> None:
        self.last_action = action
        pid = action.player
        p = self.player(pid)
        is_super = action.action_type == ActionType.SUPER_EVOLVE
        if is_super:
            if not p.can_super_evolve_now():
                raise ValueError("当前无法超进化")
        else:
            if not p.can_evolve_now():
                raise ValueError("当前无法进化")

        unit = p.find_board(action.source_id or -999)
        if unit is None or unit.card_type != CardType.FOLLOWER:
            raise ValueError("无效的进化目标")
        if unit.evolved or unit.super_evolved:
            raise ValueError("该随从已进化")

        sc = get_script(unit.base_id)
        raw_t = (
            sc.super_evolve_target
            if (is_super and serialize_target_spec(sc.super_evolve_target) != "none")
            else sc.evolve_target
        )
        opts = self.resolve_target_options(pid, raw_t, context="evolve", source_unit=unit)
        self._validate_target_selection(opts, action)

        p.evolved_this_turn = True
        if is_super:
            p.sep -= 1
            unit.super_evolved = True
            unit.evolved = True
            unit.atk += 3
            unit.life += 3
            unit.max_life += 3
            self._emit_event(
                "SUPER_EVOLVE",
                player=pid,
                source_id=unit.instance_id,
                base_id=unit.base_id,
                card_name=unit.name,
                target_id=action.target_id,
            )
            self._log("SUPER_EVOLVE", f"★ {p.name}超进化了『{unit.name}』→ {unit.atk}/{unit.life}（突进 + 己方回合无敌 + 击杀弹1）")
        else:
            p.ep -= 1
            unit.evolved = True
            unit.atk += 2
            unit.life += 2
            unit.max_life += 2
            self._emit_event(
                "EVOLVE",
                player=pid,
                source_id=unit.instance_id,
                base_id=unit.base_id,
                card_name=unit.name,
                target_id=action.target_id,
            )
            self._log("EVOLVE", f"✦ {p.name}进化了『{unit.name}』→ {unit.atk}/{unit.life}（突进）")

        self._on_allied_evolved(pid, unit)

        if is_super and sc.on_super_evolve is not None:
            sc.on_super_evolve(self, pid, unit, action.target_id, action.target_id_2)
        elif sc.on_evolve is not None:
            sc.on_evolve(self, pid, unit, action.target_id)
        self.resolve_deaths()

    def _do_fuse(self, action: Action) -> None:
        """Official Fusion: once/turn per host card; fused materials do NOT increase Cemetery."""
        pid = action.player
        p = self.player(pid)
        if action.hand_index is None or not (0 <= action.hand_index < len(p.hand)):
            raise ValueError("无效的融合主体手牌索引")
        host = p.hand[action.hand_index]
        if host.fused_this_turn:
            raise ValueError("该卡本回合已进行过融合")
        mat_indices = sorted(set(action.indices))
        if not mat_indices or action.hand_index in mat_indices:
            raise ValueError("无效的融合素材")
        if any(not (0 <= i < len(p.hand)) for i in mat_indices):
            raise ValueError("素材索引越界")

        materials = [p.hand[i] for i in mat_indices]
        sc = get_script(host.base_id)
        if not sc.fusion_validator or not sc.fusion_apply:
            raise ValueError(f"『{host.name}』不支持融合")
        if not sc.fusion_validator(self, pid, host, materials):
            raise ValueError("所选素材不满足融合条件")

        for i in sorted(mat_indices, reverse=True):
            p.hand.pop(i)
        host.fused_this_turn = True
        mat_names = "、".join(m.name for m in materials)
        self._log("FUSE", f"{p.name}将『{mat_names}』融合至『{host.name}』")
        sc.fusion_apply(self, pid, host, materials)
        self._emit_event("FUSE", player=pid, base_id=host.base_id, card_name=host.name)

    # ---- Serialization for Web UI ----

    def to_dict(self) -> dict[str, Any]:
        legal = [a.to_dict() for a in self.legal_actions()]
        active = self.state.active_player
        return {
            "phase": self.state.phase.value,
            "active_player": active,
            "mulligan_player": self.state.mulligan_player,
            "winner": self.state.winner,
            "win_reason": self.state.win_reason,
            "step_count": self.state.step_count,
            "players": [self._player_dict(p) for p in self.state.players],
            "legal_actions": legal,
            "fusible_options": self.fusible_options(active),
            "events": self.state.events[-20:],
            "log": self.state.log[-80:],
        }

    def _player_dict(self, p: PlayerState) -> dict[str, Any]:
        return {
            "player_id": p.player_id,
            "name": p.name,
            "craft": p.craft.name,
            "life": p.life,
            "max_life": p.max_life,
            "pp": p.pp,
            "max_pp": p.max_pp,
            "ep": p.ep,
            "sep": p.sep,
            "turn_count": p.turn_count,
            "evolved_this_turn": p.evolved_this_turn,
            "evolve_unlocked": p.evolve_unlocked(),
            "super_evolve_unlocked": p.super_evolve_unlocked(),
            "can_evolve_now": p.can_evolve_now(),
            "can_super_evolve_now": p.can_super_evolve_now(),
            "can_use_bonus_pp": p.can_use_bonus_pp(),
            "can_cancel_bonus_pp": False,
            "extra_pp_available": p.bonus_pp_charges_now() > 0,
            "bonus_pp_pending": False,
            "bonus_pp_early_available": p.bonus_pp_early_available,
            "bonus_pp_late_available": p.bonus_pp_late_available,
            "leader_barrier": p.leader_barrier,
            "has_victory_card": p.has_victory_card,
            "combo_count": p.combo_count,
            "rally_count": p.rally_count,
            "evolve_count": p.evolve_count,
            "is_overflow": p.is_overflow,
            "earth_sigils": p.total_earth_sigils(),
            "evidence_count": p.total_evidence(),
            "mulligan_done": p.mulligan_done,
            "deck_count": len(p.deck),
            "cemetery_count": len(p.cemetery),
            "hand": [self._hand_card_dict(c, p) for c in p.hand],
            "board": [self._board_card_dict(c) for c in p.board],
            "crests": [cr.to_dict() for cr in p.crests],
            "faiths": [ft.to_dict() for ft in p.faiths],
        }

    def _board_card_dict(self, c: CardInstance) -> dict[str, Any]:
        d = c.to_dict(self.repo)
        sc = get_script(c.base_id)
        is_cryst_amu = bool(c.extra.get("_is_crystallize"))
        d["evolve_target"] = serialize_target_spec(sc.evolve_target)
        d["super_evolve_target"] = serialize_target_spec(sc.super_evolve_target)
        d["engage_cost"] = sc.crystallize_engage_cost if is_cryst_amu else sc.engage_cost
        d["engage_target"] = serialize_target_spec(sc.crystallize_engage_target if is_cryst_amu else sc.engage_target)
        d["has_engage"] = (sc.crystallize_on_engage if is_cryst_amu else sc.on_engage) is not None
        return d

    def _hand_card_dict(self, c: CardInstance, owner: PlayerState) -> dict[str, Any]:
        d = c.to_dict(self.repo)
        sc = get_script(c.base_id)
        pm = self._resolve_play_mode(owner.player_id, c)
        d["enhance_cost"] = sc.enhance_cost or (sc.enhance_costs[0] if sc.enhance_costs else None)
        d["enhance_active"] = pm["kind"] == "ENHANCE"
        d["alt_play_mode"] = pm["kind"] if pm["kind"] in ("ACCELERATE", "CRYSTALLIZE") else None
        d["yellow_active"] = d["enhance_active"] or bool(
            sc.highlight_yellow_fn and sc.highlight_yellow_fn(self, owner.player_id, c)
        )
        d["effective_cost"] = pm["cost"] if pm["kind"] != "UNPLAYABLE" else self.effective_card_cost(owner.player_id, c)
        d["sba_gauge"] = self.sba_gauge(owner.player_id, c)
        d["modes"] = list(sc.modes)
        d["play_target"] = serialize_target_spec(pm["target"])
        d["evolve_target"] = serialize_target_spec(sc.evolve_target)
        d["super_evolve_target"] = serialize_target_spec(sc.super_evolve_target)
        return d
