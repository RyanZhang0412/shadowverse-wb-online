"""Authentic Shadowverse: Worlds Beyond card scripts & preset decks.

Covers two complete 40-card decks + all 13 related tokens/fusion forms:
  1. 超越者 · 人偶造物 (Portalcraft Puppet-Artifact)
  2. 皇家护卫 · 中速疾驰 (Swordcraft Midrange)

All card IDs, stats, tribes, and effects match official BYD Set 0/1 MasterMemory data.
"""
from __future__ import annotations

from typing import Optional

from byd_sim.core import (
    BydEngine,
    CardInstance,
    CardScript,
    CrestInstance,
    CrestScript,
    GameEvent,
    Keyword,
    TargetSpec,
    register_card,
    register_crest,
)
from byd_sim.data import CardType, Craft

# Tribe constants (from BaseCardMaster)
TRIBE_SOLDIER = 2    # 士兵
TRIBE_LUMINOUS = 3   # 鲁米那斯
TRIBE_LEVIN = 4      # 雷维翁
TRIBE_ARTIFACT = 14  # 创造物
TRIBE_PUPPET = 15    # 人偶

# Token / Fusion base card IDs
ID_PUPPET = 90071110              # 悬丝傀儡 (0c 1/1 突进)
ID_ENHANCED_PUPPET = 90071120     # 改良型·悬丝傀儡 (1c 3/3 突进)
ID_LLOYD = 90074120               # 洛伊德 (3c 1/6 守护 强制吸引)
ID_FUTURE_CORE = 90071210         # 未来核心
ID_PAST_CORE = 90071220           # 过往核心
ID_ATTACK_ARTIFACT = 90072110     # 攻击创造物 (3c 5/1 突进)
ID_CASTLE_ARTIFACT = 90072120     # 城堡创造物 (3c 1/5 守护)
ID_ARTIFACT_ALPHA = 90073110      # 毁灭创造物α (5c 3/5 回合末回3)
ID_ARTIFACT_BETA = 90073120       # 毁灭创造物β (5c 4/4 回合末打脸3)
ID_ARTIFACT_GAMMA = 90073130      # 毁灭创造物γ (5c 5/3 回合末打敌全体3)
ID_ARTIFACT_OMEGA = 90074110      # 卓越创造物Ω (10c 10/10 疾驰/守护/灵气)

ID_KNIGHT = 90021110              # 骑士 (0c 1/1 士兵)
ID_STEELCLAD_KNIGHT = 90021120    # 铁甲骑士 (1c 2/2 士兵)


# =========================================================================
# Helper utilities
# =========================================================================

def _find_enemy(eng: BydEngine, pid: int, tid: Optional[int]) -> Optional[CardInstance]:
    if tid is None:
        return None
    return eng.opponent(pid).find_board(tid)


# =========================================================================
# PORTALCRAFT (超越者) + ARTIFACT FUSION CHAIN
# =========================================================================

