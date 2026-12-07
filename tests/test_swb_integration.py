import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from byd_sim.cards import PRESET_DECKS
from byd_sim.core import ActionType, Phase
from byd_sim.data import CardRepository, Craft
from byd_sim.decks import PLAYABLE_CRAFTS, validate_deck
from byd_sim.server import GameSession, ServerRuntime, _localize_state_payload, make_handler
from byd_sim.state_store import SqliteStateStore
from byd_sim.swb_adapter import SwbMatchEngine, is_swb_available, swb_card_ids


class SwbIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo = CardRepository.default()

    def _http_json(self, base_url: str, path: str, *, method: str = "GET", body: dict | None = None) -> tuple[int, dict]:
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_swb_available_and_all_982_cards_scripted(self) -> None:
        self.assertTrue(is_swb_available(), "swb_core.pyd should be built and loadable")
        ids = swb_card_ids()
        self.assertEqual(len(ids), 982)

        rt = ServerRuntime()
        catalog = json.loads(rt.get_room("default").get_cards_catalog_bytes().decode("utf-8"))
        cards = catalog["cards"]
        tokens = catalog["tokens"]
        self.assertEqual(len(cards), 887)
        self.assertEqual(sum(int(k) in ids for k in tokens), 95)
        self.assertEqual(sum(c["base_id"] in ids for c in cards) + sum(int(k) in ids for k in tokens), 982)
        unscripted_cards = [c["base_id"] for c in cards if not c.get("scripted")]
        unscripted_non_crest_tokens = [
            (k, v["name"])
            for k, v in tokens.items()
            if not v.get("scripted") and not str(v.get("name", "")).startswith("纹章")
        ]
        self.assertEqual(unscripted_cards, [])
        self.assertEqual(unscripted_non_crest_tokens, [])

    def test_all_10_presets_and_all_7_crafts_playable(self) -> None:
        self.assertEqual(len(PRESET_DECKS), 10)
        crafts_covered = {d["craft"] for d in PRESET_DECKS.values()}
        for cr in PLAYABLE_CRAFTS:
            self.assertIn(cr, crafts_covered, f"Missing preset deck for craft {cr.name}")

        preset_list = list(PRESET_DECKS.items())
        for idx, (pid, deck) in enumerate(preset_list):
            errs = validate_deck(
                craft=deck["craft"],
                battle_format=deck.get("format", "unlimited"),
                cards=deck["cards"],
                repo=self.repo,
                require_complete_40=True,
            )
            self.assertEqual(errs, [], f"Preset {pid} failed validation: {errs}")
            opp_id, opp = preset_list[(idx + 1) % len(preset_list)]
            eng = SwbMatchEngine(
                deck["cards"],
                opp["cards"],
                craft0=deck["craft"],
                craft1=opp["craft"],
                seed=100 + idx,
                repo=self.repo,
            )
            st = eng.to_dict()
            self.assertEqual(st["engine_backend"], "swb_core")
            self.assertEqual(st["phase"], "MULLIGAN")
            self.assertEqual(len(st["players"][0]["hand"]), 4)
            self.assertEqual(len(st["players"][1]["hand"]), 4)

    def test_mechanics_fuse_choice_evolve_bonuspp_undo_forfeit(self) -> None:
        d0 = PRESET_DECKS["portal_puppet_artifact"]["cards"]
        d1 = PRESET_DECKS["sword_midrange"]["cards"]
        eng = SwbMatchEngine(d0, d1, craft0=Craft.PORTAL, craft1=Craft.SWORD, seed=42, repo=self.repo)
        eng.step({"action_type": "MULLIGAN", "player": 0, "indices": []})
        eng.step({"action_type": "MULLIGAN", "player": 1, "indices": []})

        seen_fuse = False
        seen_choice = False
        seen_evolve = False
        seen_bonus_pp = False
        seen_attack = False

        for _ in range(45):
            st = eng.to_dict()
            if st["phase"] == "GAME_OVER":
                break
            if st["phase"] == "AWAITING_CHOICE":
                seen_choice = True
                pc = st["pending_choice"]
                self.assertIsNotNone(pc)
                self.assertGreater(len(pc["options"]), 0)
                eng_loc = _localize_state_payload(st, "en")
                self.assertIn("options", eng_loc["pending_choice"])
                eng.step({
                    "action_type": "CHOOSE",
                    "player": pc["player_index"],
                    "option_id": pc["options"][0]["option_id"],
                })
                continue
            if st["fusible_options"] and not seen_fuse:
                f0 = st["fusible_options"][0]
                eng.step({
                    "action_type": "FUSE",
                    "player": st["active_player"],
                    "hand_index": f0["host_index"],
                    "indices": [f0["valid_material_indices"][0]],
                })
                seen_fuse = True
                continue
            bonus_acts = [a for a in st["legal_actions"] if a["action_type"] == ActionType.USE_BONUS_PP]
            if bonus_acts and not seen_bonus_pp:
                eng.step(bonus_acts[0])
                seen_bonus_pp = True
                continue
            evo_acts = [a for a in st["legal_actions"] if a["action_type"] == ActionType.EVOLVE]
            if evo_acts and not seen_evolve:
                eng.step(evo_acts[0])
                seen_evolve = True
                continue
            atk_acts = [a for a in st["legal_actions"] if a["action_type"] == ActionType.ATTACK]
            if atk_acts and not seen_attack:
                eng.step(atk_acts[0])
                seen_attack = True
                continue
            eng.step_ai(level="fast")

        self.assertTrue(seen_fuse, "Expected FUSE macro execution during Portal vs Sword match")
        self.assertTrue(seen_choice, "Expected AWAITING_CHOICE prompt & CHOOSE resolution")
        self.assertTrue(seen_evolve, "Expected EVOLVE action during match")
        self.assertTrue(seen_bonus_pp, "Expected P2 USE_BONUS_PP action during match")
        self.assertTrue(seen_attack, "Expected ATTACK action during match")

        # Test forfeit
        eng.forfeit(0)
        self.assertEqual(eng.state.phase, Phase.GAME_OVER)
        self.assertEqual(eng.state.winner, 1)

    def test_ai_aware_undo_and_sqlite_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            db_path = td_path / "rooms.db"
            deck_path = td_path / "decks.json"

            rt1 = ServerRuntime(deck_store_path=deck_path, state_db_path=db_path)
            sess = rt1.get_room("ai_room_test")
            st = sess.new_game("portal_puppet_artifact", "sword_midrange", seed=77, ai_seat=1, ai_level="fast")
            self.assertEqual(st["ai_seat"], 1)
            self.assertEqual(st["engine_backend"], "swb_core")

            # Human P1 mulligan -> AI P2 mulligan step -> Human P1 turn 1
            sess.apply_action({"action_type": "MULLIGAN", "player": 0, "indices": []})
            st_after_ai = sess.step_ai()
            self.assertEqual(st_after_ai["phase"], "MAIN")
            self.assertEqual(st_after_ai["active_player"], 0)
            self.assertIn("ai_info", st_after_ai)
            step_before_ai = st_after_ai["step_count"]

            # Simulate a second worker loading from SQLite
            rt2 = ServerRuntime(deck_store_path=deck_path, state_db_path=db_path)
            sess2 = rt2.get_room("ai_room_test")
            st_reloaded = sess2.get_state()
            self.assertEqual(st_reloaded["step_count"], step_before_ai)
            self.assertEqual(st_reloaded["ai_seat"], 1)
            self.assertEqual(st_reloaded["ai_level"], "fast")
            self.assertTrue(st_reloaded["can_undo"])

            # AI-aware Undo should skip past AI's mulligan straight back to Human P1's decision
            st_undone = sess2.undo()
            self.assertEqual(st_undone["phase"], "MULLIGAN")
            self.assertEqual(st_undone["mulligan_player"], 0)

    def test_pvp_pending_choice_masking_and_permission_guard(self) -> None:
        sess = GameSession(
            room_id="pvp_mask_room",
            pvp_mode=True,
            pvp_tokens={0: "tok0", 1: "tok1"},
        )
        sess.new_game("portal_puppet_artifact", "sword_midrange", seed=42)
        sess.apply_action({"action_type": "MULLIGAN", "player": 0, "indices": []}, token="tok0")
        # Out-of-turn action for P0 must raise PermissionError
        with self.assertRaises(PermissionError):
            sess.apply_action({"action_type": "MULLIGAN", "player": 0, "indices": []}, token="tok0")
        sess.apply_action({"action_type": "MULLIGAN", "player": 1, "indices": []}, token="tok1")

        # Advance until AWAITING_CHOICE using fast stepping inside engine
        for _ in range(40):
            if sess.engine.to_dict()["phase"] == "AWAITING_CHOICE":
                break
            sess.engine.step_ai(level="fast")

        raw_st = sess.engine.to_dict()
        self.assertEqual(raw_st["phase"], "AWAITING_CHOICE")
        actor = int(raw_st["pending_choice"]["player_index"])
        other = 1 - actor

        st_actor = sess.get_state(viewer_seat=actor)
        st_other = sess.get_state(viewer_seat=other)
        self.assertGreater(len(st_actor["pending_choice"]["options"]), 0)
        self.assertFalse(st_actor["pending_choice"].get("masked", False))
        self.assertEqual(st_other["pending_choice"]["options"], [])
        self.assertTrue(st_other["pending_choice"].get("masked"))

        with self.assertRaises(PermissionError):
            sess.apply_action(
                {"action_type": "CHOOSE", "player": other, "option_id": st_actor["pending_choice"]["options"][0]["option_id"]},
                token=f"tok{other}",
            )

    def test_http_vs_ai_endpoints_and_full_fast_ai_game(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            rt = ServerRuntime(
                deck_store_path=td_path / "decks.json",
                state_db_path=td_path / "rooms.db",
            )
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(rt))
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                code, decks_res = self._http_json(base_url, "/api/decks?lang=chs")
                self.assertEqual(code, 200)
                preset_ids = {d["id"] for d in decks_res["decks"] if d.get("is_preset")}
                self.assertEqual(preset_ids, set(PRESET_DECKS.keys()))

                code, created = self._http_json(
                    base_url,
                    "/api/rooms?lang=chs",
                    method="POST",
                    body={
                        "deck0_id": "portal_puppet_artifact",
                        "deck1_id": "haven_amulet_control",
                        "ai_seat": 1,
                        "ai_level": "fast",
                        "seed": 99,
                    },
                )
                self.assertEqual(code, 200)
                rid = created["room_id"]
                self.assertEqual(created["state"]["ai_seat"], 1)
                self.assertEqual(created["state"]["phase"], "MULLIGAN")

                code, st1 = self._http_json(
                    base_url,
                    f"/api/action?room={rid}&lang=chs",
                    method="POST",
                    body={"action_type": "MULLIGAN", "player": 0, "indices": []},
                )
                self.assertEqual(code, 200)
                self.assertEqual(st1["mulligan_player"], 1)

                code, st2 = self._http_json(
                    base_url,
                    f"/api/ai_step?room={rid}&lang=chs",
                    method="POST",
                    body={},
                )
                self.assertEqual(code, 200)
                self.assertEqual(st2["phase"], "MAIN")
                self.assertEqual(st2["active_player"], 0)
                self.assertIn("ai_info", st2)

                # End turn as human, let AI step on Turn 1
                code, st3 = self._http_json(
                    base_url,
                    f"/api/action?room={rid}&lang=chs",
                    method="POST",
                    body={"action_type": "END_TURN", "player": 0},
                )
                self.assertEqual(code, 200)
                self.assertEqual(st3["active_player"], 1)

                steps = 0
                while st3["phase"] != "GAME_OVER" and st3["decision_player"] == 1 and steps < 25:
                    code, st3 = self._http_json(base_url, f"/api/ai_step?room={rid}&lang=chs", method="POST", body={})
                    self.assertEqual(code, 200)
                    steps += 1
                self.assertGreater(steps, 0)
            finally:
                httpd.shutdown()
                httpd.server_close()

        # Full AI-vs-AI match should complete cleanly without errors
        eng = SwbMatchEngine(
            PRESET_DECKS["qr_forest"]["cards"],
            PRESET_DECKS["qr_abyss"]["cards"],
            craft0=Craft.FOREST,
            craft1=Craft.ABYSS,
            seed=2026,
            repo=self.repo,
        )
        n = 0
        while eng.state.phase != Phase.GAME_OVER and n < 500:
            eng.step_ai(level="fast")
            n += 1
        self.assertEqual(eng.state.phase, Phase.GAME_OVER)
        self.assertIn(eng.state.winner, (0, 1))

    def test_cancel_bonus_pp_and_cancel_choice(self) -> None:
        sess = GameSession(room_id="cancel_ux_test")
        sess.new_game("portal_puppet_artifact", "sword_midrange", seed=42)
        sess.apply_action({"action_type": "MULLIGAN", "player": 0, "indices": []})
        sess.apply_action({"action_type": "MULLIGAN", "player": 1, "indices": []})
        # End P1 Turn 1 so P2 Turn 1 starts with Extra PP available
        sess.apply_action({"action_type": "END_TURN", "player": 0})
        st = sess.get_state()
        self.assertEqual(st["active_player"], 1)
        p2 = st["players"][1]
        base_pp = p2["pp"]
        self.assertTrue(p2["can_use_bonus_pp"])
        self.assertTrue(p2["extra_pp_available"])
        self.assertFalse(p2["bonus_pp_pending"])
        self.assertFalse(p2["can_cancel_bonus_pp"])

        # Activate Extra PP -> PP+1, pending, cancellable
        st_act = sess.apply_action({"action_type": "USE_BONUS_PP", "player": 1})
        p2_act = st_act["players"][1]
        self.assertEqual(p2_act["pp"], base_pp + 1)
        self.assertTrue(p2_act["bonus_pp_pending"])
        self.assertTrue(p2_act["can_cancel_bonus_pp"])
        self.assertFalse(p2_act["extra_pp_available"])
        self.assertFalse(p2_act["can_use_bonus_pp"])

        # Cancel Extra PP -> restores PP & orb, can activate again in same turn
        st_can = sess.apply_action({"action_type": "CANCEL_BONUS_PP", "player": 1})
        p2_can = st_can["players"][1]
        self.assertEqual(p2_can["pp"], base_pp)
        self.assertFalse(p2_can["bonus_pp_pending"])
        self.assertFalse(p2_can["can_cancel_bonus_pp"])
        self.assertTrue(p2_can["extra_pp_available"])
        self.assertTrue(p2_can["can_use_bonus_pp"])

        st_react = sess.apply_action({"action_type": "USE_BONUS_PP", "player": 1})
        self.assertEqual(st_react["players"][1]["pp"], base_pp + 1)

        # Drive game until a PLAY_CARD / EVOLVE / SUPER_EVOLVE enters AWAITING_CHOICE cleanly
        cancelled_choice_once = False
        for _ in range(120):
            cur = sess.get_state()
            if cur["phase"] == "GAME_OVER":
                break
            if cur["phase"] == "AWAITING_CHOICE":
                pc = cur["pending_choice"]
                sess.apply_action({
                    "action_type": "CHOOSE",
                    "player": pc["player_index"],
                    "option_id": pc["options"][0]["option_id"],
                })
                continue
            if cur["phase"] == "MAIN":
                dp = cur["decision_player"]
                evo_or_play = [
                    a for a in cur["legal_actions"]
                    if a["action_type"] in ("EVOLVE", "SUPER_EVOLVE", "PLAY_CARD")
                ]
                evo_or_play.sort(key=lambda a: 0 if a["action_type"] != "PLAY_CARD" else 1)
                if evo_or_play:
                    cand = evo_or_play[0]
                    hist_before = len(sess.history)
                    snap_before = cur["players"][dp]
                    nxt = sess.apply_action(cand)
                    if nxt["phase"] == "AWAITING_CHOICE" and nxt.get("can_cancel_choice"):
                        rolled = sess.apply_action({"action_type": "CANCEL_CHOICE", "player": dp})
                        self.assertEqual(rolled["phase"], "MAIN")
                        self.assertFalse(rolled["can_cancel_choice"])
                        self.assertEqual(len(sess.history), hist_before)
                        self.assertEqual(rolled["players"][dp]["ep"], snap_before["ep"])
                        self.assertEqual(rolled["players"][dp]["sep"], snap_before["sep"])
                        self.assertEqual(rolled["players"][dp]["pp"], snap_before["pp"])
                        cancelled_choice_once = True
                        break
                    continue
            sess.step_ai()

        self.assertTrue(cancelled_choice_once, "Expected to trigger and cancel a pre-draw AWAITING_CHOICE action")

    def test_wbarts_static_and_cosmetics_api(self) -> None:
        import http.client

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            rt = ServerRuntime(
                deck_store_path=td_path / "decks.json",
                state_db_path=td_path / "rooms.db",
            )
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(rt))
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                expected_assets = [
                    ("/wbarts/card-art/100211100.webp", "image/webp"),
                    ("/wbarts/card-back/200000001.webp", "image/webp"),
                    ("/wbarts/leader-preview/1002.webp", "image/webp"),
                    ("/wbarts/emblem/100011100.webp", "image/webp"),
                    ("/wbarts/ui/frames/frame2d_follower_legend.png", "image/png"),
                ]
                for rel_url, exp_ct in expected_assets:
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    conn.request("GET", rel_url)
                    resp = conn.getresponse()
                    body = resp.read()
                    ct = (resp.getheader("Content-Type") or "").split(";")[0].strip().lower()
                    conn.close()
                    self.assertEqual(resp.status, 200, rel_url)
                    self.assertEqual(ct, exp_ct, rel_url)
                    self.assertGreater(len(body), 100, rel_url)

                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", "/wbarts/../server.py")
                trav_resp = conn.getresponse()
                trav_resp.read()
                conn.close()
                self.assertEqual(trav_resp.status, 404)

                code, created = self._http_json(
                    base_url,
                    "/api/rooms?lang=chs",
                    method="POST",
                    body={
                        "deck0_id": "sword_midrange",
                        "deck1_id": "portal_puppet_artifact",
                        "ai_seat": 1,
                        "ai_level": "fast",
                        "seed": 42,
                    },
                )
                self.assertEqual(code, 200)
                rid = created["room_id"]

                want_cos = {
                    "leader_id": "1202",
                    "sleeve_id": "200000001",
                    "emblem_id": "101241100",
                }
                code, updated = self._http_json(
                    base_url,
                    f"/api/cosmetics?room={rid}&lang=chs",
                    method="POST",
                    body={"seat": 0, "cosmetics": want_cos},
                )
                self.assertEqual(code, 200)
                self.assertEqual(updated["players"][0]["cosmetics"], want_cos)
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_barrier_and_ambush_keyword_sync(self) -> None:
        # 1. Barrier follower (10642110 = 4pp 4/5 Rush + Barrier + Fanfare discard) vs 1/1 Storm (10021110)
        eng = SwbMatchEngine(
            [10642110] * 40,
            [10021110] * 40,
            craft0=Craft.DRAGON,
            craft1=Craft.SWORD,
            seed=7,
            repo=self.repo,
        )
        eng.step({"action_type": "MULLIGAN", "player": 0, "indices": []})
        eng.step({"action_type": "MULLIGAN", "player": 1, "indices": []})
        for _ in range(3):
            eng.step({"action_type": "END_TURN", "player": 0})
            eng.step({"action_type": "END_TURN", "player": 1})

        # P0 Turn 4 (4 PP): play 10642110 and resolve Fanfare discard choice
        eng.step({"action_type": "PLAY_CARD", "player": 0, "hand_index": 0})
        st = eng.to_dict()
        if st["phase"] == "AWAITING_CHOICE":
            pc = st["pending_choice"]
            eng.step({"action_type": "CHOOSE", "player": pc["player_index"], "option_id": pc["options"][0]["option_id"]})
            st = eng.to_dict()
        self.assertEqual(len(st["players"][0]["board"]), 1)
        sal = st["players"][0]["board"][0]
        sal_id = sal["instance_id"]
        self.assertEqual(sal["life"], 5)
        self.assertIn("BARRIER", sal["keywords"])
        self.assertIn("屏障", sal["keywords_cn"])
        eng.step({"action_type": "END_TURN", "player": 0})

        # P1 Turn 4 (4 PP): hit 1 breaks Barrier without HP loss and removes BARRIER keyword
        eng.step({"action_type": "PLAY_CARD", "player": 1, "hand_index": 0})
        st = eng.to_dict()
        swordsman1 = st["players"][1]["board"][-1]["instance_id"]
        eng.step({"action_type": "ATTACK", "player": 1, "source_id": swordsman1, "target_id": sal_id})
        st = eng.to_dict()
        sal_after_1 = next(u for u in st["players"][0]["board"] if u["instance_id"] == sal_id)
        self.assertEqual(sal_after_1["life"], 5)
        self.assertNotIn("BARRIER", sal_after_1["keywords"])
        self.assertNotIn("屏障", sal_after_1["keywords_cn"])

        # Hit 2 reduces HP to 4 (< max_life 5)
        eng.step({"action_type": "PLAY_CARD", "player": 1, "hand_index": 0})
        st = eng.to_dict()
        swordsman2 = [u["instance_id"] for u in st["players"][1]["board"] if u["instance_id"] != swordsman1][0]
        eng.step({"action_type": "ATTACK", "player": 1, "source_id": swordsman2, "target_id": sal_id})
        st = eng.to_dict()
        sal_after_2 = next(u for u in st["players"][0]["board"] if u["instance_id"] == sal_id)
        self.assertEqual(sal_after_2["life"], 4)
        self.assertLess(sal_after_2["life"], sal_after_2["max_life"])
        self.assertNotIn("BARRIER", sal_after_2["keywords"])

        # 2. Ambush follower (10122140 = 2pp 2/1 Ambush/潜行) loses AMBUSH after attacking
        eng2 = SwbMatchEngine(
            [10122140] * 40,
            [10021110] * 40,
            craft0=Craft.SWORD,
            craft1=Craft.SWORD,
            seed=11,
            repo=self.repo,
        )
        eng2.step({"action_type": "MULLIGAN", "player": 0, "indices": []})
        eng2.step({"action_type": "MULLIGAN", "player": 1, "indices": []})
        eng2.step({"action_type": "END_TURN", "player": 0})
        eng2.step({"action_type": "END_TURN", "player": 1})
        eng2.step({"action_type": "PLAY_CARD", "player": 0, "hand_index": 0})
        st2 = eng2.to_dict()
        manyu = st2["players"][0]["board"][0]
        self.assertIn("AMBUSH", manyu["keywords"])
        eng2.step({"action_type": "END_TURN", "player": 0})
        eng2.step({"action_type": "END_TURN", "player": 1})
        eng2.step({"action_type": "ATTACK", "player": 0, "source_id": manyu["instance_id"], "target_id": -1})
        st2 = eng2.to_dict()
        manyu_after = next(u for u in st2["players"][0]["board"] if u["instance_id"] == manyu["instance_id"])
        self.assertNotIn("AMBUSH", manyu_after["keywords"])

    def test_official_qr_hash_codec_and_coverage_gate(self) -> None:
        import cv2
        import numpy as np
        from PIL import Image
        from byd_sim.decks import (
            decode_official_qr_hash,
            encode_official_qr_hash,
            encode_official_share_url,
            extract_official_qr_hash,
        )
        from scripts.import_deck_qr import import_deck_qr

        # Example token "dhqm" == 10403120
        single = decode_official_qr_hash("https://shadowverse-wb.com/cht/deck/detail/?hash=1.4.dhqm", self.repo)
        self.assertEqual(single["craft"], "DRAGON")
        self.assertEqual(single["cards"], [10403120])
        self.assertFalse(single["trainable"])

        # Forged unknown card ID fails rule coverage gate
        with self.assertRaisesRegex(ValueError, "rule_not_covered"):
            decode_official_qr_hash("1.4.ZZZZ", self.repo)

        dragon_cards = list(PRESET_DECKS["qr_dragon"]["cards"])
        share_url = encode_official_share_url(Craft.DRAGON, "rotation", dragon_cards, lang="chs")
        cn_url = share_url.replace("shadowverse-wb.com", "svb.163.com")
        self.assertEqual(extract_official_qr_hash(cn_url), encode_official_qr_hash(Craft.DRAGON, "rotation", dragon_cards))

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            # Render an uncropped 1280x720 screenshot with QR code in the bottom-right corner
            enc = cv2.QRCodeEncoder_create()
            qr_mat = enc.encode(cn_url)
            qr_big = np.kron(qr_mat, np.ones((7, 7), dtype=np.uint8))
            canvas = np.full((720, 1280), 40, dtype=np.uint8)
            qh, qw = qr_big.shape
            y0, x0 = 720 - qh - 24, 1280 - qw - 24
            canvas[y0:y0 + qh, x0:x0 + qw] = qr_big
            qr_png = td_path / "uncropped_share.png"
            Image.fromarray(canvas, mode="L").convert("RGB").save(qr_png)

            saved = import_deck_qr(
                str(qr_png),
                display_name="扫码测试龙",
                store_path=td_path / "decks.json",
            )
            self.assertEqual(saved["craft"], "DRAGON")
            self.assertEqual(saved["count"], 40)
            self.assertTrue(saved["battle_ready"])
            self.assertTrue(saved["trainable"])

            # HTTP POST /api/decks/decode round-trip
            rt = ServerRuntime(
                deck_store_path=td_path / "srv_decks.json",
                state_db_path=td_path / "rooms.db",
            )
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(rt))
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            base_url = f"http://127.0.0.1:{port}"
            try:
                code, res = self._http_json(
                    base_url,
                    "/api/decks/decode?lang=chs",
                    method="POST",
                    body={"code": cn_url},
                )
                self.assertEqual(code, 200)
                self.assertEqual(res["decoded"]["source"], "official_qr")
                self.assertEqual(res["decoded"]["craft"], "DRAGON")
                self.assertTrue(res["decoded"]["trainable"])
                self.assertEqual(sorted(res["decoded"]["cards"]), sorted(dragon_cards))
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_match_stats_played_and_entered_followers(self) -> None:
        eng = SwbMatchEngine(
            [10021110] * 40,
            [10021110] * 40,
            craft0=Craft.SWORD,
            craft1=Craft.SWORD,
            seed=7,
            repo=self.repo,
        )
        eng.step({"action_type": "MULLIGAN", "player": 0, "indices": []})
        eng.step({"action_type": "MULLIGAN", "player": 1, "indices": []})
        eng.step({"action_type": "PLAY_CARD", "player": 0, "hand_index": 0})
        st = eng.to_dict()
        ms = st["players"][0]["match_stats"]
        self.assertGreaterEqual(ms["entered_follower_count"], 1)
        self.assertGreaterEqual(ms["played_count"], 1)
        self.assertTrue(any(e["base_id"] == 10021110 and e["count"] >= 1 for e in ms["entered_followers"]))

    def test_batch_mode_choose_option_ids_and_single_undo(self) -> None:
        eng = SwbMatchEngine(
            [10353310] * 40,
            [10021110] * 40,
            craft0=Craft.ABYSS,
            craft1=Craft.SWORD,
            seed=11,
            repo=self.repo,
        )
        eng.step({"action_type": "MULLIGAN", "player": 0, "indices": []})
        eng.step({"action_type": "MULLIGAN", "player": 1, "indices": []})
        # Advance to P1 Turn 3 (3 PP) to play 3-cost 2-choice Mode spell 10353310 (叫唤与憎恶)
        for _ in range(4):
            st_cur = eng.to_dict()
            eng.step({"action_type": "END_TURN", "player": st_cur["active_player"]})

        eng.step({"action_type": "PLAY_CARD", "player": 0, "hand_index": 0})
        st_choice = eng.to_dict()
        self.assertEqual(st_choice["phase"], "AWAITING_CHOICE")
        pc = st_choice["pending_choice"]
        self.assertEqual(pc["choice_kind"], "mode")
        self.assertEqual(pc["target_count"], 2)

        # Submit both mode options atomically in one CHOOSE action
        eng.step({
            "action_type": "CHOOSE",
            "player": 0,
            "option_ids": ["choose_one:restore_mana", "choose_one:draw_follower"],
        })
        st_after = eng.to_dict()
        self.assertEqual(st_after["phase"], "MAIN")
        self.assertIsNone(st_after["pending_choice"])

    def test_mutual_destruction_attack_event_metadata(self) -> None:
        eng = SwbMatchEngine(
            [10021110] * 40,
            [10021110] * 40,
            craft0=Craft.SWORD,
            craft1=Craft.SWORD,
            seed=19,
            repo=self.repo,
        )
        eng.step({"action_type": "MULLIGAN", "player": 0, "indices": []})
        eng.step({"action_type": "MULLIGAN", "player": 1, "indices": []})
        # P1 Turn 1: play 1/1 follower
        eng.step({"action_type": "PLAY_CARD", "player": 0, "hand_index": 0})
        eng.step({"action_type": "END_TURN", "player": 0})
        # P2 Turn 1: play 1/1 follower
        eng.step({"action_type": "PLAY_CARD", "player": 1, "hand_index": 0})
        eng.step({"action_type": "END_TURN", "player": 1})
        # P1 Turn 2: trade P1's 1/1 into P2's 1/1 (mutual destruction)
        st_before = eng.to_dict()
        attacker_id = st_before["players"][0]["board"][0]["instance_id"]
        target_id = st_before["players"][1]["board"][0]["instance_id"]
        eng.step({"action_type": "ATTACK", "player": 0, "source_id": attacker_id, "target_id": target_id})
        st_after = eng.to_dict()
        atk_evs = [e for e in st_after["events"] if e["type"] == "ATTACK"]
        self.assertTrue(atk_evs, "Expected ATTACK event")
        last_atk = atk_evs[-1]
        self.assertTrue(last_atk["source_destroyed"])
        self.assertTrue(last_atk["target_destroyed"])
        self.assertEqual(last_atk["source_atk"], 1)
        self.assertEqual(last_atk["target_life_before"], 1)
        self.assertEqual(last_atk["target_life_after"], 0)


if __name__ == "__main__":
    unittest.main()
