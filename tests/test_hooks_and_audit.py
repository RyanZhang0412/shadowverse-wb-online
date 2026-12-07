"""Unit tests for the low-level BydEngine hook layer, 3-layer audit, and official Q&A rulings."""
from __future__ import annotations

import unittest
from typing import Any

import byd_sim.cards as cards_mod
from byd_sim.audit import run_sandbox_smoke_test, run_static_audit
from byd_sim.core import (
    CARD_SCRIPTS,
    Action,
    ActionType,
    BydEngine,
    CardScript,
    Keyword,
    Phase,
    TargetSpec,
)
from byd_sim.data import CardRepository, CardType, Craft


def _make_eng(seed: int = 500) -> BydEngine:
    return BydEngine(
        list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK),
        list(cards_mod.SWORD_MIDRANGE_DECK),
        craft0=Craft.PORTAL,
        craft1=Craft.SWORD,
        seed=seed,
        skip_mulligan=True,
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


class TestStaticAndSandboxAudit(unittest.TestCase):
    def test_static_audit_zero_violations(self):
        repo = CardRepository.default()
        report = run_static_audit(repo)
        self.assertEqual(report["violations"], [], msg=str(report["violations"][:10]))
        self.assertGreaterEqual(report["implemented_deck_legal"], 200)
        self.assertEqual(report["total_faith_scripts"], 5)

    def test_sandbox_smoke_all_implemented_cards(self):
        repo = CardRepository.default()
        res = run_sandbox_smoke_test(repo)
        self.assertEqual(res["failures"], [], msg=str(res["failures"][:10]))
        self.assertGreaterEqual(res["tested"], 300)