def _register_portalcraft() -> None:
    # 10171110 耀眼的发明家·伊莉斯: 谢幕曲 加1张过往核心
    register_card(10171110, CardScript(
        on_last_words=lambda eng, pid, u: eng.add_to_hand(pid, ID_PAST_CORE, 1),
    ))

    # 10071120 人偶长矛手: 入场曲 加1张改良型·悬丝傀儡
    register_card(10071120, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.add_to_hand(pid, ID_ENHANCED_PUPPET, 1),
    ))

    # 10171130 永不停火的枪手: 入场曲 加未来核心；进化时 选敌1随从打3
    def _gunner_evo(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int]) -> None:
        t = _find_enemy(eng, pid, tid)
        if t:
            eng.damage_follower(t, 3, reason="永不停火的枪手进化")

    register_card(10171130, CardScript(
        evolve_target="enemy_follower",
        on_play=lambda eng, pid, u, tid, mode, enh: eng.add_to_hand(pid, ID_FUTURE_CORE, 1),
        on_evolve=_gunner_evo,
    ))

    # 10172120 依恋的人偶师: 入场曲 加1张悬丝傀儡；进化时 同入场曲
    register_card(10172120, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.add_to_hand(pid, ID_PUPPET, 1),
        on_evolve=lambda eng, pid, u, tid: eng.add_to_hand(pid, ID_PUPPET, 1),
    ))

    # 10072210 人偶剧场 (2c 护符 吟唱2): 入场曲+己方回合结束加1张悬丝傀儡
    register_card(10072210, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.add_to_hand(pid, ID_PUPPET, 1),
        on_owner_turn_end=lambda eng, pid, u: eng.add_to_hand(pid, ID_PUPPET, 1),
    ))

    # 10172310 生命的奔流 (2c 法术): 选敌1随从打3，加1张过往核心
    def _surge_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        t = _find_enemy(eng, pid, tid)
        if t:
            eng.damage_follower(t, 3, reason="生命的奔流")
        eng.add_to_hand(pid, ID_PAST_CORE, 1)

    register_card(10172310, CardScript(
        play_target="enemy_follower",
        on_play=_surge_play,
    ))

    # 10171140 自动机械刺客: 入场曲 加改良型悬丝傀儡；己方人偶进场每回合1次获得毁灭
    def _assassin_enter(eng: BydEngine, pid: int, self_u: CardInstance, entered: CardInstance) -> None:
        if eng.state.active_player != pid:
            return
        if entered.card_type == CardType.FOLLOWER and entered.has_tribe(TRIBE_PUPPET):
            turn_now = eng.player(pid).turn_count
            if self_u.triggered_once_turn != turn_now:
                self_u.triggered_once_turn = turn_now
                entered.keywords |= Keyword.BANE
                eng._log("EFFECT", f"『{self_u.name}』赋予『{entered.name}』【毁灭】")

    register_card(10171140, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.add_to_hand(pid, ID_ENHANCED_PUPPET, 1),
        on_ally_enter=_assassin_enter,
    ))

    # 10171310 人偶替身 (3c 法术): 召唤2个改良型·悬丝傀儡
    register_card(10171310, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, ID_ENHANCED_PUPPET, 2),
    ))

    # 10171320 创造物充能 (1c 法术): 将1张未来核心和1张过往核心加入手牌
    def _charge_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        eng.add_to_hand(pid, ID_FUTURE_CORE, 1)
        eng.add_to_hand(pid, ID_PAST_CORE, 1)

    register_card(10171320, CardScript(on_play=_charge_play))

    # 10172320 改境的重启 (5c 法术): 选择手牌中最多2张费用<=5的创造物随从，召唤复制并赋予「对手回合结束破坏」
    def _reboot_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        p = eng.player(pid)
        cands = [h for h in p.hand if h.card_type == CardType.FOLLOWER and h.has_tribe(TRIBE_ARTIFACT) and h.cost <= 5]
        # Default selection: highest-cost artifacts first (or caller-provided indices via extra)
        chosen = cands[:2] if len(cands) <= 2 else sorted(cands, key=lambda c: (-c.cost, c.instance_id))[:2]
        for src in chosen:
            dup = eng.copy_card(src, pid, to_zone="board")
            if dup is not None:
                dup.destroy_at_opp_turn_end = True

    register_card(10172320, CardScript(on_play=_reboot_play))

    # 10173110 决心之誓·米莉亚姆: 入场曲+进化时 加未来核心+过往核心
    def _miriam_add(eng: BydEngine, pid: int) -> None:
        eng.add_to_hand(pid, ID_FUTURE_CORE, 1)
        eng.add_to_hand(pid, ID_PAST_CORE, 1)

    register_card(10173110, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: _miriam_add(eng, pid),
        on_evolve=lambda eng, pid, u, tid: _miriam_add(eng, pid),
    ))

    # 10071310 来自异次元的枪击 (4c 法术): 选敌1随从破坏，加未来核心+过往核心
    def _bullet_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        t = _find_enemy(eng, pid, tid)
        if t:
            eng.destroy_card(t, reason="来自异次元的枪击", resolve_now=False)
        eng.add_to_hand(pid, ID_FUTURE_CORE, 1)
        eng.add_to_hand(pid, ID_PAST_CORE, 1)

    register_card(10071310, CardScript(
        play_target="enemy_follower",
        on_play=_bullet_play,
    ))

    # 10172110 抗争领袖·露琪娜: 入场曲 加未来核心+过往核心；进化时 召唤1个攻击创造物
    register_card(10172110, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: _miriam_add(eng, pid),
        on_evolve=lambda eng, pid, u, tid: eng.summon_token(pid, ID_ATTACK_ARTIFACT, 1),
    ))

    # 10072120 魔钢骑兵 (5c 4/4 守护): 进化召唤1个魔钢骑兵；超进化改为召唤2个
    register_card(10072120, CardScript(
        on_evolve=lambda eng, pid, u, tid: eng.summon_token(pid, 10072120, 1),
        on_super_evolve=lambda eng, pid, u, t1, t2: eng.summon_token(pid, 10072120, 2),
    ))

    # 10172130 杀意之丝·诺亚: 入场曲 加3张悬丝傀儡，手牌所有人偶随从 +1/+0
    def _noah_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        eng.add_to_hand(pid, ID_PUPPET, 3)
        buffed = 0
        for h in eng.player(pid).hand:
            if h.card_type == CardType.FOLLOWER and h.has_tribe(TRIBE_PUPPET):
                h.atk += 1
                buffed += 1
        if buffed:
            eng._log("BUFF", f"『{u.name}』使手牌中 {buffed} 张人偶随从获得 +1/+0")

    register_card(10172130, CardScript(on_play=_noah_play))

    # 10173120 箱庭的断罪者·希尔薇娅: 模式(0)抽2 (1)回4血；进化破坏1敌随从；超进化破坏2敌随从
    def _sylvia_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if mode == 0:
            eng.draw_card(pid, 2)
        else:
            eng.heal_leader(pid, 4)

    def _sylvia_evo(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int]) -> None:
        t = _find_enemy(eng, pid, tid)
        if t:
            eng.destroy_card(t, reason="希尔薇娅进化", resolve_now=False)

    def _sylvia_sevo(eng: BydEngine, pid: int, u: CardInstance, t1: Optional[int], t2: Optional[int]) -> None:
        for tid in (t1, t2):
            t = _find_enemy(eng, pid, tid)
            if t:
                eng.destroy_card(t, reason="希尔薇娅超进化", resolve_now=False)

    register_card(10173120, CardScript(
        modes=("抽取 2 张卡牌", "回复己方主战者 4 点生命"),
        evolve_target="enemy_follower",
        super_evolve_target="enemy_follower_2",
        on_play=_sylvia_play,
        on_evolve=_sylvia_evo,
        on_super_evolve=_sylvia_sevo,
    ))

    # 10174110 崭新的少女·欧丝 (3c 3/3): 入场曲抽1；进化时获得『纹章：崭新的少女·欧丝』
    def _eudie_crest_end(eng: BydEngine, pid: int, cr: CrestInstance) -> None:
        if len(eng.player(pid).hand) <= 5:
            eng.draw_card(pid, 1)
            eng._log("CREST", f"『{cr.name}』触发：手牌≤5，抽取 1 张卡牌")
        else:
            eng.heal_leader(pid, 1)

    register_crest(10174112, CrestScript(on_owner_turn_end=_eudie_crest_end))
    register_card(10174110, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.draw_card(pid, 1),
        on_evolve=lambda eng, pid, u, tid: eng.grant_crest(pid, 10174112, art_base_id=10174110, countdown=3),
    ))

    # 10174120 迈进之心·奥契丝: 入场曲 召唤洛伊德；己方人偶进场获得疾驰+毁灭；超进化召唤2个改良型悬丝傀儡
    def _orchis_enter(eng: BydEngine, pid: int, self_u: CardInstance, entered: CardInstance) -> None:
        if entered.card_type == CardType.FOLLOWER and entered.has_tribe(TRIBE_PUPPET):
            entered.keywords |= (Keyword.STORM | Keyword.BANE)
            eng._log("EFFECT", f"『{self_u.name}』赋予『{entered.name}』【疾驰】与【毁灭】")

    register_card(10174120, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, ID_LLOYD, 1),
        on_ally_enter=_orchis_enter,
        on_super_evolve=lambda eng, pid, u, t1, t2: eng.summon_token(pid, ID_ENHANCED_PUPPET, 2),
    ))

    # 10173140 改境的天宫·阿洛艾特 (5c 2/4): 入场曲 加未来+过往核心；进化时 复制召唤手牌1张<=5费创造物随从
    def _alouette_evo(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int]) -> None:
        cands = [h for h in eng.player(pid).hand if h.card_type == CardType.FOLLOWER and h.has_tribe(TRIBE_ARTIFACT) and h.cost <= 5]
        if cands:
            best = max(cands, key=lambda c: (c.cost, -c.instance_id))
            eng.copy_card(best, pid, to_zone="board")

    register_card(10173140, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: _miriam_add(eng, pid),
        on_evolve=_alouette_evo,
    ))

    # 10174130 增幅加速·洛拉米亚 (8c 2/2): 入场曲 复制召唤手牌最多3张<=5费创造物随从；超进化 己方创造物随从+1/+1
    def _ralmia_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        cands = [h for h in eng.player(pid).hand if h.card_type == CardType.FOLLOWER and h.has_tribe(TRIBE_ARTIFACT) and h.cost <= 5]
        chosen = sorted(cands, key=lambda c: (-c.cost, c.instance_id))[:3]
        for src in chosen:
            eng.copy_card(src, pid, to_zone="board")

    def _ralmia_sevo(eng: BydEngine, pid: int, u: CardInstance, t1: Optional[int], t2: Optional[int]) -> None:
        for ally in eng.player(pid).followers():
            if ally.has_tribe(TRIBE_ARTIFACT):
                eng.buff_unit(ally, 1, 1)

    register_card(10174130, CardScript(on_play=_ralmia_play, on_super_evolve=_ralmia_sevo))

    # ---- Artifact Fusion Chain ----
    # 90071210 未来核心: 融合1张创造物护符 -> 变身 攻击创造物
    def _core_valid(eng: BydEngine, pid: int, host: CardInstance, mats: list[CardInstance]) -> bool:
        return len(mats) == 1 and mats[0].has_tribe(TRIBE_ARTIFACT) and mats[0].card_type.is_amulet

    def _transform_core(target_id: int):
        def _apply(eng: BydEngine, pid: int, host: CardInstance, mats: list[CardInstance]) -> None:
            new_data = eng.repo.get(target_id)
            old_name = host.name
            host.transform_into(new_data)
            eng._log("TRANSFORM", f"『{old_name}』变身为『{host.name}』({host.cost}费 {host.atk}/{host.life})")
        return _apply

    register_card(ID_FUTURE_CORE, CardScript(
        fusion_validator=_core_valid,
        fusion_apply=_transform_core(ID_ATTACK_ARTIFACT),
    ))
    register_card(ID_PAST_CORE, CardScript(
        fusion_validator=_core_valid,
        fusion_apply=_transform_core(ID_CASTLE_ARTIFACT),
    ))

    # 90072110 攻击创造物 / 90072120 城堡创造物: 融合创造物卡牌 -> 按总费用变身 α(1) / β(2) / γ(3+)
    def _mid_art_valid(eng: BydEngine, pid: int, host: CardInstance, mats: list[CardInstance]) -> bool:
        return len(mats) >= 1 and all(m.has_tribe(TRIBE_ARTIFACT) for m in mats)

    def _mid_art_apply(eng: BydEngine, pid: int, host: CardInstance, mats: list[CardInstance]) -> None:
        total_cost = sum(m.cost for m in mats)
        if total_cost <= 1:
            target_id = ID_ARTIFACT_ALPHA
        elif total_cost == 2:
            target_id = ID_ARTIFACT_BETA
        else:
            target_id = ID_ARTIFACT_GAMMA
        old_name = host.name
        host.transform_into(eng.repo.get(target_id))
        eng._log("TRANSFORM", f"融合费用合计 {total_cost}：『{old_name}』变身为『{host.name}』({host.cost}费 {host.atk}/{host.life})")

    for mid_id in (ID_ATTACK_ARTIFACT, ID_CASTLE_ARTIFACT):
        register_card(mid_id, CardScript(
            fusion_validator=_mid_art_valid,
            fusion_apply=_mid_art_apply,
        ))

    # 90073110 毁灭创造物α: 己方回合结束回3血；融合 β 或 γ，累计2种 -> 变身 卓越创造物Ω
    def _alpha_valid(eng: BydEngine, pid: int, host: CardInstance, mats: list[CardInstance]) -> bool:
        if not mats:
            return False
        seen: set[int] = set(host.fused_ids)
        for m in mats:
            if m.base_id not in (ID_ARTIFACT_BETA, ID_ARTIFACT_GAMMA):
                return False
            if m.base_id in seen:
                return False
            seen.add(m.base_id)
        return True

    def _alpha_apply(eng: BydEngine, pid: int, host: CardInstance, mats: list[CardInstance]) -> None:
        for m in mats:
            if m.base_id not in host.fused_ids:
                host.fused_ids.append(m.base_id)
        if ID_ARTIFACT_BETA in host.fused_ids and ID_ARTIFACT_GAMMA in host.fused_ids:
            old_name = host.name
            host.transform_into(eng.repo.get(ID_ARTIFACT_OMEGA))
            eng._log("TRANSFORM", f"★ 集齐 β 与 γ！『{old_name}』变身为『{host.name}』({host.cost}费 {host.atk}/{host.life})")

    register_card(ID_ARTIFACT_ALPHA, CardScript(
        on_owner_turn_end=lambda eng, pid, u: eng.heal_leader(pid, 3),
        fusion_validator=_alpha_valid,
        fusion_apply=_alpha_apply,
    ))

    # 90073120 毁灭创造物β: 己方回合结束打对手主战者3血
    register_card(ID_ARTIFACT_BETA, CardScript(
        on_owner_turn_end=lambda eng, pid, u: eng.damage_leader(1 - pid, 3, reason="毁灭创造物β"),
    ))

    # 90073130 毁灭创造物γ: 己方回合结束打对手全场随从3血
    def _gamma_end(eng: BydEngine, pid: int, u: CardInstance) -> None:
        for foe in list(eng.opponent(pid).followers()):
            eng.damage_follower(foe, 3, reason="毁灭创造物γ", resolve_now=False)

    register_card(ID_ARTIFACT_GAMMA, CardScript(on_owner_turn_end=_gamma_end))

    # 90074110 卓越创造物Ω: 入场曲 打对手全场随从5血，回己方主战者5血
    def _omega_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        for foe in list(eng.opponent(pid).followers()):
            eng.damage_follower(foe, 5, reason="卓越创造物Ω", resolve_now=False)
        eng.heal_leader(pid, 5)

    register_card(ID_ARTIFACT_OMEGA, CardScript(on_play=_omega_play))


