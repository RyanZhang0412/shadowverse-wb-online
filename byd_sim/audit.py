"""3-layer Ground-Truth Consistency & Per-Card Sandbox Feasibility Audit.

Layers:
  1. Static Contract Audit against official `chs.json`, `en.json`, and `ModeSkillText.json`:
     Verifies every implemented card's registered `CardScript` / `CrestScript` / `FaithScript`
     matches declared Engage, Fusion, Enhance, Mode, SpecificEffect, Related ID, and
     cross-language targeting/random contracts.
  2. Coverage Report:
     Exact script implementation breakdown across overall pool, crafts, and sets (Basic..Set 10).
  3. Per-Card Sandbox Smoke Execution:
     Exercises every implemented card inside a live `BydEngine` across Normal Play, Modes,
     Enhance, Accelerate/Crystallize, Evolve, Super-Evolve, Engage, Last Words, Turn End,
     `clone()`, `json.dumps(to_dict())`, and full state invariants.

CLI:
    python -m byd_sim.audit
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Optional

import byd_sim.cards as cards_mod
from byd_sim.core import (
    CARD_SCRIPTS,
    CREST_SCRIPTS,
    FAITH_SCRIPTS,
    ID_EARTH_ESSENCE,
    MAX_BOARD,
    MAX_CRESTS,
    MAX_HAND,
    MAX_PP,
    Action,
    ActionType,
    BydEngine,
    Keyword,
    Phase,
    get_script,
    is_card_implemented,
    serialize_target_spec,
)
from byd_sim.data import OFFICIAL_EN_PATH, ROOT, CardData, CardRepository, CardType, Craft

_TAG_RE = re.compile(r"</?(?:color=[^>]+|color|b|i|nobr|ridx(?:=\d+)?)>", re.I)
_EV_RE = re.compile(r"<ev>(.*?)</ev>", re.S)
_SEV_RE = re.compile(r"<sev>(.*?)</sev>", re.S)
_ENH_RE = re.compile(r"【爆能强化_(\d+)】")


def _clean_text(s: str) -> str:
    return _TAG_RE.sub("", s or "")


def _split_blocks(raw: str) -> tuple[str, str, str]:
    ev = "\n".join(_EV_RE.findall(raw or ""))
    sev = "\n".join(_SEV_RE.findall(raw or ""))
    base = _SEV_RE.sub("", _EV_RE.sub("", raw or ""))
    return _clean_text(base), _clean_text(ev), _clean_text(sev)


def _load_mode_counts() -> dict[int, int]:
    path = ROOT / "_unpack" / "master" / "all" / "ModeSkillText.json"
    if not path.exists():
        return {}
    rows = json.loads(path.read_text(encoding="utf-8"))
    by_card: dict[int, set[int]] = {}
    for row in rows:
        if int(row.get("TimingIndex", 0)) == 1:
            by_card.setdefault(int(row["CardId"]), set()).add(int(row["ModeIndex"]))
    return {cid: len(idxs) for cid, idxs in by_card.items()}


def _load_en_map() -> dict[int, str]:
    out: dict[int, str] = {}
    if not OFFICIAL_EN_PATH.exists():
        return out
    data = json.loads(OFFICIAL_EN_PATH.read_text(encoding="utf-8"))
    for cid_str, rec in (data.get("cards") or {}).items():
        common = rec.get("common") or {}
        try:
            out[int(cid_str)] = common.get("skill_text") or ""
        except ValueError:
            continue
    return out


def check_state_invariants(eng: BydEngine) -> list[str]:
    """Verify fundamental Shadowverse: Worlds Beyond rules invariants on `eng`."""
    errs: list[str] = []
    seen_ids: set[int] = set()
    for pid in (0, 1):
        p = eng.player(pid)
        if not (0 <= p.life <= p.max_life):
            errs.append(f"P{pid} life out of range: {p.life}/{p.max_life}")
        if not (0 <= p.pp <= MAX_PP):
            errs.append(f"P{pid} pp out of range: {p.pp}")
        if not (0 <= p.max_pp <= MAX_PP):
            errs.append(f"P{pid} max_pp out of range: {p.max_pp}")
        if len(p.hand) > MAX_HAND:
            errs.append(f"P{pid} hand > {MAX_HAND}: {len(p.hand)}")
        if len(p.board) > MAX_BOARD:
            errs.append(f"P{pid} board > {MAX_BOARD}: {len(p.board)}")
        if len(p.crests) > MAX_CRESTS:
            errs.append(f"P{pid} crests > {MAX_CRESTS}: {len(p.crests)}")
        if p.ep not in (0, 1, 2) or p.sep not in (0, 1, 2):
            errs.append(f"P{pid} invalid EP/SEP: {p.ep}/{p.sep}")
        c_names = [c.name for c in p.crests]
        if len(c_names) != len(set(c_names)):
            errs.append(f"P{pid} duplicate crest names: {c_names}")
        f_names = [f.name for f in p.faiths]
        if len(f_names) != len(set(f_names)):
            errs.append(f"P{pid} duplicate faith names: {f_names}")
        for u in p.board:
            if u.owner != pid:
                errs.append(f"P{pid} board unit wrong owner: {u.owner}")
            if u.card_type == CardType.FOLLOWER:
                if u.life <= 0:
                    errs.append(f"P{pid} dead follower on board: {u.name} ({u.life})")
                if u.life > u.max_life:
                    errs.append(f"P{pid} follower life > max_life: {u.name}")
                if u.atk < 0:
                    errs.append(f"P{pid} follower atk < 0: {u.name}")
            if (u.keywords & (Keyword.EARTH_SIGIL | Keyword.EVIDENCE)) and u.stack_count < 1:
                errs.append(f"P{pid} stackable amulet stack < 1: {u.name}")
        for zone_name, cards in (("deck", p.deck), ("hand", p.hand), ("board", p.board)):
            for card in cards:
                if card.instance_id in seen_ids:
                    errs.append(f"duplicate instance_id {card.instance_id} in P{pid}.{zone_name}")
                seen_ids.add(card.instance_id)
    return errs


def run_static_audit(repo: Optional[CardRepository] = None) -> dict[str, Any]:
    """Audit all implemented official cards against MasterMemory, chs.json, and en.json contracts."""
    r = repo or CardRepository.default()
    mode_counts = _load_mode_counts()
    en_texts = _load_en_map()

    pool = [
        c for c in r.all_cards()
        if c.in_official_pool and c.card_type in (CardType.FOLLOWER, CardType.AMULET, CardType.AMULET_COUNTDOWN, CardType.SPELL)
    ]
    deck_legal = [c for c in pool if c.is_deck_legal]
    tokens = [c for c in pool if c.is_token]

    violations: list[dict[str, Any]] = []
    by_craft: dict[str, dict[str, int]] = {
        cr.name: {"total": 0, "implemented": 0}
        for cr in (Craft.FOREST, Craft.SWORD, Craft.RUNE, Craft.DRAGON, Craft.ABYSS, Craft.HAVEN, Craft.PORTAL, Craft.NEUTRAL)
    }
    by_set: dict[int, dict[str, Any]] = {}
    backlog_keywords: Counter[str] = Counter()

    impl_deck_legal = 0
    impl_tokens = 0

    for c in pool:
        impl = is_card_implemented(c.base_id, r)
        if c.is_deck_legal:
            by_craft[c.craft.name]["total"] += 1
            s_entry = by_set.setdefault(c.card_set_id, {"name": c.card_set_name, "total": 0, "implemented": 0})
            s_entry["total"] += 1
            if impl:
                impl_deck_legal += 1
                by_craft[c.craft.name]["implemented"] += 1
                s_entry["implemented"] += 1
            else:
                for kw in c.skill_keywords:
                    backlog_keywords[kw] += 1
        elif c.is_token and impl:
            impl_tokens += 1

        if not impl:
            continue

        sc = get_script(c.base_id)
        base_txt, ev_txt, sev_txt = _split_blocks(c.raw_skill_text or c.skill_text)

        # 1. Related / SpecificEffect link integrity
        for rid in c.related_ids:
            if r.maybe_get(rid) is None:
                violations.append({"base_id": c.base_id, "name": c.name, "rule": f"missing related_id {rid}"})
        for se in c.specific_effects:
            sid = int(se.get("card_id") or 0)
            stype = int(se.get("specific_effect_type") or 0)
            if stype == 1 and sid not in CREST_SCRIPTS:
                violations.append({"base_id": c.base_id, "name": c.name, "rule": f"unregistered Crest specific_effect {sid}"})
            elif stype == 4 and sid not in FAITH_SCRIPTS:
                violations.append({"base_id": c.base_id, "name": c.name, "rule": f"unregistered Faith specific_effect {sid}"})
            elif stype == 2 and not sc.crystallize_options:
                violations.append({"base_id": c.base_id, "name": c.name, "rule": f"missing crystallize_options for {sid}"})
            elif stype == 3 and not sc.accelerate_options:
                violations.append({"base_id": c.base_id, "name": c.name, "rule": f"missing accelerate_options for {sid}"})

        # 2. Engage check
        if "【启动】" in base_txt and sc.on_engage is None:
            violations.append({"base_id": c.base_id, "name": c.name, "rule": "declares 【启动】 without on_engage"})

        # 3. Fusion check
        if "【融合】" in base_txt and (sc.fusion_validator is None or sc.fusion_apply is None):
            violations.append({"base_id": c.base_id, "name": c.name, "rule": "declares 【融合】 without fusion hooks"})

        # 4. Enhance tier check (single-tier base enhance declared in text)
        declared_enh = {int(x) for x in _ENH_RE.findall(base_txt)}
        if declared_enh:
            scripted_enh = set(sc.all_enhance_costs())
            if not declared_enh.issubset(scripted_enh):
                violations.append({
                    "base_id": c.base_id,
                    "name": c.name,
                    "rule": f"declared Enhance {sorted(declared_enh)} missing from CardScript {sorted(scripted_enh)}",
                })

        # 5. Mode check + ModeSkillText master ground truth
        if "【模式】选择1个能力发动" in base_txt:
            if len(sc.modes) < 2:
                violations.append({"base_id": c.base_id, "name": c.name, "rule": "declares 【模式】 with < 2 modes"})
            expected_modes = mode_counts.get(c.base_id)
            if expected_modes is not None and len(sc.modes) != expected_modes:
                violations.append({
                    "base_id": c.base_id,
                    "name": c.name,
                    "rule": f"ModeSkillText expects {expected_modes} modes, got {len(sc.modes)}",
                })

        # 6. Cross-language EN target consistency check
        en_raw = en_texts.get(c.base_id, "")
        if en_raw:
            en_base, en_ev, en_sev = _split_blocks(en_raw)
            if serialize_target_spec(sc.play_target) != "none" and not sc.modes:
                low = en_base.lower()
                if "random" in low and ("select " not in low and "choose " not in low):
                    violations.append({
                        "base_id": c.base_id,
                        "name": c.name,
                        "rule": "play_target is player-selected, but EN base text says random without select/choose",
                    })
            if serialize_target_spec(sc.evolve_target) != "none":
                chk = en_base if "same as fanfare" in en_ev.lower() else en_ev
                low = chk.lower()
                if chk and "random" in low and ("select " not in low and "choose " not in low):
                    violations.append({
                        "base_id": c.base_id,
                        "name": c.name,
                        "rule": "evolve_target is player-selected, but EN evolve text says random without select/choose",
                    })

    return {
        "total_pool": len(pool),
        "total_deck_legal": len(deck_legal),
        "implemented_deck_legal": impl_deck_legal,
        "total_tokens": len(tokens),
        "implemented_tokens": impl_tokens,
        "total_crest_scripts": len(CREST_SCRIPTS),
        "total_faith_scripts": len(FAITH_SCRIPTS),
        "by_craft": by_craft,
        "by_set": by_set,
        "backlog_top_keywords": backlog_keywords.most_common(12),
        "violations": violations,
    }


def _make_sandbox_engine(bid: int, repo: CardRepository) -> BydEngine:
    eng = BydEngine(
        list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK),
        list(cards_mod.SWORD_MIDRANGE_DECK),
        craft0=Craft.PORTAL,
        craft1=Craft.SWORD,
        seed=7000 + (bid % 997),
        repo=repo,
        skip_mulligan=True,
    )
    # Fast-forward cleanly to P0 T10 for full PP/EP/SEP unlock
    while not (eng.state.active_player == 0 and eng.player(0).turn_count == 10):
        eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))
    p0, p1 = eng.player(0), eng.player(1)
    p0.life = 15
    p1.life = 20
    p0.hand.clear()
    p0.board.clear()
    p1.board.clear()
    p0.pp = 10
    p0.max_pp = 10
    p0.ep = 2
    p0.sep = 2
    p0.evolved_this_turn = False
    p0.cemetery = [10021110] * 12
    p0.destroyed_followers = [10021110, 10001120]
    if len(p0.deck) < 12:
        p0.deck.extend(eng._make_instance(10021110, 0) for _ in range(12))

    # Rich target fixtures (keep P0 board <= 3 so normal followers can always be played onto P0 board)
    eng.summon_token(1, 90021120, 1)    # enemy 2/2 follower
    eng.summon_token(1, 90021110, 1)    # enemy 1/1 follower (for life<=1 / atk<=1 filters)
    eng.summon_token(1, 10001210, 1)    # enemy amulet
    eng.summon_token(0, 90021110, 1)    # ally follower
    eng.add_earth_sigil(0, 3)           # ally Earth Sigil(3)
    eng.add_evidence(0, 2, base_id=90001210)  # ally Evidence(2)
    eng.add_to_hand(0, cards_mod.ID_ATTACK_ARTIFACT, 1)
    eng.add_to_hand(0, cards_mod.ID_CASTLE_ARTIFACT, 1)
    eng.add_to_hand(0, 90071210, 1)
    return eng


def _verify_step(eng: BydEngine, act: Action, stage: str) -> None:
    eng.step(act)
    errs = check_state_invariants(eng)
    if errs:
        raise AssertionError(f"{stage} violated invariants: {errs}")
    dup = eng.clone()
    json.dumps(dup.to_dict(), ensure_ascii=False)


def run_sandbox_smoke_test(repo: Optional[CardRepository] = None) -> dict[str, Any]:
    """Execute every implemented official card inside a rich sandbox match and check invariants."""
    r = repo or CardRepository.default()
    targets = [
        c for c in r.all_cards()
        if c.in_official_pool
        and c.card_type in (CardType.FOLLOWER, CardType.AMULET, CardType.AMULET_COUNTDOWN, CardType.SPELL)
        and is_card_implemented(c.base_id, r)
    ]

    tested = 0
    failures: list[dict[str, Any]] = []

    for c_def in targets:
        bid = c_def.base_id
        sc = get_script(bid)
        stage = "init"
        try:
            # 1. Normal play (all modes if applicable) + Evolve/Super-Evolve/Engage/LastWords/TurnEnd
            eng = _make_sandbox_engine(bid, r)
            p0 = eng.player(0)
            inst = eng._make_instance(bid, 0)
            if inst.cost > 10:
                inst.cost = 10  # Simulate spellboosted affordability
            if not inst.cant_play:
                p0.hand.insert(0, inst)
                play_acts = [a for a in eng.legal_actions() if a.action_type == ActionType.PLAY_CARD and a.hand_index == 0]
                if not play_acts:
                    raise AssertionError(f"Expected legal PLAY_CARD action at 10 PP (eff_cost={eng.effective_card_cost(0, inst)})")
                stage = "play_normal"
                _verify_step(eng, play_acts[0], stage)

                if len(sc.modes) >= 2:
                    for m_idx in range(1, len(sc.modes)):
                        eng_m = _make_sandbox_engine(bid, r)
                        cm = eng_m._make_instance(bid, 0)
                        if cm.cost > 10:
                            cm.cost = 10
                        eng_m.player(0).hand.insert(0, cm)
                        m_acts = [
                            a for a in eng_m.legal_actions()
                            if a.action_type == ActionType.PLAY_CARD and a.hand_index == 0 and a.mode_index == m_idx
                        ]
                        if not m_acts:
                            raise AssertionError(f"Missing legal PLAY_CARD for mode {m_idx}")
                        stage = f"play_mode_{m_idx}"
                        _verify_step(eng_m, m_acts[0], stage)

            # 2. Enhance play check (when an affordable Enhance tier <= 10 exists)
            enh_tiers = [ec for ec in sc.all_enhance_costs() if ec <= 10]
            if enh_tiers and eng.state.phase == Phase.MAIN:
                eng_e = _make_sandbox_engine(bid, r)
                ce = eng_e._make_instance(bid, 0)
                eng_e.player(0).hand.insert(0, ce)
                eng_e.player(0).pp = 10
                e_acts = [a for a in eng_e.legal_actions() if a.action_type == ActionType.PLAY_CARD and a.hand_index == 0]
                if e_acts:
                    stage = f"play_enhance_{max(enh_tiers)}"
                    _verify_step(eng_e, e_acts[0], stage)

            # 3. Accelerate / Crystallize low-PP check
            if sc.accelerate_options or sc.crystallize_options:
                alt_costs = [x[0] for x in sc.accelerate_options] + [x[0] for x in sc.crystallize_options]
                alt_pp = max(alt_costs)
                if alt_pp < c_def.cost:
                    eng_a = _make_sandbox_engine(bid, r)
                    ca = eng_a._make_instance(bid, 0)
                    eng_a.player(0).hand.insert(0, ca)
                    eng_a.player(0).pp = alt_pp
                    a_acts = [a for a in eng_a.legal_actions() if a.action_type == ActionType.PLAY_CARD and a.hand_index == 0]
                    if not a_acts:
                        raise AssertionError(f"Expected Accel/Cryst play at {alt_pp} PP")
                    stage = f"play_alt_{alt_pp}"
                    _verify_step(eng_a, a_acts[0], stage)
                    if eng_a.state.phase == Phase.MAIN:
                        cryst_unit = next((u for u in eng_a.player(0).board if u.base_id == bid and u.extra.get("_is_crystallize")), None)
                        if cryst_unit is not None and sc.crystallize_on_engage is not None:
                            eng_a.player(0).pp = 10
                            c_eng_acts = [a for a in eng_a.legal_actions() if a.action_type == ActionType.ENGAGE and a.source_id == cryst_unit.instance_id]
                            if c_eng_acts:
                                stage = "engage_crystallize"
                                _verify_step(eng_a, c_eng_acts[0], stage)

            # 4. Evolve / Super-Evolve / Engage / Last Words / Turn End on unit
            if eng.state.phase == Phase.MAIN and c_def.card_type != CardType.SPELL:
                unit = next((u for u in p0.board if u.base_id == bid), None)
                if unit is None and len(p0.board) < MAX_BOARD:
                    unit = eng.summon_token(0, bid, 1)[0]
                if unit is not None and unit.card_type == CardType.FOLLOWER:
                    if sc.on_evolve:
                        p0.evolved_this_turn = False
                        evo_acts = [a for a in eng.legal_actions() if a.action_type == ActionType.EVOLVE and a.source_id == unit.instance_id]
                        if evo_acts:
                            stage = "evolve"
                            _verify_step(eng, evo_acts[0], stage)
                    if sc.on_super_evolve and eng.state.phase == Phase.MAIN and len(p0.board) < MAX_BOARD:
                        unit2 = eng.summon_token(0, bid, 1)[0]
                        p0.evolved_this_turn = False
                        sevo_acts = [a for a in eng.legal_actions() if a.action_type == ActionType.SUPER_EVOLVE and a.source_id == unit2.instance_id]
                        if sevo_acts:
                            stage = "super_evolve"
                            _verify_step(eng, sevo_acts[0], stage)
                if unit is not None and unit.card_type.is_amulet and sc.on_engage and eng.state.phase == Phase.MAIN:
                    p0.pp = 10
                    eng_acts = [a for a in eng.legal_actions() if a.action_type == ActionType.ENGAGE and a.source_id == unit.instance_id]
                    if eng_acts:
                        stage = "engage"
                        _verify_step(eng, eng_acts[0], stage)
                if eng.state.phase == Phase.MAIN:
                    stage = "end_turn"
                    _verify_step(eng, Action(ActionType.END_TURN, player=0), stage)
                if eng.state.phase == Phase.MAIN and unit is not None and p0.find_board(unit.instance_id) is not None:
                    stage = "destroy_lw"
                    eng.destroy_card(unit, reason="audit_cleanup", resolve_now=True)
                    errs = check_state_invariants(eng)
                    if errs:
                        raise AssertionError(f"destroy_lw violated invariants: {errs}")

            tested += 1
        except Exception as exc:
            failures.append({
                "base_id": bid,
                "name": c_def.name,
                "stage": stage,
                "error": f"{type(exc).__name__}: {exc}",
            })

    return {
        "tested": tested,
        "total_targets": len(targets),
        "failures": failures,
    }


def main() -> int:
    repo = CardRepository.default()
    static_rep = run_static_audit(repo)
    smoke_rep = run_sandbox_smoke_test(repo)

    dl_tot = static_rep["total_deck_legal"]
    dl_imp = static_rep["implemented_deck_legal"]
    tk_tot = static_rep["total_tokens"]
    tk_imp = static_rep["implemented_tokens"]
    print("=== BYD Rules & Card Effect Audit Report ===")
    print(f"Deck-legal cards : {dl_imp}/{dl_tot} ({dl_imp / dl_tot:.1%})")
    print(f"Official tokens  : {tk_imp}/{tk_tot} ({tk_imp / tk_tot:.1%})")
    print(f"Crests / Faiths  : {static_rep['total_crest_scripts']} Crests / {static_rep['total_faith_scripts']} Faiths")
    print(f"Static violations: {len(static_rep['violations'])}")
    print(f"Sandbox tested   : {smoke_rep['tested']}/{smoke_rep['total_targets']}, failures={len(smoke_rep['failures'])}")
    print("\n--- By Craft (Deck-Legal) ---")
    for cr, st in static_rep["by_craft"].items():
        pct = st["implemented"] / st["total"] if st["total"] else 0.0
        print(f"  {cr:8s}: {st['implemented']:3d}/{st['total']:3d} ({pct:5.1%})")
    print("\n--- By Set (Deck-Legal) ---")
    for sid in sorted(static_rep["by_set"]):
        st = static_rep["by_set"][sid]
        pct = st["implemented"] / st["total"] if st["total"] else 0.0
        print(f"  {sid} {st['name']:10s}: {st['implemented']:3d}/{st['total']:3d} ({pct:5.1%})")

    if static_rep["violations"]:
        print("\n[STATIC VIOLATIONS]")
        for v in static_rep["violations"][:20]:
            print(" ", v)
    if smoke_rep["failures"]:
        print("\n[SANDBOX FAILURES]")
        for f in smoke_rep["failures"][:20]:
            print(" ", f)

    return 1 if (static_rep["violations"] or smoke_rep["failures"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
