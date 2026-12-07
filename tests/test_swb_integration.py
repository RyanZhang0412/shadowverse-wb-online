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


if __name__ == "__main__":
    unittest.main()