# =========================================================================
# SWORDCRAFT (皇家护卫) + NEUTRAL STAPLES
# =========================================================================

def _register_swordcraft() -> None:
    # 10001120 叮当天使·莉亚 (2c 0/2 守护): 谢幕曲抽1；进化时抽1
    register_card(10001120, CardScript(
        on_last_words=lambda eng, pid, u: eng.draw_card(pid, 1),
        on_evolve=lambda eng, pid, u, tid: eng.draw_card(pid, 1),
    ))

    # 10001110 不屈的剑斗士 (2c 2/2): 爆能强化4 +3/+3
    def _gladiator_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if enh:
            eng.buff_unit(u, 3, 3)

    register_card(10001110, CardScript(enhance_cost=4, on_play=_gladiator_play))

    # 10122110 统率的鲁米那斯骑士 (1c 1/1): 己方士兵随从进场时本回合+1/+0；进化时召唤骑士
    def _lum_knight_enter(eng: BydEngine, pid: int, self_u: CardInstance, entered: CardInstance) -> None:
        if entered.card_type == CardType.FOLLOWER and entered.has_tribe(TRIBE_SOLDIER):
            eng.buff_unit(self_u, 1, 0, temporary_atk=True)

    register_card(10122110, CardScript(
        on_ally_enter=_lum_knight_enter,
        on_evolve=lambda eng, pid, u, tid: eng.summon_token(pid, ID_KNIGHT, 1),
    ))

    # 10022110 王室御用车夫 (2c 1/2): 谢幕曲召唤1个骑士
    register_card(10022110, CardScript(
        on_last_words=lambda eng, pid, u: eng.summon_token(pid, ID_KNIGHT, 1),
    ))

    # 10122130 勇猛的鲁米那斯枪士 (2c 1/2): 入场曲召唤骑士；己方士兵随从进场获得突进
    def _lum_lancer_enter(eng: BydEngine, pid: int, self_u: CardInstance, entered: CardInstance) -> None:
        if entered.card_type == CardType.FOLLOWER and entered.has_tribe(TRIBE_SOLDIER):
            entered.keywords |= Keyword.RUSH
            eng._log("EFFECT", f"『{self_u.name}』赋予『{entered.name}』【突进】")

    register_card(10122130, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, ID_KNIGHT, 1),
        on_ally_enter=_lum_lancer_enter,
    ))

    # 10121150 异端武士 (2c 2/1 突进): 入场曲若超进化已解禁获得毁灭
    def _samurai_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if eng.player(pid).super_evolve_unlocked():
            u.keywords |= Keyword.BANE
            eng._log("EFFECT", f"超进化已解禁，『{u.name}』获得【毁灭】")

    register_card(10121150, CardScript(
        highlight_yellow_fn=lambda eng, pid, c: eng.player(pid).super_evolve_unlocked(),
        on_play=_samurai_play,
    ))

    # 10121140 军犬 (3c 4/2 突进): 爆能强化6 召唤2个军犬
    def _hound_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if enh:
            eng.summon_token(pid, 10121140, 2)

    register_card(10121140, CardScript(enhance_cost=6, on_play=_hound_play))

    # 10122310 王断的威光 (3c 法术): 模式(0)召唤铁甲骑士+骑士 (1)己方全场随从+1/+1
    def _majesty_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if mode == 0:
            eng.summon_token(pid, ID_STEELCLAD_KNIGHT, 1)
            eng.summon_token(pid, ID_KNIGHT, 1)
        else:
            for ally in eng.player(pid).followers():
                eng.buff_unit(ally, 1, 1)

    register_card(10122310, CardScript(
        modes=("召唤 铁甲骑士 + 骑士", "己方所有随从 +1/+1"),
        on_play=_majesty_play,
    ))

    # 10123120 沉默的狙击手·瓦路兹 (3c 2/1): 入场曲选敌1随从打5；爆能强化6 +2/+2且潜行
    def _valse_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        t = _find_enemy(eng, pid, tid)
        if t:
            eng.damage_follower(t, 5, reason="瓦路兹入场曲", resolve_now=False)
        if enh:
            eng.buff_unit(u, 2, 2)
            u.keywords |= Keyword.AMBUSH
            eng._log("EFFECT", f"『{u.name}』爆能强化获得【潜行】")

    register_card(10123120, CardScript(
        enhance_cost=6,
        play_target="enemy_follower",
        on_play=_valse_play,
    ))

    # 10123130 王断的天宫·斯塔奇乌姆 (4c 4/4): 进化时召唤2个骑士，其他己方随从+1/+1
    def _stachium_evo(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int]) -> None:
        eng.summon_token(pid, ID_KNIGHT, 2)
        for ally in eng.player(pid).followers():
            if ally.instance_id != u.instance_id:
                eng.buff_unit(ally, 1, 1)

    register_card(10123130, CardScript(on_evolve=_stachium_evo))

    # 10121310 剑士的斩击 (4c 法术): 选敌1随从破坏，召唤1个铁甲骑士
    def _slash_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        t = _find_enemy(eng, pid, tid)
        if t:
            eng.destroy_card(t, reason="剑士的斩击", resolve_now=False)
        eng.summon_token(pid, ID_STEELCLAD_KNIGHT, 1)

    register_card(10121310, CardScript(play_target="enemy_follower", on_play=_slash_play))

    # 10122120 卓越的鲁米那斯法师 (5c 1/3): 入场曲召唤3个铁甲骑士；己方士兵随从进场获得守护
    def _lum_mage_enter(eng: BydEngine, pid: int, self_u: CardInstance, entered: CardInstance) -> None:
        if entered.card_type == CardType.FOLLOWER and entered.has_tribe(TRIBE_SOLDIER):
            entered.keywords |= Keyword.WARD
            eng._log("EFFECT", f"『{self_u.name}』赋予『{entered.name}』【守护】")

    register_card(10122120, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, ID_STEELCLAD_KNIGHT, 3),
        on_ally_enter=_lum_mage_enter,
    ))

    # 10124110 雷维翁的迅雷·阿尔贝尔 (5c 3/5 疾驰): 爆能强化9 敌全场随从打3 + 1回合攻击2次
    def _albert_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if enh:
            for foe in list(eng.opponent(pid).followers()):
                eng.damage_follower(foe, 3, reason="阿尔贝尔爆能强化", resolve_now=False)
            u.max_attacks_per_turn = 2
            eng._log("EFFECT", f"『{u.name}』爆能强化获得「1回合可攻击2次」")

    register_card(10124110, CardScript(enhance_cost=9, on_play=_albert_play))

    # 10124120 白银骑士团团长·艾蜜莉亚 (6c 4/4): 入场曲抽2张皇家随从+回3PP；超进化其他己方皇家随从获得屏障
    def _amelia_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        eng.draw_card(pid, 2, predicate=lambda c: c.craft == Craft.SWORD and c.card_type == CardType.FOLLOWER)
        p = eng.player(pid)
        before = p.pp
        p.pp = min(p.max_pp, p.pp + 3)
        eng._log("PP", f"『{u.name}』回复 {p.pp - before} 点 PP（当前 {p.pp}/{p.max_pp}）")

    def _amelia_sevo(eng: BydEngine, pid: int, u: CardInstance, t1: Optional[int], t2: Optional[int]) -> None:
        cnt = 0
        for ally in eng.player(pid).followers():
            if ally.instance_id != u.instance_id and ally.craft == Craft.SWORD:
                ally.keywords |= Keyword.BARRIER
                cnt += 1
        if cnt:
            eng._log("EFFECT", f"『{u.name}』超进化赋予 {cnt} 个己方皇家随从【屏障】")

    register_card(10124120, CardScript(on_play=_amelia_play, on_super_evolve=_amelia_sevo))

    # 10124130 常在战场·景光 (3c 2/2): 谢幕曲获得『纹章：常在战场·景光』(吟唱2，谢幕曲召唤景光)；超进化时获得疾驰
    register_crest(10124132, CrestScript(
        on_expire=lambda eng, pid, cr: eng.summon_token(pid, 10124130, 1),
    ))

    def _kagemitsu_sevo(eng: BydEngine, pid: int, u: CardInstance, t1: Optional[int], t2: Optional[int]) -> None:
        u.keywords |= Keyword.STORM
        eng._log("EFFECT", f"『{u.name}』超进化获得【疾驰】")

    register_card(10124130, CardScript(
        on_last_words=lambda eng, pid, u: eng.grant_crest(pid, 10124132, art_base_id=10124130, countdown=2),
        on_super_evolve=_kagemitsu_sevo,
    ))

    # 10123310 触手撕咬 (7c 法术): 选敌方1随从或主战者打5，回复己方主战者5血
    def _tentacle_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if tid == -1:
            eng.damage_leader(1 - pid, 5, reason="触手撕咬")
        else:
            t = _find_enemy(eng, pid, tid)
            if t:
                eng.damage_follower(t, 5, reason="触手撕咬", resolve_now=False)
        eng.heal_leader(pid, 5)

    register_card(10123310, CardScript(play_target="any_enemy", on_play=_tentacle_play))

    # 10101310 哥布林的偷袭 (5c 中立法术): 召唤5个哥布林 (90001110)
    register_card(10101310, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, 90001110, 5),
    ))

    # 10123140 煌刃勇者·阿玛利亚 (8c 6/6): 入场曲召唤4个铁甲骑士；己方其他随从进场+1/+0且获得突进与守护
    def _amalia_enter(eng: BydEngine, pid: int, self_u: CardInstance, entered: CardInstance) -> None:
        if entered.card_type == CardType.FOLLOWER:
            eng.buff_unit(entered, 1, 0)
            entered.keywords |= (Keyword.RUSH | Keyword.WARD)
            eng._log("EFFECT", f"『{self_u.name}』赋予『{entered.name}』+1/+0、【突进】与【守护】")

    register_card(10123140, CardScript(
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, ID_STEELCLAD_KNIGHT, 4),
        on_ally_enter=_amalia_enter,
    ))


