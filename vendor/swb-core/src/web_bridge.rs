//! Rich JSON PyO3 bridge and built-in PIMC search AI for the Web tabletop.

use std::collections::HashMap;
use std::sync::{Arc, OnceLock};

#[cfg(feature = "python")]
use pyo3::exceptions::{PyRuntimeError, PyValueError};
#[cfg(feature = "python")]
use pyo3::prelude::*;
use serde_json::{json, Value};

use crate::bundle::{bundle, Card};
use crate::engine::{rb, Engine, GameConfig};
use crate::env::{self, deck_from_ids, Env};
use crate::search::arena::TurnMemory;
use crate::search::determinize::Belief;
use crate::search::eval::{Heuristic, Weights};
use crate::search::plan::PlanCfg;
use crate::search::teacher::{analyze_with, make_pool, LineCache, TeacherCfg};
use crate::state::{BoardCard, ChoiceOption, Command, GameState, Phase};

fn pool_belief() -> &'static Arc<Belief> {
    static POOL_BELIEF: OnceLock<Arc<Belief>> = OnceLock::new();
    POOL_BELIEF.get_or_init(|| {
        let b = bundle();
        let mut by_class: HashMap<i64, Vec<Card>> = HashMap::new();
        for cls in 0..=7i64 {
            let mut list: Vec<Card> = Vec::new();
            for c in &b.cards {
                if c.is_collectible && (c.class_id == cls || c.class_id == 0) {
                    list.push(c);
                    list.push(c);
                    list.push(c);
                }
            }
            by_class.insert(cls, list);
        }
        Arc::new(Belief::Pool(by_class))
    })
}

fn opt_card_id(st: &GameState, opt: &ChoiceOption) -> Option<i64> {
    let eid = opt.entity_id?;
    for p in &st.players {
        if let Some(h) = p.hand.iter().find(|c| c.entity_id == eid) {
            return Some(h.card_id());
        }
        if let Some(b) = p.board.iter().find(|c| c.entity_id() == eid) {
            return Some(b.definition().card_id);
        }
        if let Some(g) = p.graveyard.iter().find(|c| c.entity_id == eid) {
            return Some(g.definition.card_id);
        }
        if let Some(em) = p.emblems.iter().find(|c| c.entity_id == eid) {
            return Some(em.definition.source_card_id);
        }
        if let Some(ft) = p.faiths.iter().find(|c| c.entity_id == eid) {
            return Some(ft.definition.source_card_id);
        }
    }
    None
}

fn command_to_json(cmd: &Command) -> Value {
    match cmd {
        Command::EndTurn { player_index } => json!({
            "cmd": "EndTurn",
            "player_index": player_index,
        }),
        Command::UseExtraPP { player_index } => json!({
            "cmd": "UseExtraPP",
            "player_index": player_index,
        }),
        Command::CancelExtraPP { player_index } => json!({
            "cmd": "CancelExtraPP",
            "player_index": player_index,
        }),
        Command::PlayCard { player_index, hand_index, mode_id } => json!({
            "cmd": "PlayCard",
            "player_index": player_index,
            "hand_index": hand_index,
            "mode_id": mode_id.as_str(),
        }),
        Command::Attack { player_index, attacker_id, target_id } => json!({
            "cmd": "Attack",
            "player_index": player_index,
            "attacker_id": attacker_id,
            "target_id": target_id,
        }),
        Command::Evolve { player_index, unit_id } => json!({
            "cmd": "Evolve",
            "player_index": player_index,
            "unit_id": unit_id,
        }),
        Command::SuperEvolve { player_index, unit_id } => json!({
            "cmd": "SuperEvolve",
            "player_index": player_index,
            "unit_id": unit_id,
        }),
        Command::ActivateAmulet { player_index, amulet_id } => json!({
            "cmd": "ActivateAmulet",
            "player_index": player_index,
            "amulet_id": amulet_id,
        }),
        Command::BeginFusion { player_index, fusion_entity_id } => json!({
            "cmd": "BeginFusion",
            "player_index": player_index,
            "fusion_entity_id": fusion_entity_id,
        }),
        Command::Choose { player_index, option_id } => json!({
            "cmd": "Choose",
            "player_index": player_index,
            "option_id": option_id.as_str(),
        }),
    }
}