class TestOfficialQARulings(unittest.TestCase):
    """Direct regression tests encoding official Cygames card Q&A rulings from chs.json."""

    def test_official_qa_nacreheim_evidence_banish_vs_destroy(self):
        # 11003210 理想国·涅格尔赫亚 Q&A #1 & #2:
        # 1) Merging a second Evidence card (90001210 神域的物证) banishes 11003210 -> triggers heal 2!
        eng = _make_eng(seed=501)
        p0 = eng.player(0)
        p0.board.clear()
        p0.hand.clear()
        p0.pp = 5
        p0.life = 14
        ev = eng.summon_token(0, 11003210, 1)[0]
        self.assertEqual(ev.stack_count, 1)
        cem_before = len(p0.cemetery)

        eng.add_to_hand(0, 90001210, 1)  # 神域的物证 (1c Evidence)
        eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0))
        self.assertEqual(p0.life, 16, "Evidence merge banishes old 11003210 -> heals 2 HP!")
        self.assertEqual(len(p0.board), 1)
        self.assertEqual(p0.board[0].base_id, 90001210)
        self.assertEqual(p0.board[0].stack_count, 2)
        self.assertEqual(len(p0.cemetery), cem_before, "Banish on merge must NOT increment Cemetery")

        # 2) Engaging 11003210 when Evidence=1 consumes it to 0 -> DESTROYED (Cemetery +1, NO heal 2!)
        p0.board.clear()
        p0.life = 14
        ev2 = eng.summon_token(0, 11003210, 1)[0]
        cem_before2 = len(p0.cemetery)
        eng.step(Action(ActionType.ENGAGE, 0, source_id=ev2.instance_id))
        self.assertEqual(p0.life, 14, "Evidence hitting 0 destroys (not banish) -> must NOT heal 2!")
        self.assertEqual(len(p0.board), 0)
        self.assertEqual(len(p0.cemetery), cem_before2 + 1)

    def test_official_qa_zero_heal_at_full_hp_triggers_heal_listener(self):
        # 10961110 条规成员 + official full-HP heal rule (0 actual HP restored still triggers LEADER_HEALED)
        eng = _make_eng(seed=502)
        p0 = eng.player(0)
        p0.board.clear()
        p0.life = 20
        reg = eng.summon_token(0, 10961110, 1)[0]
        self.assertFalse(reg.evolved)

        # Heal on opponent's turn must NOT evolve 条规成员 ("若为自己的回合")
        eng.step(Action(ActionType.END_TURN, 0))
        restored_opp = eng.heal_leader(0, 2)
        self.assertEqual(restored_opp, 0)
        self.assertFalse(reg.evolved)

        # Back to P0 turn: healing 1 at 20/20 HP restores 0 HP yet STILL triggers 条规成员 auto-evolve!
        eng.step(Action(ActionType.END_TURN, 1))
        ep_before = p0.ep
        restored_own = eng.heal_leader(0, 1)
        self.assertEqual(restored_own, 0)
        self.assertTrue(reg.evolved)
        self.assertEqual((reg.atk, reg.life), (4, 4))
        self.assertEqual(p0.ep, ep_before)

    def test_official_qa_fanfare_banish_prevents_enemy_enter_trigger(self):
        # 10224120 雷维翁超越者·尤里乌斯 Q&A:
        # Case A: Playing a normal follower while enemy Yurius stays on board triggers Yurius's stun + ping
        eng_a = _make_eng(seed=503)
        p0a, p1a = eng_a.player(0), eng_a.player(1)
        p0a.board.clear()
        p1a.board.clear()
        p0a.hand.clear()
        p0a.pp = 5
        p1a.life = 15
        eng_a.summon_token(1, 10224120, 1)  # Yurius on P1 board
        eng_a.add_to_hand(0, 10021110, 1)  # 须臾剑士 1c 1/1 Storm
        eng_a.step(Action(ActionType.PLAY_CARD, 0, hand_index=0))
        stormer = p0a.board[0]
        self.assertEqual(p0a.life, 19)
        self.assertEqual(p1a.life, 16)
        self.assertTrue(stormer.temp_cant_attack_until_opp_end)
        self.assertFalse(stormer.can_attack_leader())

        # Attack lock lasts until end of P0's turn ("对手的回合结束前"), clearing after P0's END_TURN!
        eng_a.step(Action(ActionType.END_TURN, 0))
        self.assertFalse(stormer.temp_cant_attack_until_opp_end)

        # Case B: Playing Odin (10204110) banishing Yurius via Fanfare prevents Yurius's UNIT_ENTER trigger!
        eng_b = _make_eng(seed=504)
        p0b, p1b = eng_b.player(0), eng_b.player(1)
        p0b.board.clear()
        p1b.board.clear()
        p0b.hand.clear()
        p0b.pp = 7
        p0b.max_pp = 7
        yurius = eng_b.summon_token(1, 10224120, 1)[0]
        eng_b.add_to_hand(0, 10204110, 1)  # 奥丁 7c 4/2 Storm
        eng_b.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=yurius.instance_id))
        self.assertIsNone(p1b.find_board(yurius.instance_id))
        odin = p0b.board[0]
        self.assertEqual(p0b.life, 20, "Yurius was banished during Fanfare -> must NOT deal 1 damage!")
        self.assertFalse(odin.temp_cant_attack_until_opp_end)
        self.assertTrue(odin.can_attack_leader(), "Odin retains Storm when Yurius was banished on play!")

    def test_official_qa_dimension_climb_hand_to_deck_preserves_cost_and_caps_pp(self):
        # 10134310 超越次元 Q&A #1 & #3:
        # 1) P1 at max_pp=9 uses Bonus PP -> pp=10 -> spends down to 0 -> D-Climb recovers to 9 (NOT 10!)
        # 2) Flame Destroyer returned from hand to deck keeps its Spellboosted cost & redraws before +5 spellboosts!
        eng = _make_eng(seed=505)
        _advance_to(eng, 1, 9)
        p1 = eng.player(1)
        self.assertEqual(p1.max_pp, 9)
        eng.step(Action(ActionType.USE_BONUS_PP, 1))
        self.assertEqual(p1.pp, 10)
        p1.pp = 0

        p1.hand.clear()
        p1.deck = [eng._make_instance(10021110, 1) for _ in range(4)]

        # Flame Destroyer (10c) spellboosted 3 times -> 7 -> playing D-Climb gives +1 (6) -> return/redraw keeps 6 -> +5 = 1!
        fd = eng._make_instance(10032120, 1)
        fd.cost = 7
        fd.spellboost_count = 3
        p1.hand.append(fd)

        dc = eng._make_instance(10134310, 1)
        dc.cost = 0
        p1.hand.append(dc)

        eng.step(Action(ActionType.PLAY_CARD, 1, hand_index=1))
        self.assertEqual(p1.pp, 9, "recover_pp must cap at max_pp (9), never Bonus-boosted 10")
        self.assertEqual(len(p1.hand), 5)
        redrawn_fd = next((c for c in p1.hand if c.base_id == 10032120), None)
        self.assertIsNotNone(redrawn_fd)
        self.assertEqual(redrawn_fd.cost, 1)
        self.assertEqual(redrawn_fd.spellboost_count, 9)

    def test_official_qa_super_evolve_in_hand_cost_reduction(self):
        # 10241110 庇护的智龙 (10c): reduces cost by 3 on ALLY_EVOLVED iff is_super=True
        eng = _make_eng(seed=506)
        _advance_to(eng, 0, 7)
        p0 = eng.player(0)
        p0.hand.clear()
        p0.board.clear()

        eng.add_to_hand(0, 10241110, 1)
        dragon = p0.hand[0]
        self.assertEqual(eng.effective_card_cost(0, dragon), 10)

        u1 = eng.summon_token(0, 90021120, 1)[0]
        u2 = eng.summon_token(0, 90021120, 1)[0]
        u3 = eng.summon_token(0, 90021120, 1)[0]

        # Normal evolve must NOT trigger super-evolve cost reduction
        eng.evolve_by_effect(u1, super_evolve=False)
        self.assertEqual(eng.effective_card_cost(0, dragon), 10)

        # Effect super-evolve + manual super-evolve reduce 10 -> 7 -> 4!
        eng.evolve_by_effect(u2, super_evolve=True)
        self.assertEqual(eng.effective_card_cost(0, dragon), 7)
        eng.step(Action(ActionType.SUPER_EVOLVE, 0, source_id=u3.instance_id))
        self.assertEqual(eng.effective_card_cost(0, dragon), 4)

    def test_discard_hook_and_attached_effects_clone_safety(self):
        eng = _make_eng(seed=507)
        p0 = eng.player(0)
        p1 = eng.player(1)
        p0.hand.clear()
        p0.board.clear()
        p1.life = 20
        p0.life = 15

        # 10644120 古旧天刀·波菈莱 discarded from hand summons self onto board
        eng.add_to_hand(0, 10644120, 1)
        eng.add_to_hand(0, 90044330, 1)  # 天刀深渊
        eng.discard_card(0, 0)
        self.assertEqual(len(p0.board), 1)
        self.assertEqual(p0.board[0].base_id, 10644120)

        # 90044330 天刀深渊 discarded from hand deals 1 enemy / heals 1 ally
        eng.discard_card(0, 0)
        self.assertEqual(p1.life, 19)
        self.assertEqual(p0.life, 16)

        # Attached effect: clone-safe, inherited by copy_card, cleared by bounce & transform
        knight = eng.summon_token(0, 90021120, 1)[0]
        eng.attach_effect(knight, "last_words_draw", count=2)
        dup_eng = eng.clone()
        dup_knight = dup_eng.player(0).find_board(knight.instance_id)
        hand_before = len(dup_eng.player(0).hand)
        dup_eng.destroy_card(dup_knight)
        self.assertEqual(len(dup_eng.player(0).hand), hand_before + 2)

        copied = eng.copy_card(knight, 0, to_zone="board")
        self.assertEqual(len(copied.attached_effects), 1)
        eng.transform_card(copied, 90021110)
        self.assertEqual(copied.attached_effects, [])

        bounced = eng.bounce_card(knight)
        self.assertIsNotNone(bounced)
        self.assertEqual(bounced.attached_effects, [])

    def test_hand_target_spec_and_dual_target_validation(self):
        bid_hand = 99990001
        bid_dual = 99990002
        old1 = CARD_SCRIPTS.get(bid_hand)
        old2 = CARD_SCRIPTS.get(bid_dual)
        seen: list[tuple[Any, ...]] = []
        try:
            CARD_SCRIPTS[bid_hand] = CardScript(
                play_target=TargetSpec(zone="hand", card_types=(CardType.FOLLOWER,), max_cost=5),
                on_play=lambda e, pid, u, tid, m, enh: seen.append(("HAND", e.last_action.hand_target_index)),
            )
            CARD_SCRIPTS[bid_dual] = CardScript(
                play_target=TargetSpec(zone="board", side="enemy", card_types=(CardType.FOLLOWER,), count=2),
                on_play=lambda e, pid, u, tid, m, enh: seen.append(("DUAL", tid, e.last_action.target_id_2)),
            )

            # Trick repo lookup ONLY by constructing instances from an existing repo template card then swapping base_id
            eng = _make_eng(seed=508)
            p0, p1 = eng.player(0), eng.player(1)
            p0.pp = 10
            p0.max_pp = 10
            p0.hand.clear()
            p0.board.clear()
            p1.board.clear()

            spell_h = eng._make_instance(10172310, 0)  # template Spell
            spell_h.base_id = bid_hand
            spell_h.cost = 1
            f_ok = eng._make_instance(90021120, 0)     # 1c follower (valid)
            f_big = eng._make_instance(10124120, 0)    # 6c follower (cost > 5 -> invalid)
            p0.hand.extend([spell_h, f_ok, f_big])

            acts = [a for a in eng.legal_actions() if a.action_type == ActionType.PLAY_CARD and a.hand_index == 0]
            self.assertEqual([a.hand_target_index for a in acts], [1])
            with self.assertRaises(ValueError):
                eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, hand_target_index=2))  # > 5c rejected
            with self.assertRaises(ValueError):
                eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, hand_target_index=0))  # self rejected
            eng.step(acts[0])
            self.assertEqual(seen[-1], ("HAND", 1))

            # Dual play target validation
            spell_d = eng._make_instance(10172310, 0)
            spell_d.base_id = bid_dual
            spell_d.cost = 1
            p0.hand.insert(0, spell_d)
            e1 = eng.summon_token(1, 90021120, 1)[0]
            e2 = eng.summon_token(1, 90021120, 1)[0]
            with self.assertRaises(ValueError):
                eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=e1.instance_id, target_id_2=e1.instance_id))
            with self.assertRaises(ValueError):
                eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=e1.instance_id, target_id_2=None))
            eng.step(Action(ActionType.PLAY_CARD, 0, hand_index=0, target_id=e1.instance_id, target_id_2=e2.instance_id))
            self.assertEqual(seen[-1], ("DUAL", e1.instance_id, e2.instance_id))
        finally:
            for bid, old in ((bid_hand, old1), (bid_dual, old2)):
                if old is None:
                    CARD_SCRIPTS.pop(bid, None)
                else:
                    CARD_SCRIPTS[bid] = old


if __name__ == "__main__":
    unittest.main()