# =========================================================================
# NEUTRAL / MULTI-CLASS ENGAGE, EARTH SIGIL & FAITH STAPLES
# =========================================================================

def _register_universal_mechanics() -> None:
    from byd_sim.core import FaithInstance, FaithScript, ID_EARTH_ESSENCE, register_faith

    # 10001210 侦探的放大镜 (2c 护符): 【启动】破坏本卡牌。选择敌方1随从使其失去【守护】
    def _magnifier_engage(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int]) -> None:
        eng.destroy_card(u, reason="侦探的放大镜启动", resolve_now=False)
        t = _find_enemy(eng, pid, tid)
        if t and (t.keywords & Keyword.WARD):
            t.keywords &= ~Keyword.WARD
            eng._log("EFFECT", f"『{t.name}』失去了【守护】")

    register_card(10001210, CardScript(
        engage_cost=0,
        engage_target="enemy_follower",
        on_engage=_magnifier_engage,
    ))

    # 10002210 冒险者公会 (3c 护符): 【入场曲】抽1张随从；【启动】破坏本卡牌，选己方1随从获得【突进】
    def _guild_engage(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int]) -> None:
        eng.destroy_card(u, reason="冒险者公会启动", resolve_now=False)
        ally = eng.player(pid).find_board(tid or -999)
        if ally and ally.card_type == CardType.FOLLOWER:
            ally.keywords |= Keyword.RUSH
            eng._log("EFFECT", f"『{ally.name}』获得了【突进】")

    register_card(10002210, CardScript(
        engage_cost=0,
        engage_target="ally_follower",
        on_play=lambda eng, pid, u, tid, mode, enh: eng.draw_card(pid, 1, predicate=lambda c: c.card_type == CardType.FOLLOWER),
        on_engage=_guild_engage,
    ))

    # 90031210 大地之魔片 (1c 土之印): 费用1【启动】使自己的战场上的土之印+1
    register_card(ID_EARTH_ESSENCE, CardScript(
        engage_cost=1,
        engage_target="none",
        on_engage=lambda eng, pid, u, tid: eng.add_earth_sigil(pid, 1),
    ))

    # 10624122 信仰：古旧天剑·伊德梅塔 (皇家信仰: 爆能强化出牌时信仰值+1)
    register_faith(10624122, FaithScript(
        on_enhance_play=lambda eng, pid, ft, c: eng.add_faith_value(pid, ft.base_id, 1),
    ))

    # 10354112 信仰：混融的继承者·莎木·纳克雅 (选择模式时信仰值+1)
    register_faith(10354112, FaithScript(
        on_mode_chosen=lambda eng, pid, ft: eng.add_faith_value(pid, ft.base_id, 1),
    ))

    # 10614122 / 10634122 / 10664122 其余3张官方信仰
    register_faith(10614122, FaithScript(
        on_ally_evolve=lambda eng, pid, ft, u: eng.add_faith_value(pid, ft.base_id, 1),
    ))
    register_faith(10634122, FaithScript(
        on_ally_enter=lambda eng, pid, ft, entered: (
            eng.add_faith_value(pid, ft.base_id, 1) if entered.base_id == 10631110 else None
        ),
    ))
    register_faith(10664122, FaithScript(
        on_event=lambda eng, pid, ft, ev, ctx: (
            eng.add_faith_value(pid, ft.base_id, 1)
            if (
                ev == GameEvent.UNIT_DESTROYED
                and ctx.get("owner_pid") == pid
                and ctx.get("destroyed") is not None
                and ctx["destroyed"].card_type.is_amulet
            )
            else None
        ),
    ))

    # ---- Showcase & Official Q&A Cards ----
    # 90001210 神域的物证 (1c 证据护符): 费用1【启动】抽1，证据-1
    register_card(90001210, CardScript(
        engage_cost=1,
        engage_target="none",
        can_engage_fn=lambda eng, pid, u: eng.player(pid).total_evidence() >= 1,
        on_engage=lambda eng, pid, u, tid: (eng.draw_card(pid, 1), eng.consume_evidence(pid, 1)),
    ))

    # 11003210 理想国·涅格尔赫亚 (1c 证据护符): 消失时回2血；费用1【启动】抽1，证据-1
    register_card(11003210, CardScript(
        engage_cost=1,
        engage_target="none",
        can_engage_fn=lambda eng, pid, u: eng.player(pid).total_evidence() >= 1,
        on_engage=lambda eng, pid, u, tid: (eng.draw_card(pid, 1), eng.consume_evidence(pid, 1)),
        on_banish=lambda eng, pid, u: eng.heal_leader(pid, 2),
    ))

    # 10961110 条规成员 (2c 2/2 守护): 己方回合主战者回复时（含满血0回复），本随从进化
    def _regulation_ev(eng: BydEngine, pid: int, u: CardInstance, ev: GameEvent, ctx: dict) -> None:
        if ev == GameEvent.LEADER_HEALED and ctx.get("healed_pid") == pid and eng.state.active_player == pid:
            eng.evolve_by_effect(u)

    register_card(10961110, CardScript(on_event=_regulation_ev))

    # 10224120 雷维翁超越者·尤里乌斯 (8c 5/7): 入场曲敌方召唤2骑士；敌方随从进场使其回合结束前无法攻击、打1回1
    def _yurius_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        eng.summon_token(1 - pid, ID_KNIGHT, 2)

    def _yurius_ev(eng: BydEngine, pid: int, u: CardInstance, ev: GameEvent, ctx: dict) -> None:
        if ev == GameEvent.UNIT_ENTER and ctx.get("owner_pid") == (1 - pid):
            entered = ctx.get("entered")
            if entered is not None and entered.card_type == CardType.FOLLOWER:
                entered.temp_cant_attack_until_opp_end = True
                eng.damage_leader(1 - pid, 1, reason="雷维翁超越者·尤里乌斯")
                eng.heal_leader(pid, 1)

    register_card(10224120, CardScript(on_play=_yurius_play, on_event=_yurius_ev))

    # 10204110 命运黄昏·奥丁 (7c 4/2 疾驰): 入场曲选敌方1张卡牌（随从或护符）使其消失
    def _odin_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        if tid is None:
            return
        t = eng.opponent(pid).find_board(tid)
        if t is not None:
            eng.banish_card(t, from_zone="board", reason="命运黄昏·奥丁")

    register_card(10204110, CardScript(
        play_target=TargetSpec(zone="board", side="enemy", card_types=(CardType.FOLLOWER, CardType.AMULET)),
        on_play=_odin_play,
    ))

    # 10134310 超越次元 (18c 法术): 魔力增幅-1；全手牌回牌组、抽5、全手牌增幅5、PP回满至max_pp
    def _dclimb_play(eng: BydEngine, pid: int, u: CardInstance, tid: Optional[int], mode: Optional[int], enh: bool) -> None:
        p = eng.player(pid)
        for hc in list(p.hand):
            eng.return_to_deck(hc, from_zone="hand")
        eng.draw_card(pid, 5)
        eng.spellboost_hand(pid, 5)
        eng.recover_pp(pid, None)

    register_card(10134310, CardScript(
        on_spellboost=lambda eng, pid, c: eng.modify_card_cost(c, -1),
        on_play=_dclimb_play,
    ))

    # 10032120 魔焰毁灭者 (10c 8/6): 魔力增幅-1
    register_card(10032120, CardScript(
        on_spellboost=lambda eng, pid, c: eng.modify_card_cost(c, -1),
    ))

    # 10644120 古旧天刀·波菈莱 & 90044330 天刀深渊
    register_card(10644120, CardScript(
        on_discard=lambda eng, pid, c: eng.summon_token(pid, 10644120, 1),
        on_evolve=lambda eng, pid, u, tid: eng.add_to_hand(pid, 90044330, 1),
        on_super_evolve=lambda eng, pid, u, t1, t2: eng.add_to_hand(pid, 90044330, 3),
    ))
    register_card(90044330, CardScript(
        on_discard=lambda eng, pid, c: (eng.damage_leader(1 - pid, 1, reason="天刀深渊"), eng.heal_leader(pid, 1)),
        on_play=lambda eng, pid, u, tid, mode, enh: (eng.damage_leader(1 - pid, 1, reason="天刀深渊"), eng.heal_leader(pid, 1)),
    ))

    # 10241110 庇护的智龙 (10c 4/4): 手牌中己方随从超进化时费用-3；入场曲召唤巨翼飞龙
    def _wisdragon_hand_ev(eng: BydEngine, pid: int, h: CardInstance, ev: GameEvent, ctx: dict) -> None:
        if ev == GameEvent.ALLY_EVOLVED and ctx.get("owner_pid") == pid and ctx.get("is_super"):
            eng.modify_card_cost(h, -3)

    register_card(10241110, CardScript(
        in_hand_on_event=_wisdragon_hand_ev,
        on_play=lambda eng, pid, u, tid, mode, enh: eng.summon_token(pid, 90041120, 1),
    ))


