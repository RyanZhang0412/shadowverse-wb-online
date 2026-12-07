"""Strict, zero-guess Tier-1 declarative clause compiler for Shadowverse: Worlds Beyond.

Design contract (NO silent partial regex guessing):
  1. Never overrides any hand-authored script in `CARD_SCRIPTS` or `CREST_SCRIPTS`.
  2. Splits card text cleanly by `<ev>`, `<sev>`, `<hr>`, and newlines.
  3. If ANY non-static line, sub-clause, condition, or `specific_effects` entry fails exact
     full-string (`^...$`) matching, the ENTIRE card is aborted and left unscripted.
  4. Compiles in strict dependency order: Crests -> Tokens (iterative) -> Buildable cards.
     A parent card is only registered when every referenced Crest, Token, Accelerate, and
     Crystallize dependency is also implemented.
  5. Cross-checks compiled target selection / random targeting against `official_cards/en.json`.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from byd_sim.core import (
    CARD_SCRIPTS,
    CREST_SCRIPTS,
    FAITH_SCRIPTS,
    STATIC_ONLY_LINES,
    BydEngine,
    CardInstance,
    CardScript,
    CrestInstance,
    CrestScript,
    GameEvent,
    Keyword,
    TargetSpec,
    is_card_implemented,
    register_card,
    register_crest,
    serialize_target_spec,
)
from byd_sim.data import OFFICIAL_EN_PATH, CardData, CardRepository, CardType

_INLINE_TAG_RE = re.compile(r"</?(?:color=[^>]+|color|b|i|nobr|ridx(?:=\d+)?)>", re.I)
_EV_BLOCK_RE = re.compile(r"<ev>(.*?)</ev>", re.S)
_SEV_BLOCK_RE = re.compile(r"<sev>(.*?)</sev>", re.S)
_CHANT_LINE_RE = re.compile(r"^【吟唱_(\d+)】$")
_PASSIVE_MULTI_ATK_RE = re.compile(r"^1回合可以攻击(\d+)次。$")

_KW_MAP: dict[str, Keyword] = {
    "守护": Keyword.WARD,
    "疾驰": Keyword.STORM,
    "突进": Keyword.RUSH,
    "毁灭": Keyword.BANE,
    "潜行": Keyword.AMBUSH,
    "虹吸": Keyword.DRAIN,
    "屏障": Keyword.BARRIER,
    "灵气": Keyword.AURA,
    "威慑": Keyword.INTIMIDATE,
}
_KW_CHOICES = "|".join(_KW_MAP.keys())

# Exact top-level sentence and line regexes
_R_SUMMON_2 = re.compile(r"^召唤(\d+)[个张]『([^』]+)』和(\d+)[个张]『([^』]+)』。$")
_R_SUMMON_1 = re.compile(r"^召唤(\d+)[个张]『([^』]+)』。$")
_R_SUMMON_OPP_1 = re.compile(r"^在对手的战场上召唤(\d+)[个张]『([^』]+)』。$")
_R_ADD_HAND_2 = re.compile(r"^将(\d+)张『([^』]+)』和(\d+)张『([^』]+)』加入手牌。$")
_R_ADD_HAND_1 = re.compile(r"^将(\d+)张『([^』]+)』加入手牌。$")
_R_GRANT_CREST = re.compile(r"^使自己获得『(纹章：[^』]+)』。$")
_R_DRAW = re.compile(r"^抽取(\d+)张卡牌。$")
_R_DRAW_BOTH = re.compile(r"^双方抽取(\d+)张卡牌。$")
_R_DRAW_OPP = re.compile(r"^对手抽取(\d+)张卡牌。$")
_R_HEAL_SELF = re.compile(r"^回复自己的主战者(\d+)点生命值。$")
_R_HEAL_OPP = re.compile(r"^回复对手的主战者(\d+)点生命值。$")
_R_DMG_OPP_LEADER = re.compile(r"^对对手的主战者造成(\d+)点伤害。$")
_R_DMG_SELF_LEADER = re.compile(r"^对自己的主战者造成(\d+)点伤害。$")
_R_RECOVER_PP = re.compile(r"^回复自己(\d+)点能量点。$")
_R_RECOVER_PP_MAX = re.compile(r"^回复自己的能量点至上限。$")
_R_RAMP_PP = re.compile(r"^使自己的能量点最大值\+(\d+)。$")
_R_CEMETERY_GAIN = re.compile(r"^使自己的墓场\+(\d+)。$")
_R_TGT_ENEMY_DMG = re.compile(r"^选择对手的战场上的1个随从，对其造成(\d+)点伤害。$")
_R_TGT_ENEMY_DESTROY = re.compile(r"^选择对手的战场上的1个随从，破坏该随从。$")
_R_TGT_ENEMY_BANISH = re.compile(r"^选择对手的战场上的1个随从，使其消失。$")
_R_TGT_ENEMY_AMU_ACT = re.compile(r"^选择对手的战场上的1个护符，(破坏该护符|使其消失)。$")
_R_TGT_ENEMY_STAT_ACT = re.compile(
    r"^选择对手的战场上的1个(生命值|攻击力)为(\d+)或以下的随从，(破坏该随从|使其消失)。$"
)
_R_TGT_ANY_ENEMY_DMG = re.compile(r"^选择对手的战场上的1个随从或对手的主战者，对其造成(\d+)点伤害。$")
_R_TGT_CARD_BANISH = re.compile(r"^选择对手的战场上的1张卡牌，使其消失。$")
_R_RND_ENEMY_DMG = re.compile(r"^对对手的战场上的随机1个随从造成(\d+)点伤害。$")
_R_RND_ENEMY_DESTROY = re.compile(r"^破坏对手的战场上的随机1个随从。$")
_R_AOE_ENEMY_DMG = re.compile(r"^对对手的战场上的所有随从造成(\d+)点伤害。$")
_R_AOE_ENEMY_AND_LEADER_DMG = re.compile(r"^对对手的战场上的所有随从和对手的主战者造成(\d+)点伤害。$")
_R_AOE_ALL_DMG = re.compile(r"^对战场上的所有随从造成(\d+)点伤害。$")
_R_AOE_OTHER_DMG = re.compile(r"^对战场上的所有其他随从造成(\d+)点伤害。$")
_R_SPLIT_DMG_FOE = re.compile(r"^对对手的战场上的所有随从分配(\d+)点伤害。$")
_R_SPLIT_DMG_ALL = re.compile(r"^对对手的战场上的所有随从和对手的主战者分配(\d+)点伤害。$")
_R_DESTROY_ALL_ENEMY = re.compile(r"^破坏对手的战场上的所有随从。$")
_R_DESTROY_ALL_FOLL = re.compile(r"^破坏战场上的所有随从。$")
_R_DESTROY_OTHER_FOLL = re.compile(r"^破坏战场上的所有其他随从。$")
_R_BANISH_ALL_ENEMY = re.compile(r"^使对手的战场上的所有随从消失。$")
_R_SELF_BUFF = re.compile(r"^本随从\+(\d+)/\+(\d+)。$")
_R_SELF_KW = re.compile(rf"^本随从获得【({_KW_CHOICES})】。$")
_R_SELF_BUFF_KW = re.compile(rf"^本随从\+(\d+)/\+(\d+)且获得【({_KW_CHOICES})】。$")
_R_ALLY_ALL_BUFF = re.compile(r"^使自己的战场上的(所有|其他所有)随从\+(\d+)/\+(\d+)。$")
_R_ALLY_ALL_BUFF_KW = re.compile(rf"^使自己的战场上的(所有|其他所有)随从\+(\d+)/\+(\d+)且获得【({_KW_CHOICES})】。$")
_R_ALLY_ALL_KW = re.compile(rf"^使自己的战场上的(所有|其他所有)随从获得【({_KW_CHOICES})】。$")
_R_TGT_ALLY_BUFF = re.compile(r"^选择自己的战场上的1个(其他)?随从，使其\+(\d+)/\+(\d+)。$")
_R_EARTH_SIGIL_ADD = re.compile(r"^使自己的战场上的土之印\+(\d+)。$")
_R_EVIDENCE_SUB = re.compile(r"^使自己的战场上的证据-(\d+)。$")
_R_SPELLBOOST_ALL = re.compile(r"^使自己的所有手牌发动(\d+)次魔力增幅。$")
_R_REANIMATE = re.compile(r"^【亡者召还_(\d+)】$")
_R_REDUCE_CD = re.compile(r"^本护符的倒计数-(\d+)。$")
_R_DESTROY_SELF = re.compile(r"^破坏本卡牌。$")
_R_EVOLVE_SELF = re.compile(r"^本随从(超)?进化。$")
_R_REPEAT = re.compile(r"^发动(\d+)次「([^」]+)」(?:。)?$")

# Optional single condition prefixes
_R_COND_OVERFLOW = re.compile(r"^若为【觉醒】，则(.+)$")
_R_COND_COMBO = re.compile(r"^【连击_(\d+)】(.+)$")
_R_COND_EARTH_RITE = re.compile(r"^【土之秘术_(\d+)】(.+)$")
_R_COND_NECROMANCY = re.compile(r"^【唤灵_(\d+)】(.+)$")
_R_COND_SBA = re.compile(r"^【奥义】(.+)$")
_R_COND_SSBA = re.compile(r"^【解放奥义】(.+)$")
_R_COND_SEVO_UNLOCKED = re.compile(r"^若超进化已解禁，则(.+)$")


ActionFn = Callable[[BydEngine, int, Optional[CardInstance], Optional[int]], None]


@dataclass
class _CompiledSeq:
    fn: ActionFn
    target: str | TargetSpec = "none"
    uses_random: bool = False
    has_target_action: bool = False
    deps: set[int] = field(default_factory=set)
    crest_deps: set[int] = field(default_factory=set)


def _strip_inline_tags(raw: str) -> str:
    return _INLINE_TAG_RE.sub("", raw or "")


def _split_sentences(text: str) -> Optional[list[str]]:
    """Split concatenated Chinese clauses on '。' at '「」' depth 0."""
    s = (text or "").strip()
    if not s:
        return []
    out: list[str] = []
    depth = 0
    start = 0
    for i, ch in enumerate(s):
        if ch == "「":
            depth += 1
        elif ch == "」":
            depth = max(0, depth - 1)
        elif depth == 0 and ch == "。":
            seg = s[start:i + 1].strip()
            if seg:
                out.append(seg)
            start = i + 1
    tail = s[start:].strip()
    if tail:
        # Allowed without trailing period ONLY if standalone keyword / tag such as 【亡者召还_2】 or 【疾驰】
        if _R_REANIMATE.match(tail) or (tail.startswith("【") and tail.endswith("】")):
            out.append(tail)
        else:
            return None
    return out


def _spec_key(spec: str | TargetSpec) -> str:
    if isinstance(spec, TargetSpec):
        return (
            f"spec:{spec.zone}:{spec.side}:{spec.card_types}:{spec.include_leader}:"
            f"{spec.count}:{spec.mandatory}:{spec.exclude_self}:{spec.max_atk}:{spec.min_atk}:"
            f"{spec.max_cost}:{spec.tribe_id}:{spec.require_unevolved}:{spec.custom_filter is not None}"
        )
    return str(spec or "none")


def _same_target_spec(a: str | TargetSpec, b: str | TargetSpec) -> bool:
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    return serialize_target_spec(a) == serialize_target_spec(b) and _spec_key(a) == _spec_key(b)


def _compile_atomic(
    sent: str,
    ctx_card: CardData,
    repo: CardRepository,
    *,
    is_crest: bool = False,
) -> Optional[_CompiledSeq]:
    s = sent.strip()
    if not s:
        return None
    if s in ("【疾驰】", "【守护】", "【突进】", "【毁灭】", "【潜行】", "【虹吸】", "【屏障】", "【灵气】", "【威慑】"):
        kw_key = s.strip("【】")
        if is_crest or kw_key not in _KW_MAP:
            return None
        kw = _KW_MAP[kw_key]
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, kw=kw: setattr(u, "keywords", u.keywords | kw) if u is not None else None
        )

    m = _R_REPEAT.match(s)
    if m:
        times = int(m.group(1))
        inner_txt = m.group(2).strip()
        if not inner_txt.endswith("。"):
            inner_txt += "。"
        inner = _compile_atomic(inner_txt, ctx_card, repo, is_crest=is_crest)
        if inner is None or inner.has_target_action or times <= 0 or times > 20:
            return None

        def _rep_fn(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], inner_fn=inner.fn, n=times) -> None:
            for _ in range(n):
                if eng.state.phase.value == "GAME_OVER":
                    break
                inner_fn(eng, pid, u, tid)
                eng.resolve_deaths()

        return _CompiledSeq(
            fn=_rep_fn,
            uses_random=inner.uses_random,
            deps=set(inner.deps),
            crest_deps=set(inner.crest_deps),
        )

    if m := _R_SUMMON_2.match(s):
        n1, name1, n2, name2 = int(m.group(1)), m.group(2), int(m.group(3)), m.group(4)
        c1 = repo.resolve_card_by_name(name1, context_card=ctx_card)
        c2 = repo.resolve_card_by_name(name2, context_card=ctx_card)
        if c1 is None or c2 is None or c1.card_type in (CardType.CREST, CardType.FAITH, CardType.SPELL) or c2.card_type in (CardType.CREST, CardType.FAITH, CardType.SPELL):
            return None
        b1, b2 = c1.base_id, c2.base_id
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, b1=b1, n1=n1, b2=b2, n2=n2: (eng.summon_token(pid, b1, n1), eng.summon_token(pid, b2, n2)),
            deps={b1, b2},
        )

    if m := _R_SUMMON_1.match(s):
        n1, name1 = int(m.group(1)), m.group(2)
        c1 = repo.resolve_card_by_name(name1, context_card=ctx_card)
        if c1 is None or c1.card_type in (CardType.CREST, CardType.FAITH, CardType.SPELL):
            return None
        b1 = c1.base_id
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, b1=b1, n1=n1: eng.summon_token(pid, b1, n1),
            deps={b1},
        )

    if m := _R_SUMMON_OPP_1.match(s):
        n1, name1 = int(m.group(1)), m.group(2)
        c1 = repo.resolve_card_by_name(name1, context_card=ctx_card)
        if c1 is None or c1.card_type in (CardType.CREST, CardType.FAITH, CardType.SPELL):
            return None
        b1 = c1.base_id
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, b1=b1, n1=n1: eng.summon_token(1 - pid, b1, n1),
            deps={b1},
        )

    if m := _R_ADD_HAND_2.match(s):
        n1, name1, n2, name2 = int(m.group(1)), m.group(2), int(m.group(3)), m.group(4)
        c1 = repo.resolve_card_by_name(name1, context_card=ctx_card)
        c2 = repo.resolve_card_by_name(name2, context_card=ctx_card)
        if c1 is None or c2 is None or c1.card_type in (CardType.CREST, CardType.FAITH) or c2.card_type in (CardType.CREST, CardType.FAITH):
            return None
        b1, b2 = c1.base_id, c2.base_id
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, b1=b1, n1=n1, b2=b2, n2=n2: (eng.add_to_hand(pid, b1, n1), eng.add_to_hand(pid, b2, n2)),
            deps={b1, b2},
        )

    if m := _R_ADD_HAND_1.match(s):
        n1, name1 = int(m.group(1)), m.group(2)
        c1 = repo.resolve_card_by_name(name1, context_card=ctx_card)
        if c1 is None or c1.card_type in (CardType.CREST, CardType.FAITH):
            return None
        b1 = c1.base_id
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, b1=b1, n1=n1: eng.add_to_hand(pid, b1, n1),
            deps={b1},
        )

    if m := _R_GRANT_CREST.match(s):
        if is_crest:
            return None
        cname = m.group(1)
        crest_cd = repo.resolve_card_by_name(cname, context_card=ctx_card)
        if crest_cd is None or crest_cd.card_type != CardType.CREST:
            return None
        cid = crest_cd.base_id
        return _CompiledSeq(
            fn=lambda eng, pid, u, tid, cid=cid, fallback_art=ctx_card.base_id: eng.grant_crest(pid, cid, art_base_id=(u.base_id if u else fallback_art)),
            crest_deps={cid},
        )

    if m := _R_DRAW.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.draw_card(pid, n))

    if m := _R_DRAW_BOTH.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: (eng.draw_card(pid, n), eng.draw_card(1 - pid, n)))

    if m := _R_DRAW_OPP.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.draw_card(1 - pid, n))

    if m := _R_HEAL_SELF.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.heal_leader(pid, n))

    if m := _R_HEAL_OPP.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.heal_leader(1 - pid, n))

    if m := _R_DMG_OPP_LEADER.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n, lbl=lbl: eng.damage_leader(1 - pid, n, source_unit=u if u and not is_crest else None, reason=lbl))

    if m := _R_DMG_SELF_LEADER.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n, lbl=lbl: eng.damage_leader(pid, n, source_unit=u if u and not is_crest else None, reason=lbl))

    if m := _R_RECOVER_PP.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.recover_pp(pid, n))

    if _R_RECOVER_PP_MAX.match(s):
        return _CompiledSeq(fn=lambda eng, pid, u, tid: eng.recover_pp(pid, None))

    if m := _R_RAMP_PP.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.ramp_max_pp(pid, n, recover=False))

    if m := _R_CEMETERY_GAIN.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.player(pid).cemetery.extend([0] * n))

    if not is_crest:
        if m := _R_TGT_ENEMY_DMG.match(s):
            n = int(m.group(1))
            lbl = ctx_card.name

            def _dmg_tgt(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
                if tid is None:
                    return
                t = eng.opponent(pid).find_board(tid)
                if t is not None:
                    eng.damage_follower(t, n, reason=lbl, resolve_now=False)

            return _CompiledSeq(fn=_dmg_tgt, target="enemy_follower", has_target_action=True)

        if _R_TGT_ENEMY_DESTROY.match(s):
            lbl = ctx_card.name

            def _dst_tgt(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], lbl=lbl) -> None:
                if tid is None:
                    return
                t = eng.opponent(pid).find_board(tid)
                if t is not None:
                    eng.destroy_card(t, reason=lbl, resolve_now=False)

            return _CompiledSeq(fn=_dst_tgt, target="enemy_follower", has_target_action=True)

        if _R_TGT_ENEMY_BANISH.match(s):
            lbl = ctx_card.name

            def _ban_tgt(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], lbl=lbl) -> None:
                if tid is None:
                    return
                t = eng.opponent(pid).find_board(tid)
                if t is not None:
                    eng.banish_card(t, from_zone="board", reason=lbl)

            return _CompiledSeq(fn=_ban_tgt, target="enemy_follower", has_target_action=True)

        if m := _R_TGT_ENEMY_AMU_ACT.match(s):
            act_verb = m.group(1)
            lbl = ctx_card.name
            tspec = TargetSpec(zone="board", side="enemy", card_types=(CardType.AMULET,))

            def _amu_tgt(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], act_verb=act_verb, lbl=lbl) -> None:
                if tid is None:
                    return
                t = eng.opponent(pid).find_board(tid)
                if t is not None:
                    if act_verb == "破坏该护符":
                        eng.destroy_card(t, reason=lbl, resolve_now=False)
                    else:
                        eng.banish_card(t, from_zone="board", reason=lbl)

            return _CompiledSeq(fn=_amu_tgt, target=tspec, has_target_action=True)

        if m := _R_TGT_ENEMY_STAT_ACT.match(s):
            stat_kind, limit, act_verb = m.group(1), int(m.group(2)), m.group(3)
            lbl = ctx_card.name
            if stat_kind == "攻击力":
                tspec = TargetSpec(zone="board", side="enemy", card_types=(CardType.FOLLOWER,), max_atk=limit)
            else:
                tspec = TargetSpec(
                    zone="board",
                    side="enemy",
                    card_types=(CardType.FOLLOWER,),
                    custom_filter=lambda e, p, cand, lim=limit: cand.life <= lim,
                )

            def _stat_tgt(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], act_verb=act_verb, lbl=lbl) -> None:
                if tid is None:
                    return
                t = eng.opponent(pid).find_board(tid)
                if t is not None:
                    if act_verb == "破坏该随从":
                        eng.destroy_card(t, reason=lbl, resolve_now=False)
                    else:
                        eng.banish_card(t, from_zone="board", reason=lbl)

            return _CompiledSeq(fn=_stat_tgt, target=tspec, has_target_action=True)

        if m := _R_TGT_ANY_ENEMY_DMG.match(s):
            n = int(m.group(1))
            lbl = ctx_card.name

            def _any_dmg(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
                if tid == -1:
                    eng.damage_leader(1 - pid, n, reason=lbl)
                elif tid is not None:
                    t = eng.opponent(pid).find_board(tid)
                    if t is not None:
                        eng.damage_follower(t, n, reason=lbl, resolve_now=False)

            return _CompiledSeq(fn=_any_dmg, target="any_enemy", has_target_action=True)

        if _R_TGT_CARD_BANISH.match(s):
            lbl = ctx_card.name
            tspec = TargetSpec(zone="board", side="enemy", card_types=(CardType.FOLLOWER, CardType.AMULET))

            def _card_ban(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], lbl=lbl) -> None:
                if tid is None:
                    return
                t = eng.opponent(pid).find_board(tid)
                if t is not None:
                    eng.banish_card(t, from_zone="board", reason=lbl)

            return _CompiledSeq(fn=_card_ban, target=tspec, has_target_action=True)

        if m := _R_TGT_ALLY_BUFF.match(s):
            other_kw, a, l = m.group(1), int(m.group(2)), int(m.group(3))
            tspec: str | TargetSpec = (
                TargetSpec(zone="board", side="ally", card_types=(CardType.FOLLOWER,), exclude_self=True)
                if other_kw
                else "ally_follower"
            )

            def _ally_buff(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], a=a, l=l) -> None:
                if tid is None:
                    return
                t = eng.player(pid).find_board(tid)
                if t is not None and t.card_type == CardType.FOLLOWER:
                    eng.buff_unit(t, a, l)

            return _CompiledSeq(fn=_ally_buff, target=tspec, has_target_action=True)

    if m := _R_RND_ENEMY_DMG.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name

        def _rnd_dmg(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
            foes = [f for f in eng.opponent(pid).followers() if f.life > 0 and not f.extra.get("_marked_destroy")]
            if foes:
                picked = eng.rng.choice(foes)
                eng.damage_follower(picked, n, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_rnd_dmg, uses_random=True)

    if _R_RND_ENEMY_DESTROY.match(s):
        lbl = ctx_card.name

        def _rnd_dst(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], lbl=lbl) -> None:
            foes = [f for f in eng.opponent(pid).followers() if f.life > 0 and not f.extra.get("_marked_destroy")]
            if foes:
                picked = eng.rng.choice(foes)
                eng.destroy_card(picked, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_rnd_dst, uses_random=True)

    if m := _R_AOE_ENEMY_DMG.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name

        def _aoe_foe(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
            for foe in list(eng.opponent(pid).followers()):
                eng.damage_follower(foe, n, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_aoe_foe)

    if m := _R_AOE_ENEMY_AND_LEADER_DMG.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name

        def _aoe_foe_l(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
            for foe in list(eng.opponent(pid).followers()):
                eng.damage_follower(foe, n, reason=lbl, resolve_now=False)
            eng.damage_leader(1 - pid, n, reason=lbl)

        return _CompiledSeq(fn=_aoe_foe_l)

    if m := _R_AOE_ALL_DMG.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name

        def _aoe_all(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
            for p_idx in (pid, 1 - pid):
                for foe in list(eng.player(p_idx).followers()):
                    eng.damage_follower(foe, n, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_aoe_all)

    if m := _R_AOE_OTHER_DMG.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name

        def _aoe_other(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n, lbl=lbl) -> None:
            self_id = u.instance_id if u is not None else -1
            for p_idx in (pid, 1 - pid):
                for foe in list(eng.player(p_idx).followers()):
                    if foe.instance_id != self_id:
                        eng.damage_follower(foe, n, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_aoe_other)

    if m := _R_SPLIT_DMG_FOE.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n, lbl=lbl: eng.split_damage(pid, n, include_leader=False, reason=lbl))

    if m := _R_SPLIT_DMG_ALL.match(s):
        n = int(m.group(1))
        lbl = ctx_card.name
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n, lbl=lbl: eng.split_damage(pid, n, include_leader=True, reason=lbl))

    if _R_DESTROY_ALL_ENEMY.match(s):
        lbl = ctx_card.name
        return _CompiledSeq(fn=lambda eng, pid, u, tid, lbl=lbl: [eng.destroy_card(f, reason=lbl, resolve_now=False) for f in list(eng.opponent(pid).followers())])

    if _R_DESTROY_ALL_FOLL.match(s):
        lbl = ctx_card.name

        def _dst_all(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], lbl=lbl) -> None:
            for p_idx in (pid, 1 - pid):
                for f in list(eng.player(p_idx).followers()):
                    eng.destroy_card(f, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_dst_all)

    if _R_DESTROY_OTHER_FOLL.match(s):
        lbl = ctx_card.name

        def _dst_oth(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], lbl=lbl) -> None:
            self_id = u.instance_id if u is not None else -1
            for p_idx in (pid, 1 - pid):
                for f in list(eng.player(p_idx).followers()):
                    if f.instance_id != self_id:
                        eng.destroy_card(f, reason=lbl, resolve_now=False)

        return _CompiledSeq(fn=_dst_oth)

    if _R_BANISH_ALL_ENEMY.match(s):
        lbl = ctx_card.name
        return _CompiledSeq(fn=lambda eng, pid, u, tid, lbl=lbl: [eng.banish_card(f, from_zone="board", reason=lbl) for f in list(eng.opponent(pid).followers())])

    if m := _R_SELF_BUFF.match(s):
        if is_crest:
            return None
        a, l = int(m.group(1)), int(m.group(2))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, a=a, l=l: eng.buff_unit(u, a, l) if u is not None else None)

    if m := _R_SELF_KW.match(s):
        if is_crest:
            return None
        kw = _KW_MAP[m.group(1)]

        def _self_kw(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], kw=kw) -> None:
            if u is not None:
                u.keywords |= kw

        return _CompiledSeq(fn=_self_kw)

    if m := _R_SELF_BUFF_KW.match(s):
        if is_crest:
            return None
        a, l, kw = int(m.group(1)), int(m.group(2)), _KW_MAP[m.group(3)]

        def _self_bkw(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], a=a, l=l, kw=kw) -> None:
            if u is not None:
                eng.buff_unit(u, a, l)
                u.keywords |= kw

        return _CompiledSeq(fn=_self_bkw)

    if m := _R_ALLY_ALL_BUFF.match(s):
        other_only = m.group(1) == "其他所有"
        a, l = int(m.group(2)), int(m.group(3))

        def _ally_all_buff(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], other_only=other_only, a=a, l=l) -> None:
            self_id = u.instance_id if u is not None else -1
            for ally in eng.player(pid).followers():
                if not other_only or ally.instance_id != self_id:
                    eng.buff_unit(ally, a, l)

        return _CompiledSeq(fn=_ally_all_buff)

    if m := _R_ALLY_ALL_BUFF_KW.match(s):
        other_only = m.group(1) == "其他所有"
        a, l, kw = int(m.group(2)), int(m.group(3)), _KW_MAP[m.group(4)]

        def _ally_all_bkw(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], other_only=other_only, a=a, l=l, kw=kw) -> None:
            self_id = u.instance_id if u is not None else -1
            for ally in eng.player(pid).followers():
                if not other_only or ally.instance_id != self_id:
                    eng.buff_unit(ally, a, l)
                    ally.keywords |= kw

        return _CompiledSeq(fn=_ally_all_bkw)

    if m := _R_ALLY_ALL_KW.match(s):
        other_only = m.group(1) == "其他所有"
        kw = _KW_MAP[m.group(2)]

        def _ally_all_kw(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], other_only=other_only, kw=kw) -> None:
            self_id = u.instance_id if u is not None else -1
            for ally in eng.player(pid).followers():
                if not other_only or ally.instance_id != self_id:
                    ally.keywords |= kw

        return _CompiledSeq(fn=_ally_all_kw)

    if m := _R_EARTH_SIGIL_ADD.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.add_earth_sigil(pid, n))

    if m := _R_EVIDENCE_SUB.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.consume_evidence(pid, n))

    if m := _R_SPELLBOOST_ALL.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.spellboost_hand(pid, n))

    if m := _R_REANIMATE.match(s):
        n = int(m.group(1))
        return _CompiledSeq(fn=lambda eng, pid, u, tid, n=n: eng.reanimate(pid, n))

    if m := _R_REDUCE_CD.match(s):
        n = int(m.group(1))

        def _red_cd(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], n=n) -> None:
            if u is None or not u.card_type.is_amulet or u.countdown <= 0:
                return
            u.countdown = max(0, u.countdown - n)
            if u.countdown <= 0:
                u.extra["_force_destroy"] = True
                eng.destroy_card(u, reason="倒计数归零", resolve_now=False)

        return _CompiledSeq(fn=_red_cd)

    if _R_DESTROY_SELF.match(s):
        if is_crest:
            return None

        def _dst_self(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int]) -> None:
            if u is not None:
                eng.destroy_card(u, reason=f"{u.name}效果", resolve_now=False)

        return _CompiledSeq(fn=_dst_self)

    if m := _R_EVOLVE_SELF.match(s):
        if is_crest:
            return None
        is_super = bool(m.group(1))

        def _evo_self(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], is_super=is_super) -> None:
            if u is not None and not u.evolved and not u.super_evolved:
                eng.evolve_by_effect(u, super_evolve=is_super)

        return _CompiledSeq(fn=_evo_self)

    return None


def _compile_sequence(
    clause_text: str,
    ctx_card: CardData,
    repo: CardRepository,
    *,
    is_crest: bool = False,
) -> Optional[_CompiledSeq]:
    """Compile one or more sequential sentences with optional exact condition prefixes."""
    parts = _split_sentences(clause_text)
    if parts is None or not parts:
        return None

    steps: list[_CompiledSeq] = []
    chosen_target: str | TargetSpec = "none"
    uses_random = False
    deps: set[int] = set()
    crest_deps: set[int] = set()

    for raw_sent in parts:
        # Check optional condition prefix on this sentence (cannot wrap targeted actions)
        cond_kind: Optional[str] = None
        cond_val = 0
        inner_txt = raw_sent

        if m := _R_COND_OVERFLOW.match(raw_sent):
            cond_kind, inner_txt = "overflow", m.group(1).strip()
        elif m := _R_COND_COMBO.match(raw_sent):
            cond_kind, cond_val, inner_txt = "combo", int(m.group(1)), m.group(2).strip()
        elif m := _R_COND_EARTH_RITE.match(raw_sent):
            cond_kind, cond_val, inner_txt = "earth_rite", int(m.group(1)), m.group(2).strip()
        elif m := _R_COND_NECROMANCY.match(raw_sent):
            cond_kind, cond_val, inner_txt = "necromancy", int(m.group(1)), m.group(2).strip()
        elif m := _R_COND_SBA.match(raw_sent):
            cond_kind, inner_txt = "sba", m.group(1).strip()
        elif m := _R_COND_SSBA.match(raw_sent):
            cond_kind, inner_txt = "ssba", m.group(1).strip()
        elif m := _R_COND_SEVO_UNLOCKED.match(raw_sent):
            cond_kind, inner_txt = "sevo_unlocked", m.group(1).strip()

        sub_parts = _split_sentences(inner_txt) if cond_kind is not None else [inner_txt]
        if sub_parts is None or not sub_parts:
            return None

        sub_compiled: list[_CompiledSeq] = []
        for sub in sub_parts:
            item = _compile_atomic(sub, ctx_card, repo, is_crest=is_crest)
            if item is None:
                return None
            if cond_kind is not None and item.has_target_action:
                # Never guess conditional target eligibility vs unconditional target prompt
                return None
            if item.has_target_action:
                if _spec_key(chosen_target) != "none":
                    return None
                chosen_target = item.target
            uses_random = uses_random or item.uses_random
            deps |= item.deps
            crest_deps |= item.crest_deps
            sub_compiled.append(item)

        if cond_kind is None:
            steps.extend(sub_compiled)
        else:
            def _cond_wrap(
                eng: BydEngine,
                pid: int,
                u: Optional[CardInstance],
                tid: Optional[int],
                ck=cond_kind,
                cv=cond_val,
                subs=sub_compiled,
            ) -> None:
                ok = False
                if ck == "overflow":
                    ok = eng.player(pid).is_overflow
                elif ck == "combo":
                    ok = eng.player(pid).combo_count >= cv
                elif ck == "earth_rite":
                    ok = eng.consume_earth_rite(pid, cv)
                elif ck == "necromancy":
                    ok = eng.consume_necromancy(pid, cv)
                elif ck == "sba":
                    ok = u is not None and eng.is_sba_ready(pid, u)
                elif ck == "ssba":
                    ok = u is not None and eng.is_ssba_ready(pid, u)
                elif ck == "sevo_unlocked":
                    ok = eng.player(pid).super_evolve_unlocked()
                if ok:
                    for sub_it in subs:
                        sub_it.fn(eng, pid, u, tid)

            steps.append(_CompiledSeq(fn=_cond_wrap, target="none"))

    def _run_seq(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], seq=steps) -> None:
        for st in seq:
            if eng.state.phase.value == "GAME_OVER":
                break
            st.fn(eng, pid, u, tid)

    return _CompiledSeq(
        fn=_run_seq,
        target=chosen_target,
        uses_random=uses_random,
        has_target_action=(_spec_key(chosen_target) != "none"),
        deps=deps,
        crest_deps=crest_deps,
    )


def _check_en_block_consistency(
    seq: Optional[_CompiledSeq],
    en_block_text: str,
) -> bool:
    """Verify compiled target/random semantics match official English text."""
    if seq is None or not en_block_text:
        return True
    low = en_block_text.lower()
    has_choose_en = ("select " in low) or ("choose " in low)
    has_random_en = "random" in low
    if seq.has_target_action:
        if has_random_en and not has_choose_en:
            return False
    if seq.uses_random:
        if not has_random_en:
            return False
    return True


def _load_en_texts() -> tuple[dict[int, str], dict[int, str]]:
    card_en: dict[int, str] = {}
    spec_en: dict[int, str] = {}
    if not OFFICIAL_EN_PATH.exists():
        return card_en, spec_en
    data = json.loads(OFFICIAL_EN_PATH.read_text(encoding="utf-8"))
    for cid_str, rec in (data.get("cards") or {}).items():
        common = rec.get("common") or {}
        try:
            card_en[int(cid_str)] = _strip_inline_tags(common.get("skill_text") or "")
        except ValueError:
            continue
    for sid_str, srec in (data.get("specific_effect_card_info") or {}).items():
        try:
            spec_en[int(sid_str)] = _strip_inline_tags(srec.get("skill_text") or "")
        except ValueError:
            continue
    return card_en, spec_en


def _split_en_blocks(raw_en: str) -> tuple[str, str, str]:
    ev_parts = _EV_BLOCK_RE.findall(raw_en or "")
    sev_parts = _SEV_BLOCK_RE.findall(raw_en or "")
    base = _EV_BLOCK_RE.sub("", raw_en or "")
    base = _SEV_BLOCK_RE.sub("", base)
    return base, "\n".join(ev_parts), "\n".join(sev_parts)


def _compile_crest_from_data(
    cd: CardData,
    repo: CardRepository,
    en_text: str,
    *,
    allow_deps: Optional[set[int]] = None,
) -> Optional[CrestScript]:
    clean = _strip_inline_tags(cd.raw_skill_text or cd.skill_text or "").replace("<hr>", "\n")
    on_start: Optional[Callable[[BydEngine, int, CrestInstance], None]] = None
    on_end: Optional[Callable[[BydEngine, int, CrestInstance], None]] = None
    on_expire: Optional[Callable[[BydEngine, int, CrestInstance], None]] = None
    all_compiled: list[_CompiledSeq] = []

    for raw_line in clean.splitlines():
        line = raw_line.strip()
        if not line or _CHANT_LINE_RE.match(line):
            continue
        if line.startswith("自己的回合开始时，"):
            if on_start is not None:
                return None
            seq = _compile_sequence(line[len("自己的回合开始时，"):], cd, repo, is_crest=True)
            if seq is None or seq.has_target_action:
                return None
            all_compiled.append(seq)
            on_start = lambda eng, pid, cr, fn=seq.fn: fn(eng, pid, None, None)
        elif line.startswith("自己的回合结束时，"):
            if on_end is not None:
                return None
            seq = _compile_sequence(line[len("自己的回合结束时，"):], cd, repo, is_crest=True)
            if seq is None or seq.has_target_action:
                return None
            all_compiled.append(seq)
            on_end = lambda eng, pid, cr, fn=seq.fn: fn(eng, pid, None, None)
        elif line.startswith("【谢幕曲】"):
            if on_expire is not None:
                return None
            seq = _compile_sequence(line[len("【谢幕曲】"):], cd, repo, is_crest=True)
            if seq is None or seq.has_target_action:
                return None
            all_compiled.append(seq)
            on_expire = lambda eng, pid, cr, fn=seq.fn: fn(eng, pid, None, None)
        else:
            return None

    if not all_compiled:
        return None
    if any(not _check_en_block_consistency(seq, en_text) for seq in all_compiled):
        return None
    allowed = allow_deps or set()
    for seq in all_compiled:
        for dep_id in seq.deps:
            if dep_id not in allowed and not is_card_implemented(dep_id, repo):
                return None
    return CrestScript(on_owner_turn_start=on_start, on_owner_turn_end=on_end, on_expire=on_expire)


def _is_passive_ignorable_line(line: str) -> bool:
    return (
        line in STATIC_ONLY_LINES
        or bool(_CHANT_LINE_RE.match(line))
        or bool(_PASSIVE_MULTI_ATK_RE.match(line))
        or line in ("无法使用", "无法使用。")
    )


def _try_compile_card(
    cd: CardData,
    repo: CardRepository,
    en_raw: str,
    spec_en: dict[int, str],
) -> Optional[tuple[CardScript, set[int], set[int]]]:
    """Strictly compile a CardData into (CardScript, deps, crest_deps) or return None on ANY unknown clause."""
    raw = _strip_inline_tags(cd.raw_skill_text or cd.skill_text or "")
    ev_blocks = [b.strip() for b in _EV_BLOCK_RE.findall(raw) if b.strip()]
    sev_blocks = [b.strip() for b in _SEV_BLOCK_RE.findall(raw) if b.strip()]
    base_raw = _EV_BLOCK_RE.sub("", raw)
    base_raw = _SEV_BLOCK_RE.sub("", base_raw)
    base_lines = [
        ln.strip()
        for ln in base_raw.replace("<hr>", "\n").splitlines()
        if ln.strip() and not _is_passive_ignorable_line(ln.strip())
    ]

    en_base, en_ev, en_sev = _split_en_blocks(en_raw)

    # 1. Check specific_effects FIRST (Crests / Crystallize / Accelerate / Faiths)
    accel_opts: list[tuple[int, str | TargetSpec]] = []
    accel_handlers: dict[int, _CompiledSeq] = {}
    cryst_opts: list[tuple[int, int, str | TargetSpec]] = []
    cryst_on_play: Optional[_CompiledSeq] = None
    cryst_on_lw: Optional[_CompiledSeq] = None
    cryst_eng_cost = 0
    cryst_eng_tgt: str | TargetSpec = "none"
    cryst_eng_seq: Optional[_CompiledSeq] = None

    deps: set[int] = set()
    crest_deps: set[int] = set()

    for se in cd.specific_effects:
        stype = int(se.get("specific_effect_type") or 0)
        sid = int(se.get("card_id") or 0)
        s_cost = int(se.get("cost") or 0)
        s_text = _strip_inline_tags(se.get("skill_text") or "").replace("<hr>", "\n")
        s_en = spec_en.get(sid, "")
        if stype == 4:
            if sid not in FAITH_SCRIPTS:
                return None
        elif stype == 1:
            if sid not in CREST_SCRIPTS:
                return None
            crest_deps.add(sid)
        elif stype == 3:
            # Accelerate (spell played at lower PP)
            seq = _compile_sequence(s_text.replace("\n", ""), cd, repo)
            if seq is None or not _check_en_block_consistency(seq, s_en):
                return None
            accel_opts.append((s_cost, seq.target))
            accel_handlers[s_cost] = seq
            deps |= seq.deps
            crest_deps |= seq.crest_deps
        elif stype == 2:
            # Crystallize amulet
            c_chant = 0
            for ln in s_text.splitlines():
                lns = ln.strip()
                if not lns:
                    continue
                if cm := _CHANT_LINE_RE.match(lns):
                    c_chant = int(cm.group(1))
                elif lns.startswith("【入场曲】"):
                    if cryst_on_play is not None:
                        return None
                    cryst_on_play = _compile_sequence(lns[len("【入场曲】"):], cd, repo)
                    if cryst_on_play is None or not _check_en_block_consistency(cryst_on_play, s_en):
                        return None
                    deps |= cryst_on_play.deps
                    crest_deps |= cryst_on_play.crest_deps
                elif lns.startswith("【谢幕曲】"):
                    if cryst_on_lw is not None:
                        return None
                    cryst_on_lw = _compile_sequence(lns[len("【谢幕曲】"):], cd, repo)
                    if cryst_on_lw is None or cryst_on_lw.has_target_action or not _check_en_block_consistency(cryst_on_lw, s_en):
                        return None
                    deps |= cryst_on_lw.deps
                    crest_deps |= cryst_on_lw.crest_deps
                elif em := re.match(r"^(?:费用(\d+))?【启动】(.+)$", lns):
                    if cryst_eng_seq is not None:
                        return None
                    cryst_eng_cost = int(em.group(1) or 0)
                    cryst_eng_seq = _compile_sequence(em.group(2).strip(), cd, repo)
                    if cryst_eng_seq is None or not _check_en_block_consistency(cryst_eng_seq, s_en):
                        return None
                    cryst_eng_tgt = cryst_eng_seq.target
                    deps |= cryst_eng_seq.deps
                    crest_deps |= cryst_eng_seq.crest_deps
                else:
                    return None
            c_tgt = cryst_on_play.target if cryst_on_play is not None else "none"
            cryst_opts.append((s_cost, c_chant, c_tgt))
        else:
            return None

    # 2. Parse Base lines
    fanfare_seq: Optional[_CompiledSeq] = None
    lw_seq: Optional[_CompiledSeq] = None
    strike_seq: Optional[_CompiledSeq] = None
    clash_seq: Optional[_CompiledSeq] = None
    turn_start_seq: Optional[_CompiledSeq] = None
    turn_end_seq: Optional[_CompiledSeq] = None
    opp_turn_end_seq: Optional[_CompiledSeq] = None
    engage_cost = 0
    engage_seq: Optional[_CompiledSeq] = None
    enhance_cost: Optional[int] = None
    enhance_seq: Optional[_CompiledSeq] = None
    spellboost_delta = 0
    modes: list[tuple[str, _CompiledSeq]] = []
    spell_parts: list[_CompiledSeq] = []

    idx = 0
    while idx < len(base_lines):
        ln = base_lines[idx]
        if ln == "【魔力增幅时】使本卡牌的费用-1。":
            if spellboost_delta != 0:
                return None
            spellboost_delta = -1
            idx += 1
        elif ln in ("【入场曲】【模式】选择1个能力发动。", "【模式】选择1个能力发动。"):
            if modes:
                return None
            idx += 1
            expected_num = 1
            while idx < len(base_lines) and (mm := re.match(rf"^（{expected_num}）(.+)$", base_lines[idx])):
                m_body = mm.group(1).strip()
                m_seq = _compile_sequence(m_body, cd, repo)
                if m_seq is None or not _check_en_block_consistency(m_seq, en_base):
                    return None
                deps |= m_seq.deps
                crest_deps |= m_seq.crest_deps
                modes.append((m_body, m_seq))
                expected_num += 1
                idx += 1
            if len(modes) < 2:
                return None
            # Modes must agree on the same target spec (most commonly "none")
            first_tgt = modes[0][1].target
            if any(not _same_target_spec(m_seq.target, first_tgt) for _, m_seq in modes[1:]):
                return None
        elif ln.startswith("【入场曲】"):
            if fanfare_seq is not None:
                return None
            fanfare_seq = _compile_sequence(ln[len("【入场曲】"):], cd, repo)
            if fanfare_seq is None or not _check_en_block_consistency(fanfare_seq, en_base):
                return None
            deps |= fanfare_seq.deps
            crest_deps |= fanfare_seq.crest_deps
            idx += 1
        elif ln.startswith("【谢幕曲】"):
            if lw_seq is not None:
                return None
            lw_seq = _compile_sequence(ln[len("【谢幕曲】"):], cd, repo)
            if lw_seq is None or lw_seq.has_target_action or not _check_en_block_consistency(lw_seq, en_base):
                return None
            deps |= lw_seq.deps
            crest_deps |= lw_seq.crest_deps
            idx += 1
        elif ln.startswith("【攻击时】"):
            if strike_seq is not None:
                return None
            strike_seq = _compile_sequence(ln[len("【攻击时】"):], cd, repo)
            if strike_seq is None or strike_seq.has_target_action or not _check_en_block_consistency(strike_seq, en_base):
                return None
            deps |= strike_seq.deps
            crest_deps |= strike_seq.crest_deps
            idx += 1
        elif ln.startswith("【交战时】"):
            if clash_seq is not None:
                return None
            clash_seq = _compile_sequence(ln[len("【交战时】"):], cd, repo)
            if clash_seq is None or clash_seq.has_target_action or not _check_en_block_consistency(clash_seq, en_base):
                return None
            deps |= clash_seq.deps
            crest_deps |= clash_seq.crest_deps
            idx += 1
        elif ln.startswith("自己的回合开始时，"):
            if turn_start_seq is not None:
                return None
            turn_start_seq = _compile_sequence(ln[len("自己的回合开始时，"):], cd, repo)
            if turn_start_seq is None or turn_start_seq.has_target_action or not _check_en_block_consistency(turn_start_seq, en_base):
                return None
            deps |= turn_start_seq.deps
            crest_deps |= turn_start_seq.crest_deps
            idx += 1
        elif ln.startswith("自己的回合结束时，"):
            if turn_end_seq is not None:
                return None
            turn_end_seq = _compile_sequence(ln[len("自己的回合结束时，"):], cd, repo)
            if turn_end_seq is None or turn_end_seq.has_target_action or not _check_en_block_consistency(turn_end_seq, en_base):
                return None
            deps |= turn_end_seq.deps
            crest_deps |= turn_end_seq.crest_deps
            idx += 1
        elif ln.startswith("对手的回合结束时，"):
            if opp_turn_end_seq is not None:
                return None
            opp_turn_end_seq = _compile_sequence(ln[len("对手的回合结束时，"):], cd, repo)
            if opp_turn_end_seq is None or opp_turn_end_seq.has_target_action or not _check_en_block_consistency(opp_turn_end_seq, en_base):
                return None
            deps |= opp_turn_end_seq.deps
            crest_deps |= opp_turn_end_seq.crest_deps
            idx += 1
        elif em := re.match(r"^(?:费用(\d+))?【启动】(.+)$", ln):
            if engage_seq is not None or not cd.card_type.is_amulet:
                return None
            engage_cost = int(em.group(1) or 0)
            engage_seq = _compile_sequence(em.group(2).strip(), cd, repo)
            if engage_seq is None or not _check_en_block_consistency(engage_seq, en_base):
                return None
            deps |= engage_seq.deps
            crest_deps |= engage_seq.crest_deps
            idx += 1
        elif enh_m := re.match(r"^【爆能强化_(\d+)】(.+)$", ln):
            if enhance_cost is not None:
                return None
            enhance_cost = int(enh_m.group(1))
            enhance_seq = _compile_sequence(enh_m.group(2).strip(), cd, repo)
            if enhance_seq is None or not _check_en_block_consistency(enhance_seq, en_base):
                return None
            # Only combine enhance target if non-targeted or matches existing play target
            if enhance_seq.has_target_action:
                return None
            deps |= enhance_seq.deps
            crest_deps |= enhance_seq.crest_deps
            idx += 1
        elif cd.card_type == CardType.SPELL:
            sp_seq = _compile_sequence(ln, cd, repo)
            if sp_seq is None or not _check_en_block_consistency(sp_seq, en_base):
                return None
            deps |= sp_seq.deps
            crest_deps |= sp_seq.crest_deps
            spell_parts.append(sp_seq)
            idx += 1
        else:
            return None

    # 3. Parse <ev> blocks
    evo_seq: Optional[_CompiledSeq] = None
    evo_same_as_fanfare = False
    for ev_raw in ev_blocks:
        for raw_ln in ev_raw.replace("<hr>", "\n").splitlines():
            ln = raw_ln.strip()
            if not ln or _is_passive_ignorable_line(ln):
                continue
            if ln in ("【进化时】发动与【入场曲】相同的能力。", "本随从进化时，发动与【入场曲】相同的能力。"):
                if fanfare_seq is None or modes:
                    return None
                evo_same_as_fanfare = True
            else:
                if ln.startswith("【进化时】"):
                    body = ln[len("【进化时】"):]
                elif ln.startswith("本随从进化时，"):
                    body = ln[len("本随从进化时，"):]
                else:
                    return None
                if evo_seq is not None or evo_same_as_fanfare:
                    return None
                evo_seq = _compile_sequence(body, cd, repo)
                if evo_seq is None or not _check_en_block_consistency(evo_seq, en_ev):
                    return None
                deps |= evo_seq.deps
                crest_deps |= evo_seq.crest_deps

    # 4. Parse <sev> blocks
    sevo_seq: Optional[_CompiledSeq] = None
    sevo_same_as_fanfare = False
    for sev_raw in sev_blocks:
        for raw_ln in sev_raw.replace("<hr>", "\n").splitlines():
            ln = raw_ln.strip()
            if not ln or _is_passive_ignorable_line(ln):
                continue
            if ln in ("【超进化时】发动与【入场曲】相同的能力。", "本随从超进化时，发动与【入场曲】相同的能力。"):
                if fanfare_seq is None or modes:
                    return None
                sevo_same_as_fanfare = True
            else:
                if ln.startswith("【超进化时】"):
                    body = ln[len("【超进化时】"):]
                elif ln.startswith("本随从超进化时，"):
                    body = ln[len("本随从超进化时，"):]
                else:
                    return None
                if sevo_seq is not None or sevo_same_as_fanfare:
                    return None
                sevo_seq = _compile_sequence(body, cd, repo)
                if sevo_seq is None or not _check_en_block_consistency(sevo_seq, en_sev):
                    return None
                deps |= sevo_seq.deps
                crest_deps |= sevo_seq.crest_deps

    # 5. Assemble play handler & target cleanly
    if cd.card_type == CardType.SPELL and len(spell_parts) > 1:
        # Combine multiple spell lines carefully (at most 1 targeted line)
        tgt_lines = [sp for sp in spell_parts if sp.has_target_action]
        if len(tgt_lines) > 1:
            return None
        base_play_target = tgt_lines[0].target if tgt_lines else "none"

        def _combined_spell(eng: BydEngine, pid: int, u: Optional[CardInstance], tid: Optional[int], parts=spell_parts) -> None:
            for sp in parts:
                if eng.state.phase.value == "GAME_OVER":
                    break
                sp.fn(eng, pid, u, tid)

        fanfare_seq = _CompiledSeq(fn=_combined_spell, target=base_play_target, has_target_action=(_spec_key(base_play_target) != "none"))

    if cd.card_type == CardType.SPELL and len(spell_parts) == 1:
        fanfare_seq = spell_parts[0]

    play_target: str | TargetSpec = "none"
    if modes:
        play_target = modes[0][1].target
    elif fanfare_seq is not None:
        play_target = fanfare_seq.target

    if evo_same_as_fanfare:
        evo_seq = fanfare_seq
    if sevo_same_as_fanfare:
        sevo_seq = fanfare_seq

    on_play_fn = None
    if modes or fanfare_seq is not None or enhance_seq is not None:
        def _on_play(
            eng: BydEngine,
            pid: int,
            u: CardInstance,
            tid: Optional[int],
            mode: Optional[int],
            enh: bool,
            *,
            modes_list=modes,
            base_seq=fanfare_seq,
            enh_fn=(enhance_seq.fn if enhance_seq else None),
        ) -> None:
            if modes_list and mode is not None and 0 <= mode < len(modes_list):
                modes_list[mode][1].fn(eng, pid, u, tid)
            elif base_seq is not None:
                base_seq.fn(eng, pid, u, tid)
            if enh and enh_fn is not None and eng.state.phase.value != "GAME_OVER":
                enh_fn(eng, pid, u, tid)

        on_play_fn = _on_play

    on_accel_fn = None
    if accel_handlers:
        def _on_accel(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], cost: int, handlers=accel_handlers) -> None:
            seq = handlers.get(cost)
            if seq is not None:
                seq.fn(eng, pid, u, tid)

        on_accel_fn = _on_accel

    on_cryst_fn = None
    if cryst_on_play is not None:
        on_cryst_fn = lambda eng, pid, u, tid, cost, fn=cryst_on_play.fn: fn(eng, pid, u, tid)

    on_evo_fn = (lambda eng, pid, u, tid, fn=evo_seq.fn: fn(eng, pid, u, tid)) if evo_seq else None
    on_sevo_fn = (lambda eng, pid, u, t1, t2, fn=sevo_seq.fn: fn(eng, pid, u, t1)) if sevo_seq else None
    evo_target = evo_seq.target if evo_seq else "none"
    sevo_target = sevo_seq.target if sevo_seq else "none"

    if (
        on_play_fn is None
        and on_accel_fn is None
        and on_cryst_fn is None
        and cryst_on_lw is None
        and cryst_eng_seq is None
        and on_evo_fn is None
        and on_sevo_fn is None
        and lw_seq is None
        and strike_seq is None
        and clash_seq is None
        and turn_start_seq is None
        and turn_end_seq is None
        and opp_turn_end_seq is None
        and engage_seq is None
        and spellboost_delta == 0
    ):
        return None

    script = CardScript(
        enhance_cost=enhance_cost,
        accelerate_options=tuple(sorted(accel_opts)),
        crystallize_options=tuple(sorted(cryst_opts)),
        modes=tuple(label for label, _ in modes),
        play_target=play_target,
        evolve_target=evo_target,
        super_evolve_target=sevo_target,
        engage_cost=engage_cost,
        engage_target=(engage_seq.target if engage_seq else "none"),
        crystallize_on_last_words=(lambda eng, pid, u, fn=cryst_on_lw.fn: fn(eng, pid, u, None)) if cryst_on_lw else None,
        crystallize_engage_cost=cryst_eng_cost,
        crystallize_engage_target=cryst_eng_tgt,
        crystallize_on_engage=(lambda eng, pid, u, tid, fn=cryst_eng_seq.fn: fn(eng, pid, u, tid)) if cryst_eng_seq else None,
        on_play=on_play_fn,
        on_accelerate=on_accel_fn,
        on_crystallize=on_cryst_fn,
        on_engage=(lambda eng, pid, u, tid, fn=engage_seq.fn: fn(eng, pid, u, tid)) if engage_seq else None,
        on_evolve=on_evo_fn,
        on_super_evolve=on_sevo_fn,
        on_strike=(lambda eng, pid, u, def_u, fn=strike_seq.fn: fn(eng, pid, u, def_u.instance_id if def_u else None)) if strike_seq else None,
        on_clash=(lambda eng, pid, u, opp_u, fn=clash_seq.fn: fn(eng, pid, u, opp_u.instance_id)) if clash_seq else None,
        on_last_words=(lambda eng, pid, u, fn=lw_seq.fn: fn(eng, pid, u, None)) if lw_seq else None,
        on_owner_turn_start=(lambda eng, pid, u, fn=turn_start_seq.fn: fn(eng, pid, u, None)) if turn_start_seq else None,
        on_owner_turn_end=(lambda eng, pid, u, fn=turn_end_seq.fn: fn(eng, pid, u, None)) if turn_end_seq else None,
        on_opp_turn_end=(lambda eng, pid, u, fn=opp_turn_end_seq.fn: fn(eng, pid, u, None)) if opp_turn_end_seq else None,
        on_spellboost=(lambda eng, pid, c, d=spellboost_delta: eng.modify_card_cost(c, d)) if spellboost_delta != 0 else None,
    )
    return script, deps, crest_deps


def register_auto_scripts(repo: Optional[CardRepository] = None) -> dict[str, Any]:
    """Strictly compile all unambiguous Tier-1 Crests, Tokens, and Cards into `CARD_SCRIPTS`."""
    r = repo or CardRepository.default()
    en_cards, en_specs = _load_en_texts()

    crests_added = 0
    tokens_added = 0
    cards_added = 0
    cross_lang_aborts: list[int] = []

    all_cards = [c for c in r.all_cards() if c.in_official_pool]
    crest_cards = [c for c in all_cards if c.card_type == CardType.CREST]

    # Helper to resolve iterative token/card dependency waves
    def _compile_pool(candidates: list[CardData]) -> int:
        added_total = 0
        while True:
            wave_added = 0
            for c in candidates:
                if c.base_id in CARD_SCRIPTS or is_card_implemented(c.base_id, r):
                    continue
                if c.card_type in (CardType.CREST, CardType.FAITH):
                    continue
                # If card grants an uncompiled Crest of its own (e.g. 绮罗星 <-> 纹章：绮罗星), try coupled compile!
                coupled_crests: dict[int, CrestScript] = {}
                for se in c.specific_effects:
                    if int(se.get("specific_effect_type") or 0) == 1:
                        sid = int(se.get("card_id") or 0)
                        if sid and sid not in CREST_SCRIPTS:
                            cr_cd = r.maybe_get(sid)
                            if cr_cd is not None:
                                cr_sc = _compile_crest_from_data(cr_cd, r, en_specs.get(sid, ""), allow_deps={c.base_id})
                                if cr_sc is not None:
                                    coupled_crests[sid] = cr_sc
                for sid, cr_sc in coupled_crests.items():
                    CREST_SCRIPTS[sid] = cr_sc
                res = _try_compile_card(c, r, en_cards.get(c.base_id, ""), en_specs)
                ok = False
                if res is not None:
                    sc, deps, crest_deps = res
                    if not any(not is_card_implemented(did, r) for did in deps if did != c.base_id) and not any(
                        cid not in CREST_SCRIPTS for cid in crest_deps
                    ):
                        register_card(c.base_id, sc)
                        wave_added += 1
                        ok = True
                if not ok:
                    for sid in coupled_crests:
                        CREST_SCRIPTS.pop(sid, None)
                else:
                    nonlocal crests_added
                    crests_added += len(coupled_crests)
            added_total += wave_added
            if wave_added == 0:
                break
        return added_total

    # Pass 1: Compile independent Crests first
    for c in crest_cards:
        if c.base_id in CREST_SCRIPTS:
            continue
        csc = _compile_crest_from_data(c, r, en_specs.get(c.base_id, ""))
        if csc is not None:
            register_crest(c.base_id, csc)
            crests_added += 1

    # Pass 2: Compile Token cards first
    tokens = [c for c in all_cards if c.is_token and c.card_type != CardType.CREST]
    tokens_added = _compile_pool(tokens)

    # Pass 3: Run another Crest pass now that tokens exist (e.g. Crests summoning tokens)
    for c in crest_cards:
        if c.base_id in CREST_SCRIPTS:
            continue
        csc = _compile_crest_from_data(c, r, en_specs.get(c.base_id, ""))
        if csc is not None:
            register_crest(c.base_id, csc)
            crests_added += 1

    # Pass 4: Compile remaining non-token cards + any dependent tokens
    buildable = [c for c in all_cards if not c.is_token]
    cards_added = _compile_pool(buildable)
    tokens_added += _compile_pool(tokens)

    return {
        "crests_compiled": crests_added,
        "tokens_compiled": tokens_added,
        "cards_compiled": cards_added,
        "cross_lang_aborts": cross_lang_aborts,
        "total_card_scripts": len(CARD_SCRIPTS),
        "total_crest_scripts": len(CREST_SCRIPTS),
    }
