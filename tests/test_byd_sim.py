"""Comprehensive tests for the Shadowverse: Worlds Beyond (byd_sim) offline simulator."""
from __future__ import annotations

import random
import unittest

import byd_sim.cards as cards_mod
from byd_sim.core import Action, ActionType, BydEngine, Keyword, Phase
from byd_sim.data import CardRepository, CardType, Craft
from byd_sim.server import GameSession


def make_engine(seed: int = 123, skip_mulligan: bool = True) -> BydEngine:
    return BydEngine(
        list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK),
        list(cards_mod.SWORD_MIDRANGE_DECK),
        craft0=Craft.PORTAL,
        craft1=Craft.SWORD,
        seed=seed,
        skip_mulligan=skip_mulligan,
    )


class TestDataAndDecks(unittest.TestCase):
    def test_repo_fixes_types_and_crafts(self):
        repo = CardRepository.default()
        self.assertGreater(len(repo), 1000)
        # 10001210 侦探的放大镜 is Amulet (type 2), NOT Spell
        self.assertEqual(repo.get(10001210).card_type, CardType.AMULET)
        # 10121310 剑士的斩击 is Spell (type 4)
        self.assertEqual(repo.get(10121310).card_type, CardType.SPELL)
        # Portalcraft is class 7, Swordcraft is class 2
        self.assertEqual(repo.get(10174120).craft, Craft.PORTAL)
        self.assertEqual(repo.get(10124110).craft, Craft.SWORD)

    def test_preset_decks_are_40_valid_cards(self):
        repo = CardRepository.default()
        for deck in cards_mod.PRESET_DECKS.values():
            self.assertEqual(len(deck["cards"]), 40)
            for bid in deck["cards"]:
                cd = repo.get(bid)
                self.assertTrue(cd.name)