# Register all scripts on module import
_register_portalcraft()
_register_swordcraft()
_register_universal_mechanics()

from byd_sim.auto_scripts import register_auto_scripts as _register_auto_scripts
AUTO_SCRIPT_STATS = _register_auto_scripts()


# =========================================================================
# PRESET 40-CARD DECKS
# =========================================================================

PORTAL_PUPPET_ARTIFACT_DECK: list[int] = (
    [10171110] * 3 +  # 耀眼的发明家·伊莉斯 (1c)
    [10071120] * 3 +  # 人偶长矛手 (2c)
    [10171130] * 3 +  # 永不停火的枪手 (2c)
    [10172120] * 2 +  # 依恋的人偶师 (2c)
    [10072210] * 2 +  # 人偶剧场 (2c 护符)
    [10172310] * 3 +  # 生命的奔流 (2c 法术)
    [10174110] * 2 +  # 崭新的少女·欧丝 (3c 纹章!)
    [10171140] * 3 +  # 自动机械刺客 (3c)
    [10171310] * 3 +  # 人偶替身 (3c 法术)
    [10173110] * 3 +  # 决心之誓·米莉亚姆 (3c)
    [10071310] * 2 +  # 来自异次元的枪击 (4c 法术)
    [10172110] * 3 +  # 抗争领袖·露琪娜 (4c)
    [10072120] * 2 +  # 魔钢骑兵 (5c)
    [10172130] * 2 +  # 杀意之丝·诺亚 (6c)
    [10173120] * 2 +  # 箱庭的断罪者·希尔薇娅 (6c)
    [10174120] * 2    # 迈进之心·奥契丝 (8c)
)

