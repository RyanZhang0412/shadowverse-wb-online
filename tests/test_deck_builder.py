"""Tests for official_cards integration, DeckStore persistence, deck codes, and custom-deck battles."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from byd_sim.core import Action, ActionType
from byd_sim.data import CardRepository, Craft
from byd_sim.decks import DeckStore, decode_portable_deck_code, encode_deck_code, validate_deck
from byd_sim.server import GameSession, _get_card_image


class TestOfficialCardsRepository(unittest.TestCase):
    def test_official_card_pool_counts_match_website(self):
        repo = CardRepository.default()
        self.assertEqual(len(repo.card_set_names), 11)
        # Official website Rotation & Unlimited counts (verified against shadowverse-wb.com/chs/deck)
        portal_rot = repo.deck_legal_cards(craft=Craft.PORTAL, battle_format="rotation")
        portal_unl = repo.deck_legal_cards(craft=Craft.PORTAL, battle_format="unlimited")
        all_rot = repo.deck_legal_cards(craft=None, battle_format="rotation")
        all_unl = repo.deck_legal_cards(craft=None, battle_format="unlimited")
        all_basic = repo.deck_legal_cards(craft=None, battle_format="basic")

        self.assertEqual(len(portal_rot), 113)
        self.assertEqual(len(portal_unl), 191)
        self.assertEqual(len(all_rot), 516)
        self.assertEqual(len(all_unl), 887)
        self.assertEqual(len(all_basic), 56)

    def test_local_official_card_and_list_and_evo_images_serve_png(self):
        repo = CardRepository.default()
        for variant in ("card", "list", "evo"):
            raw, ct = _get_card_image(10174120, repo, variant=variant)
            self.assertEqual(ct, "image/png")
            self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))

        # Alternate art style image also loads directly from local official_cards
        c_styled = repo.get(10664110)
        self.assertGreater(len(c_styled.style_cards), 0)
        raw_st, ct_st = _get_card_image(10664110, repo, variant="card", style_index=0)
        self.assertEqual(ct_st, "image/png")
        self.assertTrue(raw_st.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_specific_effects_faith_metadata_and_auto_attach(self):
        repo = CardRepository.default()
        # 10664120 古旧天书·莲妥丝 carries Faith (specific_effect_type == 4)
        haven_faith_card = repo.get(10664120)
        self.assertEqual(haven_faith_card.craft, Craft.HAVEN)
        self.assertTrue(any(se["specific_effect_type"] == 4 for se in haven_faith_card.specific_effects))
        self.assertIn("信仰", haven_faith_card.skill_keywords)


class TestDeckStoreAndCodes(unittest.TestCase):
    def _build_40_rotation_cards(self, repo: CardRepository, craft: Craft) -> list[int]:
        pool = repo.deck_legal_cards(craft=craft, battle_format="rotation")
        cards: list[int] = []
        for c in pool:
            take = min(c.deck_enabled_num, 40 - len(cards))
            cards.extend([c.base_id] * take)
            if len(cards) >= 40:
                break
        self.assertEqual(len(cards), 40)
        return cards

    def test_save_reload_update_duplicate_delete_and_codes(self):
        repo = CardRepository.default()
        with tempfile.TemporaryDirectory() as td:
            store_path = Path(td) / "saved_decks.json"
            store = DeckStore(repo, store_path=store_path)

            # 1) Save a draft deck (<40 cards) -> allowed, battle_ready=False
            haven_cards = self._build_40_rotation_cards(repo, Craft.HAVEN)
            draft = store.save_deck(
                name="测试主教草稿",
                craft="HAVEN",
                battle_format="rotation",
                cards=haven_cards[:18],
            )
            self.assertTrue(draft["is_draft"])
            self.assertFalse(draft["battle_ready"])
            self.assertEqual(len(draft["short_code"]), 4)

            # 2) Update in place to 40/40 -> preserves id & short_code, becomes battle_ready
            full = store.save_deck(
                deck_id=draft["id"],
                name="指定信仰主教",
                craft="HAVEN",
                battle_format="rotation",
                cards=haven_cards,
                cover_card_id=haven_cards[-1],
            )
            self.assertEqual(full["id"], draft["id"])
            self.assertEqual(full["short_code"], draft["short_code"])
            self.assertFalse(full["is_draft"])
            self.assertTrue(full["battle_ready"])
            self.assertEqual(full["cover_card_id"], haven_cards[-1])

            # 3) Reload from disk in a brand-new DeckStore instance
            reloaded_store = DeckStore(repo, store_path=store_path)
            fetched = reloaded_store.get_deck(full["id"])
            self.assertIsNotNone(fetched)
            self.assertEqual(fetched["name"], "指定信仰主教")
            self.assertEqual(len(fetched["cards"]), 40)

            # 4) Decode BOTH 4-char quick code and portable BYD1-... deck code
            dec_short = reloaded_store.decode_any_code(full["short_code"].lower())
            self.assertEqual(dec_short["craft"], "HAVEN")
            self.assertEqual(dec_short["cards"], full["cards"])

            code = encode_deck_code(Craft.HAVEN, "rotation", haven_cards, repo)
            self.assertTrue(code.startswith("BYD1-"))
            dec_port = decode_portable_deck_code(code, repo)
            self.assertEqual(dec_port["craft"], "HAVEN")
            self.assertEqual(dec_port["format"], "rotation")
            self.assertEqual(dec_port["cards"], full["cards"])

            # 5) Duplicate built-in preset to user deck, then delete both user decks
            dup = reloaded_store.duplicate_deck("portal_puppet_artifact")
            self.assertFalse(dup["is_preset"])
            self.assertEqual(dup["count"], 40)

            # Presets cannot be deleted or overwritten
            with self.assertRaises(ValueError):
                reloaded_store.delete_deck("portal_puppet_artifact")

            self.assertTrue(reloaded_store.delete_deck(dup["id"]))
            self.assertTrue(reloaded_store.delete_deck(full["id"]))
            self.assertIsNone(reloaded_store.get_deck(full["id"]))

    def test_validation_rejects_illegal_craft_format_tokens_and_copies(self):
        repo = CardRepository.default()
        # Wrong craft (Sword card 10124110 inside Portal deck)
        errs = validate_deck(craft=Craft.PORTAL, battle_format="unlimited", cards=[10124110], repo=repo)
        self.assertTrue(errs)
        # Non-rotation card (10174120 奥契丝 from Set 1) in Rotation deck
        errs_rot = validate_deck(craft=Craft.PORTAL, battle_format="rotation", cards=[10174120], repo=repo)
        self.assertTrue(errs_rot)
        # Token card (90021110 骑士)
        errs_tok = validate_deck(craft=Craft.SWORD, battle_format="unlimited", cards=[90021110], repo=repo)
        self.assertTrue(errs_tok)
        # 4 copies (>3)
        portal_rot = repo.deck_legal_cards(craft=Craft.PORTAL, battle_format="rotation")
        errs_dup = validate_deck(craft=Craft.PORTAL, battle_format="rotation", cards=[portal_rot[0].base_id] * 4, repo=repo)
        self.assertTrue(errs_dup)
        # Reprint shared-name limit: 3x 10131320 + 1x 10831310 (both 暴风破!) exceeds 3-copy limit!
        errs_reprint = validate_deck(
            craft=Craft.RUNE,
            battle_format="unlimited",
            cards=[10131320, 10131320, 10131320, 10831310],
            repo=repo,
        )
        self.assertTrue(errs_reprint)

    def test_custom_saved_deck_with_faith_launches_battle_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            sess = GameSession(deck_store_path=Path(td) / "saved_decks.json")
            repo = sess.repo
            # Build a 40-card Rotation Havencraft deck that includes 10664120 (古旧天书·莲妥丝 with Faith!)
            pool = [c for c in repo.deck_legal_cards(craft=Craft.HAVEN, battle_format="rotation") if c.base_id != 10664120]
            haven_40 = [10664120, 10664120]
            for c in pool:
                take = min(c.deck_enabled_num, 40 - len(haven_40))
                haven_40.extend([c.base_id] * take)
                if len(haven_40) >= 40:
                    break

            saved = sess.deck_store.save_deck(
                name="自建信仰主教",
                craft="HAVEN",
                battle_format="rotation",
                cards=haven_40,
            )
            # Catalog payload builds cleanly
            cat_payload = json.loads(sess.get_cards_catalog_bytes().decode("utf-8"))
            self.assertEqual(cat_payload["total"], 887)
            self.assertEqual(len(cat_payload["card_sets"]), 11)

            # Launch battle: custom Havencraft P1 vs Preset Portalcraft P2
            st = sess.new_game(saved["id"], "portal_puppet_artifact", seed=77)
            self.assertEqual(st["players"][0]["craft"], "HAVEN")
            self.assertEqual(st["players"][1]["craft"], "PORTAL")
            # Faith from 古旧天书·莲妥丝 automatically starts in P0 Leader Area!
            self.assertGreaterEqual(len(st["players"][0]["faiths"]), 1)

            # Complete mulligan and play Turn 1 without errors
            sess.apply_action(Action(ActionType.MULLIGAN, player=0, indices=()).to_dict())
            st2 = sess.apply_action(Action(ActionType.MULLIGAN, player=1, indices=()).to_dict())
            self.assertEqual(st2["phase"], "MAIN")
            self.assertEqual(st2["players"][0]["deck_count"], 35)

            # Draft (<40) deck must be rejected when trying to start a battle
            draft = sess.deck_store.save_deck(
                name="未完成草稿",
                craft="HAVEN",
                battle_format="rotation",
                cards=haven_40[:10],
            )
            with self.assertRaises(ValueError):
                sess.new_game(draft["id"], "portal_puppet_artifact", seed=77)


class TestCloudRunReadiness(unittest.TestCase):
    """Verify multi-room isolation, stateless inline decks, R2 CDN URLs, and passcode gate."""

    def test_multi_room_isolation_and_stateless_inline_deck_launch(self):
        from byd_sim.server import ServerRuntime

        with tempfile.TemporaryDirectory() as td:
            rt = ServerRuntime(
                deck_store_path=Path(td) / "saved_decks.json",
                card_img_base_url="https://img.xuangallery.me",
                card_img_ext="webp",
                cloud_mode=True,
            )
            # 1) R2 CDN URL generation and config payload
            cfg = rt.config_payload()
            self.assertEqual(cfg["card_img_base_url"], "https://img.xuangallery.me")
            self.assertTrue(cfg["cloud_mode"])
            self.assertIn("10174120", cfg["img_map"])
            cdn_url = rt.repo.get(10174120).r2_asset_url("https://img.xuangallery.me", variant="card", ext="webp")
            self.assertTrue(cdn_url.startswith("https://img.xuangallery.me/card/") and cdn_url.endswith(".webp"))
            cdn_list = rt.repo.get(10174120).r2_asset_url("https://img.xuangallery.me", variant="list", ext="webp")
            self.assertTrue(cdn_list.startswith("https://img.xuangallery.me/list/") and cdn_list.endswith(".webp"))

            # 2) Two rooms remain strictly isolated
            r1 = rt.get_room("room_alpha")
            r2 = rt.get_room("room_beta")
            r1.apply_action(Action(ActionType.MULLIGAN, player=0, indices=()).to_dict())
            self.assertEqual(r1.get_state()["mulligan_player"], 1)
            self.assertEqual(r2.get_state()["mulligan_player"], 0)

            # 3) Stateless inline 40-card deck (as sent from browser localStorage on Cloud Run!)
            pool = rt.repo.deck_legal_cards(craft=Craft.DRAGON, battle_format="rotation")
            dragon_40: list[int] = []
            for c in pool:
                take = min(c.deck_enabled_num, 40 - len(dragon_40))
                dragon_40.extend([c.base_id] * take)
                if len(dragon_40) >= 40:
                    break
            st = r2.new_game(
                "local_only_id",
                "portal_puppet_artifact",
                seed=99,
                deck0_inline={"id": "local_only_id", "name": "浏览器存档龙族", "craft": "DRAGON", "format": "rotation", "cards": dragon_40},
            )
            self.assertEqual(st["players"][0]["craft"], "DRAGON")
            self.assertEqual(st["room_id"], "room_beta")

    def test_optional_access_password_gate(self):
        from byd_sim.server import ServerRuntime

        with tempfile.TemporaryDirectory() as td:
            rt_open = ServerRuntime(deck_store_path=Path(td) / "a.json", access_password="")
            self.assertTrue(rt_open.is_authorized(None))

            rt_locked = ServerRuntime(deck_store_path=Path(td) / "b.json", access_password="secret-pass")
            self.assertFalse(rt_locked.is_authorized(None))
            self.assertFalse(rt_locked.is_authorized("byd_auth=wrong"))
            tok = rt_locked.auth_token()
            self.assertTrue(rt_locked.is_authorized(f"byd_auth={tok}"))


class TestMultiLanguageSupport(unittest.TestCase):
    """Verify unified chs / en / ja card catalogs, PNG artwork, R2 paths, and battle state localization."""

    def test_all_three_languages_load_with_localized_metadata_and_images(self):
        from byd_sim.server import _get_card_image

        expected_rarity = {"chs": "铜卡", "en": "Bronze", "ja": "ブロンズ"}
        expected_craft = {"chs": "中立", "en": "Neutral", "ja": "ニュートラル"}
        img_bytes_by_lang: dict[str, bytes] = {}

        for lang in ("chs", "en", "ja"):
            repo = CardRepository.for_lang(lang)
            self.assertEqual(repo.lang, lang)
            unlimited = repo.deck_legal_cards(craft=None, battle_format="unlimited")
            self.assertEqual(len(unlimited), 887)

            # 10001110 = 不屈的剑斗士 / Indomitable Fighter / 不屈のファイター
            c = repo.get(10001110)
            self.assertEqual(c.rarity_cn, expected_rarity[lang])
            self.assertEqual(c.craft_cn, expected_craft[lang])
            self.assertTrue(bool(c.name))

            raw, ct = _get_card_image(10001110, repo, variant="card", lang=lang)
            self.assertEqual(ct, "image/png")
            self.assertTrue(raw.startswith(b"\x89PNG"))
            img_bytes_by_lang[lang] = raw

            cdn = c.r2_asset_url("https://img.xuangallery.me", variant="card", ext="webp", lang=lang)
            if lang == "chs":
                self.assertTrue(cdn.startswith("https://img.xuangallery.me/card/"))
            elif lang == "en":
                self.assertTrue(cdn.startswith("https://img.xuangallery.me/eng/card/"))
            else:
                self.assertTrue(cdn.startswith("https://img.xuangallery.me/jpn/card/"))

        # Each language serves distinct localized PNG card art (not stale mixed-language fallback)
        self.assertNotEqual(img_bytes_by_lang["chs"], img_bytes_by_lang["en"])
        self.assertNotEqual(img_bytes_by_lang["chs"], img_bytes_by_lang["ja"])
        self.assertNotEqual(img_bytes_by_lang["en"], img_bytes_by_lang["ja"])

    def test_state_and_deck_localization(self):
        from byd_sim.server import ServerRuntime, _localize_decks_list, _localize_state_payload

        with tempfile.TemporaryDirectory() as td:
            rt = ServerRuntime(deck_store_path=Path(td) / "decks.json")
            base_state = rt.get_room("lang_test").get_state()

            en_state = _localize_state_payload(base_state, "en")
            self.assertTrue(en_state["players"][0]["name"].startswith("P1 1st · "))
            self.assertIn("Portalcraft", en_state["players"][0]["name"])
            # Hand card names localized to English (no CJK characters)
            en_card = en_state["players"][0]["hand"][0]
            self.assertTrue(en_card["name"].isascii())

            ja_state = _localize_state_payload(base_state, "ja")
            self.assertTrue(ja_state["players"][0]["name"].startswith("P1 先攻 · "))
            self.assertIn("ネメシス", ja_state["players"][0]["name"])

            en_decks = _localize_decks_list(rt.deck_store.list_decks(), "en")
            self.assertTrue(any("Portalcraft" in d["name"] and d["craft_cn"] == "Portalcraft" for d in en_decks))


class TestOnlinePinPvP(unittest.TestCase):
    """Verify 6-digit PIN online PvP matchmaking, hand privacy, turn enforcement, and forfeit."""

    def test_six_digit_pin_matchmaking_hand_privacy_and_exit_forfeit(self):
        from byd_sim.server import ServerRuntime

        with tempfile.TemporaryDirectory() as td:
            rt = ServerRuntime(deck_store_path=Path(td) / "decks.json")

            # Invalid PIN rejected
            with self.assertRaises(ValueError):
                rt.pvp_join("12345", "tok_a", "portal_puppet_artifact")

            # Player 1 creates waiting room with 6-digit PIN
            r1 = rt.pvp_join("482915", "tok_p1", "portal_puppet_artifact")
            self.assertEqual(r1["status"], "WAITING")
            self.assertEqual(r1["seat"], 0)
            self.assertEqual(rt.pvp_status("482915", "tok_p1")["status"], "WAITING")

            # Player 2 joins with same 6-digit PIN -> instant MATCHED!
            r2 = rt.pvp_join("482915", "tok_p2", "sword_midrange")
            self.assertEqual(r2["status"], "MATCHED")
            self.assertEqual(r2["seat"], 1)
            rid = r2["room_id"]
            self.assertTrue(rid.startswith("pvp_"))

            # Player 1 poll now sees MATCHED with seat 0
            st_poll = rt.pvp_status("482915", "tok_p1")
            self.assertEqual(st_poll["status"], "MATCHED")
            self.assertEqual(st_poll["room_id"], rid)
            self.assertEqual(st_poll["seat"], 0)

            # Third player cannot hijack occupied PIN
            with self.assertRaises(ValueError):
                rt.pvp_join("482915", "tok_intruder", "portal_puppet_artifact")

            # Verify hand privacy & seat enforcement
            sess = rt.get_room(rid)
            self.assertTrue(sess.pvp_mode)
            s0 = sess.get_state(viewer_seat=0)
            self.assertFalse(s0["can_undo"])
            self.assertTrue(all(not c.get("hidden") for c in s0["players"][0]["hand"]))
            self.assertTrue(all(c.get("hidden") is True for c in s0["players"][1]["hand"]))
            self.assertTrue(all(a["player"] == 0 for a in s0["legal_actions"]))

            # Player 2 cannot submit Player 1's mulligan action
            with self.assertRaises(PermissionError):
                sess.apply_action(Action(ActionType.MULLIGAN, player=0, indices=()).to_dict(), token="tok_p2")

            # Player 1 submits their own mulligan legally
            sess.apply_action(Action(ActionType.MULLIGAN, player=0, indices=()).to_dict(), token="tok_p1")
            self.assertEqual(sess.get_state(viewer_seat=1)["mulligan_player"], 1)

            # Undo is forbidden in PvP mode
            with self.assertRaises(PermissionError):
                sess.undo()

            # Player 1 exits match -> Player 2 immediately wins AND PIN 482915 is freed for rematch!
            rt.pvp_leave(rid, "tok_p1")
            after = sess.get_state(viewer_seat=1)
            self.assertEqual(after["phase"], "GAME_OVER")
            self.assertEqual(after["winner"], 1)
            rematch = rt.pvp_join("482915", "tok_new_p1", "portal_puppet_artifact")
            self.assertEqual(rematch["status"], "WAITING")

    def test_cross_worker_sqlite_state_and_wsgi_app(self):
        import io
        from byd_sim.server import ServerRuntime
        from byd_sim.wsgi import create_wsgi_app

        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "shared_state.sqlite3"
            assets_dir = Path(td) / "card_assets"
            (assets_dir / "card").mkdir(parents=True)
            (assets_dir / "card" / "demo.webp").write_bytes(b"RIFF\x00\x00\x00\x00WEBP")

            # Simulate 2 independent Passenger worker processes sharing SQLite WAL DB
            w1 = ServerRuntime(deck_store_path=Path(td) / "d.json", state_db_path=db_path, cloud_mode=True)
            w2 = ServerRuntime(deck_store_path=Path(td) / "d.json", state_db_path=db_path, cloud_mode=True)

            j1 = w1.pvp_join("771234", "tok_host", "portal_puppet_artifact")
            self.assertEqual(j1["status"], "WAITING")
            j2 = w2.pvp_join("771234", "tok_guest", "sword_midrange")
            self.assertEqual(j2["status"], "MATCHED")
            rid = j2["room_id"]

            # Worker 1 immediately observes MATCHED and room state from SQLite
            st1 = w1.pvp_status("771234", "tok_host")
            self.assertEqual(st1["status"], "MATCHED")
            self.assertEqual(st1["room_id"], rid)
            self.assertEqual(st1["seat"], 0)

            # Worker 1 submits P1 mulligan -> Worker 2 immediately observes mulligan_player == 1
            w1.get_room(rid).apply_action(Action(ActionType.MULLIGAN, player=0, indices=()).to_dict(), token="tok_host")
            self.assertEqual(w2.get_room(rid).get_state(viewer_seat=1)["mulligan_player"], 1)

            # Verify PEP-3333 WSGI application routes
            app = create_wsgi_app(w2, card_assets_dir=assets_dir)

            def _call(method: str, path: str, qs: str = "", body: bytes = b"") -> tuple[str, list[tuple[str, str]], bytes]:
                captured: list[Any] = []
                def sr(status: str, headers: list[tuple[str, str]]) -> None:
                    captured.append((status, headers))
                env = {
                    "REQUEST_METHOD": method,
                    "PATH_INFO": path,
                    "QUERY_STRING": qs,
                    "CONTENT_LENGTH": str(len(body)),
                    "wsgi.input": io.BytesIO(body),
                }
                chunks = b"".join(app(env, sr))
                return captured[0][0], captured[0][1], chunks

            status, _, raw = _call("GET", "/")
            self.assertTrue(status.startswith("200"))
            self.assertIn(b"home.js", raw)

            status, _, raw = _call("GET", "/cards")
            self.assertTrue(status.startswith("200"))
            self.assertIn(b"cards.js", raw)
            self.assertIn(b"header.js", raw)

            status, _, raw = _call("GET", "/deck/cardslist")
            self.assertTrue(status.startswith("200"))
            self.assertIn(b"cards.js", raw)

            for sub_route in ("/deck", "/deck/build", "/deck/search"):
                status, _, raw = _call("GET", sub_route)
                self.assertTrue(status.startswith("200"))
                self.assertIn(b"deck.js", raw)
                self.assertIn(b"header.js", raw)

            status, hdrs, raw_font = _call("GET", "/official/font/MementoSemiBold.woff2")
            self.assertTrue(status.startswith("200"))
            self.assertTrue(any(k.lower() == "content-type" and "font/woff2" in v for k, v in hdrs))
            self.assertGreater(len(raw_font), 1000)

            status, _, raw = _call("GET", "/battle")
            self.assertTrue(status.startswith("200"))
            self.assertIn(b"vfx-arrow-svg", raw)

            status, _, raw = _call("GET", "/healthz")
            self.assertTrue(status.startswith("200"))
            self.assertIn(b'"ok": true', raw)

            status, _, raw = _call("GET", "/card_assets/card/demo.webp")
            self.assertTrue(status.startswith("200"))
            self.assertTrue(raw.startswith(b"RIFF"))


if __name__ == "__main__":
    unittest.main()