fn parse_command_json(raw: &str) -> Result<Command, String> {
    let v: Value = serde_json::from_str(raw).map_err(|e| format!("invalid command json: {e}"))?;
    let cmd = v.get("cmd").and_then(|x| x.as_str()).ok_or("missing cmd field")?;
    let pi = v.get("player_index").and_then(|x| x.as_i64()).ok_or("missing player_index")?;
    match cmd {
        "EndTurn" => Ok(Command::EndTurn { player_index: pi }),
        "UseExtraPP" => Ok(Command::UseExtraPP { player_index: pi }),
        "CancelExtraPP" => Ok(Command::CancelExtraPP { player_index: pi }),
        "PlayCard" => {
            let hi = v.get("hand_index").and_then(|x| x.as_i64()).ok_or("missing hand_index")?;
            let mid = v.get("mode_id").and_then(|x| x.as_str()).unwrap_or("normal").to_string();
            Ok(Command::PlayCard { player_index: pi, hand_index: hi, mode_id: mid.into() })
        }
        "Attack" => {
            let aid = v.get("attacker_id").and_then(|x| x.as_i64()).ok_or("missing attacker_id")?;
            let tid = match v.get("target_id").and_then(|x| x.as_i64()) {
                Some(t) if t >= 0 => Some(t),
                _ => None,
            };
            Ok(Command::Attack { player_index: pi, attacker_id: aid, target_id: tid })
        }
        "Evolve" => {
            let uid = v.get("unit_id").and_then(|x| x.as_i64()).ok_or("missing unit_id")?;
            Ok(Command::Evolve { player_index: pi, unit_id: uid })
        }
        "SuperEvolve" => {
            let uid = v.get("unit_id").and_then(|x| x.as_i64()).ok_or("missing unit_id")?;
            Ok(Command::SuperEvolve { player_index: pi, unit_id: uid })
        }
        "ActivateAmulet" => {
            let aid = v.get("amulet_id").and_then(|x| x.as_i64()).ok_or("missing amulet_id")?;
            Ok(Command::ActivateAmulet { player_index: pi, amulet_id: aid })
        }
        "BeginFusion" => {
            let fid = v.get("fusion_entity_id").and_then(|x| x.as_i64()).ok_or("missing fusion_entity_id")?;
            Ok(Command::BeginFusion { player_index: pi, fusion_entity_id: fid })
        }
        "Choose" => {
            let oid = v.get("option_id").and_then(|x| x.as_str()).ok_or("missing option_id")?.to_string();
            Ok(Command::Choose { player_index: pi, option_id: oid.into() })
        }
        other => Err(format!("unknown cmd {other}")),
    }
}

fn phase_str(p: Phase) -> &'static str {
    match p {
        Phase::Mulligan => "MULLIGAN",
        Phase::AwaitingChoice => "AWAITING_CHOICE",
        Phase::Main => "MAIN",
        Phase::Finished => "GAME_OVER",
    }
}

#[derive(Clone)]
pub struct MatchCore {
    env: Env,
    line_cache: LineCache,
    turn_memory: TurnMemory,
    call_counter: u64,
    seed: u64,
}

impl MatchCore {
    pub fn new(
        deck0: Vec<i64>,
        class0: i64,
        deck1: Vec<i64>,
        class1: i64,
        seed: u64,
        starting_player: Option<i64>,
    ) -> Result<Self, String> {
        if !crate::bundle::is_loaded() {
            return Err("call load_bundle first".to_string());
        }
        let d0 = deck_from_ids(&deck0)?;
        let d1 = deck_from_ids(&deck1)?;
        let mut cfg = GameConfig::official();
        cfg.starting_player = starting_player;
        let mut core = Engine::new(d0, d1, class0, class1, seed, cfg);
        env::guard(|| core.reset(Some(seed))).map_err(|e| format!("{e:?}"))?;
        let mut e = Env::from_engine(core);
        e.invalidate_cache();
        Ok(MatchCore {
            env: e,
            line_cache: LineCache::default(),
            turn_memory: TurnMemory::default(),
            call_counter: 0,
            seed,
        })
    }