SWORD_MIDRANGE_DECK: list[int] = (
    [10021110] * 3 +  # 须臾剑士 (1c)
    [10122110] * 3 +  # 统率的鲁米那斯骑士 (1c)
    [10022110] * 2 +  # 王室御用车夫 (2c)
    [10122130] * 3 +  # 勇猛的鲁米那斯枪士 (2c)
    [10121150] * 2 +  # 异端武士 (2c)
    [10001120] * 2 +  # 叮当天使·莉亚 (2c)
    [10001110] * 2 +  # 不屈的剑斗士 (2c)
    [10124130] * 2 +  # 常在战场·景光 (3c 纹章!)
    [10121140] * 3 +  # 军犬 (3c)
    [10122310] * 3 +  # 王断的威光 (3c 法术)
    [10123120] * 3 +  # 沉默的狙击手·瓦路兹 (3c)
    [10123130] * 3 +  # 王断的天宫·斯塔奇乌姆 (4c)
    [10121310] * 2 +  # 剑士的斩击 (4c 法术)
    [10122120] * 2 +  # 卓越的鲁米那斯法师 (5c)
    [10124110] * 2 +  # 雷维翁的迅雷·阿尔贝尔 (5c)
    [10124120] * 2 +  # 白银骑士团团长·艾蜜莉亚 (6c)
    [10123140] * 1    # 煌刃勇者·阿玛利亚 (8c)
)

