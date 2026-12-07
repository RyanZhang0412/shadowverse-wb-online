"""Adapter wrapping the Rust `swb_core` engine (`WebMatch` + PIMC `Teacher`) to provide
full 982-card (10 sets) Shadowverse: Worlds Beyond rules, multi-step `AWAITING_CHOICE`
interactions, and exact lethal + tree-search AI behind the `byd_sim` HTTP/WSGI API.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from byd_sim.core import Action, ActionType, Phase
from byd_sim.data import TRIBE_CN, CardRepository, Craft

BUNDLE_PATH = Path(__file__).resolve().parent.parent / "vendor" / "swb-core" / "data" / "bundle.json"

_SWB_MOD: Any = None
_SWB_LOAD_ERROR: Optional[str] = None
_BUNDLE_META: Optional[tuple[int, int, str]] = None
_BUNDLE_CARD_IDS: Optional[set[int]] = None

_RT_CN_TO_KEY: dict[str, str] = {
    "守护": "WARD",
    "疾驰": "STORM",
    "突进": "RUSH",
    "必杀": "BANE",
    "毁灭": "BANE",
    "潜行": "AMBUSH",
    "吸血": "DRAIN",
    "虹吸": "DRAIN",
    "屏障": "BARRIER",
    "障壁": "BARRIER",
    "灵气": "AURA",
    "威慑": "INTIMIDATE",
}

_KEY_TO_DISPLAY_CN: dict[str, str] = {
    "WARD": "守护",
    "STORM": "疾驰",
    "RUSH": "突进",
    "BANE": "毁灭",
    "AMBUSH": "潜行",
    "DRAIN": "虹吸",
    "BARRIER": "屏障",
    "AURA": "灵气",
    "INTIMIDATE": "威慑",
    "LURE_ONLY": "强制吸引",
    "EARTH_SIGIL": "土之印",
    "EVIDENCE": "证据",
}

_MODE_PREFIX_TO_KIND: dict[str, str] = {
    "enhance": "ENHANCE",
    "accelerate": "ACCELERATE",
    "crystallize": "CRYSTALLIZE",
}

_MODE_TYPE_LABEL: dict[str, str] = {
    "enhance": "爆能强化",
    "accelerate": "激奏",
    "crystallize": "结晶",
}


def ensure_swb_loaded() -> bool:
    """Import `swb_core` and load `vendor/swb-core/data/bundle.json` once per process."""
    global _SWB_MOD, _SWB_LOAD_ERROR, _BUNDLE_META, _BUNDLE_CARD_IDS
    if _SWB_MOD is not None and _BUNDLE_META is not None:
        return True
    if not BUNDLE_PATH.is_file():
        _SWB_LOAD_ERROR = f"missing bundle: {BUNDLE_PATH}"
        return False
    mod = None
    errs: list[str] = []
    for mod_name in ("byd_sim.swb_core", "swb_core"):
        try:
            mod = __import__(mod_name, fromlist=["WebMatch"])
            break
        except Exception as exc:
            errs.append(f"{mod_name}: {exc}")
    if mod is None or not hasattr(mod, "WebMatch"):
        _SWB_LOAD_ERROR = "; ".join(errs) or "WebMatch missing in swb_core"
        return False
    try:
        meta = mod.load_bundle(str(BUNDLE_PATH))
    except Exception as exc:
        _SWB_LOAD_ERROR = f"load_bundle failed: {exc}"
        return False
    _SWB_MOD = mod
    _BUNDLE_META = tuple(meta)
    _SWB_LOAD_ERROR = None
    return True


def is_swb_available() -> bool:
    return ensure_swb_loaded()


def swb_load_error() -> Optional[str]:
    ensure_swb_loaded()
    return _SWB_LOAD_ERROR


def swb_card_ids() -> set[int]:
    """Return the set of all 982 card IDs covered by `vendor/swb-core/data/bundle.json`."""
    global _BUNDLE_CARD_IDS
    if _BUNDLE_CARD_IDS is None:
        if not BUNDLE_PATH.is_file():
            _BUNDLE_CARD_IDS = set()
        else:
            raw = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
            _BUNDLE_CARD_IDS = {int(c["card_id"]) for c in (raw.get("cards") or []) if "card_id" in c}
    return _BUNDLE_CARD_IDS


def _map_keywords(
    raw_cn: list[str],
    *,
    lure_only: bool = False,
    earth_sigil: bool = False,
    evidence: bool = False,
    barrier_active: Optional[bool] = None,
    ambush_active: Optional[bool] = None,
) -> tuple[list[str], list[str]]:
    """Convert swb-core CN keyword strings into internal keys and localized labels.

    For board units, ``barrier_active`` / ``ambush_active`` override the static
    ``effective_keywords()`` list because swb-core retains printed keywords even
    after a unit's barrier charge is consumed or ambush is broken.
    """
    keys: list[str] = []
    seen: set[str] = set()
    for s in raw_cn or ():
        code = _RT_CN_TO_KEY.get(s)
        if code == "BARRIER" and barrier_active is False:
            continue
        if code == "AMBUSH" and ambush_active is False:
            continue
        if code and code not in seen:
            seen.add(code)
            keys.append(code)
    if barrier_active is True and "BARRIER" not in seen:
        seen.add("BARRIER")
        keys.append("BARRIER")
    if ambush_active is True and "AMBUSH" not in seen:
        seen.add("AMBUSH")
        keys.append("AMBUSH")
    if lure_only and "LURE_ONLY" not in seen:
        seen.add("LURE_ONLY")
        keys.append("LURE_ONLY")
    if earth_sigil and "EARTH_SIGIL" not in seen:
        seen.add("EARTH_SIGIL")
        keys.append("EARTH_SIGIL")
    if evidence and "EVIDENCE" not in seen:
        seen.add("EVIDENCE")
        keys.append("EVIDENCE")
    cn_list = [_KEY_TO_DISPLAY_CN.get(k, k) for k in keys]
    return keys, cn_list


def _mode_kind(mode_id: str) -> str:
    low = (mode_id or "").lower()
    for prefix, val in _MODE_PREFIX_TO_KIND.items():
        if low.startswith(prefix):
            return val
    return ""


@dataclass
class _SwbStateShim:
    phase: Any = Phase.MULLIGAN
    winner: Optional[int] = None
    win_reason: str = ""
    step_count: int = 0
    active_player: int = 0
    mulligan_player: int = 0
    events: list[dict[str, Any]] = field(default_factory=list)
    log: list[dict[str, Any]] = field(default_factory=list)


class SwbMatchEngine:
    """Drop-in replacement for `BydEngine` powered by Rust `swb_core.WebMatch`."""

    BACKEND = "swb_core"

    def __init__(
        self,
        deck0: list[int],
        deck1: list[int],
        *,
        craft0: Craft = Craft.PORTAL,
        craft1: Craft = Craft.SWORD,
        name0: str = "P1 先手",
        name1: str = "P2 后手",
        seed: Optional[int] = None,
        repo: Optional[CardRepository] = None,
        starting_player: Optional[int] = 0,
    ) -> None:
        if not ensure_swb_loaded():
            raise RuntimeError(f"swb_core unavailable: {_SWB_LOAD_ERROR}")
        self.repo = repo or CardRepository.default()
        self.deck0 = [int(x) for x in deck0]
        self.deck1 = [int(x) for x in deck1]
        self.craft0 = Craft(craft0)
        self.craft1 = Craft(craft1)
        self.name0 = str(name0)
        self.name1 = str(name1)
        self.seed = int(seed if seed is not None else random.SystemRandom().randrange(1, 2**63))
        self.starting_player = starting_player
        self._match = _SWB_MOD.WebMatch(
            self.deck0,
            int(self.craft0),
            self.deck1,
            int(self.craft1),
            self.seed,
            starting_player=self.starting_player,
        )
        self.command_log: list[dict[str, Any]] = []
        self._choice_rollback: Optional[dict[str, Any]] = None
        self._pending_attack: Optional[dict[str, Any]] = None
        self._next_event_id: int = 1
        self._forfeited_winner: Optional[int] = None
        self._forfeited_reason: str = ""
        self.last_action: Optional[Action] = None
        self.state = _SwbStateShim()
        self._log("START", f"对局开始：{self.name0} vs {self.name1}")
        self._sync_shim()

    @classmethod
    def from_snapshot_dict(cls, snap: dict[str, Any], repo: CardRepository) -> "SwbMatchEngine":
        eng = cls(
            list(snap["deck0"]),
            list(snap["deck1"]),
            craft0=Craft(int(snap["craft0"])),
            craft1=Craft(int(snap["craft1"])),
            name0=str(snap["name0"]),
            name1=str(snap["name1"]),
            seed=int(snap["seed"]),
            repo=repo,
            starting_player=snap.get("starting_player", 0),
        )
        eng.state.log.clear()
        for cmd in snap.get("command_log") or []:
            eng._match.apply_command_json(json.dumps(cmd, ensure_ascii=False))
            eng.command_log.append(dict(cmd))
        eng.state.events = [dict(e) for e in (snap.get("events") or [])]
        eng.state.log = [dict(l) for l in (snap.get("log") or [])]
        eng.state.step_count = int(snap.get("step_count", len(eng.command_log)))
        eng._next_event_id = int(snap.get("next_event_id", len(eng.state.events) + 1))
        eng._forfeited_winner = snap.get("forfeited_winner")
        eng._forfeited_reason = str(snap.get("forfeited_reason") or "")
        rb = snap.get("choice_rollback")
        eng._choice_rollback = dict(rb) if isinstance(rb, dict) else None
        pa = snap.get("pending_attack")
        eng._pending_attack = dict(pa) if isinstance(pa, dict) else None
        eng._sync_shim()
        return eng

    def to_snapshot_dict(self) -> dict[str, Any]:
        return {
            "backend": "swb_core",
            "seed": self.seed,
            "starting_player": self.starting_player,
            "deck0": list(self.deck0),
            "deck1": list(self.deck1),
            "craft0": int(self.craft0),
            "craft1": int(self.craft1),
            "name0": self.name0,
            "name1": self.name1,
            "command_log": [dict(c) for c in self.command_log],
            "choice_rollback": dict(self._choice_rollback) if isinstance(self._choice_rollback, dict) else None,
            "pending_attack": dict(self._pending_attack) if isinstance(self._pending_attack, dict) else None,
            "events": [dict(e) for e in self.state.events[-30:]],
            "log": [dict(l) for l in self.state.log[-100:]],
            "step_count": self.state.step_count,
            "next_event_id": self._next_event_id,
            "forfeited_winner": self._forfeited_winner,
            "forfeited_reason": self._forfeited_reason,
        }

    def clone(self) -> "SwbMatchEngine":
        dup = object.__new__(SwbMatchEngine)
        dup.repo = self.repo
        dup.deck0 = list(self.deck0)
        dup.deck1 = list(self.deck1)
        dup.craft0 = self.craft0
        dup.craft1 = self.craft1
        dup.name0 = self.name0
        dup.name1 = self.name1
        dup.seed = self.seed
        dup.starting_player = self.starting_player
        dup._match = self._match.clone_match()
        dup.command_log = [dict(c) for c in self.command_log]
        dup._choice_rollback = dict(self._choice_rollback) if isinstance(self._choice_rollback, dict) else None
        dup._pending_attack = dict(self._pending_attack) if isinstance(self._pending_attack, dict) else None
        dup._next_event_id = self._next_event_id
        dup._forfeited_winner = self._forfeited_winner
        dup._forfeited_reason = self._forfeited_reason
        dup.last_action = self.last_action
        dup.state = _SwbStateShim(
            phase=self.state.phase,
            winner=self.state.winner,
            win_reason=self.state.win_reason,
            step_count=self.state.step_count,
            active_player=self.state.active_player,
            mulligan_player=self.state.mulligan_player,
            events=[dict(e) for e in self.state.events],
            log=[dict(l) for l in self.state.log],
        )
        return dup

    def _raw_state(self) -> dict[str, Any]:
        return json.loads(self._match.export_state_json())

    def _legal_commands(self) -> list[dict[str, Any]]:
        return json.loads(self._match.legal_commands_json())

    def _pname(self, pid: int) -> str:
        return self.name0 if int(pid) == 0 else self.name1

    def _emit_event(self, ev_type: str, **payload: Any) -> None:
        ev = {"id": self._next_event_id, "type": ev_type, **payload}
        self._next_event_id += 1
        self.state.events.append(ev)
        if len(self.state.events) > 60:
            self.state.events = self.state.events[-60:]

    def _log(self, kind: str, text: str) -> None:
        self.state.log.append({"kind": kind, "text": text})
        if len(self.state.log) > 160:
            self.state.log = self.state.log[-160:]

    def _sync_shim(self, raw: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        if raw is None:
            raw = self._raw_state()
        if self._forfeited_winner is not None:
            self.state.phase = Phase.GAME_OVER
            self.state.winner = self._forfeited_winner
            self.state.win_reason = self._forfeited_reason or f"{self._pname(self._forfeited_winner)} 获胜"
            self.state.active_player = int(raw.get("turn_player", 0))
            return raw

        p_raw = str(raw.get("phase") or "MAIN")
        if p_raw == "MULLIGAN":
            self.state.phase = Phase.MULLIGAN
            self.state.mulligan_player = int(raw.get("decision_player", 0))
        elif p_raw == "AWAITING_CHOICE":
            self.state.phase = "AWAITING_CHOICE"
        elif p_raw == "GAME_OVER":
            self.state.phase = Phase.GAME_OVER
            w = raw.get("winner")
            self.state.winner = w
            if not self.state.win_reason:
                self.state.win_reason = f"{self._pname(w)} 赢得了对战！" if w in (0, 1) else "双方平局"
        else:
            self.state.phase = Phase.MAIN
        self.state.active_player = int(raw.get("turn_player", 0))
        return raw

    def forfeit(self, seat: int) -> None:
        winner = 1 - int(seat)
        if self.state.phase == Phase.GAME_OVER:
            return
        self._forfeited_winner = winner
        self._forfeited_reason = f"P{int(seat) + 1} 已退出对局"
        self._choice_rollback = None
        self.state.phase = Phase.GAME_OVER
        self.state.winner = winner
        self.state.win_reason = self._forfeited_reason
        self.state.step_count += 1
        self._log("GAME_OVER", f"P{int(seat) + 1} 退出对局，P{winner + 1} 获胜！")

    def _emit_resolved_attack(
        self,
        pid: int,
        aid: int,
        tid: int,
        u_before: Optional[dict[str, Any]],
        t_before: Optional[dict[str, Any]],
        opp_life_before: int,
        opp_barrier_before: bool,
        raw_after: dict[str, Any],
    ) -> None:
        p_after = raw_after["players"][pid]
        opp_after = raw_after["players"][1 - pid]
        u_after = next((u for u in p_after["board"] if int(u["instance_id"]) == aid), None)
        t_after = next((u for u in opp_after["board"] if int(u["instance_id"]) == tid), None) if tid != -1 else None

        src_bid = int(u_before["base_id"]) if u_before else (int(u_after["base_id"]) if u_after else 0)
        src_cd = self.repo.maybe_get(src_bid) if src_bid else None
        src_name = src_cd.name if src_cd else "随从"
        tgt_bid = int(t_before["base_id"]) if t_before else (int(t_after["base_id"]) if t_after else None)

        if tid == -1:
            barrier_broken = bool(opp_barrier_before and not opp_after.get("leader_barrier"))
        else:
            barrier_broken = bool(
                t_before
                and t_before.get("barrier")
                and t_after is not None
                and not t_after.get("barrier")
                and int(t_after.get("life", 0)) == int(t_before.get("life", 0))
            )

        self._emit_event(
            "ATTACK",
            player=pid,
            source_id=aid,
            target_id=int(tid),
            source_base_id=src_bid,
            source_name=src_name,
            source_atk=int(u_before.get("atk", 0)) if u_before else 0,
            source_life_before=int(u_before.get("life", 0)) if u_before else 0,
            source_life_after=int(u_after.get("life", 0)) if u_after else 0,
            source_evolved=bool(u_before.get("evolved")) if u_before else False,
            source_super_evolved=bool(u_before.get("super_evolved")) if u_before else False,
            source_destroyed=bool(u_before is not None and u_after is None),
            target_base_id=tgt_bid,
            target_atk=int(t_before.get("atk", 0)) if t_before else 0,
            target_life_before=int(t_before.get("life", 0)) if t_before else opp_life_before,
            target_life_after=int(t_after.get("life", 0)) if t_after else (0 if tid != -1 else int(opp_after.get("health", 0))),
            target_destroyed=bool(tid != -1 and t_before is not None and t_after is None),
            target_barrier_broken=barrier_broken,
            leader_damage=max(0, opp_life_before - int(opp_after.get("health", 0))),
        )

    def _execute_command(self, cmd: dict[str, Any]) -> None:
        raw_before = self._raw_state()
        kind = str(cmd["cmd"])
        pid = int(cmd["player_index"])
        was_main = str(raw_before.get("phase") or "") == "MAIN"
        pre_decks = (
            int(raw_before["players"][0]["deck_count"]),
            int(raw_before["players"][1]["deck_count"]),
        )
        pre_snap = {
            "actor": pid,
            "cmd_len": len(self.command_log),
            "ev_len": len(self.state.events),
            "log_len": len(self.state.log),
        }
        p_before = raw_before["players"][pid]

        before_board_ids = {int(u["instance_id"]) for u in p_before["board"]}
        played_card_meta: Optional[dict[str, Any]] = None
        if kind == "PlayCard":
            hi = int(cmd["hand_index"])
            if 0 <= hi < len(p_before["hand"]):
                played_card_meta = p_before["hand"][hi]

        self._match.apply_command_json(json.dumps(cmd, ensure_ascii=False))
        self.command_log.append(dict(cmd))
        self.state.step_count += 1

        raw_after = self._raw_state()
        post_decks = (
            int(raw_after["players"][0]["deck_count"]),
            int(raw_after["players"][1]["deck_count"]),
        )
        if (
            was_main
            and str(raw_after.get("phase") or "") == "AWAITING_CHOICE"
            and pre_decks == post_decks
            and kind in ("Evolve", "SuperEvolve", "PlayCard", "ActivateAmulet", "BeginFusion")
        ):
            self._choice_rollback = pre_snap
        elif str(raw_after.get("phase") or "") != "AWAITING_CHOICE" or pre_decks != post_decks:
            self._choice_rollback = None
        p_after = raw_after["players"][pid]

        if kind == "Choose":
            pc = raw_before.get("pending_choice") or {}
            oid = str(cmd["option_id"])
            if raw_before.get("phase") == "MULLIGAN" and oid.startswith("mulligan:"):
                mask = int(oid.split(":", 1)[1])
                cnt = bin(mask).count("1")
                self._log("MULLIGAN", f"{self._pname(pid)} 更换了 {cnt} 张起手牌")
            else:
                hit_opt = None
                lbl = oid
                for opt in pc.get("options") or ():
                    if opt.get("option_id") == oid:
                        hit_opt = opt
                        lbl = str(opt.get("label") or oid)
                        break
                self._log("CHOICE", f"{self._pname(pid)} 选择：{lbl}")
                if hit_opt and str(pc.get("choice_kind") or "").lower() != "fusion":
                    eid = hit_opt.get("entity_id")
                    lpi = hit_opt.get("leader_player_index")
                    board_ids_before = {
                        int(u["instance_id"])
                        for pl in raw_before.get("players") or ()
                        for u in pl.get("board") or ()
                    }
                    is_board_tgt = eid is not None and int(eid) in board_ids_before
                    is_leader_tgt = lpi in (0, 1)
                    if is_board_tgt or is_leader_tgt:
                        cont_head = str(pc.get("continuation_id") or "").split(":", 1)[0]
                        src_bid = int(cont_head) if cont_head.isdigit() else 0
                        src_u = None
                        if src_bid > 0:
                            matches = [u for u in p_before["board"] if int(u["base_id"]) == src_bid]
                            if matches:
                                src_u = matches[-1]
                        self._emit_event(
                            "EFFECT_TARGET",
                            player=pid,
                            source_id=int(src_u["instance_id"]) if src_u else None,
                            source_base_id=src_bid,
                            target_id=int(eid) if is_board_tgt else -1,
                            target_leader=int(lpi) if is_leader_tgt else None,
                        )
            if self._pending_attack is not None and str(raw_after.get("phase") or "") != "AWAITING_CHOICE":
                pa = self._pending_attack
                self._pending_attack = None
                self._emit_resolved_attack(
                    pa["pid"],
                    pa["aid"],
                    pa["tid"],
                    pa["u_before"],
                    pa["t_before"],
                    pa["opp_life_before"],
                    pa["opp_barrier_before"],
                    raw_after,
                )

        elif kind == "PlayCard":
            mid = str(cmd.get("mode_id") or "normal")
            pmode = _mode_kind(mid)
            if played_card_meta is not None:
                bid = int(played_card_meta["base_id"])
                cd = self.repo.maybe_get(bid)
                cname = cd.name if cd else str(bid)
                if pmode == "ACCELERATE":
                    ctype = "SPELL"
                elif pmode == "CRYSTALLIZE":
                    ctype = "AMULET"
                else:
                    ctype = cd.card_type.name if cd else "FOLLOWER"
                new_units = [u for u in p_after["board"] if int(u["instance_id"]) not in before_board_ids]
                entered_iid = None
                if new_units:
                    for u in new_units:
                        if int(u["base_id"]) == bid:
                            entered_iid = int(u["instance_id"])
                            break
                    if entered_iid is None:
                        entered_iid = int(new_units[0]["instance_id"])
                self._emit_event(
                    "PLAY_CARD",
                    player=pid,
                    base_id=bid,
                    card_name=cname,
                    card_type=ctype,
                    play_mode=pmode,
                    instance_id=entered_iid,
                    target_id=None,
                )
                mode_tag = f"（{pmode}）" if pmode else ""
                self._log("PLAY", f"{self._pname(pid)} 打出了『{cname}』{mode_tag}")

        elif kind == "Attack":
            aid = int(cmd["attacker_id"])
            tid = cmd.get("target_id")
            if tid is None:
                tid = -1
            u_info = next((u for u in p_before["board"] if int(u["instance_id"]) == aid), None)
            u_cd = self.repo.maybe_get(int(u_info["base_id"])) if u_info else None
            u_name = u_cd.name if u_cd else "随从"
            opp_before = raw_before["players"][1 - pid]
            t_info = next((u for u in opp_before["board"] if int(u["instance_id"]) == int(tid)), None) if int(tid) != -1 else None
            opp_life_before = int(opp_before["health"])
            opp_barrier_before = bool(opp_before.get("leader_barrier"))
            if int(tid) == -1:
                self._log("ATTACK", f"{self._pname(pid)} 的『{u_name}』攻击敌方主战者")
            else:
                t_cd = self.repo.maybe_get(int(t_info["base_id"])) if t_info else None
                t_name = t_cd.name if t_cd else "随从"
                self._log("ATTACK", f"『{u_name}』攻击了『{t_name}』")
            if str(raw_after.get("phase") or "") == "AWAITING_CHOICE":
                self._pending_attack = {
                    "pid": pid,
                    "aid": aid,
                    "tid": int(tid),
                    "u_before": u_info,
                    "t_before": t_info,
                    "opp_life_before": opp_life_before,
                    "opp_barrier_before": opp_barrier_before,
                }
            else:
                self._pending_attack = None
                self._emit_resolved_attack(
                    pid,
                    aid,
                    int(tid),
                    u_info,
                    t_info,
                    opp_life_before,
                    opp_barrier_before,
                    raw_after,
                )

        elif kind in ("Evolve", "SuperEvolve"):
            uid = int(cmd["unit_id"])
            is_sevo = kind == "SuperEvolve"
            u_info = next((u for u in p_after["board"] if int(u["instance_id"]) == uid), None)
            if u_info is None:
                u_info = next((u for u in p_before["board"] if int(u["instance_id"]) == uid), None)
            bid = int(u_info["base_id"]) if u_info else 0
            u_cd = self.repo.maybe_get(bid) if bid else None
            u_name = u_cd.name if u_cd else "随从"
            self._emit_event(
                "SUPER_EVOLVE" if is_sevo else "EVOLVE",
                player=pid,
                source_id=uid,
                base_id=bid,
                card_name=u_name,
                target_id=None,
            )
            tag = "超进化" if is_sevo else "进化"
            self._log("EVOLVE", f"{self._pname(pid)} {tag}了『{u_name}』")

        elif kind == "ActivateAmulet":
            aid = int(cmd["amulet_id"])
            a_info = next((u for u in p_before["board"] if int(u["instance_id"]) == aid), None)
            bid = int(a_info["base_id"]) if a_info else 0
            a_cd = self.repo.maybe_get(bid) if bid else None
            a_name = a_cd.name if a_cd else "护符"
            self._emit_event("ENGAGE", player=pid, source_id=aid, base_id=bid, card_name=a_name)
            self._log("ENGAGE", f"{self._pname(pid)} 启动了『{a_name}』")

        elif kind == "UseExtraPP":
            self._log("BONUS_PP", f"{self._pname(pid)} 使用了额外能量点 (+1 PP)")

        elif kind == "CancelExtraPP":
            self._log("BONUS_PP", f"{self._pname(pid)} 取消了额外能量点")

        elif kind == "EndTurn":
            nxt = int(raw_after.get("turn_player", 1 - pid))
            nxt_turn = int(raw_after["players"][nxt]["turn_count"])
            if raw_after.get("phase") != "GAME_OVER":
                self._log("TURN", f"── {self._pname(nxt)} 第 {nxt_turn} 回合 ──")

        self._sync_shim(raw_after)

    def _apply_fuse_macro(self, action: Action) -> None:
        raw = self._raw_state()
        pid = int(action.player)
        if raw.get("phase") != "MAIN" or int(raw.get("turn_player", -1)) != pid:
            raise ValueError("当前不是可以融合的主阶段")
        hand = raw["players"][pid]["hand"]
        if action.hand_index is None or not (0 <= action.hand_index < len(hand)):
            raise ValueError("无效的融合主体手牌索引")
        mat_indices = sorted(set(int(i) for i in action.indices))
        if not mat_indices or action.hand_index in mat_indices:
            raise ValueError("无效的融合素材")
        if any(not (0 <= i < len(hand)) for i in mat_indices):
            raise ValueError("融合素材索引越界")

        host_card = hand[action.hand_index]
        host_eid = int(host_card["instance_id"])
        host_bid = int(host_card["base_id"])
        host_cd = self.repo.maybe_get(host_bid)
        host_name = host_cd.name if host_cd else str(host_bid)
        mat_eids = [int(hand[i]["instance_id"]) for i in mat_indices]
        mat_names = [
            (self.repo.maybe_get(int(hand[i]["base_id"])).name if self.repo.maybe_get(int(hand[i]["base_id"])) else str(hand[i]["base_id"]))
            for i in mat_indices
        ]

        snap_match = self._match.clone_match()
        snap_cmds_len = len(self.command_log)
        try:
            cmds_seq: list[dict[str, Any]] = [
                {"cmd": "BeginFusion", "player_index": pid, "fusion_entity_id": host_eid},
                *({"cmd": "Choose", "player_index": pid, "option_id": f"hand:{meid}"} for meid in mat_eids),
                {"cmd": "Choose", "player_index": pid, "option_id": "fusion:confirm"},
            ]
            for c in cmds_seq:
                self._match.apply_command_json(json.dumps(c, ensure_ascii=False))
                self.command_log.append(c)
        except Exception as exc:
            self._match = snap_match
            del self.command_log[snap_cmds_len:]
            raise ValueError(f"融合失败：{exc}") from exc

        self.state.step_count += 1
        self._emit_event("FUSE", player=pid, base_id=host_bid, card_name=host_name)
        self._log("FUSE", f"{self._pname(pid)} 将『{'、'.join(mat_names)}』融合至『{host_name}』")
        self._sync_shim()

    def step(self, action_or_dict: Action | dict[str, Any]) -> None:
        if self._forfeited_winner is not None:
            raise ValueError("对局已结束")
        action = action_or_dict if isinstance(action_or_dict, Action) else Action.from_dict(action_or_dict)
        self.last_action = action
        at = action.action_type
        pid = int(action.player)

        if at == ActionType.MULLIGAN:
            mask = 0
            for idx in action.indices:
                mask |= 1 << int(idx)
            self._execute_command({"cmd": "Choose", "player_index": pid, "option_id": f"mulligan:{mask}"})
            return

        if at == ActionType.CHOOSE:
            opt_ids = [str(x) for x in action.option_ids] if action.option_ids else ([str(action.option_id)] if action.option_id else [])
            if not opt_ids:
                raise ValueError("缺少 option_id")
            if len(opt_ids) == 1:
                self._execute_command({"cmd": "Choose", "player_index": pid, "option_id": opt_ids[0]})
                return
            snap_match = self._match.clone_match()
            snap_cmd_len = len(self.command_log)
            snap_ev_len = len(self.state.events)
            snap_log_len = len(self.state.log)
            snap_step = self.state.step_count
            snap_next_ev = self._next_event_id
            snap_rb = dict(self._choice_rollback) if isinstance(self._choice_rollback, dict) else None
            snap_pa = dict(self._pending_attack) if isinstance(self._pending_attack, dict) else None
            try:
                for oid in opt_ids:
                    self._execute_command({"cmd": "Choose", "player_index": pid, "option_id": oid})
            except Exception:
                self._match = snap_match
                del self.command_log[snap_cmd_len:]
                del self.state.events[snap_ev_len:]
                del self.state.log[snap_log_len:]
                self.state.step_count = snap_step
                self._next_event_id = snap_next_ev
                self._choice_rollback = snap_rb
                self._pending_attack = snap_pa
                self._sync_shim()
                raise
            if snap_rb is not None and str(self._raw_state().get("phase") or "") == "AWAITING_CHOICE":
                self._choice_rollback = snap_rb
            return

        if at == ActionType.CANCEL_CHOICE:
            raw = self._raw_state()
            rb = self._choice_rollback
            if not rb or str(raw.get("phase") or "") != "AWAITING_CHOICE" or pid != int(rb["actor"]):
                raise ValueError("当前选择不可取消")
            del self.command_log[int(rb["cmd_len"]):]
            del self.state.events[int(rb["ev_len"]):]
            del self.state.log[int(rb["log_len"]):]
            self.state.step_count += 1
            self._choice_rollback = None
            self._pending_attack = None
            rebuilt = _SWB_MOD.WebMatch(
                self.deck0,
                int(self.craft0),
                self.deck1,
                int(self.craft1),
                self.seed,
                starting_player=self.starting_player,
            )
            for cmd in self.command_log:
                rebuilt.apply_command_json(json.dumps(cmd, ensure_ascii=False))
            self._match = rebuilt
            self._sync_shim()
            return

        if at == ActionType.FUSE:
            self._apply_fuse_macro(action)
            return

        if at == ActionType.PLAY_CARD:
            if action.hand_index is None:
                raise ValueError("缺少 hand_index")
            mid = action.mode_id
            if not mid:
                legal = [
                    c for c in self._legal_commands()
                    if c["cmd"] == "PlayCard" and int(c["player_index"]) == pid and int(c["hand_index"]) == int(action.hand_index)
                ]
                if not legal:
                    raise ValueError("该卡牌当前不可打出")
                idx = int(action.mode_index) if action.mode_index is not None and 0 <= int(action.mode_index) < len(legal) else 0
                mid = str(legal[idx]["mode_id"])
            self._execute_command({
                "cmd": "PlayCard",
                "player_index": pid,
                "hand_index": int(action.hand_index),
                "mode_id": mid,
            })
            return

        if at == ActionType.ATTACK:
            if action.source_id is None:
                raise ValueError("缺少攻击随从 source_id")
            tid = None if (action.target_id is None or int(action.target_id) < 0) else int(action.target_id)
            self._execute_command({
                "cmd": "Attack",
                "player_index": pid,
                "attacker_id": int(action.source_id),
                "target_id": tid,
            })
            return

        if at == ActionType.EVOLVE:
            if action.source_id is None:
                raise ValueError("缺少进化随从 source_id")
            self._execute_command({"cmd": "Evolve", "player_index": pid, "unit_id": int(action.source_id)})
            return

        if at == ActionType.SUPER_EVOLVE:
            if action.source_id is None:
                raise ValueError("缺少超进化随从 source_id")
            self._execute_command({"cmd": "SuperEvolve", "player_index": pid, "unit_id": int(action.source_id)})
            return

        if at == ActionType.ENGAGE:
            if action.source_id is None:
                raise ValueError("缺少启动护符 source_id")
            self._execute_command({"cmd": "ActivateAmulet", "player_index": pid, "amulet_id": int(action.source_id)})
            return

        if at == ActionType.USE_BONUS_PP:
            self._execute_command({"cmd": "UseExtraPP", "player_index": pid})
            return

        if at == ActionType.CANCEL_BONUS_PP:
            self._execute_command({"cmd": "CancelExtraPP", "player_index": pid})
            return

        if at == ActionType.END_TURN:
            self._execute_command({"cmd": "EndTurn", "player_index": pid})
            return

        raise ValueError(f"不支持的动作类型：{at}")

    def step_ai(self, *, level: str = "master") -> dict[str, Any]:
        """Run swb-core PIMC Teacher search for the current decision player and execute its move."""
        if self.state.phase == Phase.GAME_OVER:
            raise ValueError("对局已结束")
        if level == "fast":
            worlds, beam, reply = 2, 12, False
        else:
            worlds, beam, reply = 6, 24, True
        res = json.loads(self._match.ai_choose_command_json(worlds=worlds, beam=beam, reply=reply))
        cmd = res["command"]
        self._execute_command(cmd)
        return {
            "command": cmd,
            "all_lethal": bool(res.get("all_lethal")),
            "lethal_worlds": int(res.get("lethal_worlds", 0)),
            "worlds": int(res.get("worlds", worlds)),
            "micros": int(res.get("micros", 0)),
        }

    def _enrich_crest(self, cr: dict[str, Any], craft: Craft) -> dict[str, Any]:
        src_bid = int(cr["base_id"])
        src_cd = self.repo.maybe_get(src_bid)
        crest_bid = src_bid
        desc = ""
        name = str(cr.get("emblem_id") or src_bid)
        if src_cd is not None:
            desc = src_cd.skill_text
            for se in src_cd.specific_effects:
                if int(se.get("specific_effect_type") or 0) == 1:
                    crest_bid = int(se["card_id"])
                    desc = str(se.get("skill_text") or desc)
                    break
            crest_cd = self.repo.maybe_get(crest_bid)
            if crest_cd is not None:
                name = crest_cd.name
                if crest_cd.skill_text:
                    desc = crest_cd.skill_text
            else:
                name = f"纹章：{src_cd.name}"
        return {
            "instance_id": int(cr["instance_id"]),
            "base_id": crest_bid,
            "art_base_id": src_bid,
            "name": name,
            "countdown": cr.get("countdown"),
            "description": desc,
            "craft": craft.name,
        }

    def _enrich_faith(self, ft: dict[str, Any], craft: Craft) -> dict[str, Any]:
        src_bid = int(ft["base_id"])
        src_cd = self.repo.maybe_get(src_bid)
        faith_bid = src_bid
        desc = ""
        name = str(ft.get("faith_id") or src_bid)
        if src_cd is not None:
            desc = src_cd.skill_text
            for se in src_cd.specific_effects:
                if int(se.get("specific_effect_type") or 0) == 4:
                    faith_bid = int(se["card_id"])
                    desc = str(se.get("skill_text") or desc)
                    break
            faith_cd = self.repo.maybe_get(faith_bid)
            if faith_cd is not None:
                name = faith_cd.name
                if faith_cd.skill_text:
                    desc = faith_cd.skill_text
            else:
                name = f"信仰：{src_cd.name}"
        return {
            "instance_id": int(ft["instance_id"]),
            "base_id": faith_bid,
            "art_base_id": src_bid,
            "name": name,
            "faith_value": int(ft.get("faith_value", 0)),
            "description": desc,
            "craft": craft.name,
        }

    def _convert_hand_card(
        self,
        hc: dict[str, Any],
        pid: int,
        legal_play_modes_for_slot: list[tuple[str, str, int]],
    ) -> dict[str, Any]:
        bid = int(hc["base_id"])
        cd = self.repo.maybe_get(bid)
        craft = cd.craft if cd else (self.craft0 if pid == 0 else self.craft1)
        ctype = cd.card_type.name if cd else "FOLLOWER"
        tribes = list(cd.tribes) if cd else []
        tribe_names = [TRIBE_CN[t] for t in tribes if t in TRIBE_CN and TRIBE_CN[t]]
        keys, keys_cn = _map_keywords(list(hc.get("keywords_cn") or []))

        all_modes = hc.get("all_modes") or []
        enh_costs = [int(m[2]) for m in all_modes if m[1] == "enhance"]
        enhance_cost = min(enh_costs) if enh_costs else None
        sel_enh = hc.get("selected_enhance")
        enhance_active = sel_enh is not None

        alt_play_mode: Optional[str] = None
        effective_cost = int(hc["cost"])
        yellow_active = bool(enhance_active)
        if enhance_active:
            effective_cost = int(sel_enh[1])
        elif len(legal_play_modes_for_slot) == 1:
            mid, mtype, mcost = legal_play_modes_for_slot[0]
            if mtype == "accelerate":
                alt_play_mode = "ACCELERATE"
                effective_cost = int(mcost)
                yellow_active = True
            elif mtype == "crystallize":
                alt_play_mode = "CRYSTALLIZE"
                effective_cost = int(mcost)
                yellow_active = True

        mode_labels: list[str] = []
        if len(legal_play_modes_for_slot) > 1:
            for mid, mtype, mcost in legal_play_modes_for_slot:
                if mid == "normal":
                    mode_labels.append(f"原牌打出 ({int(hc['cost'])}费)")
                else:
                    lbl = _MODE_TYPE_LABEL.get(mtype, mid)
                    mode_labels.append(f"{lbl} ({int(mcost)}费)")

        return {
            "instance_id": int(hc["instance_id"]),
            "base_id": bid,
            "owner": pid,
            "name": cd.name if cd else str(bid),
            "card_type": ctype,
            "craft": craft.name,
            "cost": int(hc["cost"]),
            "base_cost": int(hc["base_cost"]),
            "effective_cost": effective_cost,
            "atk": int(hc.get("atk", 0)),
            "life": int(hc.get("life", 0)),
            "max_life": int(hc.get("life", 0)),
            "tribes": tribes,
            "tribe_names": tribe_names,
            "keywords": keys,
            "keywords_cn": keys_cn,
            "countdown": cd.chant_count if cd else 0,
            "stack_count": 0,
            "evolved": False,
            "super_evolved": False,
            "fused_this_turn": bool(hc.get("fused_this_turn")),
            "fused_ids": list(hc.get("fused_material_ids") or []),
            "spellboost_count": int(hc.get("spellboost", 0)),
            "sba_gauge": int(hc.get("sba_gauge", 0)),
            "enhance_cost": enhance_cost,
            "enhance_active": enhance_active,
            "alt_play_mode": alt_play_mode,
            "yellow_active": yellow_active,
            "modes": mode_labels,
            "play_target": "none",
            "evolve_target": "none",
            "super_evolve_target": "none",
            "scripted": True,
            "skill_text": cd.skill_text if cd else "",
            "image_url": cd.image_url if cd else "",
        }

    def _convert_board_card(self, bc: dict[str, Any], pid: int) -> dict[str, Any]:
        bid = int(bc["base_id"])
        cd = self.repo.maybe_get(bid)
        craft = cd.craft if cd else (self.craft0 if pid == 0 else self.craft1)
        tribes = list(cd.tribes) if cd else []
        tribe_names = [TRIBE_CN[t] for t in tribes if t in TRIBE_CN and TRIBE_CN[t]]
        es = int(bc.get("earth_sigil_count", 0))
        clue = int(bc.get("clue_count", 0))
        keys, keys_cn = _map_keywords(
            list(bc.get("keywords_cn") or []),
            lure_only=bool(bc.get("lure_only")),
            earth_sigil=(es > 0),
            evidence=(clue > 0),
            barrier_active=bool(bc.get("barrier")),
            ambush_active=bool(bc.get("ambush")),
        )
        ctype = str(bc.get("card_type") or (cd.card_type.name if cd else "FOLLOWER"))
        return {
            "instance_id": int(bc["instance_id"]),
            "base_id": bid,
            "owner": pid,
            "name": cd.name if cd else str(bid),
            "card_type": ctype,
            "craft": craft.name,
            "cost": int(bc.get("cost", cd.cost if cd else 0)),
            "base_cost": int(bc.get("cost", cd.cost if cd else 0)),
            "atk": int(bc.get("atk", 0)),
            "life": int(bc.get("life", 0)),
            "max_life": int(bc.get("max_life", 0)),
            "tribes": tribes,
            "tribe_names": tribe_names,
            "keywords": keys,
            "keywords_cn": keys_cn,
            "countdown": int(bc.get("countdown", 0)),
            "stack_count": es if es > 0 else clue,
            "evolved": bool(bc.get("evolved")),
            "super_evolved": bool(bc.get("super_evolved")),
            "can_attack_leader": bool(bc.get("can_attack_leader")),
            "evolve_target": "none",
            "super_evolve_target": "none",
            "engage_cost": int(bc.get("engage_cost", 0)),
            "engage_target": "none",
            "has_engage": bool(bc.get("has_engage")),
            "scripted": True,
            "skill_text": cd.skill_text if cd else "",
            "image_url": cd.image_url if cd else "",
        }

    def _aggregate_card_ids(self, id_list: list[Any]) -> list[dict[str, Any]]:
        grouped: dict[int, dict[str, Any]] = {}
        for raw_id in id_list:
            bid = int(raw_id)
            entry = grouped.get(bid)
            if entry is not None:
                entry["count"] += 1
                continue
            cd = self.repo.maybe_get(bid)
            grouped[bid] = {
                "base_id": bid,
                "name": cd.name if cd else str(bid),
                "card_type": cd.card_type.name if cd else "FOLLOWER",
                "count": 1,
            }
        return list(grouped.values())

    def to_dict(self) -> dict[str, Any]:
        raw = self._raw_state()
        self._sync_shim(raw)

        phase_str = str(raw["phase"])
        if self._forfeited_winner is not None:
            phase_str = "GAME_OVER"

        legal_cmds = [] if self._forfeited_winner is not None else self._legal_commands()

        # Index legal PlayCard modes per (player, hand_index) to populate modes & mode_id cleanly
        play_modes_by_slot: dict[tuple[int, int], list[tuple[str, str, int]]] = {}
        hand_lookup: dict[tuple[int, int], dict[str, Any]] = {}
        for p in raw["players"]:
            pid = int(p["player_id"])
            for hi, hc in enumerate(p["hand"]):
                hand_lookup[(pid, hi)] = hc

        for cmd in legal_cmds:
            if cmd["cmd"] != "PlayCard":
                continue
            pid = int(cmd["player_index"])
            hi = int(cmd["hand_index"])
            mid = str(cmd["mode_id"])
            hc = hand_lookup.get((pid, hi))
            mtype = "normal"
            mcost = int(hc["cost"]) if hc else 0
            if mid != "normal" and hc:
                for m in (hc.get("all_modes") or []):
                    if m[0] == mid:
                        mtype = str(m[1])
                        mcost = int(m[2])
                        break
            play_modes_by_slot.setdefault((pid, hi), []).append((mid, mtype, mcost))

        legal_actions: list[dict[str, Any]] = []
        if phase_str == "MULLIGAN":
            dp = int(raw["decision_player"])
            legal_actions.append(
                Action(ActionType.MULLIGAN, player=dp, indices=()).to_dict()
            )
        elif phase_str == "AWAITING_CHOICE":
            pc = raw.get("pending_choice") or {}
            dp = int(pc.get("player_index", raw["decision_player"]))
            for opt in pc.get("options") or []:
                legal_actions.append(
                    Action(ActionType.CHOOSE, player=dp, option_id=str(opt["option_id"])).to_dict()
                )
        elif phase_str == "MAIN":
            for cmd in legal_cmds:
                ckind = cmd["cmd"]
                pid = int(cmd["player_index"])
                if ckind == "PlayCard":
                    hi = int(cmd["hand_index"])
                    mid = str(cmd["mode_id"])
                    slot_modes = play_modes_by_slot.get((pid, hi), [])
                    mode_idx = next((idx for idx, m in enumerate(slot_modes) if m[0] == mid), None)
                    legal_actions.append(
                        Action(
                            ActionType.PLAY_CARD,
                            player=pid,
                            hand_index=hi,
                            mode_index=mode_idx if len(slot_modes) > 1 else None,
                            mode_id=mid,
                        ).to_dict()
                    )
                elif ckind == "Attack":
                    tid = cmd.get("target_id")
                    legal_actions.append(
                        Action(
                            ActionType.ATTACK,
                            player=pid,
                            source_id=int(cmd["attacker_id"]),
                            target_id=(-1 if tid is None else int(tid)),
                        ).to_dict()
                    )
                elif ckind == "Evolve":
                    legal_actions.append(
                        Action(ActionType.EVOLVE, player=pid, source_id=int(cmd["unit_id"])).to_dict()
                    )
                elif ckind == "SuperEvolve":
                    legal_actions.append(
                        Action(ActionType.SUPER_EVOLVE, player=pid, source_id=int(cmd["unit_id"])).to_dict()
                    )
                elif ckind == "ActivateAmulet":
                    legal_actions.append(
                        Action(ActionType.ENGAGE, player=pid, source_id=int(cmd["amulet_id"])).to_dict()
                    )
                elif ckind == "UseExtraPP":
                    legal_actions.append(
                        Action(ActionType.USE_BONUS_PP, player=pid).to_dict()
                    )
                elif ckind == "EndTurn":
                    legal_actions.append(
                        Action(ActionType.END_TURN, player=pid).to_dict()
                    )

        fusible_options: list[dict[str, Any]] = []
        active_pid = int(raw["turn_player"])
        players_out: list[dict[str, Any]] = []
        mull_done = raw.get("mulligan_completed") or [False, False]

        for p in raw["players"]:
            pid = int(p["player_id"])
            craft = Craft(int(p["class_id"]))
            hand_out = []
            for hi, hc in enumerate(p["hand"]):
                slot_modes = play_modes_by_slot.get((pid, hi), [])
                hand_out.append(self._convert_hand_card(hc, pid, slot_modes))
                if phase_str == "MAIN" and pid == active_pid and hc.get("can_fuse") and hc.get("fuse_candidates"):
                    bid = int(hc["base_id"])
                    cd = self.repo.maybe_get(bid)
                    max_m = hc.get("fuse_max_materials")
                    fusible_options.append({
                        "host_index": hi,
                        "host_instance_id": int(hc["instance_id"]),
                        "host_base_id": bid,
                        "host_name": cd.name if cd else str(bid),
                        "valid_material_indices": [int(i) for i in hc["fuse_candidates"]],
                        "multi_select": (max_m is None or int(max_m) > 1),
                    })

            board_out = [self._convert_board_card(bc, pid) for bc in p["board"]]
            crests_out = [self._enrich_crest(cr, craft) for cr in p["crests"]]
            faiths_out = [self._enrich_faith(ft, craft) for ft in p["faiths"]]

            played_ids = list(p.get("played_card_ids") or [])
            entered_ids = list(p.get("entered_follower_ids") or [])
            grave_ids = list(p.get("graveyard_ids") or [])
            match_stats = {
                "evolve_count": int(p["evolve_count"]),
                "played_count": len(played_ids),
                "entered_follower_count": len(entered_ids),
                "graveyard_count": len(grave_ids),
                "follower_attacks_this_turn": int(p.get("follower_attacks_this_turn", 0)),
                "followers_destroyed_this_turn": int(p.get("followers_destroyed_this_turn", 0)),
                "played_cards": self._aggregate_card_ids(played_ids),
                "entered_followers": self._aggregate_card_ids(entered_ids),
                "graveyard": self._aggregate_card_ids(grave_ids),
            }

            players_out.append({
                "player_id": pid,
                "name": self._pname(pid),
                "craft": craft.name,
                "life": int(p["health"]),
                "max_life": int(p["max_health"]),
                "pp": int(p["pp"]),
                "max_pp": int(p["max_pp"]),
                "ep": int(p["ep"]),
                "sep": int(p["sep"]),
                "turn_count": int(p["turn_count"]),
                "evolved_this_turn": bool(p["evolved_this_turn"]),
                "super_evolved_this_turn": bool(p.get("super_evolved_this_turn", False)),
                "evolve_unlocked": bool(p["evolve_unlocked"]),
                "super_evolve_unlocked": bool(p["super_evolve_unlocked"]),
                "can_evolve_now": bool(p["can_evolve_now"]),
                "can_super_evolve_now": bool(p["can_super_evolve_now"]),
                "can_use_bonus_pp": bool(p["can_use_bonus_pp"]),
                "can_cancel_bonus_pp": bool(p.get("can_cancel_bonus_pp", False)),
                "extra_pp_available": bool(p.get("extra_pp_available", False)),
                "bonus_pp_pending": bool(p.get("bonus_pp_pending", False)),
                "bonus_pp_early_available": bool(p["bonus_pp_early_available"]),
                "bonus_pp_late_available": bool(p["bonus_pp_late_available"]),
                "leader_barrier": bool(p["leader_barrier"]),
                "has_victory_card": str(p.get("empty_deck_outcome")) == "victory",
                "combo_count": int(p["combo_count"]),
                "rally_count": int(p["rally_count"]),
                "evolve_count": int(p["evolve_count"]),
                "is_overflow": bool(p["is_overflow"]),
                "earth_sigils": int(p["earth_sigils"]),
                "evidence_count": int(p["evidence_count"]),
                "mulligan_done": bool(mull_done[pid]),
                "deck_count": int(p["deck_count"]),
                "cemetery_count": int(p["cemetery_count"]),
                "hand": hand_out,
                "board": board_out,
                "crests": crests_out,
                "faiths": faiths_out,
                "match_stats": match_stats,
            })

        pending_choice = raw.get("pending_choice")
        if isinstance(pending_choice, dict):
            opts_out = []
            for o in pending_choice.get("options") or ():
                o2 = dict(o)
                if o2.get("base_id") is not None:
                    cd = self.repo.maybe_get(int(o2["base_id"]))
                    if cd:
                        o2["card_name"] = cd.name
                        o2["skill_text"] = cd.skill_text
                opts_out.append(o2)
            pending_choice = dict(pending_choice)
            pending_choice["options"] = opts_out

        return {
            "engine_backend": "swb_core",
            "phase": phase_str,
            "active_player": active_pid,
            "decision_player": int(raw["decision_player"]),
            "mulligan_player": self.state.mulligan_player,
            "winner": self.state.winner,
            "win_reason": self.state.win_reason,
            "step_count": self.state.step_count,
            "can_cancel_choice": bool(self._choice_rollback and phase_str == "AWAITING_CHOICE"),
            "_choice_rollback_actor": (int(self._choice_rollback["actor"]) if self._choice_rollback else None),
            "players": players_out,
            "legal_actions": legal_actions,
            "fusible_options": fusible_options,
            "pending_choice": pending_choice,
            "events": self.state.events[-20:],
            "log": self.state.log[-80:],
        }