class TestBydCoreRules(unittest.TestCase):
    def test_mulligan_and_turn1_start(self):
        eng = make_engine(seed=7, skip_mulligan=False)
        self.assertEqual(eng.state.phase, Phase.MULLIGAN)
        self.assertEqual(len(eng.player(0).hand), 4)
        self.assertEqual(len(eng.player(1).hand), 4)

        eng.step(Action(ActionType.MULLIGAN, player=0, indices=(0, 2)))
        self.assertEqual(eng.state.phase, Phase.MULLIGAN)
        self.assertEqual(eng.state.mulligan_player, 1)
        self.assertEqual(len(eng.player(0).hand), 4)

        eng.step(Action(ActionType.MULLIGAN, player=1, indices=(1,)))
        self.assertEqual(eng.state.phase, Phase.MAIN)
        self.assertEqual(eng.state.active_player, 0)
        # P0 starts turn 1 and draws 1 card -> 5 cards, 1/1 PP
        self.assertEqual(len(eng.player(0).hand), 5)
        self.assertEqual(eng.player(0).pp, 1)
        self.assertEqual(eng.player(0).max_pp, 1)

    def test_bonus_pp_second_player_windows(self):
        eng = make_engine(seed=11)
        # P0 (first) cannot use bonus PP
        self.assertFalse(eng.player(0).can_use_bonus_pp())
        eng.step(Action(ActionType.END_TURN, player=0))

        # P1 turn 1: early bonus PP available -> PP 1 -> 2
        self.assertEqual(eng.state.active_player, 1)
        self.assertTrue(eng.player(1).can_use_bonus_pp())
        eng.step(Action(ActionType.USE_BONUS_PP, player=1))
        self.assertEqual(eng.player(1).pp, 2)
        self.assertFalse(eng.player(1).can_use_bonus_pp())

        # Advance to P1 turn 5 -> still no second bonus PP until T6
        while eng.player(1).turn_count < 5:
            eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))
        self.assertEqual(eng.state.active_player, 1)
        self.assertFalse(eng.player(1).can_use_bonus_pp())

        # Advance to P1 turn 6 -> late bonus PP unlocks!
        eng.step(Action(ActionType.END_TURN, player=1))
        eng.step(Action(ActionType.END_TURN, player=0))
        self.assertEqual(eng.player(1).turn_count, 6)
        self.assertTrue(eng.player(1).can_use_bonus_pp())
        eng.step(Action(ActionType.USE_BONUS_PP, player=1))
        self.assertEqual(eng.player(1).pp, 7)

    def test_super_evolve_immunity_and_blowback(self):
        eng = make_engine(seed=22)
        # Fast-forward to P1 turn 6 (Super-Evolve unlocked for P2 on T6)
        while not (eng.state.active_player == 1 and eng.player(1).turn_count == 6):
            eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))

        # Give P0 a 6/4 follower with Bane, and P1 a 2/2 follower
        foe = eng.summon_token(0, 10071130, 1)[0]  # 兽性铁人 4/9 毁灭 守护
        foe.life = 4
        ally = eng.summon_token(1, 10021110, 1)[0]  # 须臾剑士 1/1 疾驰
        ally.atk = 2
        ally.life = 2
        ally.max_life = 2

        # Super-Evolve ally -> 5/5, immune on owner's turn (even against Bane!), blowback 1 dmg on kill
        eng.step(Action(ActionType.SUPER_EVOLVE, player=1, source_id=ally.instance_id))
        self.assertTrue(ally.super_evolved)
        self.assertEqual(ally.atk, 5)
        self.assertEqual(ally.life, 5)

        p0_hp_before = eng.player(0).life
        eng.step(Action(ActionType.ATTACK, player=1, source_id=ally.instance_id, target_id=foe.instance_id))
        # Foe died, ally survived with FULL 5/5 despite 4 atk + Bane, and P0 took 1 blowback dmg!
        self.assertIsNone(eng.player(0).find_board(foe.instance_id))
        self.assertEqual(ally.life, 5)
        self.assertEqual(eng.player(0).life, p0_hp_before - 1)

    def test_barrier_blocks_damage_but_bane_still_destroys(self):
        eng = make_engine(seed=33)
        # 1) Barrier blocks normal combat damage completely
        normal_atk = eng.summon_token(0, 90021120, 1)[0]  # 2/2 no Bane
        normal_atk.summoned_this_turn = False
        shielded = eng.summon_token(1, 90021120, 1)[0]    # 2/2 + Barrier
        shielded.keywords |= Keyword.BARRIER

        eng.step(Action(ActionType.ATTACK, player=0, source_id=normal_atk.instance_id, target_id=shielded.instance_id))
        self.assertIsNotNone(eng.player(1).find_board(shielded.instance_id))
        self.assertEqual(shielded.life, 2)
        self.assertFalse(bool(shielded.keywords & Keyword.BARRIER))

        # 2) Official BYD Tips rule: Bane STILL destroys even when Barrier reduces damage to 0!
        bane_atk = eng.summon_token(0, 10071130, 1)[0]    # 4/9 Bane
        bane_atk.summoned_this_turn = False
        shielded2 = eng.summon_token(1, 90021120, 1)[0]   # 2/2 + Barrier
        shielded2.keywords |= Keyword.BARRIER

        eng.step(Action(ActionType.ATTACK, player=0, source_id=bane_atk.instance_id, target_id=shielded2.instance_id))
        self.assertIsNone(eng.player(1).find_board(shielded2.instance_id))

    def test_banish_and_split_damage(self):
        eng = make_engine(seed=34)
        # Banish skips Last Words and does NOT increment cemetery
        elise = eng.summon_token(0, 10171110, 1)[0]  # 谢幕曲加过往核心
        hand_before = len(eng.player(0).hand)
        cem_before = len(eng.player(0).cemetery)
        eng.banish_card(elise, reason="test")
        self.assertEqual(len(eng.player(0).board), 0)
        self.assertEqual(len(eng.player(0).hand), hand_before)
        self.assertEqual(len(eng.player(0).cemetery), cem_before)

        # Split damage: allocates earliest follower first, overflow goes to leader
        f1 = eng.summon_token(1, 90021110, 1)[0]  # 1/1
        f2 = eng.summon_token(1, 90021120, 1)[0]  # 2/2
        eng.split_damage(0, 5, include_leader=True)
        self.assertEqual(len(eng.player(1).board), 0)
        self.assertEqual(eng.player(1).life, 18)  # 5 - 1 - 2 = 2 overflow to leader

    def test_lloyd_lure_forces_enemy_spell_target(self):
        eng = make_engine(seed=44)
        # Put Lloyd + another follower on P0 board
        lloyd = eng.summon_token(0, cards_mod.ID_LLOYD, 1)[0]
        other = eng.summon_token(0, 10171110, 1)[0]
        eng.step(Action(ActionType.END_TURN, player=0))

        # P1 gets 剑士的斩击 (4c destroy enemy follower) and 4 PP
        p1 = eng.player(1)
        p1.pp = 4
        p1.hand.clear()
        eng.add_to_hand(1, 10121310, 1)

        targets = [a.target_id for a in eng.legal_actions() if a.action_type == ActionType.PLAY_CARD]
        self.assertEqual(targets, [lloyd.instance_id])
        self.assertNotIn(other.instance_id, targets)

    def test_albert_enhance_9_aoe_and_double_attack(self):
        eng = make_engine(seed=55)
        # Put two 2/2 enemies on P1 board
        eng.summon_token(1, cards_mod.ID_STEELCLAD_KNIGHT, 2)
        p0 = eng.player(0)
        p0.pp = 9
        p0.max_pp = 9
        p0.hand.clear()
        eng.add_to_hand(0, 10124110, 1)  # 阿尔贝尔 5c 3/5 疾驰 爆能9

        eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0))
        self.assertEqual(p0.pp, 0)
        # Both 2/2 knights wiped by 3 AOE
        self.assertEqual(len(eng.player(1).board), 0)
        albert = p0.board[0]
        self.assertEqual(albert.max_attacks_per_turn, 2)
        # Can hit leader twice for 6 total damage
        eng.step(Action(ActionType.ATTACK, player=0, source_id=albert.instance_id, target_id=-1))
        eng.step(Action(ActionType.ATTACK, player=0, source_id=albert.instance_id, target_id=-1))
        self.assertEqual(eng.player(1).life, 14)

    def test_artifact_fusion_full_chain_to_omega(self):
        eng = make_engine(seed=66)
        p0 = eng.player(0)
        p0.hand.clear()
        # 1) Future Core + Past Core -> Attack Artifact (3c 5/1 Rush)
        eng.add_to_hand(0, cards_mod.ID_FUTURE_CORE, 1)
        eng.add_to_hand(0, cards_mod.ID_PAST_CORE, 1)
        eng.step(Action(ActionType.FUSE, player=0, hand_index=0, indices=(1,)))
        self.assertEqual(len(p0.hand), 1)
        self.assertEqual(p0.hand[0].base_id, cards_mod.ID_ATTACK_ARTIFACT)

        # 2) Attack Artifact + 1c core -> Artifact Alpha (5c 3/5)
        eng.add_to_hand(0, cards_mod.ID_FUTURE_CORE, 1)
        eng.step(Action(ActionType.FUSE, player=0, hand_index=0, indices=(1,)))
        self.assertEqual(p0.hand[0].base_id, cards_mod.ID_ARTIFACT_ALPHA)

        # 3) Fuse Beta + Gamma into Alpha -> Omega (10c 10/10 Storm/Ward/Aura)
        eng.add_to_hand(0, cards_mod.ID_ARTIFACT_BETA, 1)
        eng.add_to_hand(0, cards_mod.ID_ARTIFACT_GAMMA, 1)
        eng.step(Action(ActionType.FUSE, player=0, hand_index=0, indices=(1, 2)))
        self.assertEqual(len(p0.hand), 1)
        omega = p0.hand[0]
        self.assertEqual(omega.base_id, cards_mod.ID_ARTIFACT_OMEGA)
        self.assertEqual(omega.atk, 10)
        self.assertTrue(bool(omega.keywords & Keyword.STORM))
        self.assertTrue(bool(omega.keywords & Keyword.WARD))
        self.assertTrue(bool(omega.keywords & Keyword.AURA))

    def test_orchis_puppets_and_opp_turn_end_self_destroy(self):
        eng = make_engine(seed=77)
        while not (eng.state.active_player == 0 and eng.player(0).turn_count == 8):
            eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))

        p0 = eng.player(0)
        p0.hand.clear()
        p0.board.clear()
        eng.add_to_hand(0, 10174120, 1)  # 迈进之心·奥契丝 (8c)
        eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0))
        # Orchis + Lloyd on board; Lloyd should have Storm & Bane from Orchis!
        self.assertEqual(len(p0.board), 2)
        orchis, lloyd = p0.board[0], p0.board[1]
        self.assertEqual(lloyd.base_id, cards_mod.ID_LLOYD)
        self.assertTrue(bool(lloyd.keywords & Keyword.STORM))
        self.assertTrue(bool(lloyd.keywords & Keyword.BANE))

        # Super-Evolve Orchis -> summons 2 Enhanced Puppets with Storm + Bane
        eng.step(Action(ActionType.SUPER_EVOLVE, player=0, source_id=orchis.instance_id))
        self.assertEqual(len(p0.board), 4)
        puppets = [u for u in p0.board if u.base_id == cards_mod.ID_ENHANCED_PUPPET]
        self.assertEqual(len(puppets), 2)
        for pup in puppets:
            self.assertTrue(bool(pup.keywords & Keyword.STORM))
            self.assertTrue(bool(pup.keywords & Keyword.BANE))

        # End P0 turn (puppets still alive), then end P1 turn -> puppets self-destroy!
        eng.step(Action(ActionType.END_TURN, player=0))
        self.assertEqual(len([u for u in p0.board if u.base_id == cards_mod.ID_ENHANCED_PUPPET]), 2)
        eng.step(Action(ActionType.END_TURN, player=1))
        self.assertEqual(len([u for u in p0.board if u.base_id == cards_mod.ID_ENHANCED_PUPPET]), 0)

    def test_crest_eudie_and_kagemitsu(self):
        eng = make_engine(seed=88)
        while not (eng.state.active_player == 0 and eng.player(0).turn_count == 5):
            eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))

        p0 = eng.player(0)
        p0.hand.clear()
        p0.board.clear()
        eng.add_to_hand(0, 10174110, 1)  # 崭新的少女·欧丝 (3c 3/3)
        eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0))
        eudie = p0.board[0]
        eng.step(Action(ActionType.EVOLVE, player=0, source_id=eudie.instance_id))
        self.assertEqual(len(p0.crests), 1)
        self.assertEqual(p0.crests[0].base_id, 10174112)
        self.assertEqual(p0.crests[0].countdown, 3)

        # End P0 turn with <= 5 cards -> Eudie crest draws 1 card!
        hand_before = len(p0.hand)
        eng.step(Action(ActionType.END_TURN, player=0))
        self.assertEqual(len(p0.hand), hand_before + 1)

        # Test Kagemitsu (10124130) Last Words -> Crest (cd 2) -> revives on countdown 0
        p1 = eng.player(1)
        p1.board.clear()
        kage = eng.summon_token(1, 10124130, 1)[0]
        eng.destroy_card(kage, reason="test")
        self.assertEqual(len(p1.crests), 1)
        self.assertEqual(p1.crests[0].base_id, 10124132)
        self.assertEqual(p1.crests[0].countdown, 2)
        # Advance 2 P1 turns -> crest expires and summons Kagemitsu!
        for _ in range(4):
            eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))
        self.assertEqual(len(p1.crests), 0)
        self.assertTrue(any(u.base_id == 10124130 for u in p1.board))

    def test_damage_resolution_order_and_leader_barrier(self):
        from byd_sim.core import compute_damage
        # Official order: delta (+2) BEFORE set-value cap (3): min(2 + 2, 3) = 3
        dmg, b_used = compute_damage(2, delta_mod=2, set_value=3)
        self.assertEqual((dmg, b_used), (3, False))
        # Barrier sets non-zero damage to 0 and is consumed
        dmg2, b_used2 = compute_damage(5, has_barrier=True)
        self.assertEqual((dmg2, b_used2), (0, True))

        eng = make_engine(seed=91)
        eng.grant_leader_barrier(1)
        self.assertTrue(eng.player(1).leader_barrier)
        dealt = eng.damage_leader(1, 6, reason="test")
        self.assertEqual(dealt, 0)
        self.assertEqual(eng.player(1).life, 20)
        self.assertFalse(eng.player(1).leader_barrier)
        # Next hit goes through
        eng.damage_leader(1, 4, reason="test2")
        self.assertEqual(eng.player(1).life, 16)

    def test_ward_negated_by_ambush_and_intimidate(self):
        eng = make_engine(seed=92)
        atk = eng.summon_token(0, 10021110, 1)[0]  # 1/1 Storm
        ward_ambush = eng.summon_token(1, 10001120, 1)[0]  # 0/2 Ward
        ward_ambush.keywords |= Keyword.AMBUSH
        ward_intim = eng.summon_token(1, 10001120, 1)[0]
        ward_intim.keywords |= Keyword.INTIMIDATE

        targets = eng.enemy_attackable_targets(0, atk)
        # Both Wards are negated by Ambush/Intimidate -> enemy leader (-1) IS attackable!
        self.assertEqual(targets, [-1])

    def test_drain_strike_clash_and_ambush_broken_by_ability(self):
        from byd_sim.core import CARD_SCRIPTS, CardScript
        eng = make_engine(seed=93)
        # Fast-forward to P0 T7 for Super-Evolve
        while not (eng.state.active_player == 0 and eng.player(0).turn_count == 7):
            eng.step(Action(ActionType.END_TURN, player=eng.state.active_player))

        # 1) Drain heals leader on combat damage
        eng.player(0).life = 14
        drainer = eng.summon_token(0, 10021110, 1)[0]  # 1/1 Storm
        drainer.atk = 3
        drainer.keywords |= Keyword.DRAIN
        eng.step(Action(ActionType.ATTACK, player=0, source_id=drainer.instance_id, target_id=-1))
        self.assertEqual(eng.player(0).life, 17)

        # 2) Ambush lost when dealing ability damage
        sneaky = eng.summon_token(0, 90021120, 1)[0]
        sneaky.keywords |= Keyword.AMBUSH
        eng.damage_leader(1, 1, source_unit=sneaky, reason="ability")
        self.assertFalse(bool(sneaky.keywords & Keyword.AMBUSH))

        # 3) Strike ability killing enemy follower during Super-Evolved attack STILL triggers 1-dmg blowback!
        test_bid = 90021130  # 娜哈特的私兵 3c 4/4
        old_sc = CARD_SCRIPTS.get(test_bid)
        try:
            CARD_SCRIPTS[test_bid] = CardScript(
                on_strike=lambda e, pid, u, d: e.destroy_card(d, reason="strike kill", resolve_now=False) if d else None
            )
            sevo_u = eng.summon_token(0, test_bid, 1)[0]
            foe = eng.summon_token(1, 10001130, 1)[0]  # 4/5 Ward
            eng.step(Action(ActionType.SUPER_EVOLVE, player=0, source_id=sevo_u.instance_id))
            hp_before = eng.player(1).life
            eng.step(Action(ActionType.ATTACK, player=0, source_id=sevo_u.instance_id, target_id=foe.instance_id))
            self.assertIsNone(eng.player(1).find_board(foe.instance_id))
            self.assertEqual(eng.player(1).life, hp_before - 1)
        finally:
            if old_sc is None:
                CARD_SCRIPTS.pop(test_bid, None)
            else:
                CARD_SCRIPTS[test_bid] = old_sc

    def test_earth_sigil_stacking_engage_and_earth_rite(self):
        from byd_sim.core import ID_EARTH_ESSENCE
        eng = make_engine(seed=94)
        p0 = eng.player(0)
        p0.board.clear()
        p0.pp = 5

        # Summon first Earth Essence (stack 1), then summon a second -> banishes first (0 cemetery!), sums to 2
        cem0 = len(p0.cemetery)
        eng.summon_token(0, ID_EARTH_ESSENCE, 1)
        eng.summon_token(0, ID_EARTH_ESSENCE, 1)
        self.assertEqual(len(p0.board), 1)
        self.assertEqual(p0.board[0].stack_count, 2)
        self.assertEqual(len(p0.cemetery), cem0)  # Banish did NOT increase cemetery

        # Immune to ability destroy
        self.assertFalse(eng.destroy_card(p0.board[0], reason="spell"))
        self.assertEqual(len(p0.board), 1)

        # Engage on Earth Essence (1 PP -> +1 Earth Sigil -> stack 3)
        eng.step(Action(ActionType.ENGAGE, player=0, source_id=p0.board[0].instance_id))
        self.assertEqual(p0.board[0].stack_count, 3)
        self.assertEqual(p0.pp, 4)

        # Consume Earth Rite 3 -> stack hits 0 -> destroyed (adds to cemetery)
        self.assertTrue(eng.consume_earth_rite(0, 3))
        self.assertEqual(len(p0.board), 0)
        self.assertEqual(len(p0.cemetery), cem0 + 1)

    def test_engage_magnifier_strips_ward(self):
        eng = make_engine(seed=95)
        foe = eng.summon_token(1, 10001120, 1)[0]  # 叮当天使 守护
        self.assertTrue(bool(foe.keywords & Keyword.WARD))
        mag = eng.summon_token(0, 10001210, 1)[0]  # 侦探的放大镜
        eng.step(Action(ActionType.ENGAGE, player=0, source_id=mag.instance_id, target_id=foe.instance_id))
        self.assertIsNone(eng.player(0).find_board(mag.instance_id))
        self.assertFalse(bool(foe.keywords & Keyword.WARD))

    def test_faith_combo_spellboost_rally_overflow_necromancy_reanimate_sba(self):
        from byd_sim.core import TRIBE_UNDEAD
        # Include Faith card 10624122 (爆能强化时信仰值+1) in deck0
        eng = BydEngine(
            [10624122] + list(cards_mod.SWORD_MIDRANGE_DECK),
            list(cards_mod.PORTAL_PUPPET_ARTIFACT_DECK),
            craft0=Craft.SWORD,
            craft1=Craft.PORTAL,
            seed=96,
            skip_mulligan=True,
        )
        p0 = eng.player(0)
        # Faith automatically started in Leader Area with faith_value=0
        self.assertEqual(len(p0.faiths), 1)
        self.assertEqual(p0.faiths[0].base_id, 10624122)
        self.assertEqual(p0.faiths[0].faith_value, 0)

        # Play Enhanced 不屈的剑斗士 (4 PP) -> Faith value increments to 1, Combo=1, Rally=1
        p0.pp = 7
        p0.max_pp = 7
        self.assertTrue(p0.is_overflow)
        p0.hand.clear()
        eng.add_to_hand(0, 10001110, 1)  # 不屈的剑斗士 Enhance 4
        eng.add_to_hand(0, 10122310, 1)  # 王断的威光 Spell
        eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0))
        self.assertEqual(p0.faiths[0].faith_value, 1)
        self.assertEqual(p0.combo_count, 1)
        self.assertEqual(p0.rally_count, 1)

        # Play Spell -> remaining hand cards gain Spellboost +1
        eng.add_to_hand(0, 10021110, 1)
        eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0, mode_index=1))
        self.assertEqual(p0.hand[0].spellboost_count, 1)

        # Evolve by effect -> SBA gauge increases for cards in hand
        p0.turn_count = 8
        hand_card = p0.hand[0]
        self.assertEqual(eng.sba_gauge(0, hand_card), 8)
        eng.evolve_by_effect(p0.board[0])
        self.assertEqual(eng.sba_gauge(0, hand_card), 9)
        eng.evolve_by_effect(eng.summon_token(0, 90021110, 1)[0])
        self.assertTrue(eng.is_sba_ready(0, hand_card))

        # Destroy 2c follower -> Necromancy & Reanimate(3) summons it with TRIBE_UNDEAD
        eng.destroy_card(p0.board[0])  # 不屈的剑斗士 (2c)
        self.assertTrue(eng.consume_necromancy(0, 1))
        revived = eng.reanimate(0, 3)
        self.assertIsNotNone(revived)
        self.assertEqual(revived.base_id, 10001110)
        self.assertTrue(revived.has_tribe(TRIBE_UNDEAD))

    def test_multi_tier_enhance_accelerate_crystallize_and_invocation(self):
        from byd_sim.core import CARD_SCRIPTS, CardScript
        eng = make_engine(seed=97)
        p0 = eng.player(0)
        bid_multi = 10002120  # 商队猛犸象 7c 10/10 (test script)
        bid_inv = 10001130    # 激震的歌利亚 4c (test invocation)
        old1, old2 = CARD_SCRIPTS.get(bid_multi), CARD_SCRIPTS.get(bid_inv)
        accel_seen = []
        try:
            CARD_SCRIPTS[bid_multi] = CardScript(
                enhance_costs=(8, 10),
                accelerate_options=((2, "none"), (5, "none")),
                crystallize_options=((3, 2, "none"),),
                on_accelerate=lambda e, pid, c, tid, cost: accel_seen.append(("ACCEL", cost)),
                on_crystallize=lambda e, pid, c, tid, cost: accel_seen.append(("CRYST", cost, c.countdown)),
            )
            CARD_SCRIPTS[bid_inv] = CardScript(
                invocation_timing="turn_start",
                invocation_cond=lambda e, pid: True,
            )

            # At 4 PP (< 7): highest affordable alt is Crystallize 3 (countdown 2)!
            p0.hand.clear()
            p0.board.clear()
            p0.pp = 4
            eng.add_to_hand(0, bid_multi, 1)
            eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0))
            self.assertEqual(accel_seen[-1], ("CRYST", 3, 2))
            self.assertEqual(p0.board[0].card_type, CardType.AMULET_COUNTDOWN)

            # At 6 PP (< 7): highest affordable alt is Accelerate 5 (Spell -> Spellboosts hand!)
            p0.pp = 6
            eng.add_to_hand(0, bid_multi, 1)
            eng.add_to_hand(0, 10021110, 1)
            eng.step(Action(ActionType.PLAY_CARD, player=0, hand_index=0))
            self.assertEqual(accel_seen[-1], ("ACCEL", 5))
            self.assertEqual(p0.hand[0].spellboost_count, 1)

            # Invocation: put 3 copies in deck -> only 1 enters per trigger!
            p0.deck = [eng._make_instance(bid_inv, 0) for _ in range(3)]
            p0.board.clear()
            invoked = eng.trigger_invocations(0, "turn_start")
            self.assertEqual(len(invoked), 1)
            self.assertEqual(len(p0.board), 1)
            self.assertEqual(len(p0.deck), 2)
        finally:
            for bid, old in ((bid_multi, old1), (bid_inv, old2)):
                if old is None:
                    CARD_SCRIPTS.pop(bid, None)
                else:
                    CARD_SCRIPTS[bid] = old

    def test_copy_transform_bounce_return_to_deck_discard_and_victory_card(self):
        eng = make_engine(seed=98)
        p0 = eng.player(0)
        p0.board.clear()
        p0.hand.clear()

        # Copy inherits buff & damage, resets attacks
        u = eng.summon_token(0, 90021120, 1)[0]  # 2/2
        eng.buff_unit(u, 2, 2)  # 4/4
        eng.damage_follower(u, 1)  # 4/3
        u.attacks_made_this_turn = 1
        dup = eng.copy_card(u, 0, to_zone="board")
        self.assertEqual((dup.atk, dup.life, dup.max_life, dup.attacks_made_this_turn), (4, 3, 4, 0))

        # Transform resets buffs & does NOT fire Last Words; preserves board index
        elise = eng.summon_token(0, 10171110, 1)[0]  # 谢幕曲加过往核心
        eng.transform_card(elise, 90021110)  # -> 骑士 1/1
        self.assertEqual(elise.base_id, 90021110)
        self.assertEqual(len(p0.hand), 0)  # Last Words did NOT trigger

        # Bounce resets buffs (returns fresh base copy)
        bounced = eng.bounce_card(dup)
        self.assertEqual((bounced.atk, bounced.life), (2, 2))

        # Return to deck from HAND inherits buffs!
        bounced.atk = 9
        p0.deck.clear()
        eng.return_to_deck(bounced, from_zone="hand")
        self.assertEqual(p0.deck[0].atk, 9)

        # Discard increments cemetery
        eng.add_to_hand(0, 90021110, 1)
        cem_b = len(p0.cemetery)
        eng.discard_card(0, 0)
        self.assertEqual(len(p0.cemetery), cem_b + 1)

        # Victory Card: 0-deck draw WINS instead of losing!
        p0.deck.clear()
        eng.set_victory_card(0)
        eng.draw_card(0, 1)
        self.assertEqual(eng.state.phase, Phase.GAME_OVER)
        self.assertEqual(eng.state.winner, 0)

    def test_random_rollouts_complete_cleanly(self):
        for seed in range(1, 6):
            eng = make_engine(seed=seed, skip_mulligan=False)
            rng = random.Random(seed * 100)
            steps = 0
            while eng.state.phase != Phase.GAME_OVER and steps < 400:
                acts = eng.legal_actions()
                self.assertTrue(acts)
                # Prefer non-END_TURN actions 80% of the time so games exercise combat/cards heavily
                non_end = [a for a in acts if a.action_type != ActionType.END_TURN]
                act = rng.choice(non_end) if (non_end and rng.random() < 0.85) else rng.choice(acts)
                eng.step(act)
                steps += 1
            self.assertEqual(eng.state.phase, Phase.GAME_OVER)
            self.assertIn(eng.state.winner, (0, 1))


class TestServerSession(unittest.TestCase):
    def test_session_flow_and_undo(self):
        sess = GameSession()
        s0 = sess.get_state()
        self.assertEqual(s0["phase"], "MULLIGAN")
        self.assertFalse(s0["can_undo"])

        s1 = sess.apply_action({"action_type": "MULLIGAN", "player": 0, "indices": [0]})
        self.assertEqual(s1["mulligan_player"], 1)
        self.assertTrue(s1["can_undo"])

        s_back = sess.undo()
        self.assertEqual(s_back["mulligan_player"], 0)
        self.assertFalse(s_back["can_undo"])


if __name__ == "__main__":
    unittest.main()