HAVEN_AMULET_DECK: list[int] = (
    [10062210] * 3 +  # 羽翼石像 (1c 护符)
    [10761210] * 3 +  # 阳光耳饰 (1c 护符)
    [10061120] * 3 +  # 纯洁白狐 (2c 守护)
    [10661210] * 3 +  # 污浊的圣水 (2c 护符)
    [10662210] * 3 +  # 救赎的圣典 (2c 护符)
    [10762110] * 3 +  # 神圣策划人 (2c)
    [10861110] * 2 +  # 图书室的魔女·莉莉尤姆 (2c)
    [10961210] * 3 +  # 咆哮圣堂 (2c 护符)
    [10563210] * 2 +  # 坚固的雾卷花 (3c 护符)
    [10863110] * 2 +  # 圣洁驱魔人·珂蕾特 (3c)
    [10962120] * 2 +  # 奇迹独角兔 (3c 疾驰)
    [10062110] * 2 +  # 铁拳神父 (4c)
    [10664110] * 2 +  # 崇高的憎恶·康蒂玛 (4c)
    [10861130] * 2 +  # 亡灵猎人·格兰特 (5c)
    [10964110] * 2 +  # 神纹的罪人·艾尔拉德 (6c)
    [10764110] * 2 +  # 裁神的安纳提玛·罗德欧 (8c)
    [10664120] * 1    # 古旧天书·莲妥丝 (9c)
)