    pub fn apply_command_json(&mut self, cmd_json: &str) -> Result<(), String> {
        let cmd = parse_command_json(cmd_json)?;
        let core = &mut self.env.core;
        env::guard(|| core.apply(&cmd)).map_err(|e| format!("{e:?}"))?;
        self.env.core.detached.clear();
        self.env.agent_steps += 1;
        self.env.invalidate_cache();
        Ok(())
    }

    pub fn legal_commands_json(&mut self) -> Result<String, String> {
        let cmds = env::guard(|| self.env.core.legal_commands()).map_err(|e| format!("{e:?}"))?;
        let arr: Vec<Value> = cmds.iter().map(command_to_json).collect();
        serde_json::to_string(&arr).map_err(|e| e.to_string())
    }

    pub fn export_state_json(&self) -> Result<String, String> {
        let core = &self.env.core;
        let st = &core.state;
        let bundle_ref = rb();

        let pending_choice = st.pending_choice.as_ref().map(|req| {
            let opts: Vec<Value> = req
                .options
                .iter()
                .map(|o| {
                    json!({
                        "option_id": o.option_id.as_str(),
                        "label": o.label.as_str(),
                        "entity_id": o.entity_id,
                        "leader_player_index": o.leader_player_index,
                        "base_id": opt_card_id(st, o),
                    })
                })
                .collect();
            let selected: Vec<Value> = req
                .selected_options
                .iter()
                .map(|o| {
                    json!({
                        "option_id": o.option_id.as_str(),
                        "label": o.label.as_str(),
                        "entity_id": o.entity_id,
                        "leader_player_index": o.leader_player_index,
                        "base_id": opt_card_id(st, o),
                    })
                })
                .collect();
            json!({
                "player_index": req.player_index,
                "prompt": req.prompt.as_str(),
                "continuation_id": req.continuation_id.as_str(),
                "choice_kind": req.choice_kind.as_str(),
                "request_id": req.request_id,
                "target_count": req.target_count,
                "allow_duplicate_targets": req.allow_duplicate_targets,
                "selected_options": selected,
                "options": opts,
            })
        });

        let mut players_json = Vec::with_capacity(2);
        for pid in 0..2i64 {
            let p = core.p(pid);
            let is_active_main = st.phase == Phase::Main && st.active_player == pid;
            let evo_unlock = core.evolution_unlock_turn(pid);
            let sevo_unlocked = core.super_evolution_is_unlocked(pid);
            let evo_unlocked = p.turns_started >= evo_unlock;
            let can_evolve_now = is_active_main
                && p.evolution_points > 0
                && evo_unlocked
                && !p.evolved_this_turn;
            let can_super_evolve_now = is_active_main
                && p.super_evolution_points > 0
                && sevo_unlocked
                && !p.evolved_this_turn
                && !p.super_evolved_this_turn;

            let is_second = pid != st.first_player;
            let bonus_pp_early_available = is_second && !p.extra_pp_refresh_done && p.extra_pp_available;
            let bonus_pp_late_available = is_second && (!p.extra_pp_refresh_done || p.extra_pp_available);

            let mut hand_json = Vec::with_capacity(p.hand.len());
            for (hi, hc) in p.hand.iter().enumerate() {
                let cid = hc.card_id();
                let can_fuse = is_active_main && core.can_begin_fusion(pid, hi);
                let fuse_candidates = if can_fuse {
                    core.fusion_material_candidates(pid, hc.entity_id)
                } else {
                    vec![]
                };
                let fuse_max_materials = bundle_ref.fusion_for(cid).and_then(|d| d.max_materials);
                let selected_enhance = if is_active_main {
                    core.selected_enhance_mode(pid, hi)
                        .map(|m| json!([m.mode_id.as_str(), m.cost]))
                } else {
                    None
                };
                let all_modes: Vec<Value> = bundle_ref
                    .modes_for(cid)
                    .iter()
                    .map(|m| {
                        let playable = is_active_main && core.is_mode_playable(pid, hi, Some(m));
                        json!([m.mode_id.as_str(), m.mode_type.as_str(), m.cost, playable])
                    })
                    .collect();
                let normal_playable = is_active_main && core.is_mode_playable(pid, hi, None);

                hand_json.push(json!({
                    "instance_id": hc.entity_id,
                    "base_id": cid,
                    "cost": hc.current_cost(),
                    "base_cost": hc.definition.cost,
                    "atk": hc.attack().unwrap_or(0),
                    "life": hc.life().unwrap_or(0),
                    "spellboost": hc.spellboost_count,
                    "sba_gauge": hc.union_burst_gauge(p.turns_started),
                    "fused_material_ids": hc.fused_material_ids,
                    "fused_this_turn": hc.fusion_used_turn == Some(core.turn()),
                    "keywords_cn": hc.effective_keywords(),
                    "can_fuse": can_fuse,
                    "fuse_candidates": fuse_candidates,
                    "fuse_max_materials": fuse_max_materials,
                    "selected_enhance": selected_enhance,
                    "all_modes": all_modes,
                    "normal_playable": normal_playable,
                }));
            }

            let mut board_json = Vec::with_capacity(p.board.len());
            for bc in &p.board {
                match bc {
                    BoardCard::Unit(u) => {
                        let kws = u.effective_keywords();
                        board_json.push(json!({
                            "instance_id": u.entity_id,
                            "base_id": u.definition.card_id,
                            "card_type": "FOLLOWER",
                            "cost": u.definition.cost,
                            "atk": u.attack,
                            "life": u.health,
                            "max_life": u.max_health,
                            "evolved": u.evolved,
                            "super_evolved": u.super_evolved,
                            "keywords_cn": kws,
                            "barrier": u.barrier_charges > 0,
                            "ambush": u.ambush_active,
                            "lure_only": u.forces_enemy_ability_target(),
                            "untargetable": u.cannot_be_enemy_targeted(),
                            "destroy_immune": core.effect_destroy_immunity_active(u),
                            "can_attack_leader": is_active_main && u.can_attack && u.attacks_remaining > 0 && u.can_attack_leader(),
                        }));
                    }
                    BoardCard::Amulet(a) => {
                        let act_def = bundle_ref.activation_for(a.definition.card_id);
                        board_json.push(json!({
                            "instance_id": a.entity_id,
                            "base_id": a.definition.card_id,
                            "card_type": "AMULET",
                            "cost": a.definition.cost,
                            "countdown": a.countdown.unwrap_or(0),
                            "earth_sigil_count": a.earth_sigil_count,
                            "clue_count": a.clue_count,
                            "can_engage": is_active_main && core.can_activate_amulet(a.entity_id, pid),
                            "engage_cost": act_def.map(|d| d.cost).unwrap_or(0),
                            "has_engage": act_def.is_some(),
                        }));
                    }
                }
            }

            let crests_json: Vec<Value> = p
                .emblems
                .iter()
                .map(|em| {
                    json!({
                        "instance_id": em.entity_id,
                        "emblem_id": em.emblem_id.as_str(),
                        "base_id": em.definition.source_card_id,
                        "countdown": em.countdown,
                    })
                })
                .collect();

            let faiths_json: Vec<Value> = p
                .faiths
                .iter()
                .map(|ft| {
                    json!({
                        "instance_id": ft.entity_id,
                        "faith_id": ft.definition.faith_id.as_str(),
                        "base_id": ft.definition.source_card_id,
                        "faith_value": ft.value,
                    })
                })
                .collect();

            players_json.push(json!({
                "player_id": pid,
                "class_id": p.class_id,
                "health": p.health,
                "max_health": p.max_health,
                "pp": p.mana,
                "max_pp": p.max_mana,
                "ep": p.evolution_points,
                "sep": p.super_evolution_points,
                "turn_count": p.turns_started,
                "evolved_this_turn": p.evolved_this_turn,
                "super_evolved_this_turn": p.super_evolved_this_turn,
                "follower_attacks_this_turn": p.follower_attacks_this_turn,
                "followers_destroyed_this_turn": p.followers_destroyed_this_turn,
                "played_card_ids": p.played_cards.iter().map(|c| c.card_id).collect::<Vec<_>>(),
                "entered_follower_ids": st.follower_entries.iter().filter(|r| r.owner == pid).map(|r| r.definition.card_id).collect::<Vec<_>>(),
                "graveyard_ids": p.graveyard.iter().map(|g| g.definition.card_id).collect::<Vec<_>>(),
                "evolve_unlocked": evo_unlocked,
                "super_evolve_unlocked": sevo_unlocked,
                "can_evolve_now": can_evolve_now,
                "can_super_evolve_now": can_super_evolve_now,
                "can_use_bonus_pp": core.can_use_extra_pp(pid),
                "can_cancel_bonus_pp": core.can_cancel_extra_pp(pid),
                "extra_pp_available": p.extra_pp_available,
                "bonus_pp_pending": p.extra_pp_pending,
                "bonus_pp_early_available": bonus_pp_early_available,
                "bonus_pp_late_available": bonus_pp_late_available,
                "leader_barrier": p.leader_barrier_charges > 0,
                "empty_deck_outcome": p.empty_deck_outcome.as_str(),
                "combo_count": p.cards_played_this_turn,
                "rally_count": p.cooperation,
                "evolve_count": p.followers_evolved_this_match,
                "is_overflow": p.max_mana >= 7,
                "earth_sigils": p.earth_sigils(),
                "evidence_count": p.clues(),
                "deck_count": p.deck.len(),
                "cemetery_count": p.shadows,
                "graveyard_count": p.graveyard.len(),
                "hand": hand_json,
                "board": board_json,
                "crests": crests_json,
                "faiths": faiths_json,
            }));
        }

        let payload = json!({
            "phase": phase_str(st.phase),
            "turn_player": st.active_player,
            "decision_player": self.env.decision_player(),
            "first_player": st.first_player,
            "turn": st.turn,
            "winner": st.winner,
            "mulligan_completed": st.mulligan_completed,
            "pending_choice": pending_choice,
            "players": players_json,
        });

        serde_json::to_string(&payload).map_err(|e| e.to_string())
    }

