"""Adversarial edge-case tests, full card-script coverage, and 200-game invariant fuzzer.

Designed specifically to stress-test `BydEngine` and catch subtle rule bugs across all
79 official Shadowverse: Worlds Beyond rules, target validation, overflow accounting,
keyword interactions, multi-turn state invariants, clone determinism, and JSON output.
"""
from __future__ import annotations

import json
import random
import unittest

import byd_sim.cards as cards_mod
from byd_sim.core import (
    CARD_SCRIPTS,
    ID_EARTH_ESSENCE,
    MAX_BOARD,
    MAX_CRESTS,
    MAX_HAND,
    MAX_PP,
    TRIBE_UNDEAD,
    Action,
    ActionType,
    BydEngine,
    CardScript,
    Keyword,
    Phase,
)
from byd_sim.data import CardType, Craft


def _make_eng(seed: int = 1, skip_mulligan: bool = True) -> BydEngine:
    return BydEngine(
        list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK),
        list(cards_mod.SWORD_MIDRANGE_DECK),
        craft0=Craft.PORTAL,
        craft1=Craft.SWORD,
        seed=seed,
        skip_mulligan=skip_mulligan,
    )


def _advance_to(eng: BydEngine, pid: int, turn: int) -> None:
    guard = 0
    while not (eng.state.active_player == pid and eng.player(pid).turn_count == turn):
        if eng.state.phase == Phase.GAME_OVER:
            raise AssertionError(f"Game ended early before P{pid} T{turn}: {eng.state.win_reason}")
        eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))
        guard += 1
        if guard > 60:
            raise AssertionError("Guard exceeded in _advance_to")


def _assert_state_invariants(tc: unittest.TestCase, eng: BydEngine, context: str = "") -> None:
    seen_ids: set[int] = set()
    for pid in (0, 1):
        p = eng.player(pid)
        tc.assertGreaterEqual(p.life, 0, f"{context} P{pid} life < 0")
        tc.assertLessEqual(p.life, p.max_life, f"{context} P{pid} life > max_life")
        tc.assertGreaterEqual(p.pp, 0, f"{context} P{pid} pp < 0")
        tc.assertLessEqual(p.pp, MAX_PP, f"{context} P{pid} pp > MAX_PP")
        tc.assertGreaterEqual(p.max_pp, 0, f"{context} P{pid} max_pp < 0")
        tc.assertLessEqual(p.max_pp, MAX_PP, f"{context} P{pid} max_pp > MAX_PP")
        tc.assertLessEqual(len(p.hand), MAX_HAND, f"{context} P{pid} hand > MAX_HAND")
        tc.assertLessEqual(len(p.board), MAX_BOARD, f"{context} P{pid} board > MAX_BOARD")
        tc.assertLessEqual(len(p.crests), MAX_CRESTS, f"{context} P{pid} crests > MAX_CRESTS")
        tc.assertIn(p.ep, (0, 1, 2), f"{context} P{pid} invalid ep={p.ep}")
        tc.assertIn(p.sep, (0, 1, 2), f"{context} P{pid} invalid sep={p.sep}")
        tc.assertGreaterEqual(p.rally_count, 0, f"{context} P{pid} negative rally")
        tc.assertGreaterEqual(p.evolve_count, 0, f"{context} P{pid} negative evolve_count")

        # Unique Crest and Faith names
        crest_names = [c.name for c in p.crests]
        tc.assertEqual(len(crest_names), len(set(crest_names)), f"{context} duplicate crests {crest_names}")
        faith_names = [f.name for f in p.faiths]
        tc.assertEqual(len(faith_names), len(set(faith_names)), f"{context} duplicate faiths {faith_names}")

        # Board unit health / stat / stack invariants
        for u in p.board:
            tc.assertEqual(u.owner, pid, f"{context} board unit wrong owner")
            if u.card_type == CardType.FOLLOWER:
                tc.assertGreater(u.life, 0, f"{context} dead follower {u.name} left on board")
                tc.assertLessEqual(u.life, u.max_life, f"{context} follower life > max_life")
                tc.assertGreaterEqual(u.atk, 0, f"{context} follower atk < 0")
            if u.keywords & (Keyword.EARTH_SIGIL | Keyword.EVIDENCE):
                tc.assertGreaterEqual(u.stack_count, 1, f"{context} stackable amulet stack < 1")

        # Globally unique instance_ids across deck, hand, board
        for zone_name, cards in (("deck", p.deck), ("hand", p.hand), ("board", p.board)):
            for c in cards:
                tc.assertNotIn(
                    c.instance_id,
                    seen_ids,
                    f"{context} duplicate instance_id {c.instance_id} in P{pid}.{zone_name}",
                )
                seen_ids.add(c.instance_id)