assert len(PORTAL_PUPPET_ARTIFACT_DECK) == 40
assert len(SWORD_MIDRANGE_DECK) == 40
assert len(HAVEN_AMULET_DECK) == 40

PRESET_DECKS: dict[str, dict[str, Any]] = {
    "portal_puppet_artifact": {
        "id": "portal_puppet_artifact",
        "name": "超越者 · 人偶造物",
        "craft": Craft.PORTAL,
        "cards": PORTAL_PUPPET_ARTIFACT_DECK,
    },
    "sword_midrange": {
        "id": "sword_midrange",
        "name": "皇家护卫 · 中速疾驰",
        "craft": Craft.SWORD,
        "cards": SWORD_MIDRANGE_DECK,
    },
    "haven_amulet_control": {
        "id": "haven_amulet_control",
        "name": "主教 · 圣堂护符",
        "craft": Craft.HAVEN,
        "cards": HAVEN_AMULET_DECK,
    },
}

_QR_FIXTURE_MAP: dict[str, tuple[str, str]] = {
    "international_qr_forest_20260728": ("qr_forest", "精灵 · 国际服比赛构筑"),
    "international_qr_sword_20260728": ("qr_sword", "皇家护卫 · 国际服比赛构筑"),
    "international_qr_runecraft_20260728": ("qr_rune", "巫师 · 国际服比赛构筑"),
    "international_qr_dragon_20260728": ("qr_dragon", "龙族 · 国际服比赛构筑"),
    "international_qr_nightmare_20260728": ("qr_abyss", "梦魇 · 国际服比赛构筑"),
    "international_qr_portal_lishenna_20260728": ("qr_portal_lishenna", "超越者 · 破坏里榭娜"),
    "international_qr_portal_myuu_20260728": ("qr_portal_myuu", "超越者 · 造物巴力"),
}


def _load_swb_fixture_presets() -> None:
    import json
    from pathlib import Path

    fp = Path(__file__).resolve().parent.parent / "vendor" / "swb-core" / "data" / "decks" / "fixtures.json"
    if not fp.is_file():
        return
    try:
        rows = json.loads(fp.read_text(encoding="utf-8"))
    except Exception:
        return
    for row in rows:
        raw_name = str(row.get("name") or "")
        meta = _QR_FIXTURE_MAP.get(raw_name)
        cards = [int(x) for x in (row.get("card_ids") or [])]
        cls_id = int(row.get("class_id") or 0)
        if not meta or len(cards) != 40 or cls_id not in Craft._value2member_map_:
            continue
        pid, cname = meta
        PRESET_DECKS[pid] = {
            "id": pid,
            "name": cname,
            "craft": Craft(cls_id),
            "cards": cards,
        }


_load_swb_fixture_presets()