    pub fn ai_choose_command_json(
        &mut self,
        worlds: usize,
        beam: usize,
        reply: bool,
        seed: Option<u64>,
    ) -> Result<String, String> {
        if self.env.core.terminated() {
            return Err("game is already finished".to_string());
        }
        self.call_counter += 1;
        let run_seed = seed
            .unwrap_or(self.seed)
            .wrapping_mul(0x9E37_79B9_7F4A_7C15)
            ^ self.call_counter;
        let visited = self.turn_memory.visit(&self.env);

        let mut probe = self.env.clone();
        let _ = env::guard(|| probe.action_mask()).map_err(|e| format!("{e:?}"))?;

        if let Some(cached_act) = self.line_cache.take(&mut self.env) {
            let mut cprobe = self.env.clone();
            let _ = env::guard(|| cprobe.action_mask()).map_err(|e| format!("{e:?}"))?;
            if let Ok(Some(cmd)) = cprobe.decode_command(cached_act as usize) {
                let res = json!({
                    "command": command_to_json(&cmd),
                    "all_lethal": true,
                    "lethal_worlds": worlds.max(1),
                    "worlds": worlds.max(1),
                    "micros": 0u64,
                });
                return serde_json::to_string(&res).map_err(|e| e.to_string());
            }
        }

        let belief = pool_belief().clone();
        let worlds_n = worlds.max(1);
        #[cfg(not(target_arch = "wasm32"))]
        let threads = if worlds_n > 1 && reply { 2.min(worlds_n) } else { 1 };
        #[cfg(target_arch = "wasm32")]
        let threads = 1usize;

        #[cfg(target_arch = "wasm32")]
        let (per_root, max_depth, node_cap, lethal_budget) = (1usize, 10usize, 300usize, 250usize);
        #[cfg(not(target_arch = "wasm32"))]
        let (per_root, max_depth, node_cap, lethal_budget) = (2usize, 40usize, 20_000usize, 3_000usize);

        let cfg = TeacherCfg {
            worlds: worlds_n,
            plan: PlanCfg {
                beam: beam.max(4),
                per_root,
                max_depth,
                node_cap,
                root_only: None,
                leaf_top: 0,
                leaf_by_first: true,
                step_prior_k: 0,
            },
            reply,
            reply_plan: PlanCfg {
                beam: 6,
                per_root: 1,
                max_depth: 30,
                node_cap: 4_000,
                root_only: None,
                leaf_top: 0,
                leaf_by_first: false,
                step_prior_k: 0,
            },
            reply_firsts: 6,
            reply_per_first: 3,
            reply_cap: 14,
            lethal_budget,
            threads,
            mulligan_keep_cost: 3,
            burst: None,
            pool: make_pool(threads),
            reuse_lines: true,
            prior_k: 0,
            reply_weight: 1.0,
        };

        let ev = Heuristic { w: Weights::default() };
        let mut total_micros = 0u64;
        let mut first_an = analyze_with(&mut probe, &cfg, &belief, &ev, run_seed, &visited);
        total_micros += first_an.micros;
        let mut cur_act = first_an.action;
        let line = if first_an.all_lethal {
            first_an.line.clone()
        } else {
            vec![]
        };
        let all_lethal = first_an.all_lethal;
        let lethal_worlds = first_an.lethal_worlds;
        let total_worlds = first_an.worlds;

        let mut resolved: Option<Command> = None;
        let mut hop_used = 0usize;
        for hop in 0..8 {
            let _ = probe.action_mask();
            match probe.decode_command(cur_act as usize) {
                Ok(Some(cmd)) => {
                    resolved = Some(cmd);
                    break;
                }
                Ok(None) => {
                    hop_used = hop + 1;
                    probe.invalidate_cache();
                    first_an = analyze_with(
                        &mut probe,
                        &cfg,
                        &belief,
                        &ev,
                        run_seed ^ ((hop as u64 + 1) << 16),
                        &visited,
                    );
                    total_micros += first_an.micros;
                    cur_act = first_an.action;
                }
                Err(_) => break,
            }
        }
        if resolved.is_none() {
            if let Ok(cmds) = env::guard(|| probe.core.legal_commands()) {
                resolved = cmds.into_iter().next();
            }
        }

        let cmd = resolved.ok_or_else(|| "no legal command available for AI".to_string())?;
        if all_lethal && hop_used == 0 && !line.is_empty() {
            self.line_cache.store(&self.env, &line, cur_act);
        } else {
            self.line_cache.store(&self.env, &[], cur_act);
        }

        let res = json!({
            "command": command_to_json(&cmd),
            "all_lethal": all_lethal,
            "lethal_worlds": lethal_worlds,
            "worlds": total_worlds,
            "micros": total_micros,
        });
        serde_json::to_string(&res).map_err(|e| e.to_string())
    }
}