class TestAdversarialValidation(unittest.TestCase):
    """Ensure `step()` strictly rejects every illegal target, timing, and resource misuse."""

    def test_any_enemy_and_lloyd_lure_strict_validation(self):
        eng = _make_eng(seed=101)
        lloyd = eng.summon_token(0, cards_mod.ID_LLOYD, 1)[0]
        other = eng.summon_token(0, 10171110, 1)[0]
        eng.step(Action(ActionType.END_TURN, 0))

        p1 = eng.player(1)
        p1.pp = 7
        p1.max_pp = 7
        p1.hand.clear()
        eng.add_to_hand(1, 10123310, 1)  # 触手撕咬 (7c any_enemy)

        # Must reject None, leader (-1), and non-Lloyd follower
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=None))
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=-1))
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=other.instance_id))

        # Targeting Lloyd succeeds!
        eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=lloyd.instance_id))
        self.assertEqual(lloyd.life, 1)

    def test_any_enemy_rejects_aura_and_ambush_followers(self):
        eng = _make_eng(seed=102)
        aura_u = eng.summon_token(0, cards_mod.ID_ARTIFACT_OMEGA, 1)[0]  # has AURA
        ambush_u = eng.summon_token(0, 90021120, 1)[0]
        ambush_u.keywords |= Keyword.AMBUSH
        eng.step(Action(ActionType.END_TURN, 0))

        p1 = eng.player(1)
        p1.pp = 7
        p1.hand.clear()
        eng.add_to_hand(1, 10123310, 1)  # 触手撕咬

        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=aura_u.instance_id))
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=ambush_u.instance_id))
        # Leader (-1) IS legal because no Lloyd is present
        eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0, target_id=-1))
        self.assertEqual(eng.player(0).life, 15)

    def test_follower_fanfare_requires_target_when_available_but_allows_none_when_empty(self):
        eng = _make_eng(seed=103)
        p0 = eng.player(0)
        p0.pp = 6
        p0.hand.clear()
        eng.add_to_hand(0, 10123120, 1)  # 瓦路兹 (enemy_follower)

        foe = eng.summon_token(1, 90021120, 1)[0]
        # Targetable enemy exists -> target_id=None MUST fail
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=None))

        # Make foe untargetable (Aura) -> now no targetable enemy exists -> target_id=None MUST succeed!
        foe.keywords |= Keyword.AURA
        eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=None))
        self.assertEqual(len(p0.board), 1)
        self.assertEqual(p0.board[0].base_id, 10123120)

    def test_evolve_and_super_evolve_target_validation(self):
        eng = _make_eng(seed=104)
        _advance_to(eng, 0, 7)  # P0 T7: both Evo and SEvo unlocked
        p0 = eng.player(0)
        p0.board.clear()
        eng.player(1).board.clear()

        sylvia = eng.summon_token(0, 10173120, 1)[0]
        f1 = eng.summon_token(1, 90021120, 1)[0]
        f2 = eng.summon_token(1, 90021120, 1)[0]
        aura_f = eng.summon_token(1, cards_mod.ID_ARTIFACT_OMEGA, 1)[0]

        # Duplicate target (f1, f1) rejected
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=sylvia.instance_id, target_id=f1.instance_id, target_id_2=f1.instance_id))
        # Aura target rejected
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=sylvia.instance_id, target_id=f1.instance_id, target_id_2=aura_f.instance_id))
        # Only 1 target when 2 valid targets exist rejected
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=sylvia.instance_id, target_id=f1.instance_id, target_id_2=None))

        # With 1 Lloyd + 2 other enemies: Lloyd forces ONLY 1 valid target (Lloyd)!
        lloyd = eng.summon_token(1, cards_mod.ID_LLOYD, 1)[0]
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=sylvia.instance_id, target_id=lloyd.instance_id, target_id_2=f1.instance_id))
        # Choosing ONLY Lloyd succeeds and destroys ONLY Lloyd!
        eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=sylvia.instance_id, target_id=lloyd.instance_id, target_id_2=None))
        self.assertIsNone(eng.player(1).find_board(lloyd.instance_id))
        self.assertIsNotNone(eng.player(1).find_board(f1.instance_id))
        self.assertIsNotNone(eng.player(1).find_board(f2.instance_id))

    def test_engage_rejects_amulet_target_and_double_engage(self):
        eng = _make_eng(seed=105)
        p0 = eng.player(0)
        p0.board.clear()
        p0.pp = 5
        guild = eng.summon_token(0, 10002210, 1)[0]  # 冒险者公会 (engage_target=ally_follower)
        other_amu = eng.summon_token(0, 10001210, 1)[0]  # 侦探的放大镜 (Amulet, NOT follower!)
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.ENGAGE, 0, source_id=guild.instance_id, target_id=other_amu.instance_id))

        # Earth Essence engages once/turn; 2nd engage same turn MUST fail
        ess = eng.summon_token(0, ID_EARTH_ESSENCE, 1)[0]
        eng.step(Action(ActionType.ENGAGE, 0, source_id=ess.instance_id))
        self.assertEqual(ess.stack_count, 2)
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.ENGAGE, 0, source_id=ess.instance_id))

    def test_fusion_once_per_turn_and_transform_chain_rules(self):
        eng = _make_eng(seed=106)
        p0 = eng.player(0)
        p0.hand.clear()
        # Alpha fuses Beta (does not transform yet) -> fused_this_turn=True -> cannot fuse Gamma same turn!
        eng.add_to_hand(0, cards_mod.ID_ARTIFACT_ALPHA, 1)
        eng.add_to_hand(0, cards_mod.ID_ARTIFACT_BETA, 1)
        eng.add_to_hand(0, cards_mod.ID_ARTIFACT_GAMMA, 1)
        eng.step(Action(ActionType.FUSE, 0, hand_index=0, indices=(1,)))
        self.assertTrue(p0.hand[0].fused_this_turn)
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.FUSE, 0, hand_index=0, indices=(1,)))

        # Next turn: fusing a duplicate Beta into Alpha MUST fail, while Gamma succeeds -> Omega!
        eng.step(Action(ActionType.END_TURN, 0))
        eng.step(Action(ActionType.END_TURN, 1))
        eng.add_to_hand(0, cards_mod.ID_ARTIFACT_BETA, 1)
        beta_idx = next(i for i, c in enumerate(p0.hand) if c.base_id == cards_mod.ID_ARTIFACT_BETA)
        alpha_idx = next(i for i, c in enumerate(p0.hand) if c.base_id == cards_mod.ID_ARTIFACT_ALPHA)
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.FUSE, 0, hand_index=alpha_idx, indices=(beta_idx,)))
        gamma_idx = next(i for i, c in enumerate(p0.hand) if c.base_id == cards_mod.ID_ARTIFACT_GAMMA)
        eng.step(Action(ActionType.FUSE, 0, hand_index=alpha_idx, indices=(gamma_idx,)))
        self.assertEqual(p0.hand[alpha_idx].base_id, cards_mod.ID_ARTIFACT_OMEGA)