#[cfg(feature = "python")]
#[pyclass(module = "swb_core")]
#[derive(Clone)]
pub struct WebMatch {
    inner: MatchCore,
}

#[cfg(feature = "python")]
#[pymethods]
impl WebMatch {
    #[new]
    #[pyo3(signature = (deck0, class0, deck1, class1, seed, starting_player=Some(0)))]
    fn new(
        deck0: Vec<i64>,
        class0: i64,
        deck1: Vec<i64>,
        class1: i64,
        seed: u64,
        starting_player: Option<i64>,
    ) -> PyResult<Self> {
        let inner = MatchCore::new(deck0, class0, deck1, class1, seed, starting_player)
            .map_err(PyValueError::new_err)?;
        Ok(WebMatch { inner })
    }

    fn clone_match(&self) -> WebMatch {
        self.clone()
    }

    fn apply_command_json(&mut self, cmd_json: &str) -> PyResult<()> {
        self.inner.apply_command_json(cmd_json).map_err(PyValueError::new_err)
    }

    fn legal_commands_json(&mut self) -> PyResult<String> {
        self.inner.legal_commands_json().map_err(PyRuntimeError::new_err)
    }

    fn export_state_json(&self) -> PyResult<String> {
        self.inner.export_state_json().map_err(PyRuntimeError::new_err)
    }

    #[pyo3(signature = (worlds=6, beam=24, reply=true, seed=None))]
    fn ai_choose_command_json(
        &mut self,
        py: Python<'_>,
        worlds: usize,
        beam: usize,
        reply: bool,
        seed: Option<u64>,
    ) -> PyResult<String> {
        py.allow_threads(|| self.inner.ai_choose_command_json(worlds, beam, reply, seed))
            .map_err(PyRuntimeError::new_err)
    }
}

#[cfg(feature = "python")]
pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<WebMatch>()?;
    Ok(())
}