class TestSubtleOfficialRuleEdges(unittest.TestCase):
    """Deep edge-case coverage of the 79 official Shadowverse: Worlds Beyond rules."""

    def test_bonus_pp_carryover_past_turn5_and_turn10_cap(self):
        eng = _make_eng(seed=201)
        # P2 skips Bonus PP completely during T1..T5 -> arrives at T6 with BOTH charges!
        _advance_to(eng, 1, 6)
        p1 = eng.player(1)
        self.assertEqual(p1.bonus_pp_charges_now(), 2)
        self.assertTrue(p1.can_use_bonus_pp())

        # Use 1st charge on T6 (6 -> 7 PP), cannot use 2nd charge same turn
        eng.step(Action(ActionType.USE_BONUS_PP, 1))
        self.assertEqual(p1.pp, 7)
        self.assertEqual(p1.bonus_pp_charges_now(), 1)
        self.assertFalse(p1.can_use_bonus_pp())
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.USE_BONUS_PP, 1))

        # On T10 at 10/10 PP: cannot waste Bonus PP while PP == 10!
        _advance_to(eng, 1, 10)
        self.assertEqual(p1.pp, 10)
        self.assertEqual(p1.bonus_pp_charges_now(), 1)
        self.assertFalse(p1.can_use_bonus_pp())
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.USE_BONUS_PP, 1))

        # After playing an 8c card (10 -> 2 PP), Bonus PP IS usable (2 -> 3 PP = 11 total PP turn!)
        p1.hand.clear()
        p1.board.clear()
        eng.add_to_hand(1, 10123140, 1)  # 阿玛利亚 (8c)
        eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=0))
        self.assertEqual(p1.pp, 2)
        self.assertTrue(p1.can_use_bonus_pp())
        eng.step(Action(ActionType.USE_BONUS_PP, 1))
        self.assertEqual(p1.pp, 3)
        self.assertEqual(p1.bonus_pp_charges_now(), 0)

    def test_ep_sep_unlock_turns_and_shared_lock_and_effect_evolve(self):
        eng = _make_eng(seed=202)
        # Chronological order: P1 T3 -> P0 T4 -> P1 T4 -> P0 T5 -> P1 T5 -> P0 T6 -> P1 T6 -> P0 T7
        _advance_to(eng, 1, 3)
        self.assertFalse(eng.player(1).evolve_unlocked())
        _advance_to(eng, 0, 4)
        self.assertFalse(eng.player(0).evolve_unlocked())
        _advance_to(eng, 1, 4)
        self.assertTrue(eng.player(1).evolve_unlocked())
        self.assertFalse(eng.player(1).super_evolve_unlocked())
        _advance_to(eng, 0, 5)
        self.assertTrue(eng.player(0).evolve_unlocked())
        self.assertFalse(eng.player(0).super_evolve_unlocked())
        _advance_to(eng, 1, 5)
        self.assertFalse(eng.player(1).super_evolve_unlocked())
        _advance_to(eng, 0, 6)
        self.assertFalse(eng.player(0).super_evolve_unlocked())
        _advance_to(eng, 1, 6)
        self.assertTrue(eng.player(1).super_evolve_unlocked())
        _advance_to(eng, 0, 7)
        self.assertTrue(eng.player(0).super_evolve_unlocked())

        # Effect evolve does NOT spend EP or set evolved_this_turn!
        eng.player(0).board.clear()
        u1 = eng.summon_token(0, 90021120, 1)[0]
        u2 = eng.summon_token(0, 90021120, 1)[0]
        eng.evolve_by_effect(u1)
        self.assertTrue(u1.evolved)
        self.assertEqual(eng.player(0).ep, 2)
        self.assertFalse(eng.player(0).evolved_this_turn)

        # Manual Evolve uses shared lock -> cannot ALSO Super-Evolve same turn
        eng.step(Action(ActionType.EVOLVE, 0, source_id=u2.instance_id))
        self.assertEqual(eng.player(0).ep, 1)
        self.assertFalse(eng.player(0).can_super_evolve_now())
        u3 = eng.summon_token(0, 90021120, 1)[0]
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=u3.instance_id))

    def test_zero_atk_bane_defender_destroys_attacker_even_through_barrier(self):
        eng = _make_eng(seed=203)
        eng.player(0).board.clear()
        eng.player(1).board.clear()

        atk = eng.summon_token(0, 90021120, 1)[0]  # 2/2
        atk.summoned_this_turn = False
        atk.keywords |= Keyword.BARRIER
        zero_bane = eng.summon_token(1, 10001120, 1)[0]  # 0/2 Ward
        zero_bane.keywords |= Keyword.BANE

        eng.step(Action(ActionType.ATTACK, 0, source_id=atk.instance_id, target_id=zero_bane.instance_id))
        # Both die! Even though zero_bane had 0 ATK AND atk had Barrier, Bane still destroys atk!
        self.assertIsNone(eng.player(0).find_board(atk.instance_id))
        self.assertIsNone(eng.player(1).find_board(zero_bane.instance_id))

    def test_ward_restored_immediately_after_ambush_breaks(self):
        eng = _make_eng(seed=204)
        eng.player(0).board.clear()
        eng.player(1).board.clear()

        wa = eng.summon_token(0, 10001120, 1)[0]  # 0/2 Ward
        wa.atk = 2
        wa.summoned_this_turn = False
        wa.keywords |= Keyword.AMBUSH

        # While Ambush is active, P1 can ignore Ward and attack face
        eng.step(Action(ActionType.END_TURN, 0))
        stormer = eng.summon_token(1, 10021110, 1)[0]  # 1/1 Storm
        self.assertEqual(eng.enemy_attackable_targets(1, stormer), [-1])

        # Back to P0: wa attacks face -> loses Ambush!
        eng.step(Action(ActionType.END_TURN, 1))
        eng.step(Action(ActionType.ATTACK, 0, source_id=wa.instance_id, target_id=-1))
        self.assertFalse(bool(wa.keywords & Keyword.AMBUSH))
        self.assertTrue(bool(wa.keywords & Keyword.WARD))

        # Now on P1's turn, Ward IS active again -> P1 MUST attack wa, NOT face!
        eng.step(Action(ActionType.END_TURN, 0))
        self.assertEqual(eng.enemy_attackable_targets(1, stormer), [wa.instance_id])

    def test_super_evolve_asymmetry_and_lethal_blowback_stops_last_words(self):
        eng = _make_eng(seed=205)
        _advance_to(eng, 0, 7)
        p0, p1 = eng.player(0), eng.player(1)
        p0.board.clear()
        p1.board.clear()

        # 1) Super-Evolve attacker hitting enemy leader directly deals NO extra blowback!
        sevo_u = eng.summon_token(0, 10021110, 1)[0]  # 1/1 Storm
        eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=sevo_u.instance_id))  # 4/4
        hp_before = p1.life
        eng.step(Action(ActionType.ATTACK, 0, source_id=sevo_u.instance_id, target_id=-1))
        self.assertEqual(p1.life, hp_before - 4)  # Exact 4 dmg, no extra +1

        # 2) On OPP's turn, enemy attacks into P0's SEvo follower -> SEvo takes damage, NO blowback!
        eng.step(Action(ActionType.END_TURN, 0))
        hp0_before = p0.life
        hp1_before = p1.life
        kamikaze = eng.summon_token(1, 10021110, 1)[0]  # 1/1 Storm
        eng.step(Action(ActionType.ATTACK, 1, source_id=kamikaze.instance_id, target_id=sevo_u.instance_id))
        self.assertEqual(sevo_u.life, 3)  # Took 1 damage on opponent's turn!
        self.assertEqual(p0.life, hp0_before)
        self.assertEqual(p1.life, hp1_before)  # No blowback on opponent's turn!

        # 3) Lethal blowback immediately ends game BEFORE dead enemy's Last Words fires!
        eng.step(Action(ActionType.END_TURN, 1))
        p1.life = 1
        p1.hand.clear()
        bell = eng.summon_token(1, 10001120, 1)[0]  # 0/2 LW draw 1
        eng.step(Action(ActionType.ATTACK, 0, source_id=sevo_u.instance_id, target_id=bell.instance_id))
        self.assertEqual(eng.state.phase, Phase.GAME_OVER)
        self.assertEqual(eng.state.winner, 0)
        self.assertEqual(len(p1.hand), 0)  # Bell LW did NOT run after lethal blowback!

    def test_end_of_turn_trigger_chain_resolves_deaths_and_stops_on_lethal(self):
        # 1) Two Artifact Gammas vs 王室御用车夫 (LW: summon Knight 1/1):
        #    Gamma #1 kills Coachman -> LW spawns Knight -> Gamma #2 kills the newly spawned Knight!
        eng = _make_eng(seed=215)
        eng.player(0).board.clear()
        eng.player(1).board.clear()
        eng.summon_token(0, cards_mod.ID_ARTIFACT_GAMMA, 2)
        eng.summon_token(1, 10022110, 1)  # 王室御用车夫 (1/2, LW summons Knight)
        eng.step(Action(ActionType.END_TURN, 0))
        self.assertEqual(len(eng.player(1).board), 0, "Gamma #2 must wipe the Knight spawned by Coachman LW!")

        # 2) Lethal Artifact Beta EOT stops remaining EOT triggers immediately on GAME_OVER
        eng2 = _make_eng(seed=216)
        eng2.player(0).board.clear()
        eng2.player(0).hand.clear()
        eng2.player(1).life = 3
        eng2.summon_token(0, cards_mod.ID_ARTIFACT_BETA, 1)  # EOT 3 face -> lethal
        eng2.summon_token(0, 10072210, 1)                    # 人偶剧场 (EOT +1 puppet)
        eng2.step(Action(ActionType.END_TURN, 0))
        self.assertEqual(eng2.state.phase, Phase.GAME_OVER)
        self.assertEqual(eng2.state.winner, 0)
        self.assertEqual(len(eng2.player(0).hand), 0, "Puppet Theatre EOT must not run after lethal Beta!")

    def test_full_board_earth_sigil_merge_and_token_overflow_cemetery(self):
        eng = _make_eng(seed=206)
        p0 = eng.player(0)
        p0.board.clear()
        p0.hand.clear()
        p0.pp = 10
        p0.max_pp = 10

        # Fill 5 slots: 1 Earth Sigil + 4 Knights
        eng.summon_token(0, ID_EARTH_ESSENCE, 1)
        eng.summon_token(0, cards_mod.ID_KNIGHT, 4)
        self.assertEqual(len(p0.board), 5)

        # Playing another Earth Sigil from hand on a FULL 5-slot board MUST SUCCEED and merge stack!
        cem_before = len(p0.cemetery)
        eng.add_to_hand(0, ID_EARTH_ESSENCE, 1)
        eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0))
        self.assertEqual(len(p0.board), 5)
        self.assertEqual(p0.total_earth_sigils(), 2)
        self.assertEqual(len(p0.cemetery), cem_before)  # Merge banishes old -> 0 cemetery!

        # Playing a normal follower on a FULL 5-slot board MUST FAIL
        eng.add_to_hand(0, 10021110, 1)
        with self.assertRaises(ValueError):
            eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0))

        # Summoning 5 tokens on a FULL 5-slot board spawns 0 and adds 0 to Cemetery!
        cem_before = len(p0.cemetery)
        spawned = eng.summon_token(0, 90001110, 5)
        self.assertEqual(spawned, [])
        self.assertEqual(len(p0.board), 5)
        self.assertEqual(len(p0.cemetery), cem_before)

    def test_full_hand_overflow_cemetery_for_draw_add_bounce_and_copy(self):
        eng = _make_eng(seed=207)
        p0 = eng.player(0)
        p0.hand.clear()
        p0.board.clear()
        eng.add_to_hand(0, cards_mod.ID_PUPPET, 9)
        self.assertEqual(len(p0.hand), 9)
        cem0 = len(p0.cemetery)

        # Draw 2 -> both burned (+2 Cemetery)
        eng.draw_card(0, 2)
        self.assertEqual(len(p0.hand), 9)
        self.assertEqual(len(p0.cemetery), cem0 + 2)

        # add_to_hand 3 -> all 3 burned (+3 Cemetery)
        eng.add_to_hand(0, cards_mod.ID_PUPPET, 3)
        self.assertEqual(len(p0.hand), 9)
        self.assertEqual(len(p0.cemetery), cem0 + 5)

        # bounce_card at 9 hand -> leaves board and burns (+1 Cemetery)
        u = eng.summon_token(0, 90021120, 1)[0]
        self.assertIsNone(eng.bounce_card(u))
        self.assertEqual(len(p0.board), 0)
        self.assertEqual(len(p0.hand), 9)
        self.assertEqual(len(p0.cemetery), cem0 + 6)

        # copy_card to hand at 9 hand -> burns (+1 Cemetery)
        u2 = eng.summon_token(0, 90021120, 1)[0]
        self.assertIsNone(eng.copy_card(u2, 0, to_zone="hand"))
        self.assertEqual(len(p0.hand), 9)
        self.assertEqual(len(p0.cemetery), cem0 + 7)

    def test_crest_uniqueness_no_refresh_and_5_slot_cap(self):
        eng = _make_eng(seed=208)
        p0 = eng.player(0)
        c1 = eng.grant_crest(0, 10174112, countdown=3)
        c1.countdown = 1
        # Re-granting same crest must NOT duplicate or reset countdown back to 3!
        eng.grant_crest(0, 10174112, countdown=3)
        self.assertEqual(len(p0.crests), 1)
        self.assertEqual(p0.crests[0].countdown, 1)

        # Grant 4 more distinct synthetic crests -> hits cap 5; 6th is rejected
        for i in range(1, 5):
            eng.grant_crest(0, 999000 + i, countdown=2)
        self.assertEqual(len(p0.crests), 5)
        self.assertIsNone(eng.grant_crest(0, 999999, countdown=2))
        self.assertEqual(len(p0.crests), 5)

    def test_mutual_death_dual_last_words_and_once_per_turn_assassin(self):
        eng = _make_eng(seed=209)
        p0, p1 = eng.player(0), eng.player(1)
        p0.board.clear()
        p1.board.clear()
        p0.hand.clear()

        # Mutual death: 伊莉斯 (1/1 LW +过往核心) vs 王室御用车夫 (1/2 -> damaged to 1/1, LW summon 骑士)
        elise = eng.summon_token(0, 10171110, 1)[0]
        elise.summoned_this_turn = False
        coach = eng.summon_token(1, 10022110, 1)[0]
        coach.life = 1
        eng.step(Action(ActionType.ATTACK, 0, source_id=elise.instance_id, target_id=coach.instance_id))
        self.assertEqual(len(p0.board), 0)
        self.assertEqual([c.base_id for c in p0.hand], [cards_mod.ID_PAST_CORE])
        self.assertEqual([u.base_id for u in p1.board], [cards_mod.ID_KNIGHT])

        # 自动机械刺客 once-per-turn Bane check
        eng.summon_token(0, 10171140, 1)
        pup_a = eng.summon_token(0, cards_mod.ID_PUPPET, 1)[0]
        pup_b = eng.summon_token(0, cards_mod.ID_PUPPET, 1)[0]
        self.assertTrue(bool(pup_a.keywords & Keyword.BANE))
        self.assertFalse(bool(pup_b.keywords & Keyword.BANE))
        # Next turn: triggers once again!
        eng.step(Action(ActionType.END_TURN, 0))
        eng.step(Action(ActionType.END_TURN, 1))
        pup_c = eng.summon_token(0, cards_mod.ID_PUPPET, 1)[0]
        self.assertTrue(bool(pup_c.keywords & Keyword.BANE))

    def test_split_damage_preserves_order_across_transform(self):
        eng = _make_eng(seed=210)
        p1 = eng.player(1)
        p1.board.clear()
        f1 = eng.summon_token(1, cards_mod.ID_KNIGHT, 1)[0]           # slot 0 (1/1)
        f2 = eng.summon_token(1, cards_mod.ID_STEELCLAD_KNIGHT, 1)[0] # slot 1 (2/2)
        # Transform slot 0 into 4/4 (10123130 斯塔奇乌姆) -> must STILL be hit first by Split Damage!
        eng.transform_card(f1, 10123130)
        self.assertEqual(p1.board[0].instance_id, f1.instance_id)
        self.assertEqual(p1.board[0].life, 4)

        eng.split_damage(0, 5, include_leader=True)
        # 4 dmg kills slot 0, remaining 1 dmg hits slot 1 (2 -> 1), 0 hits leader!
        self.assertIsNone(p1.find_board(f1.instance_id))
        self.assertEqual(f2.life, 1)
        self.assertEqual(p1.life, 20)

    def test_multi_tier_enhance_triggers_all_tiers_up_to_paid(self):
        eng = _make_eng(seed=211)
        p0 = eng.player(0)
        bid = 10002110  # test script card
        old_sc = CARD_SCRIPTS.get(bid)
        fired: list[tuple[int, list[int]]] = []
        try:
            def _multi_play(e: BydEngine, pid: int, u, tid, mode, enh):
                tiers = []
                if e.last_enhance_tier >= 4:
                    tiers.append(4)
                if e.last_enhance_tier >= 7:
                    tiers.append(7)
                fired.append((e.last_enhance_tier, tiers))

            CARD_SCRIPTS[bid] = CardScript(enhance_costs=(4, 7), on_play=_multi_play)

            for pp_avail, expected_tier, expected_tiers, expected_left in (
                (3, 0, [], 0),  # base 3c? let's force card.cost=2 below
                (5, 4, [4], 1),
                (8, 7, [4, 7], 1),
            ):
                p0.hand.clear()
                p0.board.clear()
                p0.pp = pp_avail
                p0.max_pp = max(pp_avail, 8)
                c = eng._make_instance(bid, 0)
                c.cost = 2
                p0.hand.append(c)
                eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0))
                self.assertEqual(fired[-1], (expected_tier, expected_tiers))
                self.assertEqual(p0.pp, expected_left if pp_avail != 3 else 1)
        finally:
            if old_sc is None:
                CARD_SCRIPTS.pop(bid, None)
            else:
                CARD_SCRIPTS[bid] = old_sc

    def test_weighted_invocation_and_reanimate_and_filtered_draw_no_deckout(self):
        eng = _make_eng(seed=212)
        p0 = eng.player(0)
        # 1) Filtered draw on empty deck does NOT lose the game!
        p0.deck.clear()
        drawn = eng.draw_card(0, 2, predicate=lambda c: c.card_type == CardType.FOLLOWER)
        self.assertEqual(drawn, [])
        self.assertEqual(eng.state.phase, Phase.MAIN)

        # 2) Reanimate weighted probability + highest cost <= X + TRIBE_UNDEAD
        # Destroy 2x 10022110 (2c), 1x 10001120 (2c), 5x 10021110 (1c)
        p0.destroyed_followers = [10022110, 10022110, 10001120] + [10021110] * 5
        counts = {10022110: 0, 10001120: 0}
        for _ in range(240):
            p0.board.clear()
            u = eng.reanimate(0, 2)
            self.assertIsNotNone(u)
            self.assertIn(u.base_id, counts)  # Never 1c 10021110!
            self.assertTrue(u.has_tribe(TRIBE_UNDEAD))
            counts[u.base_id] += 1
        # Expected ~160 vs ~80 (2:1 ratio)
        self.assertGreater(counts[10022110], counts[10001120] + 20)

    def test_all_registered_card_scripts_execute_cleanly(self):
        """Smoke-test every single registered card script in `byd_sim/cards.py`."""
        exercised: set[int] = set()
        for bid, sc in list(CARD_SCRIPTS.items()):
            eng = _make_eng(seed=300 + (bid % 97))
            _advance_to(eng, 0, 10)
            p0, p1 = eng.player(0), eng.player(1)
            p0.hand.clear()
            p0.board.clear()
            p1.board.clear()
            p0.pp = 10
            p0.max_pp = 10
            p0.ep = 2
            p0.sep = 2
            p0.evolved_this_turn = False

            # Provide fodder targets and hand cards for every kind of card effect
            foe1 = eng.summon_token(1, 90021120, 1)[0]
            foe2 = eng.summon_token(1, 90021120, 1)[0]
            ally1 = eng.summon_token(0, 90021110, 1)[0]
            eng.add_to_hand(0, cards_mod.ID_ATTACK_ARTIFACT, 1)
            eng.add_to_hand(0, cards_mod.ID_CASTLE_ARTIFACT, 1)

            c = eng._make_instance(bid, 0)
            if not c.cant_play:
                p0.hand.insert(0, c)
                mode = 0 if sc.modes else None
                tgt = None
                if sc.play_target in ("enemy_follower", "any_enemy"):
                    tgt = foe1.instance_id
                elif sc.play_target == "ally_follower":
                    tgt = ally1.instance_id
                eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=tgt, mode_index=mode))
                # Also exercise Mode 1 if multi-mode
                if len(sc.modes) >= 2 and eng.state.phase == Phase.MAIN:
                    p0.pp = 10
                    p0.hand.insert(0, eng._make_instance(bid, 0))
                    if len(p0.board) < MAX_BOARD or c.card_type == CardType.SPELL:
                        eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=tgt, mode_index=1))

            # Exercise on_evolve / on_super_evolve / on_engage if present
            if eng.state.phase == Phase.MAIN:
                unit = next((u for u in p0.board if u.base_id == bid), None)
                if unit is None and eng.repo.get(bid).card_type != CardType.SPELL and len(p0.board) < MAX_BOARD:
                    unit = eng.summon_token(0, bid, 1)[0]
                if unit is not None and unit.card_type == CardType.FOLLOWER:
                    if sc.on_evolve:
                        evo_t = foe1.instance_id if (sc.evolve_target == "enemy_follower" and p1.find_board(foe1.instance_id)) else None
                        p0.evolved_this_turn = False
                        eng.step(Action(ActionType.EVOLVE, 0, source_id=unit.instance_id, target_id=evo_t))
                    if sc.on_super_evolve and len(p0.board) < MAX_BOARD:
                        unit2 = eng.summon_token(0, bid, 1)[0]
                        tgs = eng.enemy_targetable_followers(0)
                        t1 = tgs[0].instance_id if (sc.super_evolve_target != "none" and len(tgs) >= 1) else None
                        t2 = tgs[1].instance_id if (sc.super_evolve_target == "enemy_follower_2" and len(tgs) >= 2) else None
                        p0.evolved_this_turn = False
                        eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=unit2.instance_id, target_id=t1, target_id_2=t2))
                if unit is not None and unit.card_type.is_amulet and sc.on_engage:
                    p0.pp = 10
                    eng_t = None
                    if sc.engage_target == "enemy_follower" and p1.followers():
                        eng_t = p1.followers()[0].instance_id
                    elif sc.engage_target == "ally_follower" and p0.followers():
                        eng_t = p0.followers()[0].instance_id
                    if sc.engage_target == "none" or eng_t is not None:
                        eng.step(Action(ActionType.ENGAGE, 0, source_id=unit.instance_id, target_id=eng_t))

            _assert_state_invariants(self, eng, f"card_smoke({bid})")
            exercised.add(bid)

        self.assertEqual(exercised, set(CARD_SCRIPTS.keys()))
        self.assertGreaterEqual(len(exercised), 40)


class Test200GameInvariantFuzzer(unittest.TestCase):
    """200-game randomized full-match invariant fuzzer with clone determinism & JSON checks."""

    def _build_mixed_decks(self, variant: int) -> tuple[list[int], list[int], Craft, Craft]:
        if variant == 0:
            return list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK), list(cards_mod.SWORD_MIDRANGE_DECK), Craft.PORTAL, Craft.SWORD
        if variant == 1:
            return list(cards_mod.SWORD_MIDRANGE_DECK), list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK), Craft.SWORD, Craft.PORTAL
        if variant == 2:
            # Portalcraft expanded with 创造物充能, 改境的重启, 阿洛艾特, 洛拉米亚, 放大镜, 冒险者公会 + Faith
            d0 = (
                [10354112]  # Mode Faith!
                + list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK[:30])
                + [10171320, 10171320, 10172320, 10172320, 10173140, 10174130, 10001210, 10002210, ID_EARTH_ESSENCE, ID_EARTH_ESSENCE]
            )
            # Swordcraft expanded with 触手撕咬, 哥布林的偷袭, 放大镜, 冒险者公会 + Enhance Faith
            d1 = (
                [10624122]  # Enhance Faith!
                + list(cards_mod.SWORD_MIDRANGE_DECK[:32])
                + [10123310, 10123310, 10101310, 10101310, 10001210, 10002210, ID_EARTH_ESSENCE, ID_EARTH_ESSENCE]
            )
            return d0, d1, Craft.PORTAL, Craft.SWORD
        # Variant 3: Portal mirror
        return list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK), list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK), Craft.PORTAL, Craft.PORTAL

    def test_200_full_games_preserve_all_invariants_and_clone_determinism(self):
        total_steps = 0
        total_fusions = 0
        total_engages = 0
        total_evolves = 0
        total_sevos = 0
        total_bonus_pp = 0
        wins = {0: 0, 1: 0}

        for game_idx in range(200):
            rng = random.Random(10_000 + game_idx)
            d0, d1, c0, c1 = self._build_mixed_decks(game_idx % 4)
            eng = BydEngine(d0, d1, craft0=c0, craft1=c1, seed=50_000 + game_idx, skip_mulligan=False)

            # Randomized Mulligan subsets for both players
            for mp in (0, 1):
                swaps = tuple(i for i in range(4) if rng.random() < 0.45)
                eng.step(Action(ActionType.MULLIGAN, player=mp, indices=swaps))
                _assert_state_invariants(self, eng, f"g{game_idx}:mulligan:{mp}")

            steps = 0
            while eng.state.phase != Phase.GAME_OVER and steps < 450:
                pid = eng.state.active_player
                acts = eng.legal_actions()
                self.assertTrue(acts, f"g{game_idx} s{steps}: empty legal_actions")

                # Periodically verify ALL legal actions execute cleanly on clones + JSON serializes
                if steps % 25 == 0 and game_idx < 40:
                    payload = eng.to_dict()
                    json.dumps(payload, ensure_ascii=False)
                    sample_acts = acts if len(acts) <= 10 else rng.sample(acts, 10)
                    for probe in sample_acts:
                        c_eng = eng.clone()
                        c_eng.step(probe)
                        _assert_state_invariants(self, c_eng, f"g{game_idx}:probe:{probe.action_type}")

                # Exercise Fusion frequently when available!
                fusible = eng.fusible_options(pid)
                chosen: Action | None = None
                if fusible and rng.random() < 0.65:
                    opt = rng.choice(fusible)
                    mats = opt["valid_material_indices"]
                    if opt["multi_select"] and len(mats) >= 2 and rng.random() < 0.5:
                        picked_mats = tuple(sorted(rng.sample(mats, min(2, len(mats)))))
                    else:
                        picked_mats = (rng.choice(mats),)
                    # Double check alpha distinct material constraint when multi-selecting
                    host_c = eng.player(pid).hand[opt["host_index"]]
                    if host_c.base_id == cards_mod.ID_ARTIFACT_ALPHA and len(picked_mats) == 2:
                        m0 = eng.player(pid).hand[picked_mats[0]].base_id
                        m1 = eng.player(pid).hand[picked_mats[1]].base_id
                        if m0 == m1:
                            picked_mats = (picked_mats[0],)
                    chosen = Action(ActionType.FUSE, player=pid, hand_index=opt["host_index"], indices=picked_mats)
                    total_fusions += 1
                else:
                    non_end = [a for a in acts if a.action_type != ActionType.END_TURN]
                    if non_end and rng.random() < 0.90:
                        # Prioritize Engage / Bonus PP / Evolve / Super-Evolve slightly so all paths get heavy stress
                        priority = [
                            a for a in non_end
                            if a.action_type in (ActionType.ENGAGE, ActionType.USE_BONUS_PP, ActionType.SUPER_EVOLVE, ActionType.EVOLVE)
                        ]
                        chosen = rng.choice(priority) if (priority and rng.random() < 0.55) else rng.choice(non_end)
                    else:
                        chosen = Action(ActionType.END_TURN, player=pid)

                # Spot-check clone determinism (exact state parity after same step!)
                if steps == 12 and game_idx < 30:
                    dup = eng.clone()
                    eng.step(chosen)
                    dup.step(chosen)
                    self.assertEqual(eng.to_dict(), dup.to_dict(), f"g{game_idx}: clone determinism diverged!")
                else:
                    eng.step(chosen)

                if chosen.action_type == ActionType.ENGAGE:
                    total_engages += 1
                elif chosen.action_type == ActionType.EVOLVE:
                    total_evolves += 1
                elif chosen.action_type == ActionType.SUPER_EVOLVE:
                    total_sevos += 1
                elif chosen.action_type == ActionType.USE_BONUS_PP:
                    total_bonus_pp += 1

                _assert_state_invariants(self, eng, f"g{game_idx}:s{steps}:{chosen.action_type}")
                steps += 1
                total_steps += 1

            self.assertEqual(eng.state.phase, Phase.GAME_OVER, f"g{game_idx} did not terminate within 450 steps")
            self.assertIn(eng.state.winner, (0, 1))
            wins[eng.state.winner] += 1

        # Sanity bounds proving all major subsystems actually got heavily exercised across the 200 games
        self.assertGreater(total_steps, 10_000)
        self.assertGreater(total_fusions, 100)
        self.assertGreater(total_engages, 20)
        self.assertGreater(total_evolves, 100)
        self.assertGreater(total_sevos, 100)
        self.assertGreater(total_bonus_pp, 100)
        self.assertGreater(wins[0], 10)
        self.assertGreater(wins[1], 10)


if __name__ == "__main__":
    unittest.main()
