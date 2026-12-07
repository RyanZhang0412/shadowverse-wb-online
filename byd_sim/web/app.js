(() => {
  const LS_DECKS_KEY = "byd_sim_my_decks_v1";
  const LS_COSMETICS_KEY = "byd_sim_cosmetics_v1";
  const LS_LANG_KEY = "byd_sim_lang";
  const LANG_IMG_FOLDER = { chs: "chs", en: "eng", ja: "jpn" };

  function normalizeLang(v) {
    const s = String(v || "").toLowerCase();
    if (s === "en" || s === "eng") return "en";
    if (s === "ja" || s === "jp" || s === "jpn") return "ja";
    return "chs";
  }

  let currentLang = normalizeLang(
    new URLSearchParams(window.location.search).get("lang") || localStorage.getItem(LS_LANG_KEY) || "chs"
  );

  const I18N = {
    chs: {
      htmlLang: "zh-CN",
      pageTitle: "Shadowverse: Worlds Beyond — 离线对战桌",
      btnDeckBuilder: "❖ 牌组",
      btnCosmetics: "✦ 外观",
      cosModalTitle: "自定义外观（主战者 · 卡背）",
      cosTabLeaders: "主战者皮肤",
      cosTabSleeves: "卡背",
      cosTabEmblems: "徽记",
      cosDone: "完成",
      cosDefaultSleeve: "跟随职业自动默认",
      cosNoEmblem: "不佩戴徽记",
      cosSearchPlaceholder: "搜索名称 / 卡牌...",
      cosAllCats: "全部分类",
      cosCurLeader: "当前主战者",
      cosCurSleeve: "卡背",
      cosCurEmblem: "徽记",
      btnExitShort: "⏻ 退出",
      btnExitMatch: "退出对局",
      exitModalTitle: "退出当前对局",
      exitModalDesc: "确定要退出当前对局并返回主界面吗？",
      exitModalPvpDesc: "线上联机模式中退出对局将直接判负并通知对手，确定要退出吗？",
      btnExitConfirm: "确认退出",
      btnBackHome: "返回主界面",
      comboLbl: "连击数",
      oppTurnHtml: "对手<br/>回合",
      pvpWaitMulligan: "等待对手完成起手换牌……",
      bannerYourTurn: "你的回合",
      vsYou: "YOU · 你",
      vsOpponent: "OPPONENT · 对手",
      vsFirst: "P1 · 先手",
      vsSecond: "P2 · 后手",
      bannerOppTurn: "对手回合",
      bannerP1Turn: "先手 P1 回合",
      bannerP2Turn: "后手 P2 回合",
      bannerEvolve: "进化",
      bannerSuperEvolve: "超进化",
      sevoImmuneZero: "0 · 超进化免伤",
      barrierBlocked: "屏障抵挡",
      revOppPlay: "对手打出",
      revSelfPlay: "打出",
      revSpell: "法术发动",
      revEnhance: "爆能强化",
      revAccel: "激奏",
      revCryst: "结晶",
      revEngage: "启动护符",
      revFuse: "创造物融合",
      battleLog: "战场纪录",
      btnCancelSel: "取消选择",
      hkEndTurn: "回合结束",
      hkUndo: "撤回",
      menuTitle: "对局菜单与设置",
      menuLangLbl: "界面与卡牌语言 / Language",
      ttFuseBtn: "⚡ 融合",
      ttInfoBtn: "🔍 详情",
      ttDragHint: "拖动到战场即可打出",
      ttMatchNote: (name, enteredCount, graveyardCount) => `当前对战记录：『${name}』已入场 ${enteredCount} 次 · 墓地 ${graveyardCount} 张`,
      ttEvolveNote: (n) => `当前对战累计进化 ${n} 次`,
      evoCountTitle: "进化次数",
      cntHand: "手牌数量",
      cntDeck: "牌库剩余",
      cntGrave: "墓场数量",
      cntOpenStats: "点击查看对战记录与计数",
      statsTitle: (name) => `${name} — 对战记录`,
      statsEvolve: "进化次数",
      statsCombo: "本回合连击",
      statsRally: "协作次数",
      statsAttacks: "本回合随从攻击",
      statsDestroyed: "本回合破坏随从",
      statsCemetery: "墓场数量",
      statsEntered: "已进入战场的随从",
      statsPlayed: "已使用的卡牌",
      statsGraveyard: "墓地卡牌",
      statsEmpty: "暂无记录",
      dragPlayPrompt: "拖动到蓝色高亮战场区域即可打出，松手返回手牌",
      menuRoomLbl: "当前房间（发链接可与好友同桌联机）",
      btnCopyRoom: "🔗 复制房间链接",
      btnNewRoom: "+ 新房间",
      menuDeck0: "P1 先手卡组（下方）",
      menuDeck1: "P2 后手卡组（上方）",
      menuGodView: "双明牌模式（显示双方手牌，方便双人左右互搏）",
      menuAutoFlip: "自动切换上下视角（默认关闭，固定 P1 下 / P2 上）",
      menuDeckEditor: "❖ 牌组编辑器",
      btnUndoStep: "↶ 撤回一步",
      btnRestartGame: "重开对局",
      mulliganSub: "点击想要换回牌库的卡牌（可多选，不选则全部保留），确认后开始对局。",
      btnMulliganOk: "确认换牌",
      btnCancel: "取消",
      btnFuseConfirm: "执行融合",
      btnUndoPlain: "撤回一步",
      btnPlayAgain: "再来一局",
      // Dynamic
      reqFailed: "请求失败",
      opIllegal: "操作非法",
      costLbl: "费用",
      atkLbl: "攻击",
      lifeLbl: "生命",
      cdLbl: "倒数",
      spellboost: "魔力增幅",
      sbaGauge: "奥义槽",
      stackLbl: "叠层",
      accelReady: "激奏可用",
      crystReady: "结晶可用",
      superEvoTag: " · ★超进化",
      evoTag: " · ✦已进化",
      noEffect: "（无特殊效果）",
      faithMeta: (v) => `信仰 · 当前信仰值 ${v}`,
      faithFallback: "主战者区域信仰效果",
      crestMeta: (cd) => `纹章${cd !== null ? ` · 剩余倒数 ${cd}` : " · 永久"}`,
      crestFallback: "主战者纹章效果",
      turnStatus: (pid, t) => `P${pid + 1} 回合 · 第 ${t} 回合`,
      waitingOpp: "等待回应",
      mulliganing: "换牌中",
      gameEnded: "对局结束",
      emptyCrest: "空纹章槽（最多 5 个）",
      turnWaitHtml: "等待<br/>中",
      turnEndHtml: "回合<br/>结束",
      turnP2EndHtml: "P2<br/>结束",
      bonusBtnLabel: "能量点+1",
      bonusTitle: "后手专属额外能量点（T1-5 可用 1 次，T6+ 刷新 1 次；未消耗前再次点击可取消）",
      bonusPendingTitle: "已开启额外能量点 (+1 PP) — 再次点击可取消",
      promptPickEvo: (isSevo) => isSevo ? "请选择要【超进化】的我方随从（再次点击超进化点、右键或点取消）" : "请选择要【进化】的我方随从（再次点击进化点、右键或点取消）",
      epOrbTitle: (cur, unlocked, canPick, active) => active ? `取消选择进化随从 (${cur}/2)` : canPick ? `点击选择要进化的随从 (EP ${cur}/2)` : unlocked ? `EP (${cur}/2)` : `进化未解锁 (EP ${cur}/2)`,
      sepOrbTitle: (cur, unlocked, canPick, active) => active ? `取消选择超进化随从 (${cur}/2)` : canPick ? `点击选择要超进化的随从 (SEP ${cur}/2)` : unlocked ? `SEP (${cur}/2)` : `超进化未解锁 (SEP ${cur}/2)`,
      fuseBtn: "⚡融合",
      fuseTitle: "点击进行创造物融合",
      accelBadge: "激奏",
      crystBadge: "结晶",
      earthShort: "土",
      evidShort: "证",
      evoPop: "✦ 进化",
      sevoPop: "★ 超进化",
      engPop: "⚡ 启动",
      hintAttack: "拖动至敌方随从或主战者发起攻击",
      hintEvo: "点击详情卡中的按钮进化（或拖动 EP/SEP）",
      hintEng: "点击详情卡中的【启动】按钮",
      hintJoin: "，或",
      promptUnit: (name, msg) => `『${name}』：${msg}`,
      promptPlayTarget: (name) => `打出『${name}』：请选择红框高亮目标`,
      promptModeTitle: (name) => `${name} — 请选择模式`,
      promptSevo1: (name) => `『${name}』超进化：请选择第 1 个要破坏的敌方随从`,
      promptSevo2: "超进化：请选择第 2 个要破坏的敌方随从",
      promptEvoTarget: (name, isEvo) => `『${name}』${isEvo ? "进化" : "超进化"}：请选择目标`,
      promptEngTarget: (name) => `【启动】『${name}』：请选择红框高亮目标`,
      promptHandTarget: (name) => `打出『${name}』：请选择手牌中红框高亮的目标卡牌`,
      promptPlay2First: (name) => `打出『${name}』：请选择第 1 个红框高亮目标`,
      promptPlay2Second: "请选择第 2 个红框高亮目标",
      unscriptedWarn: "⚠ 特殊效果待实装（仅基础身材与关键词生效）",
      fuseModalTitle: (name) => `创造物融合 — 主体：${name}`,
      fuseHintMulti: "可多选素材：费用合计 1→毁灭α，2→毁灭β，≥3→毁灭γ（α集齐β+γ→卓越Ω）",
      fuseHintSingle: "选择 1 张创造物护符进行融合变身",
      costUnit: "费",
      pickedMat: "✓ 已选素材",
      clickPick: "点击选中",
      mulliganTitle: (name) => `${name} — 起手换牌`,
      mullReplace: "⇄ 将替换",
      mullKeep: "保留",
      winTitle: (name) => `🏆 ${name} 获胜！`,
      tagPreset: "[预设] ",
      tagMine: "[我的] ",
      roomCopied: (url) => `✓ 房间链接已复制：${url}`,
      roomManual: (id) => `房间号：${id}（请手动复制地址栏链接）`,
      typeNames: { FOLLOWER: "随从", SPELL: "法术", AMULET: "护符", AMULET_COUNTDOWN: "护符" },
      aiModeBadge: (s) => `VS AI · P${s}`,
      aiThinking: "🤖 AI 正在思考中……",
      oppChoosing: "等待对手做出选择……",
      menuModeLbl: "对战模式 / 先后手",
      mode2p: "本地双人互搏（Hotseat 2P）",
      modeAiP1: "人机对战：我方先手 (VS AI)",
      modeAiP2: "人机对战：我方后手 (VS AI)",
      choiceTitle: "请选择效果目标 / 选项",
      choiceProgress: (cur, tot) => `已选 ${cur} / ${tot}`,
      btnModeConfirm: "确定",
      modeBadge: (n) => `模式 ${n}`,
      modePickHint: (tot) => tot > 1 ? `点击点亮 ${tot} 项模式，选好后点击【确定】` : "点击点亮要发动的模式，点击【确定】生效",
      baneLethal: "💀 必杀",
      sideSelf: "我方",
      sideOpp: "敌方",
    },
    en: {
      htmlLang: "en",
      pageTitle: "Shadowverse: Worlds Beyond — Battle Tabletop",
      btnDeckBuilder: "❖ Decks",
      btnCosmetics: "✦ Style",
      cosModalTitle: "Customize Appearance (Leader · Card Back)",
      cosTabLeaders: "Leader Skins",
      cosTabSleeves: "Card Backs",
      cosTabEmblems: "Emblems",
      cosDone: "Done",
      cosDefaultSleeve: "Auto (Class Standard)",
      cosNoEmblem: "No Emblem",
      cosSearchPlaceholder: "Search name / card...",
      cosAllCats: "All Categories",
      cosCurLeader: "Leader",
      cosCurSleeve: "Sleeve",
      cosCurEmblem: "Emblem",
      btnExitShort: "⏻ Exit",
      btnExitMatch: "Exit Match",
      exitModalTitle: "Exit Match",
      exitModalDesc: "Leave the current match and return to Home?",
      exitModalPvpDesc: "Leaving an Online PvP match forfeits the game and notifies your opponent. Continue?",
      btnExitConfirm: "Exit",
      btnBackHome: "Back to Home",
      comboLbl: "Combo",
      oppTurnHtml: "OPP<br/>TURN",
      pvpWaitMulligan: "Waiting for opponent's mulligan…",
      bannerYourTurn: "YOUR TURN",
      vsYou: "YOU",
      vsOpponent: "OPPONENT",
      vsFirst: "P1 · FIRST",
      vsSecond: "P2 · SECOND",
      bannerOppTurn: "OPPONENT'S TURN",
      bannerP1Turn: "P1 TURN",
      bannerP2Turn: "P2 TURN",
      bannerEvolve: "Evolve",
      bannerSuperEvolve: "Super Evolve",
      sevoImmuneZero: "0 · SEVO Immune",
      barrierBlocked: "BARRIER",
      revOppPlay: "OPPONENT PLAYED",
      revSelfPlay: "PLAYED",
      revSpell: "SPELL",
      revEnhance: "ENHANCE",
      revAccel: "ACCELERATE",
      revCryst: "CRYSTALLIZE",
      revEngage: "ENGAGE",
      revFuse: "FUSION",
      battleLog: "Battle Log",
      btnCancelSel: "Cancel",
      hkEndTurn: "End Turn",
      hkUndo: "Undo",
      menuTitle: "Match Menu & Settings",
      menuLangLbl: "Language",
      ttFuseBtn: "⚡ Fuse",
      ttInfoBtn: "🔍 Info",
      ttDragHint: "Drag onto the battlefield to play",
      ttMatchNote: (name, enteredCount, graveyardCount) => `Match log: "${name}" entered ${enteredCount} · graveyard ${graveyardCount}`,
      ttEvolveNote: (n) => `Evolutions this match: ${n}`,
      evoCountTitle: "Evolutions this match",
      cntHand: "Hand",
      cntDeck: "Deck",
      cntGrave: "Cemetery",
      cntOpenStats: "Click to view match records & counts",
      statsTitle: (name) => `${name} — Match Records`,
      statsEvolve: "Evolutions",
      statsCombo: "Combo (Turn)",
      statsRally: "Rally",
      statsAttacks: "Follower Attacks (Turn)",
      statsDestroyed: "Destroyed (Turn)",
      statsCemetery: "Cemetery",
      statsEntered: "Followers Entered This Match",
      statsPlayed: "Cards Played",
      statsGraveyard: "Cemetery Cards",
      statsEmpty: "None yet",
      dragPlayPrompt: "Drag onto the highlighted battlefield to play",
      menuRoomLbl: "Current Room (share link to play together)",
      btnCopyRoom: "🔗 Copy Room Link",
      btnNewRoom: "+ New Room",
      menuDeck0: "P1 Going 1st Deck (Bottom)",
      menuDeck1: "P2 Going 2nd Deck (Top)",
      menuGodView: "Open Hands (show both hands for solo testing)",
      menuAutoFlip: "Auto-flip perspective (off by default: P1 bottom / P2 top)",
      menuDeckEditor: "❖ Deck Builder",
      btnUndoStep: "↶ Undo",
      btnRestartGame: "Restart Match",
      mulliganSub: "Click cards to redraw (optional), then confirm to begin.",
      btnMulliganOk: "Confirm",
      btnCancel: "Cancel",
      btnFuseConfirm: "Fuse",
      btnUndoPlain: "Undo",
      btnPlayAgain: "Play Again",
      reqFailed: "Request failed",
      opIllegal: "Illegal action",
      costLbl: "Cost",
      atkLbl: "ATK",
      lifeLbl: "DEF",
      cdLbl: "CD",
      spellboost: "Spellboost",
      sbaGauge: "Skybound",
      stackLbl: "Stack",
      accelReady: "Accelerate Ready",
      crystReady: "Crystallize Ready",
      superEvoTag: " · ★Super-Evolved",
      evoTag: " · ✦Evolved",
      noEffect: "(No special effect)",
      faithMeta: (v) => `Faith · Value ${v}`,
      faithFallback: "Leader Faith effect",
      crestMeta: (cd) => `Crest${cd !== null ? ` · Countdown ${cd}` : " · Permanent"}`,
      crestFallback: "Leader Crest effect",
      turnStatus: (pid, t) => `P${pid + 1} Turn · Turn ${t}`,
      waitingOpp: "Waiting",
      mulliganing: "Mulligan",
      gameEnded: "Match Over",
      emptyCrest: "Empty Crest Slot (max 5)",
      turnWaitHtml: "WAIT",
      turnEndHtml: "END<br/>TURN",
      turnP2EndHtml: "P2<br/>END",
      bonusBtnLabel: "Extra PP",
      bonusTitle: "Going-2nd Bonus PP (1x T1-5, refreshes T6+; click again while unspent to cancel)",
      bonusPendingTitle: "Extra PP active (+1 PP) — click again to cancel",
      promptPickEvo: (isSevo) => isSevo ? "Select an allied follower to Super-Evolve (click SEP orb again or right-click to cancel)" : "Select an allied follower to Evolve (click EP orb again or right-click to cancel)",
      epOrbTitle: (cur, unlocked, canPick, active) => active ? `Cancel Evolve selection (${cur}/2)` : canPick ? `Click to select a follower to Evolve (EP ${cur}/2)` : unlocked ? `EP (${cur}/2)` : `Evolve locked (EP ${cur}/2)`,
      sepOrbTitle: (cur, unlocked, canPick, active) => active ? `Cancel Super-Evolve selection (${cur}/2)` : canPick ? `Click to select a follower to Super-Evolve (SEP ${cur}/2)` : unlocked ? `SEP (${cur}/2)` : `Super-Evolve locked (SEP ${cur}/2)`,
      fuseBtn: "⚡Fuse",
      fuseTitle: "Artifact Fusion",
      accelBadge: "Accel",
      crystBadge: "Cryst",
      earthShort: "E",
      evidShort: "Ev",
      evoPop: "✦ Evolve",
      sevoPop: "★ Super Evo",
      engPop: "⚡ Engage",
      hintAttack: "click a red-highlighted target to attack",
      hintEvo: "click Evolve / Super Evolve above",
      hintEng: "click Engage above",
      hintJoin: ", or ",
      promptUnit: (name, msg) => `${name}: ${msg}`,
      promptPlayTarget: (name) => `Play ${name}: select a highlighted target`,
      promptModeTitle: (name) => `${name} — Choose Mode`,
      promptSevo1: (name) => `${name} Super-Evolve: select 1st enemy follower`,
      promptSevo2: "Super-Evolve: select 2nd enemy follower",
      promptEvoTarget: (name, isEvo) => `${name} ${isEvo ? "Evolve" : "Super-Evolve"}: select target`,
      promptEngTarget: (name) => `Engage ${name}: select a highlighted target`,
      promptHandTarget: (name) => `Play ${name}: select a highlighted card in hand`,
      promptPlay2First: (name) => `Play ${name}: select 1st highlighted target`,
      promptPlay2Second: "Select 2nd highlighted target",
      unscriptedWarn: "⚠ Special effect not scripted yet (base stats/keywords only)",
      fuseModalTitle: (name) => `Artifact Fusion — Host: ${name}`,
      fuseHintMulti: "Select materials (total cost 1→α, 2→β, ≥3→γ; α+β+γ→Ω)",
      fuseHintSingle: "Select 1 Artifact amulet material to fuse",
      costUnit: "PP",
      pickedMat: "✓ Selected",
      clickPick: "Click to pick",
      mulliganTitle: (name) => `${name} — Mulligan`,
      mullReplace: "⇄ Redraw",
      mullKeep: "Keep",
      winTitle: (name) => `🏆 ${name} Wins!`,
      tagPreset: "[Preset] ",
      tagMine: "[Mine] ",
      roomCopied: (url) => `✓ Room link copied: ${url}`,
      roomManual: (id) => `Room: ${id} (copy URL from address bar)`,
      typeNames: { FOLLOWER: "Follower", SPELL: "Spell", AMULET: "Amulet", AMULET_COUNTDOWN: "Amulet" },
      aiModeBadge: (s) => `VS AI · P${s}`,
      aiThinking: "🤖 AI is thinking...",
      oppChoosing: "Waiting for opponent's choice...",
      menuModeLbl: "Match Mode / Turn Order",
      mode2p: "Local 2P (Hotseat)",
      modeAiP1: "VS AI: You Go 1st (P1)",
      modeAiP2: "VS AI: You Go 2nd (P2)",
      choiceTitle: "Choose Effect Target / Option",
      choiceProgress: (cur, tot) => `Selected ${cur} / ${tot}`,
      btnModeConfirm: "Confirm",
      modeBadge: (n) => `MODE ${n}`,
      modePickHint: (tot) => tot > 1 ? `Select ${tot} modes to light them up, then click Confirm` : "Select a mode to light it up, then click Confirm",
      baneLethal: "💀 BANE",
      sideSelf: "Ally",
      sideOpp: "Enemy",
    },
    ja: {
      htmlLang: "ja",
      pageTitle: "Shadowverse: Worlds Beyond — バトル卓",
      btnDeckBuilder: "❖ デッキ",
      btnCosmetics: "✦ スキン",
      cosModalTitle: "外観カスタマイズ（リーダー・スリーブ）",
      cosTabLeaders: "リーダースキン",
      cosTabSleeves: "スリーブ",
      cosTabEmblems: "エンブレム",
      cosDone: "完了",
      cosDefaultSleeve: "クラス別スタンダード",
      cosNoEmblem: "エンブレムなし",
      cosSearchPlaceholder: "名前・カード検索...",
      cosAllCats: "すべて",
      cosCurLeader: "リーダー",
      cosCurSleeve: "スリーブ",
      cosCurEmblem: "エンブレム",
      btnExitShort: "⏻ 退出",
      btnExitMatch: "バトル退出",
      exitModalTitle: "バトルを終了",
      exitModalDesc: "現在のバトルを終了してホームに戻りますか？",
      exitModalPvpDesc: "オンライン対戦から退出すると敗北となり相手へ通知されます。退出しますか？",
      btnExitConfirm: "退出する",
      btnBackHome: "ホームへ戻る",
      comboLbl: "コンボ",
      oppTurnHtml: "相手<br/>ターン",
      pvpWaitMulligan: "相手のマリガンを待っています……",
      bannerYourTurn: "あなたのターン",
      vsYou: "YOU · あなた",
      vsOpponent: "OPPONENT · 相手",
      vsFirst: "P1 · 先攻",
      vsSecond: "P2 · 後攻",
      bannerOppTurn: "相手のターン",
      bannerP1Turn: "P1 先攻ターン",
      bannerP2Turn: "P2 後攻ターン",
      bannerEvolve: "進化",
      bannerSuperEvolve: "超進化",
      sevoImmuneZero: "0 · 超進化無敵",
      barrierBlocked: "バリア",
      revOppPlay: "相手のプレイ",
      revSelfPlay: "プレイ",
      revSpell: "スペル",
      revEnhance: "エンハンス",
      revAccel: "アクセラレート",
      revCryst: "結晶",
      revEngage: "アクト",
      revFuse: "融合",
      battleLog: "バトルログ",
      btnCancelSel: "キャンセル",
      hkEndTurn: "ターン終了",
      hkUndo: "戻す",
      menuTitle: "バトルメニュー・設定",
      menuLangLbl: "表示言語 / Language",
      ttFuseBtn: "⚡ 融合",
      ttInfoBtn: "🔍 詳細",
      ttDragHint: "場へドラッグしてプレイ",
      ttMatchNote: (name, enteredCount, graveyardCount) => `バトル記録：『${name}』場に出た ${enteredCount} 回・墓場 ${graveyardCount} 枚`,
      ttEvolveNote: (n) => `このバトル中の進化回数：${n} 回`,
      evoCountTitle: "進化回数",
      cntHand: "手札",
      cntDeck: "デッキ",
      cntGrave: "墓場",
      cntOpenStats: "クリックしてバトル記録を表示",
      statsTitle: (name) => `${name} — バトル記録`,
      statsEvolve: "進化回数",
      statsCombo: "このターンのコンボ",
      statsRally: "連携",
      statsAttacks: "このターンのフォロワー攻撃",
      statsDestroyed: "このターンの破壊数",
      statsCemetery: "墓場",
      statsEntered: "このバトル中に出たフォロワー",
      statsPlayed: "プレイしたカード",
      statsGraveyard: "墓場のカード",
      statsEmpty: "まだありません",
      dragPlayPrompt: "青くハイライトされた場へドラッグしてプレイ",
      menuRoomLbl: "現在のルーム（URL共有で対戦可能）",
      btnCopyRoom: "🔗 ルームURLコピー",
      btnNewRoom: "+ 新規ルーム",
      menuDeck0: "P1 先攻デッキ（下側）",
      menuDeck1: "P2 後攻デッキ（上側）",
      menuGodView: "両手札公開モード（一人回し用）",
      menuAutoFlip: "視点自動反転（デフォルトOFF：P1下 / P2上）",
      menuDeckEditor: "❖ デッキ編成",
      btnUndoStep: "↶ 1手戻す",
      btnRestartGame: "再戦する",
      mulliganSub: "引き直すカードをクリックして選択し、決定を押してください。",
      btnMulliganOk: "決定",
      btnCancel: "キャンセル",
      btnFuseConfirm: "融合する",
      btnUndoPlain: "1手戻す",
      btnPlayAgain: "もう一度遊ぶ",
      reqFailed: "リクエスト失敗",
      opIllegal: "不正な操作",
      costLbl: "コスト",
      atkLbl: "攻撃",
      lifeLbl: "体力",
      cdLbl: "CD",
      spellboost: "スペルブースト",
      sbaGauge: "奥義",
      stackLbl: "スタック",
      accelReady: "アクセラレート可",
      crystReady: "結晶可",
      superEvoTag: " · ★超進化",
      evoTag: " · ✦進化済",
      noEffect: "（能力なし）",
      faithMeta: (v) => `信仰 · 現在値 ${v}`,
      faithFallback: "リーダー信仰効果",
      crestMeta: (cd) => `クレスト${cd !== null ? ` · 残り ${cd}` : " · 永続"}`,
      crestFallback: "リーダークレスト効果",
      turnStatus: (pid, t) => `P${pid + 1} ターン · ${t} ターン目`,
      waitingOpp: "待機中",
      mulliganing: "マリガン中",
      gameEnded: "バトル終了",
      emptyCrest: "空きクレスト枠（最大5）",
      turnWaitHtml: "待機<br/>中",
      turnEndHtml: "ターン<br/>終了",
      turnP2EndHtml: "P2<br/>終了",
      bonusBtnLabel: "エクストラPP",
      bonusTitle: "後攻エクストラPP（1-5Tに1回、6T以降に1回回復；消費前なら再クリックで解除可能）",
      bonusPendingTitle: "エクストラPP発動中 (+1 PP) — 再クリックで解除",
      promptPickEvo: (isSevo) => isSevo ? "超進化させるフォロワーを選択（超進化玉を再クリック・右クリックで解除）" : "進化させるフォロワーを選択（進化玉を再クリック・右クリックで解除）",
      epOrbTitle: (cur, unlocked, canPick, active) => active ? `進化選択をキャンセル (${cur}/2)` : canPick ? `クリックして進化対象を選択 (EP ${cur}/2)` : unlocked ? `EP (${cur}/2)` : `進化未開放 (EP ${cur}/2)`,
      sepOrbTitle: (cur, unlocked, canPick, active) => active ? `超進化選択をキャンセル (${cur}/2)` : canPick ? `クリックして超進化対象を選択 (SEP ${cur}/2)` : unlocked ? `SEP (${cur}/2)` : `超進化未開放 (SEP ${cur}/2)`,
      fuseBtn: "⚡融合",
      fuseTitle: "アーティファクト融合",
      accelBadge: "アクセラ",
      crystBadge: "結晶",
      earthShort: "土",
      evidShort: "証",
      evoPop: "✦ 進化",
      sevoPop: "★ 超進化",
      engPop: "⚡ アクト",
      hintAttack: "赤枠の対象をクリックして攻撃",
      hintEvo: "上のボタンで進化 / 超進化",
      hintEng: "上のボタンでアクト",
      hintJoin: "、または",
      promptUnit: (name, msg) => `「${name}」：${msg}`,
      promptPlayTarget: (name) => `「${name}」をプレイ：対象を選択してください`,
      promptModeTitle: (name) => `${name} — モード選択`,
      promptSevo1: (name) => `「${name}」超進化：1体目の相手フォロワーを選択`,
      promptSevo2: "超進化：2体目の相手フォロワーを選択",
      promptEvoTarget: (name, isEvo) => `「${name}」${isEvo ? "進化" : "超進化"}：対象を選択`,
      promptEngTarget: (name) => `アクト「${name}」：対象を選択`,
      promptHandTarget: (name) => `「${name}」をプレイ：手札の対象カードを選択`,
      promptPlay2First: (name) => `「${name}」をプレイ：1つ目の対象を選択`,
      promptPlay2Second: "2つ目の対象を選択",
      unscriptedWarn: "⚠ 特殊能力は未実装（基本ステータス・キーワードのみ有効）",
      fuseModalTitle: (name) => `アーティファクト融合 — 本体：${name}`,
      fuseHintMulti: "素材を選択（合計コスト 1→α / 2→β / 3以上→γ、α+β+γ→Ω）",
      fuseHintSingle: "融合するアーティファクトを選択",
      costUnit: "PP",
      pickedMat: "✓ 選択中",
      clickPick: "クリックで選択",
      mulliganTitle: (name) => `${name} — マリガン`,
      mullReplace: "⇄ 引き直す",
      mullKeep: "キープ",
      winTitle: (name) => `🏆 ${name} の勝利！`,
      tagPreset: "[公式] ",
      tagMine: "[マイ] ",
      roomCopied: (url) => `✓ ルームURLをコピーしました：${url}`,
      roomManual: (id) => `ルーム：${id}（アドレスバーからコピーしてください）`,
      typeNames: { FOLLOWER: "フォロワー", SPELL: "スペル", AMULET: "アミュレット", AMULET_COUNTDOWN: "アミュレット" },
      aiModeBadge: (s) => `VS AI · P${s}`,
      aiThinking: "🤖 AI 思考中……",
      oppChoosing: "相手の選択を待っています……",
      menuModeLbl: "対戦モード / 先攻・後攻",
      mode2p: "ローカル2P対戦",
      modeAiP1: "AI対戦：自分が先攻 (P1)",
      modeAiP2: "AI対戦：自分が後攻 (P2)",
      choiceTitle: "対象・選択肢を選んでください",
      choiceProgress: (cur, tot) => `選択済み ${cur} / ${tot}`,
      btnModeConfirm: "決定",
      modeBadge: (n) => `モード ${n}`,
      modePickHint: (tot) => tot > 1 ? `${tot}つのモードを選んで点灯させ、「決定」を押してください` : "発動するモードを選んで点灯させ、「決定」を押してください",
      baneLethal: "💀 必殺",
      sideSelf: "味方",
      sideOpp: "相手",
    },
  };

  function t(key, ...args) {
    const dict = I18N[currentLang] || I18N.chs;
    const val = dict[key] ?? I18N.chs[key] ?? key;
    return typeof val === "function" ? val(...args) : val;
  }

  function applyI18n() {
    document.documentElement.lang = t("htmlLang");
    document.title = t("pageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    const cosSearch = $("cos-search");
    if (cosSearch) cosSearch.placeholder = t("cosSearchPlaceholder");
    const sel = $("lang-select");
    if (sel) sel.value = currentLang;
    const msel = $("menu-lang-select");
    if (msel) msel.value = currentLang;
    const cosModal = $("cosmetics-modal");
    if (cosModal && !cosModal.classList.contains("hidden")) renderCosmeticsModal();
    const statsModal = $("stats-modal");
    if (statsModal && !statsModal.classList.contains("hidden")) renderStatsModal();
  }

  const urlParams = new URLSearchParams(window.location.search);
  let runtimeCfg = { card_img_base_url: "", card_img_ext: "webp", cloud_mode: false, img_map: {} };
  let roomId = urlParams.get("room") || "default";
  let pvpSeatParam = urlParams.has("seat") ? Number(urlParams.get("seat")) : null;
  let pvpToken = sessionStorage.getItem(`byd_room_token_${roomId}`) || sessionStorage.getItem("byd_pvp_token") || "";
  let state = null;
  let lastSeenEventId = 0;
  let decks = [];
  let pending = null;
  let mulliganPicked = new Set();
  let fusionCtx = null;
  let userTouchedGodView = false;
  let autoInitializedAiGodView = false;
  let aiInFlight = false;
  let aiTimer = null;
  let lastPointerType = "";
  let pinnedTip = null;
  let dragState = null;
  let dragJustEnded = false;
  let activeStatsPid = null;
  let modeSelectCtx = null;
  let activeVfxCleanups = [];
  let vfxBusyUntil = 0;
  const knownCardsById = new Map();

  window.addEventListener("pointerdown", (ev) => {
    if (ev.pointerType) lastPointerType = ev.pointerType;
  }, { passive: true });
  window.addEventListener("dragstart", (ev) => {
    if (ev.target && ev.target.closest && ev.target.closest(".stage")) {
      ev.preventDefault();
    }
  });
  window.addEventListener("click", (ev) => {
    if (dragJustEnded) {
      ev.stopPropagation();
      ev.preventDefault();
    }
  }, true);

  function isCoarseOrTouch(ev) {
    if (ev && ev.pointerType === "touch") return true;
    if (lastPointerType === "touch") return true;
    return Boolean(window.matchMedia && window.matchMedia("(hover: none) and (pointer: coarse)").matches);
  }

  function isTouchPreviewMode(ev) {
    return isCoarseOrTouch(ev) || window.innerWidth <= 768 || window.innerHeight <= 540;
  }

  function isPvpMode() {
    return Boolean((state && state.pvp_mode) || urlParams.get("mode") === "pvp");
  }

  function isAiMode() {
    return Boolean(state && !isPvpMode() && (state.ai_seat === 0 || state.ai_seat === 1));
  }

  function aiSeat() {
    return isAiMode() ? state.ai_seat : null;
  }

  function mySeat() {
    if (state && typeof state.viewer_seat === "number") return state.viewer_seat;
    if (typeof pvpSeatParam === "number" && !Number.isNaN(pvpSeatParam)) return pvpSeatParam;
    const saved = sessionStorage.getItem(`byd_room_seat_${roomId}`);
    return saved !== null ? Number(saved) : 0;
  }

  function humanSeat() {
    return isAiMode() ? 1 - state.ai_seat : mySeat();
  }

  function decisionPlayerId() {
    if (!state) return 0;
    if (state.phase === "MULLIGAN") return state.mulligan_player;
    if (state.phase === "AWAITING_CHOICE" && state.pending_choice && typeof state.pending_choice.player_index === "number") {
      return state.pending_choice.player_index;
    }
    if (typeof state.decision_player === "number") return state.decision_player;
    return state.active_player;
  }

  function cardImgUrl(baseId, evolved = false) {
    const base = runtimeCfg.card_img_base_url;
    if (base && runtimeCfg.img_map) {
      const m = runtimeCfg.img_map[String(baseId)];
      const ext = runtimeCfg.card_img_ext || "webp";
      const prefix = currentLang === "chs" ? base : `${base}/${LANG_IMG_FOLDER[currentLang] || "chs"}`;
      if (m) {
        const h = evolved ? (m.evo || m.card) : m.card;
        if (h) return `${prefix}/card/${h}.${ext}`;
      }
    }
    const q = [`lang=${encodeURIComponent(currentLang)}`];
    if (evolved) q.push("variant=evo");
    return `/api/card_img/${baseId}?${q.join("&")}`;
  }

  function loadLocalUserDecks() {
    try {
      const raw = localStorage.getItem(LS_DECKS_KEY);
      if (!raw) return [];
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.filter((d) => d && d.id && !d.is_preset) : [];
    } catch { return []; }
  }

  function withRoom(url) {
    const params = [];
    if (roomId && roomId !== "default") params.push(`room=${encodeURIComponent(roomId)}`);
    if (pvpToken) params.push(`token=${encodeURIComponent(pvpToken)}`);
    params.push(`lang=${encodeURIComponent(currentLang)}`);
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}${params.join("&")}`;
  }

  function withLang(url) {
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}lang=${encodeURIComponent(currentLang)}`;
  }

  // Signature character portrait card IDs for all 7 Craft Leader medallions
  const LEADER_ART = {
    FOREST: 10114110, // 自然妖精公主·阿丽雅
    SWORD:  10124110, // 雷维翁的迅雷·阿尔贝尔
    RUNE:   10134110, // 五行之巅·久苑
    DRAGON: 10144120, // 霸道的龙翼·法露特
    ABYSS:  10154110, // 奔放的狱焰·凯尔贝洛斯
    HAVEN:  10164120, // 纯白圣女·贞德
    PORTAL: 10174120, // 迈进之心·奥契丝
  };

  const $ = (id) => document.getElementById(id);
  const OF = window.SVOfficial;
  const WB = window.SVWbArts || null;

  function loadLocalCosmetics() {
    try {
      const raw = localStorage.getItem(LS_COSMETICS_KEY);
      const parsed = raw ? JSON.parse(raw) : {};
      return {
        leaders: parsed && typeof parsed.leaders === "object" && parsed.leaders ? parsed.leaders : {},
        sleeve: String(parsed?.sleeve || "auto"),
        emblem: String(parsed?.emblem || ""),
      };
    } catch {
      return { leaders: {}, sleeve: "auto", emblem: "" };
    }
  }

  let localCosmetics = loadLocalCosmetics();

  function saveLocalCosmetics(next) {
    localCosmetics = next;
    try { localStorage.setItem(LS_COSMETICS_KEY, JSON.stringify(localCosmetics)); } catch {}
  }

  function isLocalHumanSeat(pid) {
    if (!state) return pid === 0;
    if (isPvpMode()) return pid === mySeat();
    if (isAiMode()) return pid === humanSeat();
    return pid === 0;
  }

  function seatCosmeticsPayload(craft, pid) {
    const cr = String(craft || "PORTAL").toUpperCase();
    return {
      leader_id: localCosmetics.leaders[cr] || (WB?.defaultLeaderByCraft?.[cr] || ""),
      sleeve_id: localCosmetics.sleeve && localCosmetics.sleeve !== "auto" ? localCosmetics.sleeve : "",
      emblem_id: localCosmetics.emblem || "",
    };
  }

  function resolvePlayerCosmetics(p) {
    const srv = (p && p.cosmetics) || {};
    if (p && isLocalHumanSeat(p.player_id)) {
      const loc = seatCosmeticsPayload(p.craft, p.player_id);
      return {
        leader_id: loc.leader_id || srv.leader_id || "",
        sleeve_id: localCosmetics.sleeve === "auto" ? "auto" : (loc.sleeve_id || srv.sleeve_id || "auto"),
        emblem_id: loc.emblem_id !== undefined ? loc.emblem_id : (srv.emblem_id || ""),
      };
    }
    return {
      leader_id: srv.leader_id || "",
      sleeve_id: srv.sleeve_id || "auto",
      emblem_id: srv.emblem_id || "",
    };
  }

  function cardArtUrl(baseId, evolved = false) {
    if (WB && WB.hasCardArt(baseId)) return WB.cardArt(baseId, evolved);
    return cardImgUrl(baseId, evolved);
  }

  function crestArtUrl(baseId) {
    return cardArtUrl(baseId, false);
  }

  function leaderFaceUrl(p) {
    if (WB) return WB.leaderPortraitUrl(p.craft, resolvePlayerCosmetics(p).leader_id);
    return OF.face(p.craft);
  }

  function leaderSkinDisplayName(p) {
    if (WB) {
      const info = WB.leaderInfo(p.craft, resolvePlayerCosmetics(p).leader_id);
      const lk = currentLang === "en" ? "en" : currentLang === "ja" ? "ja" : "chs";
      if (info && info[lk]) return info[lk];
    }
    return OF.leaderName(p.craft, currentLang);
  }

  function classIconUrl(craft) {
    if (WB) return WB.classIconUrl(craft);
    return OF.icon(craft);
  }

  function cardBackUrl(p) {
    if (WB) return WB.cardBackUrl(resolvePlayerCosmetics(p).sleeve_id, p.craft);
    return "/wbarts/card-back/200000001.webp";
  }

  function playerEmblemUrl(p) {
    if (!WB) return "";
    return WB.emblemUrl(resolvePlayerCosmetics(p).emblem_id);
  }

  async function apiGet(url) {
    const r = await fetch(url);
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || t("reqFailed"));
    return data;
  }

  async function apiPost(url, body = {}) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || t("opIllegal"));
    return data;
  }

  // ================================================================
  // OFFICIAL-STYLE REAL-TIME BATTLE VFX ENGINE
  // ================================================================
  function captureSceneRects() {
    const map = new Map();
    document.querySelectorAll(".unit-token[data-iid]").forEach((el) => {
      const r = el.getBoundingClientRect();
      map.set("u_" + el.dataset.iid, { x: r.left + r.width / 2, y: r.top + r.height / 2, rect: r });
    });
    document.querySelectorAll(".leader-portrait[data-leader]").forEach((el) => {
      const r = el.getBoundingClientRect();
      map.set("l_" + el.dataset.leader, { x: r.left + r.width / 2, y: r.top + r.height / 2, rect: r });
    });
    return map;
  }

  function captureSceneDomSnapshots() {
    const snaps = new Map();
    document.querySelectorAll(".unit-token[data-iid]").forEach((el) => {
      const r = el.getBoundingClientRect();
      snaps.set(Number(el.dataset.iid), {
        x: r.left + r.width / 2,
        y: r.top + r.height / 2,
        left: r.left,
        top: r.top,
        width: r.width,
        height: r.height,
        html: el.outerHTML,
      });
    });
    return snaps;
  }

  function registerVfxCleanup(fn) {
    if (typeof fn === "function") activeVfxCleanups.push(fn);
  }

  function flushActiveVfx() {
    while (activeVfxCleanups.length) {
      const fn = activeVfxCleanups.pop();
      try { fn(); } catch {}
    }
    const layer = $("vfx-layer");
    if (layer) layer.innerHTML = "";
  }

  function createUnitGhost(snap, fallbackUnit) {
    let ghost = null;
    if (snap && snap.html) {
      const wrap = document.createElement("div");
      wrap.innerHTML = snap.html.trim();
      ghost = wrap.firstElementChild;
    }
    if (!ghost && fallbackUnit) {
      ghost = document.createElement("div");
      ghost.className = "unit-token" + (fallbackUnit.super_evolved ? " super-evolved" : fallbackUnit.evolved ? " evolved" : "");
      const bid = fallbackUnit.base_id || fallbackUnit.source_base_id || 0;
      const evo = Boolean(fallbackUnit.evolved || fallbackUnit.super_evolved);
      const atkVal = fallbackUnit.atk ?? 0;
      const lifeVal = fallbackUnit.life ?? 1;
      ghost.innerHTML = `
        <div class="unit-frame">
          <img class="unit-art" src="${cardArtUrl(bid, evo)}" alt="" draggable="false" />
        </div>
        <div class="token-atk">${atkVal}</div>
        <div class="token-def">${lifeVal}</div>
      `;
    }
    if (!ghost) return null;
    ghost.removeAttribute("data-iid");
    ghost.classList.remove("can-attack-leader", "can-attack-rush", "can-engage", "targetable", "selected", "vfx-lunge-up", "vfx-lunge-down", "vfx-just-summoned", "vfx-slam-land");
    ghost.classList.add("vfx-unit-ghost");
    const w = snap?.width || (ghost.classList.contains("super-evolved") ? 132 : 108);
    const h = snap?.height || (ghost.classList.contains("super-evolved") ? 136 : 132);
    const left = snap ? snap.left : (window.innerWidth * 0.5 - w / 2);
    const top = snap ? snap.top : (window.innerHeight * 0.42 - h / 2);
    ghost.style.left = `${left}px`;
    ghost.style.top = `${top}px`;
    ghost.style.width = `${w}px`;
    ghost.style.height = `${h}px`;
    return ghost;
  }

  function spawnAttackStreak(x1, y1, x2, y2) {
    const layer = $("vfx-layer");
    if (!layer) return;
    const dx = x2 - x1;
    const dy = y2 - y1;
    const len = Math.hypot(dx, dy);
    if (len < 18) return;
    const ang = (Math.atan2(dy, dx) * 180) / Math.PI;
    const el = document.createElement("div");
    el.className = "vfx-atk-trail";
    el.style.left = `${x1}px`;
    el.style.top = `${y1 - 3.5}px`;
    el.style.width = `${Math.max(40, len * 0.85)}px`;
    el.style.transform = `rotate(${ang}deg)`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 360);
  }

  function triggerStageShake() {
    const st = $("stage");
    if (!st) return;
    st.classList.remove("vfx-shake");
    void st.offsetWidth;
    st.classList.add("vfx-shake");
  }

  function spawnRing(x, y, variant = "") {
    const layer = $("vfx-layer");
    if (!layer) return;
    const el = document.createElement("div");
    el.className = "vfx-ring" + (variant ? " " + variant : "");
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 680);
  }

  function spawnFlare(x, y, variant = "") {
    const layer = $("vfx-layer");
    if (!layer) return;
    const el = document.createElement("div");
    el.className = "vfx-flare" + (variant ? " " + variant : "");
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 640);
  }

  function spawnSlash(x, y) {
    const layer = $("vfx-layer");
    if (!layer) return;
    const el = document.createElement("div");
    el.className = "vfx-slash";
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 420);
  }

  function spawnSparks(x, y, count = 10, variant = "", spread = 78) {
    const layer = $("vfx-layer");
    if (!layer) return;
    for (let i = 0; i < count; i++) {
      const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.45;
      const dist = spread * (0.45 + Math.random() * 0.75);
      const sp = document.createElement("div");
      sp.className = "vfx-spark" + (variant ? " " + variant : "");
      sp.style.left = `${x}px`;
      sp.style.top = `${y}px`;
      sp.style.setProperty("--dx", `${Math.cos(ang) * dist}px`);
      sp.style.setProperty("--dy", `${Math.sin(ang) * dist}px`);
      layer.appendChild(sp);
      setTimeout(() => sp.remove(), 600);
    }
  }

  function spawnFloatText(x, y, text, variant = "") {
    const layer = $("vfx-layer");
    if (!layer) return;
    const el = document.createElement("div");
    el.className = "vfx-float-num" + (variant ? " " + variant : "");
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    el.textContent = text;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 960);
  }

  function spawnBolt(x1, y1, x2, y2, variant = "", onArrive = null) {
    const layer = $("vfx-layer");
    if (!layer) return;
    const el = document.createElement("div");
    el.className = "vfx-bolt" + (variant ? " " + variant : "");
    el.style.left = `${x1}px`;
    el.style.top = `${y1}px`;
    layer.appendChild(el);
    requestAnimationFrame(() => {
      el.style.transform = `translate(${x2 - x1}px, ${y2 - y1}px) scale(1.25)`;
    });
    setTimeout(() => {
      el.style.opacity = "0";
      if (onArrive) onArrive();
      setTimeout(() => el.remove(), 160);
    }, 330);
  }

  function spawnBanner(sub, main, variant = "") {
    const layer = $("vfx-layer");
    if (!layer) return;
    layer.querySelectorAll(".vfx-banner").forEach((b) => b.remove());
    const el = document.createElement("div");
    el.className = "vfx-banner" + (variant ? " " + variant : "");
    el.innerHTML = `<span class="vfx-banner-sub">${escapeHtml(sub)}</span><span class="vfx-banner-main">${escapeHtml(main)}</span>`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 1200);
  }

  // ================================================================
  // OFFICIAL ASSET LAYERS: craft battlefield, VS intro, turn & evolve cut-ins
  // ================================================================
  let stageCraftKey = "";
  function applyStageCraft(bottomCraft, topCraft) {
    const key = `${bottomCraft}|${topCraft}`;
    if (key === stageCraftKey) return;
    stageCraftKey = key;
    const bot = $("sbg-bottom");
    const top = $("sbg-top");
    if (bot) bot.style.backgroundImage = `url('${OF.bg(bottomCraft)}')`;
    if (top) top.style.backgroundImage = `url('${OF.bg(topCraft)}')`;
    const st = $("stage");
    st.style.setProperty("--my-craft", OF.color(bottomCraft));
    st.style.setProperty("--my-glow", OF.glow(bottomCraft));
    st.style.setProperty("--opp-craft", OF.color(topCraft));
    st.style.setProperty("--opp-glow", OF.glow(topCraft));
  }

  function leaderSubtitle(p) {
    return String(p.name || "").replace(/^P\d\s*(?:先手|后手|1st|2nd|先攻|後攻)\s*·\s*/, "");
  }

  function vsIntroKey() {
    return `byd_vs_${roomId}`;
  }

  function maybePlayVsIntro(bPid) {
    if (!state || state.phase !== "MULLIGAN") return;
    try {
      if (sessionStorage.getItem(vsIntroKey()) === "1") return;
      sessionStorage.setItem(vsIntroKey(), "1");
    } catch {}
    spawnVsIntro(state.players[bPid], state.players[1 - bPid]);
  }

  function spawnVsIntro(me, opp) {
    const box = $("vs-intro");
    if (!box || !me || !opp) return;
    const pvp = isPvpMode();
    const seatLbl = (p) => {
      if (pvp) return p.player_id === mySeat() ? t("vsYou") : t("vsOpponent");
      return p.player_id === 0 ? t("vsFirst") : t("vsSecond");
    };
    const half = (p, side) => `
      <div class="vs-half vs-${side}" style="--c:${OF.color(p.craft)};--g:${OF.glow(p.craft)}">
        <div class="vs-bg" style="background-image:url('${OF.bg(p.craft)}')"></div>
        <div class="vs-tint"></div>
        <img class="vs-bust" src="${leaderFaceUrl(p)}" onerror="this.onerror=null;this.src='${OF.bust(p.craft)}'" alt="" />
        <div class="vs-plate">
          <img class="vs-ico" src="${classIconUrl(p.craft)}" alt="" />
          <div class="vs-plate-txt">
            <span class="vs-seat">${escapeHtml(seatLbl(p))}</span>
            <strong>${escapeHtml(leaderSkinDisplayName(p))}</strong>
            <em>${escapeHtml(leaderSubtitle(p))}</em>
          </div>
        </div>
      </div>`;
    box.innerHTML = `
      ${half(me, "left")}
      ${half(opp, "right")}
      <div class="vs-seam"></div>
      <div class="vs-flash"></div>
      <div class="vs-mark"><span class="vs-v">V</span><span class="vs-s">S</span></div>
      <img class="vs-wordmark" src="${OF.brand("wordmark")}" alt="" />
      <button type="button" class="vs-skip">SKIP ›</button>
    `;
    box.classList.remove("hidden", "out");
    void box.offsetWidth;
    box.classList.add("play");
    const close = () => {
      if (!box.classList.contains("play")) return;
      box.classList.add("out");
      setTimeout(() => { box.classList.add("hidden"); box.classList.remove("play", "out"); box.innerHTML = ""; }, 520);
    };
    box.querySelector(".vs-skip").addEventListener("click", close);
    setTimeout(() => triggerStageShake(), 620);
    setTimeout(close, 3300);
  }

  function spawnTurnBanner(pid, turnNo, label) {
    const layer = $("vfx-layer");
    if (!layer || !state) return;
    const p = state.players[pid];
    if (!p) return;
    layer.querySelectorAll(".vfx-banner, .vfx-turn").forEach((b) => b.remove());
    const mine = pid === bottomPlayerId();
    const el = document.createElement("div");
    el.className = "vfx-turn" + (mine ? " mine" : " opp");
    el.style.setProperty("--c", OF.color(p.craft));
    el.style.setProperty("--g", OF.glow(p.craft));
    el.innerHTML = `
      <div class="vt-band"></div>
      <div class="vt-streak vt-streak-a"></div>
      <div class="vt-streak vt-streak-b"></div>
      <div class="vt-core">
        <div class="vt-face" style="background-image:url('${leaderFaceUrl(p)}')"><img src="${classIconUrl(p.craft)}" alt="" /></div>
        <div class="vt-text">
          <span class="vt-sub">TURN ${turnNo}</span>
          <span class="vt-main">${escapeHtml(label)}</span>
        </div>
      </div>`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 1650);
  }

  function spawnEvolveCutin(u, sevo) {
    const layer = $("vfx-layer");
    if (!layer || !u) return;
    layer.querySelectorAll(".vfx-cutin").forEach((b) => b.remove());
    const el = document.createElement("div");
    el.className = "vfx-cutin " + (sevo ? "sevo" : "evo");
    el.innerHTML = `
      <div class="vc-strip"><img src="${cardArtUrl(u.base_id, true)}" onerror="this.onerror=null;this.src='${cardImgUrl(u.base_id, true)}'" alt="" /></div>
      <div class="vc-shine"></div>
      <div class="vc-text">
        <span class="vc-sub">${sevo ? "SUPER EVOLVE" : "EVOLVE"}</span>
        <span class="vc-main">${escapeHtml(u.name || "")}</span>
        <span class="vc-tag">${escapeHtml(sevo ? t("bannerSuperEvolve") : t("bannerEvolve"))}</span>
      </div>`;
    layer.appendChild(el);
    setTimeout(() => el.remove(), 1500);
  }

  function spawnCardPlaySlam(ev, curRects, prevRects) {
    const layer = $("vfx-layer");
    if (!layer || !ev || !ev.base_id) return;

    const isBottom = ev.player === bottomPlayerId();
    const isOpp = !isBottom;
    const isSpell = ev.card_type === "SPELL" || ev.play_mode === "ACCELERATE";
    const isEnh = ev.play_mode === "ENHANCE";

    const modeTag =
      ev.play_mode === "ENHANCE" ? t("revEnhance") :
      ev.play_mode === "ACCELERATE" ? t("revAccel") :
      ev.play_mode === "CRYSTALLIZE" ? t("revCryst") :
      isSpell ? t("revSpell") : "";
    const whoTag = isOpp ? t("revOppPlay") : t("revSelfPlay");
    const fullTag = modeTag ? `${whoTag} · ${modeTag}` : whoTag;

    // Origin near player's hand
    const startX = isOpp ? window.innerWidth * 0.28 : window.innerWidth * 0.50;
    const startY = isOpp ? 64 : window.innerHeight - 85;
    // Clear showcase position (centered on narrow portrait phones, left-of-center on landscape/desktop!)
    const isNarrowPortrait = window.innerWidth < 600;
    const isCompactLand = !isNarrowPortrait && window.innerHeight <= 540;
    const showX = isNarrowPortrait
      ? window.innerWidth * 0.50
      : isCompactLand
      ? Math.max(120, window.innerWidth * 0.22)
      : Math.max(185, window.innerWidth * 0.24);
    const showY = isCompactLand
      ? (isOpp ? window.innerHeight * 0.30 : window.innerHeight * 0.54)
      : (isOpp ? window.innerHeight * 0.34 : window.innerHeight * 0.58);

    const el = document.createElement("div");
    el.className = "vfx-play-reveal" + (isOpp ? " opp" : "") + (isSpell ? " spell" : "") + (isEnh ? " enhance" : "");
    el.innerHTML = `
      <div class="vfx-reveal-tag">${escapeHtml(fullTag)}</div>
      <img class="vfx-reveal-img" src="${cardImgUrl(ev.base_id, false)}" alt="${escapeHtml(ev.card_name || "")}" />
      <div class="vfx-reveal-name">${escapeHtml(ev.card_name || "")}</div>
    `;
    el.style.opacity = "0";
    el.style.transform = `translate(${startX}px, ${startY}px) scale(0.42)`;
    layer.appendChild(el);

    // Stage 1: Pop out from hand to showcase spot so player clearly sees what was played!
    requestAnimationFrame(() => {
      el.style.transition = "transform 0.26s cubic-bezier(0.18, 1.25, 0.32, 1), opacity 0.18s ease";
      el.style.opacity = "1";
      el.style.transform = `translate(${showX}px, ${showY}px) scale(${isOpp ? 1.04 : 0.92})`;
    });

    const boardPos = ev.instance_id != null ? curRects.get("u_" + ev.instance_id) : null;
    const holdMs = isOpp ? (isSpell ? 920 : 720) : (isSpell ? 460 : 260);
    // Keep the newly summoned board token invisible until the revealed card physically slams onto its slot!
    const preUnitEl = (boardPos && !isSpell) ? document.querySelector(`.unit-token[data-iid="${ev.instance_id}"]`) : null;
    if (preUnitEl) {
      preUnitEl.style.opacity = "0";
      preUnitEl.style.transition = "opacity 0.08s ease";
      registerVfxCleanup(() => { preUnitEl.style.opacity = ""; });
    }

    // Stage 2: Slam onto the board slot (followers/amulets) OR fire spell energy bolt!
    setTimeout(() => {
      if (boardPos && !isSpell) {
        el.style.transition = "transform 0.25s cubic-bezier(0.55, 0.04, 0.72, 0.98), opacity 0.22s ease";
        el.style.transform = `translate(${boardPos.x}px, ${boardPos.y}px) scale(0.48)`;
        el.style.opacity = "0.25";
        setTimeout(() => {
          el.remove();
          const unitEl = document.querySelector(`.unit-token[data-iid="${ev.instance_id}"]`) || preUnitEl;
          if (unitEl) {
            unitEl.style.opacity = "";
            unitEl.classList.remove("vfx-slam-land");
            void unitEl.offsetWidth;
            unitEl.classList.add("vfx-slam-land");
          }
          spawnFlare(boardPos.x, boardPos.y);
          spawnRing(boardPos.x, boardPos.y);
          spawnSparks(boardPos.x, boardPos.y, 12, "", 76);
        }, 240);
      } else {
        // Spell / Accelerate / immediately-merged card -> arcane burst + bolt to target!
        spawnRing(showX, showY, isEnh ? "" : "cyan");
        spawnSparks(showX, showY, 10, isEnh ? "" : "cyan", 66);
        const dstPos = ev.target_id === -1
          ? curRects.get("l_" + (1 - ev.player))
          : (ev.target_id != null ? (curRects.get("u_" + ev.target_id) || prevRects.get("u_" + ev.target_id)) : { x: window.innerWidth * 0.5, y: isOpp ? window.innerHeight * 0.58 : window.innerHeight * 0.36 });
        if (dstPos) {
          spawnBolt(showX, showY, dstPos.x, dstPos.y, "", () => {
            spawnRing(dstPos.x, dstPos.y, "cyan");
            spawnSparks(dstPos.x, dstPos.y, 12, "cyan", 78);
          });
        }
        el.style.transition = "transform 0.24s ease, opacity 0.24s ease";
        el.style.transform = `translate(${showX}px, ${showY - 18}px) scale(1.14)`;
        el.style.opacity = "0";
        setTimeout(() => el.remove(), 260);
      }
    }, holdMs);
    return holdMs + 240;
  }

  function normKeywords(card) {
    const raw = Array.isArray(card?.keywords) ? card.keywords : [];
    const rawCn = Array.isArray(card?.keywords_cn) ? card.keywords_cn : [];
    const hasStorm = raw.includes("STORM") || rawCn.some((k) => k === "疾驰" || k === "Storm" || k === "疾走");
    if (!hasStorm) {
      return { kwSet: new Set(raw), kwLabels: rawCn.slice() };
    }
    const rushLabels = new Set(["RUSH", "突进", "Rush", "突進"]);
    return {
      kwSet: new Set(raw.filter((k) => k !== "RUSH")),
      kwLabels: rawCn.filter((k) => !rushLabels.has(k)),
    };
  }

  function hideTargetArrow() {
    $("vfx-arrow-path")?.classList.add("hidden");
    $("vfx-arrow-head")?.classList.add("hidden");
    $("vfx-arrow-ring")?.classList.add("hidden");
  }

  function drawArrow(x1, y1, x2, y2) {
    const dx = x2 - x1;
    const dy = y2 - y1;
    const dist = Math.hypot(dx, dy);
    if (dist < 24) { hideTargetArrow(); return; }
    // Graceful upward-arched quadratic Bezier curve
    const cx = (x1 + x2) / 2;
    const cy = Math.min(y1, y2) - Math.min(110, dist * 0.22);

    const path = $("vfx-arrow-path");
    const head = $("vfx-arrow-head");
    const ring = $("vfx-arrow-ring");
    if (!path || !head || !ring) return;

    path.setAttribute("d", `M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`);
    path.classList.remove("hidden");

    // Tangent angle at end of quadratic Bezier: vector from (cx, cy) -> (x2, y2)
    const ang = Math.atan2(y2 - cy, x2 - cx);
    const hl = 18;
    const hw = 10;
    const p1x = x2 + Math.cos(ang) * 4;
    const p1y = y2 + Math.sin(ang) * 4;
    const p2x = x2 - Math.cos(ang) * hl + Math.cos(ang + Math.PI / 2) * hw;
    const p2y = y2 - Math.sin(ang) * hl + Math.sin(ang + Math.PI / 2) * hw;
    const p3x = x2 - Math.cos(ang) * hl + Math.cos(ang - Math.PI / 2) * hw;
    const p3y = y2 - Math.sin(ang) * hl + Math.sin(ang - Math.PI / 2) * hw;
    head.setAttribute("points", `${p1x},${p1y} ${p2x},${p2y} ${p3x},${p3y}`);
    head.classList.remove("hidden");

    ring.setAttribute("cx", String(x2));
    ring.setAttribute("cy", String(y2));
    ring.classList.remove("hidden");
  }

  function updateTargetArrow(clientX, clientY) {
    if (!pending) { hideTargetArrow(); return; }
    let srcEl = null;
    if (pending.sourceId != null) {
      srcEl = document.querySelector(`.unit-token[data-iid="${pending.sourceId}"]`);
    } else if (pending.handIndex != null) {
      srcEl = document.querySelector(`.sv-hand-card[data-hidx="${pending.handIndex}"][data-owner="${pending.player}"]`);
    }
    if (!srcEl) { hideTargetArrow(); return; }
    const r = srcEl.getBoundingClientRect();
    drawArrow(r.left + r.width / 2, r.top + r.height / 2, clientX, clientY);
  }

  function resolveDropHit(x, y, selfPid) {
    let unitId = null;
    let leaderPid = null;
    const els = document.elementsFromPoint ? document.elementsFromPoint(x, y) : [];
    for (const node of els) {
      if (unitId === null) {
        const uEl = node.closest?.(".unit-token[data-iid]");
        if (uEl) unitId = Number(uEl.dataset.iid);
      }
      if (leaderPid === null) {
        const lEl = node.closest?.("[data-leader]");
        if (lEl) {
          const lp = Number(lEl.dataset.leader);
          if (selfPid == null || lp !== selfPid) leaderPid = lp;
        }
      }
      if (unitId !== null && leaderPid !== null) break;
    }
    return { unitId, leaderPid };
  }

  function isHandDropInPlayZone(x, y, pid, singleBoardTargets, srcEl) {
    const srcFan = srcEl?.closest?.(".hand-fan");
    const handRect = (srcFan || $("bottom-hand"))?.getBoundingClientRect();
    if (handRect && x >= handRect.left && x <= handRect.right) {
      if (srcFan && srcFan.id === "top-hand") {
        if (y <= handRect.bottom - 8) return false;
      } else if (y >= handRect.top + 8) {
        return false;
      }
    }
    if (singleBoardTargets && singleBoardTargets.size > 0) {
      const hit = resolveDropHit(x, y, pid);
      const tId = hit.unitId !== null ? hit.unitId : (hit.leaderPid !== null ? -1 : null);
      if (tId !== null && singleBoardTargets.has(tId)) return true;
    }
    const boards = document.querySelector(".arena-boards");
    if (!boards) return false;
    const br = boards.getBoundingClientRect();
    return x >= br.left - 24 && x <= br.right + 24 && y >= br.top - 40 && y <= br.bottom + 24;
  }

  function clearDragEffects() {
    if (dragState && dragState.ghostEl) {
      dragState.ghostEl.remove();
      dragState.ghostEl = null;
    }
    $("stage")?.classList.remove("drag-playing", "drop-hover");
    document.querySelectorAll(".sv-hand-card.is-dragging").forEach((n) => n.classList.remove("is-dragging"));
    if (dragState && Array.isArray(dragState.markedEls)) {
      for (const item of dragState.markedEls) {
        item.el.classList.remove(...item.classes);
      }
      dragState.markedEls = [];
    }
    hideTargetArrow();
  }

  function cleanupDrag(wasStarted, keepPrompt = false) {
    const prevMode = dragState?.mode;
    clearDragEffects();
    dragState = null;
    if (wasStarted && !keepPrompt && prevMode === "hand" && !pending) {
      setPrompt("");
    }
    if (wasStarted) {
      dragJustEnded = true;
      setTimeout(() => { dragJustEnded = false; }, 90);
    }
  }

  function _markDragEl(el, ...classes) {
    if (!el || !dragState) return;
    const added = [];
    for (const c of classes) {
      if (!el.classList.contains(c)) {
        el.classList.add(c);
        added.push(c);
      }
    }
    if (added.length) {
      if (!dragState.markedEls) dragState.markedEls = [];
      dragState.markedEls.push({ el, classes: added });
    }
  }

  function _activateDrag(ev) {
    if (!dragState || dragState.started) return;
    dragState.started = true;
    hideTooltip();

    if (dragState.mode === "hand") {
      const ghost = document.createElement("div");
      ghost.className = "drag-ghost";
      ghost.innerHTML = `<img src="${cardImgUrl(dragState.card.base_id, false)}" alt="" />`;
      ghost.style.left = `${ev.clientX}px`;
      ghost.style.top = `${ev.clientY}px`;
      document.body.appendChild(ghost);
      dragState.ghostEl = ghost;
      dragState.srcEl?.classList.add("is-dragging");
      $("stage")?.classList.add("drag-playing");
      if (!$("prompt-banner")?.textContent) setPrompt(t("dragPlayPrompt"));

      if (dragState.singleTargets && dragState.singleTargets.size > 0) {
        document.querySelectorAll(".unit-token[data-iid]").forEach((uEl) => {
          if (dragState.singleTargets.has(Number(uEl.dataset.iid))) _markDragEl(uEl, "targetable");
        });
        if (dragState.singleTargets.has(-1)) {
          document.querySelectorAll(".leader-portrait[data-leader]").forEach((lEl) => {
            if (Number(lEl.dataset.leader) !== dragState.pid) _markDragEl(lEl, "targetable");
          });
        }
      }
    } else if (dragState.mode === "attack") {
      _markDragEl(dragState.srcEl, "selected");
      document.querySelectorAll(".unit-token[data-iid]").forEach((uEl) => {
        if (dragState.validTargets.has(Number(uEl.dataset.iid))) _markDragEl(uEl, "targetable");
      });
      if (dragState.validTargets.has(-1)) {
        document.querySelectorAll(".leader-portrait[data-leader]").forEach((lEl) => {
          if (Number(lEl.dataset.leader) !== dragState.pid) _markDragEl(lEl, "targetable");
        });
      }
    } else if (dragState.mode === "evo") {
      const orb = document.createElement("div");
      orb.className = `drag-orb-ghost ${dragState.evoType === "SUPER_EVOLVE" ? "sep" : "ep"}`;
      orb.style.left = `${ev.clientX}px`;
      orb.style.top = `${ev.clientY}px`;
      document.body.appendChild(orb);
      dragState.ghostEl = orb;
      _markDragEl(dragState.srcEl, "active-evo");
      const pickCls = dragState.evoType === "SUPER_EVOLVE" ? "pick-sevo-target" : "pick-evo-target";
      document.querySelectorAll(".unit-token[data-iid]").forEach((uEl) => {
        if (dragState.validTargets.has(Number(uEl.dataset.iid))) _markDragEl(uEl, "targetable", pickCls);
      });
    }
  }

  window.addEventListener("pointermove", (ev) => {
    if (dragState && ev.pointerId === dragState.pointerId) {
      const dx = ev.clientX - dragState.startX;
      const dy = ev.clientY - dragState.startY;
      if (!dragState.started) {
        if (Math.hypot(dx, dy) < 8) return;
        if (dragState.mode === "hand" && dragState.pointerType === "touch" && Math.abs(dx) > Math.abs(dy) * 1.1 && dy > -12) {
          cleanupDrag(false);
          return;
        }
        _activateDrag(ev);
      }
      if (dragState.mode === "hand") {
        if (dragState.ghostEl) {
          dragState.ghostEl.style.left = `${ev.clientX}px`;
          dragState.ghostEl.style.top = `${ev.clientY}px`;
        }
        const inZone = isHandDropInPlayZone(ev.clientX, ev.clientY, dragState.pid, dragState.singleTargets, dragState.srcEl);
        $("stage")?.classList.toggle("drop-hover", inZone);
      } else if (dragState.mode === "attack") {
        const uEl = document.querySelector(`.unit-token[data-iid="${dragState.sourceId}"]`) || dragState.srcEl;
        const r = uEl?.getBoundingClientRect();
        const x1 = r ? (r.left + r.width / 2) : dragState.startCx;
        const y1 = r ? (r.top + r.height / 2) : dragState.startCy;
        drawArrow(x1, y1, ev.clientX, ev.clientY);
      } else if (dragState.mode === "evo") {
        if (dragState.ghostEl) {
          dragState.ghostEl.style.left = `${ev.clientX}px`;
          dragState.ghostEl.style.top = `${ev.clientY}px`;
        }
        drawArrow(dragState.startCx, dragState.startCy, ev.clientX, ev.clientY);
      }
      return;
    }
    if (pending) updateTargetArrow(ev.clientX, ev.clientY);
  });

  window.addEventListener("pointerup", (ev) => {
    if (!dragState || ev.pointerId !== dragState.pointerId) return;
    if (!dragState.started) {
      cleanupDrag(false);
      return;
    }
    const snap = dragState;
    const hit = resolveDropHit(ev.clientX, ev.clientY, snap.pid);

    if (snap.mode === "hand") {
      const inZone = isHandDropInPlayZone(ev.clientX, ev.clientY, snap.pid, snap.singleTargets, snap.srcEl);
      cleanupDrag(true);
      if (!inZone) return;
      const hasModes = Boolean(snap.card.modes && snap.card.modes.length > 0);
      if (!hasModes && snap.singleTargets.size > 0) {
        const hitTarget = hit.unitId !== null ? hit.unitId : (hit.leaderPid !== null ? -1 : null);
        if (hitTarget !== null && snap.singleTargets.has(hitTarget)) {
          const matched = snap.playActs.find((a) => a.target_id === hitTarget);
          if (matched) {
            sendAction(matched);
            return;
          }
        }
      }
      handleHandCardClick(snap.pid, snap.idx, snap.card, snap.playActs);
    } else if (snap.mode === "attack") {
      cleanupDrag(true, true);
      const tId = hit.unitId !== null ? hit.unitId : (hit.leaderPid !== null ? -1 : null);
      if (tId !== null && snap.validTargets.has(tId)) {
        sendAction({ action_type: "ATTACK", player: snap.pid, source_id: snap.sourceId, target_id: tId });
      }
    } else if (snap.mode === "evo") {
      cleanupDrag(true, true);
      if (hit.unitId !== null && snap.validTargets.has(hit.unitId)) {
        const ownerP = state?.players?.[snap.pid];
        const unit = ownerP && (ownerP.board || []).find((x) => x.instance_id === hit.unitId);
        const matched = snap.evoActs.filter((a) => a.source_id === hit.unitId);
        if (unit && matched.length) {
          handleEvolveClick(snap.pid, unit, snap.evoType, matched);
        }
      }
    }
  });

  window.addEventListener("pointercancel", (ev) => {
    if (dragState && ev.pointerId === dragState.pointerId) {
      cleanupDrag(dragState.started);
    }
  });
  window.addEventListener("blur", () => {
    if (dragState) cleanupDrag(dragState.started);
  });

  function playTransitionVfx(prev, next, action, prevRects, prevDomSnaps = new Map()) {
    if (!prev || !next) return;
    const layer = $("vfx-layer");
    const curRects = captureSceneRects();
    const prevUnits = new Map();
    const nextUnits = new Map();
    for (const p of prev.players || []) for (const u of p.board || []) prevUnits.set(u.instance_id, { u, pid: p.player_id });
    for (const p of next.players || []) for (const u of p.board || []) nextUnits.set(u.instance_id, { u, pid: p.player_id });

    // Extract newly occurred structured events (works identically for BOTH local & remote PvP opponent moves!)
    const allEvs = next.events || [];
    const newEvents = allEvs.filter((e) => e.id > lastSeenEventId);
    if (allEvs.length) {
      lastSeenEventId = Math.max(lastSeenEventId, allEvs[allEvs.length - 1].id);
    }
    const playEvs = newEvents.filter((e) => e.type === "PLAY_CARD");
    const atkEvs = newEvents.filter((e) => e.type === "ATTACK");
    const effTgtEvs = newEvents.filter((e) => e.type === "EFFECT_TARGET");
    const engEvs = newEvents.filter((e) => e.type === "ENGAGE");
    const fuseEvs = newEvents.filter((e) => e.type === "FUSE");
    const playedBoardIds = new Set(playEvs.map((e) => e.instance_id).filter((x) => x != null));
    let maxDurationMs = 0;
    const bumpDur = (ms) => { if (ms > maxDurationMs) maxDurationMs = ms; };

    // 1. Turn transition banner sweep
    let turnBannerShown = false;
    if (
      (prev.phase === "MULLIGAN" && next.phase === "MAIN") ||
      (prev.phase === "MAIN" && next.phase === "MAIN" && prev.active_player !== next.active_player)
    ) {
      const ap = next.active_player;
      const tn = next.players[ap]?.turn_count || 1;
      const label = isPvpMode()
        ? (ap === mySeat() ? t("bannerYourTurn") : t("bannerOppTurn"))
        : (ap === 0 ? t("bannerP1Turn") : t("bannerP2Turn"));
      spawnTurnBanner(ap, tn, label);
      turnBannerShown = true;
      bumpDur(1400);
    }

    // 2. Shadowverse-style Card Play Reveal & Slam-to-Board (staggered cleanly if multiple arrived in one poll)
    const playDelay = turnBannerShown && playEvs.length ? 1150 : 0;
    if (playDelay) {
      for (const ev of playEvs) {
        const isSpellEv = ev.card_type === "SPELL" || ev.play_mode === "ACCELERATE";
        const tok = ev.instance_id != null && !isSpellEv ? document.querySelector(`.unit-token[data-iid="${ev.instance_id}"]`) : null;
        if (tok) {
          tok.style.opacity = "0";
          registerVfxCleanup(() => { tok.style.opacity = ""; });
        }
      }
    }
    let lastPlayLandMs = playDelay;
    playEvs.forEach((ev, idx) => {
      const startAt = playDelay + idx * 440;
      const isOppEv = ev.player !== bottomPlayerId();
      const isSpellEv = ev.card_type === "SPELL" || ev.play_mode === "ACCELERATE";
      const holdEst = isOppEv ? (isSpellEv ? 920 : 720) : (isSpellEv ? 460 : 260);
      lastPlayLandMs = Math.max(lastPlayLandMs, startAt + holdEst + 240);
      bumpDur(startAt + holdEst + 360);
      setTimeout(() => spawnCardPlaySlam(ev, captureSceneRects(), prevRects), startAt);
    });

    // 2b. Token / Fanfare bonus summons (sequenced AFTER parent played card slams onto board!)
    const bonusSummonIds = [];
    for (const [iid] of nextUnits.entries()) {
      if (!prevUnits.has(iid) && !playedBoardIds.has(iid)) bonusSummonIds.push(iid);
    }
    bonusSummonIds.forEach((iid, tokIdx) => {
      const el = document.querySelector(`.unit-token[data-iid="${iid}"]`);
      const waitMs = playEvs.length ? (lastPlayLandMs + 90 + tokIdx * 110) : 0;
      if (waitMs > 0 && el) {
        el.style.opacity = "0";
        registerVfxCleanup(() => { el.style.opacity = ""; });
      }
      bumpDur(waitMs + 560);
      setTimeout(() => {
        const pos = captureSceneRects().get("u_" + iid) || curRects.get("u_" + iid);
        if (el) {
          el.style.opacity = "";
          el.classList.add("vfx-just-summoned");
        }
        if (pos) {
          spawnFlare(pos.x, pos.y);
          spawnRing(pos.x, pos.y);
          spawnSparks(pos.x, pos.y, 10, "", 68);
        }
      }, waitMs);
    });

    // 3. Engage, Artifact Fusion & Choose-resolved Effect Target Bolts
    for (const ev of engEvs) {
      const pos = curRects.get("u_" + ev.source_id) || prevRects.get("u_" + ev.source_id);
      if (pos) {
        spawnFlare(pos.x, pos.y);
        spawnRing(pos.x, pos.y);
        spawnSparks(pos.x, pos.y, 12, "", 72);
        bumpDur(680);
      }
      if (ev.player !== bottomPlayerId() && ev.base_id) {
        spawnCardPlaySlam({ ...ev, card_type: "SPELL", play_mode: "NORMAL" }, curRects, prevRects);
        bumpDur(1200);
      }
    }
    for (const ev of fuseEvs) {
      const isOpp = ev.player !== bottomPlayerId();
      const cx = window.innerWidth * 0.5;
      const cy = isOpp ? 110 : window.innerHeight * 0.80;
      spawnRing(cx, cy, "sevo");
      spawnSparks(cx, cy, 14, "sevo", 86);
      bumpDur(680);
    }
    const effectTargetedIds = new Set();
    for (const ev of effTgtEvs) {
      const isOpp = ev.player !== bottomPlayerId();
      const srcPos = (ev.source_id != null && (curRects.get("u_" + ev.source_id) || prevRects.get("u_" + ev.source_id)))
        || { x: window.innerWidth * 0.5, y: isOpp ? 110 : window.innerHeight - 130 };
      const dstPos = ev.target_leader != null
        ? curRects.get("l_" + ev.target_leader)
        : (ev.target_id != null && ev.target_id !== -1 ? (curRects.get("u_" + ev.target_id) || prevRects.get("u_" + ev.target_id)) : null);
      if (ev.target_id != null && ev.target_id !== -1) effectTargetedIds.add(ev.target_id);
      if (srcPos && dstPos) {
        spawnRing(srcPos.x, srcPos.y, "cyan");
        spawnBolt(srcPos.x, srcPos.y, dstPos.x, dstPos.y, "", () => {
          spawnRing(dstPos.x, dstPos.y, "cyan");
          spawnSparks(dstPos.x, dstPos.y, 12, "cyan", 76);
        });
        bumpDur(620);
      }
    }

    // 4. Evolve & Super-Evolve dramatic cut-in + pillar + floating +2/+2 or +3/+3 badges!
    let evoShown = false;
    for (const [iid, { u }] of nextUnits.entries()) {
      const old = prevUnits.get(iid)?.u;
      if (!old) continue;
      const pos = curRects.get("u_" + iid);
      if (!old.super_evolved && u.super_evolved) {
        spawnEvolveCutin(u, true);
        evoShown = true;
        bumpDur(1450);
        if (pos) {
          spawnFlare(pos.x, pos.y, "sevo");
          spawnRing(pos.x, pos.y, "sevo");
          setTimeout(() => spawnRing(pos.x, pos.y, "cyan"), 120);
          spawnSparks(pos.x, pos.y, 18, "sevo", 105);
          spawnFloatText(pos.x - 28, pos.y - 26, "+3", "buff-sevo");
          spawnFloatText(pos.x + 28, pos.y - 26, "+3", "buff-sevo");
        }
      } else if (!old.evolved && u.evolved) {
        spawnEvolveCutin(u, false);
        evoShown = true;
        bumpDur(1450);
        if (pos) {
          spawnFlare(pos.x, pos.y);
          spawnRing(pos.x, pos.y);
          spawnSparks(pos.x, pos.y, 14, "", 90);
          spawnFloatText(pos.x - 26, pos.y - 24, "+2", "buff-evo");
          spawnFloatText(pos.x + 26, pos.y - 24, "+2", "buff-evo");
        }
      }
    }

    // 5. Choreographed Vector Attack Lunge, Clash Damage & Death Shatter (works even when attacker/defender died!)
    const blowbackLeaders = new Set();
    const handledDeadIds = new Set();
    const handledDamagedIds = new Set();
    const handledBarrierIds = new Set();
    const atkSources = atkEvs.length ? atkEvs : (action && action.action_type === "ATTACK" ? [action] : []);
    const baseAtkOffset = evoShown ? 760 : (playEvs.length ? Math.max(0, lastPlayLandMs + 80) : 0);

    atkSources.forEach((aev, atkIdx) => {
      const atkDelay = baseAtkOffset + atkIdx * 620;
      const atkSnap = prevDomSnaps.get(aev.source_id);
      const defSnap = aev.target_id !== -1 ? prevDomSnaps.get(aev.target_id) : null;
      const srcPos = prevRects.get("u_" + aev.source_id) || curRects.get("u_" + aev.source_id);
      const dstPos = aev.target_id === -1
        ? (curRects.get("l_" + (1 - aev.player)) || prevRects.get("l_" + (1 - aev.player)))
        : (prevRects.get("u_" + aev.target_id) || curRects.get("u_" + aev.target_id));

      const atkUnitBefore = prevUnits.get(aev.source_id)?.u;
      const defUnitBefore = aev.target_id !== -1 ? prevUnits.get(aev.target_id)?.u : null;
      const atkSurvived = nextUnits.has(aev.source_id);
      const defSurvived = aev.target_id !== -1 && nextUnits.has(aev.target_id);
      const oppPid = 1 - aev.player;
      const leaderDmg = typeof aev.leader_damage === "number"
        ? aev.leader_damage
        : Math.max(0, (prev.players[oppPid]?.life || 0) - (next.players[oppPid]?.life || 0));

      if (aev.target_id !== -1) {
        handledDamagedIds.add(aev.target_id);
        handledBarrierIds.add(aev.target_id);
      }
      handledDamagedIds.add(aev.source_id);
      handledBarrierIds.add(aev.source_id);

      // Keep dead defender visibly on board until attacker impacts it!
      let defGhost = null;
      if (aev.target_id !== -1 && !defSurvived && layer) {
        handledDeadIds.add(aev.target_id);
        defGhost = createUnitGhost(defSnap, defUnitBefore || (aev.target_base_id ? {
          base_id: aev.target_base_id,
          atk: aev.target_atk,
          life: aev.target_life_before,
        } : null));
        if (defGhost) {
          defGhost.classList.add("is-target-waiting");
          layer.appendChild(defGhost);
          registerVfxCleanup(() => defGhost.remove());
        }
      }

      // If defender survived, freeze its displayed DEF at pre-hit life until impact
      const liveDefEl = defSurvived ? document.querySelector(`.unit-token[data-iid="${aev.target_id}"]`) : null;
      const liveDefNumEl = liveDefEl ? liveDefEl.querySelector(".token-def") : null;
      const newDefU = defSurvived ? nextUnits.get(aev.target_id)?.u : null;
      if (liveDefNumEl && defUnitBefore && newDefU && newDefU.life !== defUnitBefore.life) {
        liveDefNumEl.textContent = String(defUnitBefore.life);
        registerVfxCleanup(() => { liveDefNumEl.textContent = String(newDefU.life); });
      }

      // Build attacker ghost (even if attacker died in combat!)
      const atkGhost = layer ? createUnitGhost(atkSnap, atkUnitBefore || (aev.source_base_id ? {
        base_id: aev.source_base_id,
        atk: aev.source_atk,
        life: aev.source_life_before,
        evolved: aev.source_evolved,
        super_evolved: aev.source_super_evolved,
      } : null)) : null;

      const liveAtkEl = atkSurvived ? document.querySelector(`.unit-token[data-iid="${aev.source_id}"]`) : null;
      if (!atkSurvived) handledDeadIds.add(aev.source_id);
      if (atkGhost) {
        if (!atkSurvived) {
          layer.appendChild(atkGhost);
          registerVfxCleanup(() => atkGhost.remove());
        }
      }

      const sx = atkSnap ? atkSnap.x : (srcPos ? srcPos.x : window.innerWidth * 0.5);
      const sy = atkSnap ? atkSnap.y : (srcPos ? srcPos.y : (aev.player === bottomPlayerId() ? window.innerHeight * 0.62 : window.innerHeight * 0.34));
      const tx = dstPos ? dstPos.x : window.innerWidth * 0.5;
      const ty = dstPos ? dstPos.y : (aev.player === bottomPlayerId() ? window.innerHeight * 0.25 : window.innerHeight * 0.75);
      const dx = tx - sx;
      const dy = ty - sy;

      bumpDur(atkDelay + 760);

      // Phase A: Wind-up (0..120ms)
      setTimeout(() => {
        if (liveAtkEl) {
          liveAtkEl.style.visibility = "hidden";
          registerVfxCleanup(() => { liveAtkEl.style.visibility = ""; });
        }
        if (atkGhost) {
          if (!atkGhost.parentElement && layer) {
            layer.appendChild(atkGhost);
            registerVfxCleanup(() => atkGhost.remove());
          }
          atkGhost.classList.add("is-attacker");
          atkGhost.style.transition = "transform 0.12s cubic-bezier(0.25, 0.8, 0.25, 1)";
          atkGhost.style.transform = `translate(${(-dx * 0.14).toFixed(1)}px, ${(-dy * 0.14).toFixed(1)}px) scale(1.12)`;
        }
      }, atkDelay);

      // Phase B: Vector Charge (120..280ms)
      setTimeout(() => {
        spawnAttackStreak(sx, sy, tx, ty);
        if (atkGhost) {
          atkGhost.style.transition = "transform 0.16s cubic-bezier(0.55, 0.05, 0.85, 0.3)";
          atkGhost.style.transform = `translate(${(dx * 0.78).toFixed(1)}px, ${(dy * 0.78).toFixed(1)}px) scale(1.16)`;
        }
      }, atkDelay + 120);

      // Phase C: Impact, Floating Damage & Death Shatter (280ms)
      setTimeout(() => {
        spawnSlash(tx, ty);
        spawnRing(tx, ty, "crimson");
        spawnSparks(tx, ty, 12, "", 82);
        triggerStageShake();

        if (aev.target_id !== -1) {
          const oldLife = defUnitBefore ? defUnitBefore.life : (aev.target_life_before ?? 0);
          const newLife = defSurvived ? (newDefU ? newDefU.life : oldLife) : 0;
          const atkDmg = typeof aev.source_atk === "number" ? aev.source_atk : (atkUnitBefore?.atk ?? 0);
          const dmgToTarget = defSurvived ? Math.max(0, oldLife - newLife) : Math.max(oldLife, atkDmg);
          const targetBarrierBroken = Boolean(
            aev.target_barrier_broken ||
            ((defUnitBefore?.keywords || []).includes("BARRIER") && defSurvived && !(newDefU?.keywords || []).includes("BARRIER"))
          );
          if (targetBarrierBroken) {
            spawnRing(tx, ty, "cyan");
            spawnFloatText(tx, ty - 24, t("barrierBlocked"), "zero");
          } else if (dmgToTarget > 0) {
            spawnFloatText(tx, ty - 12, `-${dmgToTarget}`);
          } else if (!defSurvived && (atkUnitBefore?.keywords || []).includes("BANE")) {
            spawnFloatText(tx, ty - 20, t("baneLethal"));
          }

          if (liveDefNumEl && newDefU) {
            liveDefNumEl.textContent = String(newDefU.life);
          }
          if (liveDefEl) {
            liveDefEl.classList.remove("vfx-hit-jolt");
            void liveDefEl.offsetWidth;
            liveDefEl.classList.add("vfx-hit-jolt");
          }
          if (defGhost) {
            defGhost.classList.remove("is-target-waiting");
            defGhost.classList.add("vfx-death-shatter");
            setTimeout(() => defGhost.remove(), 450);
          }
        } else {
          // Leader direct attack
          if (aev.target_barrier_broken) {
            spawnRing(tx, ty, "cyan");
            spawnFloatText(tx, ty - 24, t("barrierBlocked"), "zero");
          } else if (leaderDmg > 0) {
            blowbackLeaders.add(oppPid);
            spawnFloatText(tx, ty, `-${leaderDmg}`);
          }
        }

        // Counter-damage / Super-Evolve immunity / shatter on attacker
        const isSevoAtk = Boolean(aev.source_super_evolved || atkUnitBefore?.super_evolved);
        if (aev.target_id !== -1) {
          const oldSrcLife = atkUnitBefore ? atkUnitBefore.life : (aev.source_life_before ?? 0);
          const newSrcU = atkSurvived ? nextUnits.get(aev.source_id)?.u : null;
          const newSrcLife = atkSurvived ? (newSrcU ? newSrcU.life : oldSrcLife) : 0;
          const defAtkVal = typeof aev.target_atk === "number" ? aev.target_atk : (defUnitBefore?.atk ?? 0);
          const dmgToSrc = atkSurvived ? Math.max(0, oldSrcLife - newSrcLife) : Math.max(oldSrcLife, defAtkVal);
          if (isSevoAtk && atkSurvived && defAtkVal > 0 && newSrcLife === oldSrcLife) {
            spawnRing(sx, sy, "sevo");
            spawnFloatText(sx, sy - 24, t("sevoImmuneZero"), "zero");
          } else if (dmgToSrc > 0) {
            spawnFloatText(sx + dx * 0.42, sy + dy * 0.42 - 14, `-${dmgToSrc}`);
          }
        }

        if (!atkSurvived && atkGhost) {
          atkGhost.classList.remove("is-attacker");
          atkGhost.classList.add("vfx-death-shatter");
          setTimeout(() => atkGhost.remove(), 440);
        } else if (atkGhost) {
          const curAtkPos = curRects.get("u_" + aev.source_id);
          const retDx = curAtkPos ? (curAtkPos.x - sx) : 0;
          const retDy = curAtkPos ? (curAtkPos.y - sy) : 0;
          atkGhost.style.transition = "transform 0.22s cubic-bezier(0.22, 1, 0.36, 1)";
          atkGhost.style.transform = `translate(${retDx.toFixed(1)}px, ${retDy.toFixed(1)}px) scale(1)`;
          setTimeout(() => {
            atkGhost.remove();
            if (liveAtkEl) liveAtkEl.style.visibility = "";
          }, 235);
        }

        // Super-Evolve Blowback projectile from destroyed defender straight into enemy leader!
        if (isSevoAtk && aev.target_id !== -1 && !defSurvived && leaderDmg > 0) {
          const ldrPos = curRects.get("l_" + oppPid);
          if (ldrPos) {
            blowbackLeaders.add(oppPid);
            setTimeout(() => {
              spawnBolt(tx, ty, ldrPos.x, ldrPos.y, "blowback", () => {
                spawnRing(ldrPos.x, ldrPos.y, "sevo");
                spawnSparks(ldrPos.x, ldrPos.y, 14, "sevo", 84);
                spawnFloatText(ldrPos.x, ldrPos.y, `-${leaderDmg}`);
                triggerStageShake();
              });
            }, 60);
            bumpDur(atkDelay + 740);
          }
        }
      }, atkDelay + 280);
    });

    // 6. Non-combat Destroyed Units & Damage / Heal / Barrier pops on all units & leaders
    for (const [iid, { u: oldU }] of prevUnits.entries()) {
      const pos = curRects.get("u_" + iid) || prevRects.get("u_" + iid);
      if (!pos) continue;
      if (!nextUnits.has(iid)) {
        if (!handledDeadIds.has(iid)) {
          const snap = prevDomSnaps.get(iid);
          const deadGhost = layer ? createUnitGhost(snap, oldU) : null;
          if (deadGhost) {
            layer.appendChild(deadGhost);
            registerVfxCleanup(() => deadGhost.remove());
          }
          const waitMs = effectTargetedIds.has(iid) || playEvs.some((e) => e.card_type === "SPELL" || e.play_mode === "ACCELERATE") ? 280 : 60;
          bumpDur(waitMs + 480);
          setTimeout(() => {
            spawnSlash(pos.x, pos.y);
            spawnRing(pos.x, pos.y, "crimson");
            spawnSparks(pos.x, pos.y, 10, "", 70);
            if (oldU.life > 0) spawnFloatText(pos.x, pos.y - 12, `-${oldU.life}`);
            if (deadGhost) {
              deadGhost.classList.add("vfx-death-shatter");
              setTimeout(() => deadGhost.remove(), 440);
            }
          }, waitMs);
        }
        continue;
      }
      const newU = nextUnits.get(iid).u;
      const dLife = newU.life - oldU.life;
      if (!handledDamagedIds.has(iid)) {
        if (dLife < 0) {
          spawnFloatText(pos.x, pos.y - 10, `${dLife}`);
          spawnRing(pos.x, pos.y, "crimson");
        } else if (dLife > 0 && oldU.evolved === newU.evolved && oldU.super_evolved === newU.super_evolved) {
          spawnFloatText(pos.x, pos.y - 10, `+${dLife}`, "heal");
          spawnSparks(pos.x, pos.y, 8, "heal", 58);
        }
      }
      if (!handledBarrierIds.has(iid)) {
        const hadBar = (oldU.keywords || []).includes("BARRIER");
        const hasBar = (newU.keywords || []).includes("BARRIER");
        if (hadBar && !hasBar) {
          spawnRing(pos.x, pos.y, "cyan");
          spawnFloatText(pos.x, pos.y - 24, t("barrierBlocked"), "zero");
        }
      }
    }

    for (const pid of [0, 1]) {
      const pOld = prev.players[pid];
      const pNew = next.players[pid];
      const pos = curRects.get("l_" + pid);
      if (!pOld || !pNew || !pos) continue;
      const dLife = pNew.life - pOld.life;
      if (dLife < 0 && !blowbackLeaders.has(pid)) {
        spawnRing(pos.x, pos.y, "crimson");
        spawnSparks(pos.x, pos.y, 12, "", 76);
        spawnFloatText(pos.x, pos.y, `${dLife}`);
        triggerStageShake();
      } else if (dLife > 0) {
        spawnRing(pos.x, pos.y, "cyan");
        spawnSparks(pos.x, pos.y, 10, "heal", 66);
        spawnFloatText(pos.x, pos.y, `+${dLife}`, "heal");
      }
      if (pOld.leader_barrier && !pNew.leader_barrier) {
        spawnRing(pos.x, pos.y, "cyan");
        spawnFloatText(pos.x, pos.y - 24, t("barrierBlocked"), "zero");
      }
    }

    if (maxDurationMs > 0) {
      vfxBusyUntil = Math.max(vfxBusyUntil, performance.now() + maxDurationMs);
    }
  }

  function clearAiTimer() {
    if (aiTimer) {
      clearTimeout(aiTimer);
      aiTimer = null;
    }
  }

  function scheduleAiTurn() {
    if (!state || !isAiMode() || state.phase === "GAME_OVER") {
      clearAiTimer();
      return;
    }
    const aiS = aiSeat();
    if (decisionPlayerId() !== aiS) {
      clearAiTimer();
      return;
    }
    if (aiInFlight || aiTimer) return;
    setPrompt(t("aiThinking"));
    const waitVfx = Math.max(0, vfxBusyUntil - performance.now());
    const minBase = (state.phase === "MULLIGAN" || state.phase === "AWAITING_CHOICE") ? 320 : 650;
    const delay = Math.max(minBase, Math.ceil(waitVfx + 120));
    aiTimer = setTimeout(async () => {
      aiTimer = null;
      if (!state || !isAiMode() || state.phase === "GAME_OVER" || decisionPlayerId() !== aiSeat()) return;
      aiInFlight = true;
      try {
        const prev = state;
        const prevRects = captureSceneRects();
        const prevDomSnaps = captureSceneDomSnapshots();
        const fresh = await apiPost(withRoom("/api/ai_step"), {});
        state = fresh;
        aiInFlight = false;
        render();
        playTransitionVfx(prev, state, null, prevRects, prevDomSnaps);
        scheduleAiTurn();
      } catch (err) {
        aiInFlight = false;
        setPrompt("⚠ " + err.message);
      }
    }, delay);
  }

  async function sendAction(action) {
    try {
      clearAiTimer();
      const prev = state;
      const prevRects = captureSceneRects();
      const prevDomSnaps = captureSceneDomSnapshots();
      pending = null;
      hideTargetArrow();
      hideTooltip();
      state = await apiPost(withRoom("/api/action"), action);
      render();
      playTransitionVfx(prev, state, action, prevRects, prevDomSnaps);
      scheduleAiTurn();
    } catch (err) {
      setPrompt("⚠ " + err.message);
    }
  }

  function escapeHtml(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function bottomPlayerId() {
    if (!state) return 0;
    if (isPvpMode()) return mySeat();
    if (isAiMode()) return humanSeat();
    if (!$("auto-flip").checked) return 0;
    return decisionPlayerId();
  }

  function setPrompt(msg) {
    const el = $("action-banner");
    if (!msg) {
      el.classList.add("hidden");
      el.textContent = "";
    } else {
      el.textContent = msg;
      el.classList.remove("hidden");
    }
  }

  function _bindInteractiveTooltip(el, actions) {
    const closeBtn = el.querySelector(".tt-close-btn");
    if (closeBtn) {
      closeBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        hideTooltip();
      });
    }
    const btns = el.querySelectorAll(".tt-act-btn");
    btns.forEach((btn, i) => {
      const act = actions && actions[i];
      if (!act || typeof act.onClick !== "function") return;
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        act.onClick();
      });
    });
  }

  function _computeCardMatchNotes(card, opts) {
    if (!state || !state.players || !card) return "";
    const skill = String(card.skill_text || "");
    if (!/本次对战|this match|このバトル/i.test(skill)) return "";
    const ownerPid = opts.ownerPid != null
      ? opts.ownerPid
      : (isAiMode() ? humanSeat() : (isPvpMode() ? mySeat() : (state.active_player ?? 0)));
    const ownerP = state.players[ownerPid];
    const ms = ownerP?.match_stats;
    if (!ms) return "";

    const notes = [];
    const quotedNames = Array.from(new Set([...skill.matchAll(/『([^』]+)』/g)].map((m) => m[1])));
    if (!quotedNames.length && card.name && card.name.length >= 3 && skill.toLowerCase().includes(card.name.toLowerCase())) {
      quotedNames.push(card.name);
    }
    for (const refName of quotedNames) {
      const enteredCnt = (ms.entered_followers || [])
        .filter((x) => x.name === refName)
        .reduce((s, x) => s + (x.count || 0), 0);
      const graveCnt = (ms.graveyard || [])
        .filter((x) => x.name === refName)
        .reduce((s, x) => s + (x.count || 0), 0);
      notes.push(t("ttMatchNote", refName, enteredCnt, graveCnt));
    }
    if (!notes.length && /进化次数|evolved this match|進化した回数/i.test(skill)) {
      notes.push(t("ttEvolveNote", ms.evolve_count ?? ownerP.evolve_count ?? 0));
    }
    return notes.map((line) => `<div class="tt-match-note">${escapeHtml(line)}</div>`).join("");
  }

  function showCardTooltip(card, opts = {}) {
    const el = $("card-tooltip");
    if (!card) {
      el.classList.add("hidden");
      el.classList.remove("above-modal");
      return;
    }
    const interactive = Boolean(opts.interactive || window.innerWidth <= 900 || window.innerHeight <= 540);
    const actions = Array.isArray(opts.actions) ? opts.actions : [];
    const { kwLabels } = normKeywords(card);
    const kwHtml = kwLabels
      .map((k) => `<span class="tt-kw">${escapeHtml(k)}</span>`)
      .join("");
    const tribes = (card.tribe_names || []).join(" · ");
    const typeLabel = (t("typeNames") || {})[card.card_type] || card.card_type;
    const costVal = card.effective_cost ?? card.cost ?? "?";
    const atkVal = card.atk ?? "?";
    const lifeVal = card.life ?? "?";
    const maxLifeVal = card.max_life ?? card.life ?? "?";
    const statsHtml =
      card.card_type === "FOLLOWER"
        ? `<span class="tt-pill tt-cost">${t("costLbl")} ${costVal}</span>
           <span class="tt-pill tt-atk">${t("atkLbl")} ${atkVal}</span>
           <span class="tt-pill tt-life">${t("lifeLbl")} ${lifeVal}/${maxLifeVal}</span>`
        : `<span class="tt-pill tt-cost">${t("costLbl")} ${costVal}</span>` +
          (card.countdown ? `<span class="tt-pill tt-atk">${t("cdLbl")} ${card.countdown}</span>` : "");

    const extraMeta = [];
    if (card.spellboost_count > 0) extraMeta.push(`${t("spellboost")} ${card.spellboost_count}`);
    if (card.skill_text && (card.skill_text.includes("奥义") || card.skill_text.includes("Skybound") || card.skill_text.includes("奥義")) && typeof card.sba_gauge === "number") {
      extraMeta.push(`${t("sbaGauge")} ${card.sba_gauge}`);
    }
    if (card.stack_count > 0) extraMeta.push(`${t("stackLbl")} ${card.stack_count}`);
    if (card.alt_play_mode === "ACCELERATE") extraMeta.push(t("accelReady"));
    if (card.alt_play_mode === "CRYSTALLIZE") extraMeta.push(t("crystReady"));

    const warnHtml = card.scripted === false
      ? `<div class="tt-warn">${escapeHtml(t("unscriptedWarn"))}</div>`
      : "";
    const matchNotesHtml = _computeCardMatchNotes(card, opts);
    const closeHtml = interactive ? `<button type="button" class="tt-close-btn" aria-label="Close">✕</button>` : "";
    const hintHtml = interactive && opts.hint ? `<div class="tt-touch-hint">${escapeHtml(opts.hint)}</div>` : "";
    const actionsHtml = actions.length
      ? `<div class="tt-actions">${actions.map((a) => `<button type="button" class="tt-act-btn ${a.cls || ""}">${escapeHtml(a.label)}</button>`).join("")}</div>`
      : "";

    el.classList.toggle("is-interactive", interactive);
    el.classList.toggle("above-modal", Boolean(opts.aboveModal));
    el.innerHTML = `
      ${closeHtml}
      <div class="tt-head-wrap">
        <img class="tt-art" src="${cardImgUrl(card.base_id, Boolean(card.evolved || card.super_evolved))}" alt="${escapeHtml(card.name)}" />
        <div class="tt-head-meta">
          <div class="tt-name">${escapeHtml(card.name)}</div>
          <div class="tt-meta">${escapeHtml(typeLabel)}${tribes ? " · " + escapeHtml(tribes) : ""}${card.super_evolved ? t("superEvoTag") : card.evolved ? t("evoTag") : ""}${extraMeta.length ? " · " + escapeHtml(extraMeta.join(" · ")) : ""}</div>
          <div class="tt-stats">${statsHtml}</div>
          <div class="tt-kws">${kwHtml}</div>
        </div>
      </div>
      ${warnHtml}
      <div class="tt-skill">${escapeHtml(card.skill_text || t("noEffect"))}</div>
      ${matchNotesHtml}
      ${hintHtml}
      ${actionsHtml}
    `;
    if (interactive) _bindInteractiveTooltip(el, actions);
    el.classList.remove("hidden");
  }

  function showFaithTooltip(faith, interactive = false) {
    const el = $("card-tooltip");
    if (!faith) {
      el.classList.add("hidden");
      el.classList.remove("above-modal");
      return;
    }
    const isInter = Boolean(interactive || window.innerWidth <= 900 || window.innerHeight <= 540);
    el.classList.toggle("is-interactive", isInter);
    el.classList.remove("above-modal");
    el.innerHTML = `
      ${isInter ? `<button type="button" class="tt-close-btn" aria-label="Close">✕</button>` : ""}
      <div class="tt-head-wrap">
        <img class="tt-art" src="${crestArtUrl(faith.art_base_id)}" onerror="this.onerror=null;this.src='${cardImgUrl(faith.art_base_id)}'" alt="${escapeHtml(faith.name)}" />
        <div class="tt-head-meta">
          <div class="tt-name">${escapeHtml(faith.name)}</div>
          <div class="tt-meta">${escapeHtml(t("faithMeta", faith.faith_value))}</div>
        </div>
      </div>
      <div class="tt-skill">${escapeHtml(faith.description || t("faithFallback"))}</div>
    `;
    if (isInter) _bindInteractiveTooltip(el, []);
    el.classList.remove("hidden");
  }

  function showCrestTooltip(crest, interactive = false) {
    const el = $("card-tooltip");
    if (!crest) {
      el.classList.add("hidden");
      el.classList.remove("above-modal");
      return;
    }
    const isInter = Boolean(interactive || window.innerWidth <= 900 || window.innerHeight <= 540);
    el.classList.toggle("is-interactive", isInter);
    el.classList.remove("above-modal");
    el.innerHTML = `
      ${isInter ? `<button type="button" class="tt-close-btn" aria-label="Close">✕</button>` : ""}
      <div class="tt-head-wrap">
        <img class="tt-art" src="${crestArtUrl(crest.art_base_id)}" onerror="this.onerror=null;this.src='${cardImgUrl(crest.art_base_id)}'" alt="${escapeHtml(crest.name)}" />
        <div class="tt-head-meta">
          <div class="tt-name">${escapeHtml(crest.name)}</div>
          <div class="tt-meta">${escapeHtml(t("crestMeta", crest.countdown))}</div>
        </div>
      </div>
      <div class="tt-skill">${escapeHtml(crest.description || t("crestFallback"))}</div>
    `;
    if (isInter) _bindInteractiveTooltip(el, []);
    el.classList.remove("hidden");
  }

  function hideTooltip() {
    pinnedTip = null;
    document.querySelectorAll(".sv-hand-card.touch-preview").forEach((n) => n.classList.remove("touch-preview"));
    const el = $("card-tooltip");
    if (el) {
      el.classList.add("hidden");
      el.classList.remove("is-interactive", "above-modal");
    }
  }

  function findLegalActions(pred) {
    return (state.legal_actions || []).filter(pred);
  }

  function isUnitTargetable(instanceId) {
    if (pending && pending.kind === "choice_board" && pending.boardOptByEntity) {
      return pending.boardOptByEntity.has(instanceId);
    }
    return Boolean(pending && pending.validTargets && pending.validTargets.has(instanceId));
  }

  function isLeaderTargetable(pid) {
    if (pending && pending.kind === "choice_board" && pending.leaderOptByPid) {
      return pending.leaderOptByPid.has(pid);
    }
    return Boolean(pending && pending.validTargets && pid !== pending.player && pending.validTargets.has(-1));
  }

  function isHandCardTargetable(ownerPid, handIdx) {
    if (pending && pending.kind === "choice_hand" && pending.handOptByKey) {
      return pending.handOptByKey.has(`${ownerPid}:${handIdx}`);
    }
    return Boolean(
      pending &&
      pending.kind === "play_hand_target" &&
      ownerPid === pending.player &&
      pending.validHandTargets &&
      pending.validHandTargets.has(handIdx)
    );
  }

  function closeChoiceModal() {
    const modal = $("choice-modal");
    if (modal) modal.classList.add("hidden");
  }

  function collectVisibleChoiceTargets(godView) {
    const boardUnits = new Map();
    const handSlots = new Map();
    const pvp = isPvpMode();
    const ai = isAiMode();
    const active = state.active_player;
    const bPid = bottomPlayerId();
    for (const p of state.players || []) {
      const pid = p.player_id;
      for (const u of p.board || []) {
        boardUnits.set(u.instance_id, { unit: u, ownerPid: pid });
      }
      const isFaceUp = pvp
        ? pid === mySeat()
        : ai
        ? (pid === bPid || godView)
        : (godView || pid === active || (state.phase === "AWAITING_CHOICE" && pid === decisionPlayerId()));
      if (isFaceUp) {
        (p.hand || []).forEach((c, idx) => {
          if (!c.hidden && typeof c.instance_id === "number") {
            handSlots.set(c.instance_id, { ownerPid: pid, handIdx: idx, card: c });
          }
        });
      }
    }
    return { boardUnits, handSlots };
  }

  function openChoiceModal(pc, boardUnits) {
    const modal = $("choice-modal");
    if (!modal) return;
    const cardEl = modal.querySelector(".modal-card");
    const isModeChoice = String(pc.choice_kind || "").toLowerCase() === "mode";
    if (cardEl) cardEl.classList.toggle("is-mode-choice", isModeChoice);

    const promptTxt = pc.prompt || t("choiceTitle");
    const titleEl = $("choice-title");
    const subEl = $("choice-sub");
    const cardsBox = $("choice-cards");
    const optsBox = $("choice-options");
    const confirmBtn = $("btn-choice-confirm");
    const actsRow = $("choice-modal-actions");

    cardsBox.innerHTML = "";
    optsBox.innerHTML = "";

    if (isModeChoice) {
      const modeKey = `${pc.player_index}:${pc.continuation_id || ""}:${pc.target_count || 1}`;
      const preSelected = Array.isArray(pc.selected_options) ? pc.selected_options : [];
      const curOpts = Array.isArray(pc.options) ? pc.options : [];
      const mergedOpts = [];
      const seenOids = new Set();
      for (const o of [...preSelected, ...curOpts]) {
        if (o && o.option_id && !seenOids.has(o.option_id)) {
          seenOids.add(o.option_id);
          mergedOpts.push(o);
        }
      }
      const targetCount = Math.max(1, Number(pc.target_count || 1));
      if (!modeSelectCtx || modeSelectCtx.key !== modeKey) {
        const preIds = preSelected.map((o) => o.option_id);
        modeSelectCtx = {
          key: modeKey,
          playerIndex: Number(pc.player_index),
          targetCount,
          preSubmitted: new Set(preIds),
          pickedOrder: [...preIds],
          options: mergedOpts,
        };
      }

      const srcBid = Number(String(pc.continuation_id || "").split(":")[0]) || 0;
      titleEl.innerHTML = "";
      if (srcBid > 0) {
        titleEl.innerHTML = `<div class="mode-card-header"><img class="mode-card-thumb" src="${cardImgUrl(srcBid, false)}" alt="" /><div class="mode-card-header-meta"><div>${escapeHtml(promptTxt)}</div><p class="mode-card-hint">${escapeHtml(t("modePickHint", targetCount))}</p></div></div>`;
        subEl.textContent = "";
      } else {
        titleEl.textContent = promptTxt;
        subEl.textContent = t("modePickHint", targetCount);
      }

      const syncModeRows = () => {
        const pickedSet = new Set(modeSelectCtx.pickedOrder);
        optsBox.querySelectorAll(".sv-mode-row").forEach((r) => {
          r.classList.toggle("is-selected", pickedSet.has(r.dataset.oid));
        });
        if (confirmBtn) confirmBtn.disabled = modeSelectCtx.pickedOrder.length !== modeSelectCtx.targetCount;
      };

      modeSelectCtx.options.forEach((o, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "sv-mode-row";
        btn.dataset.oid = o.option_id;
        const cleanLbl = String(o.label || o.card_name || o.option_id).replace(/_/g, " ");
        btn.innerHTML = `
          <span class="sv-mode-lamp" aria-hidden="true"></span>
          <span class="sv-mode-badge">${escapeHtml(t("modeBadge", idx + 1))}</span>
          <span class="sv-mode-text">${escapeHtml(cleanLbl)}</span>
        `;
        btn.addEventListener("click", () => {
          const oid = o.option_id;
          if (modeSelectCtx.preSubmitted.has(oid)) return;
          const pos = modeSelectCtx.pickedOrder.indexOf(oid);
          if (pos >= 0) {
            modeSelectCtx.pickedOrder.splice(pos, 1);
          } else if (modeSelectCtx.targetCount === 1) {
            modeSelectCtx.pickedOrder = modeSelectCtx.pickedOrder.filter((id) => modeSelectCtx.preSubmitted.has(id));
            modeSelectCtx.pickedOrder.push(oid);
          } else {
            while (modeSelectCtx.pickedOrder.length >= modeSelectCtx.targetCount) {
              const dropIdx = modeSelectCtx.pickedOrder.findIndex((id) => !modeSelectCtx.preSubmitted.has(id));
              if (dropIdx >= 0) modeSelectCtx.pickedOrder.splice(dropIdx, 1);
              else break;
            }
            if (modeSelectCtx.pickedOrder.length < modeSelectCtx.targetCount) {
              modeSelectCtx.pickedOrder.push(oid);
            }
          }
          syncModeRows();
        });
        optsBox.appendChild(btn);
      });

      cardsBox.classList.add("hidden");
      optsBox.classList.remove("hidden");
      if (confirmBtn) {
        confirmBtn.classList.remove("hidden");
        confirmBtn.onclick = () => {
          if (!modeSelectCtx || modeSelectCtx.pickedOrder.length !== modeSelectCtx.targetCount) return;
          const toSend = modeSelectCtx.pickedOrder.filter((id) => !modeSelectCtx.preSubmitted.has(id));
          const pIdx = modeSelectCtx.playerIndex;
          modeSelectCtx = null;
          closeChoiceModal();
          if (toSend.length > 0) {
            sendAction({ action_type: "CHOOSE", player: pIdx, option_ids: toSend, option_id: toSend[0] });
          }
        };
      }
      const canCancel = Boolean(state && state.can_cancel_choice);
      const cancelBtn = $("btn-choice-cancel");
      if (cancelBtn) cancelBtn.classList.toggle("hidden", !canCancel);
      if (actsRow) actsRow.classList.remove("hidden");
      syncModeRows();
      modal.classList.remove("hidden");
      return;
    }

    modeSelectCtx = null;
    if (confirmBtn) confirmBtn.classList.add("hidden");
    const cancelBtn = $("btn-choice-cancel");
    if (cancelBtn) cancelBtn.classList.remove("hidden");

    titleEl.textContent = promptTxt;
    const tc = Number(pc.target_count || 0);
    const selCount = Array.isArray(pc.selected_options) ? pc.selected_options.length : 0;
    subEl.textContent = tc > 1 ? t("choiceProgress", selCount, tc) : "";

    const bPid = bottomPlayerId();
    let cardCount = 0;
    for (const o of pc.options || []) {
      if (o.base_id !== null && o.base_id !== undefined) {
        cardCount += 1;
        const item = document.createElement("div");
        item.className = "choice-card-item";
        const bInfo = o.entity_id !== null && o.entity_id !== undefined ? boardUnits.get(o.entity_id) : null;
        let displayLabel = o.card_name || o.label || String(o.base_id);
        if (bInfo && bInfo.unit) {
          const sideTag = bInfo.ownerPid === bPid ? t("sideSelf") : t("sideOpp");
          const statTag = bInfo.unit.card_type === "FOLLOWER" ? ` ${bInfo.unit.atk}/${bInfo.unit.life}` : "";
          displayLabel = `${sideTag}${statTag} · ${displayLabel}`;
        }
        item.innerHTML = `
          <img src="${cardImgUrl(o.base_id, false)}" alt="${escapeHtml(displayLabel)}" />
          <div class="choice-card-label">${escapeHtml(displayLabel)}</div>
        `;
        item.addEventListener("mouseenter", () => {
          if (isTouchPreviewMode() || pinnedTip) return;
          showCardTooltip({
            base_id: o.base_id,
            name: o.card_name || o.label || String(o.base_id),
            cost: bInfo?.unit?.cost ?? "?",
            card_type: bInfo?.unit?.card_type || "SPELL",
            atk: bInfo?.unit?.atk ?? 0,
            life: bInfo?.unit?.life ?? 0,
            max_life: bInfo?.unit?.max_life ?? 0,
            skill_text: o.skill_text || o.label || "",
          }, { aboveModal: true, ownerPid: bInfo?.ownerPid });
        });
        item.addEventListener("mouseleave", () => { if (!isTouchPreviewMode() && !pinnedTip) hideTooltip(); });
        item.addEventListener("click", () => {
          hideTooltip();
          closeChoiceModal();
          sendAction({ action_type: "CHOOSE", player: pc.player_index, option_id: o.option_id });
        });
        cardsBox.appendChild(item);
      } else {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "action-confirm-btn";
        btn.textContent = o.label || o.card_name || o.option_id;
        btn.addEventListener("click", () => {
          closeChoiceModal();
          sendAction({ action_type: "CHOOSE", player: pc.player_index, option_id: o.option_id });
        });
        optsBox.appendChild(btn);
      }
    }
    cardsBox.classList.toggle("hidden", cardCount === 0);
    optsBox.classList.toggle("hidden", optsBox.children.length === 0);
    if (actsRow) actsRow.classList.toggle("hidden", !Boolean(state && state.can_cancel_choice));
    modal.classList.remove("hidden");
  }

  function cancelActiveSelection() {
    if (dragState) {
      cleanupDrag(dragState.started);
      return true;
    }
    if (state && state.phase === "AWAITING_CHOICE" && state.can_cancel_choice) {
      closeChoiceModal();
      hideTooltip();
      sendAction({ action_type: "CANCEL_CHOICE", player: decisionPlayerId() });
      return true;
    }
    if (pending && !pending.nonCancellable) {
      pending = null;
      hideTargetArrow();
      hideTooltip();
      render();
      return true;
    }
    return false;
  }

  function syncChoiceInteraction(godView) {
    if (!state || state.phase !== "AWAITING_CHOICE" || !state.pending_choice) {
      modeSelectCtx = null;
      closeChoiceModal();
      if (pending && pending.nonCancellable) pending = null;
      return;
    }
    const pc = state.pending_choice;
    if (String(pc.choice_kind || "").toLowerCase() !== "mode") modeSelectCtx = null;
    const actor = Number(pc.player_index);
    if (pc.masked || (isPvpMode() && actor !== mySeat()) || (isAiMode() && actor === aiSeat())) {
      modeSelectCtx = null;
      closeChoiceModal();
      if (pending && pending.nonCancellable) pending = null;
      setPrompt(isAiMode() ? t("aiThinking") : t("oppChoosing"));
      return;
    }

    const opts = Array.isArray(pc.options) ? pc.options : [];
    const { boardUnits, handSlots } = collectVisibleChoiceTargets(godView);
    const allBoardOrLeader =
      opts.length > 0 &&
      opts.every(
        (o) =>
          (o.entity_id !== null && o.entity_id !== undefined && boardUnits.has(o.entity_id)) ||
          (typeof o.leader_player_index === "number" && (o.leader_player_index === 0 || o.leader_player_index === 1))
      );

    if (allBoardOrLeader) {
      closeChoiceModal();
      const boardOptByEntity = new Map();
      const leaderOptByPid = new Map();
      for (const o of opts) {
        if (o.entity_id !== null && o.entity_id !== undefined) boardOptByEntity.set(o.entity_id, o.option_id);
        if (typeof o.leader_player_index === "number") leaderOptByPid.set(o.leader_player_index, o.option_id);
      }
      pending = {
        kind: "choice_board",
        nonCancellable: !Boolean(state.can_cancel_choice),
        player: actor,
        boardOptByEntity,
        leaderOptByPid,
      };
      const baseMsg = pc.prompt || t("choiceTitle");
      const tc = Number(pc.target_count || 0);
      const selCount = Array.isArray(pc.selected_options) ? pc.selected_options.length : 0;
      setPrompt(tc > 1 ? `${baseMsg} (${t("choiceProgress", selCount, tc)})` : baseMsg);
      return;
    }

    const allVisibleHand =
      opts.length > 0 &&
      opts.every((o) => o.entity_id !== null && o.entity_id !== undefined && handSlots.has(o.entity_id));

    if (allVisibleHand) {
      closeChoiceModal();
      const handOptByKey = new Map();
      for (const o of opts) {
        const slot = handSlots.get(o.entity_id);
        if (slot) handOptByKey.set(`${slot.ownerPid}:${slot.handIdx}`, o.option_id);
      }
      pending = {
        kind: "choice_hand",
        nonCancellable: !Boolean(state.can_cancel_choice),
        player: actor,
        handOptByKey,
      };
      const baseMsg = pc.prompt || t("choiceTitle");
      const tc = Number(pc.target_count || 0);
      const selCount = Array.isArray(pc.selected_options) ? pc.selected_options.length : 0;
      setPrompt(tc > 1 ? `${baseMsg} (${t("choiceProgress", selCount, tc)})` : baseMsg);
      return;
    }

    pending = { kind: "choice_modal", nonCancellable: !Boolean(state.can_cancel_choice), player: actor };
    setPrompt(pc.prompt || t("choiceTitle"));
    openChoiceModal(pc, boardUnits);
  }

  function render() {
    if (!state) return;
    if (dragState && dragState.started) cleanupDrag(true);
    for (const pl of state.players || []) {
      for (const c of pl.hand || []) {
        if (c && !c.hidden && c.base_id) {
          knownCardsById.set(Number(c.base_id), c);
        }
      }
      for (const u of pl.board || []) {
        if (u && u.base_id) {
          const prev = knownCardsById.get(Number(u.base_id));
          if (!prev || (!prev.skill_text && u.skill_text)) {
            knownCardsById.set(Number(u.base_id), { ...u, evolved: false, super_evolved: false });
          }
        }
      }
    }
    const pvp = isPvpMode();
    const ai = isAiMode();
    const myS = mySeat();
    const hSeat = humanSeat();
    const dp = decisionPlayerId();

    if (ai && !autoInitializedAiGodView && !userTouchedGodView) {
      $("god-view").checked = false;
      autoInitializedAiGodView = true;
    } else if (!ai && !pvp && autoInitializedAiGodView && !userTouchedGodView) {
      autoInitializedAiGodView = false;
    }

    const godView = pvp ? false : $("god-view").checked;
    syncChoiceInteraction(godView);

    const bPid = bottomPlayerId();
    const tPid = 1 - bPid;
    const bPlayer = state.players[bPid];
    const tPlayer = state.players[tPid];
    const active = state.active_player;
    applyStageCraft(bPlayer.craft, tPlayer.craft);
    maybePlayVsIntro(bPid);

    $("btn-undo").disabled = pvp || !state.can_undo;
    $("btn-menu-undo").disabled = pvp || !state.can_undo;
    $("btn-undo").classList.toggle("hidden", pvp);
    $("btn-menu-undo").classList.toggle("hidden", pvp);
    $("btn-new-game").classList.toggle("hidden", pvp);
    $("btn-gameover-undo").classList.toggle("hidden", pvp);
    $("btn-gameover-restart").classList.toggle("hidden", pvp);
    const pvpBadge = $("pvp-mode-badge");
    if (pvpBadge) {
      pvpBadge.classList.toggle("hidden", !pvp && !ai);
      pvpBadge.classList.toggle("ai-mode", !pvp && ai);
      if (pvp) pvpBadge.textContent = `ONLINE PvP · P${myS + 1}`;
      else if (ai) pvpBadge.textContent = t("aiModeBadge", hSeat + 1);
    }
    const comboBadge = $("combo-badge");
    if (comboBadge) {
      const cc = bPlayer.combo_count || 0;
      comboBadge.classList.toggle("hidden", cc <= 0);
      if ($("combo-val")) $("combo-val").textContent = `×${cc}`;
    }
    const canCancelPending = Boolean(pending && !pending.nonCancellable);
    const canCancelChoice = Boolean(state.phase === "AWAITING_CHOICE" && state.can_cancel_choice);
    $("btn-cancel-mode").classList.toggle("hidden", !(canCancelPending || canCancelChoice));
    if (!pending || pending.kind === "choice_modal" || pending.kind === "pick_evo_unit") hideTargetArrow();

    const topFaceUp = pvp ? false : (ai ? godView : (godView || tPid === active));
    const botFaceUp = pvp ? true : (ai ? true : (godView || bPid === active));
    const topCanAct = (pvp || ai) ? false : (tPid === active && dp === tPid);
    const botCanAct = pvp
      ? (bPid === active && dp === myS)
      : ai
      ? (bPid === active && dp === hSeat)
      : (bPid === active && dp === bPid);

    // 1. Top Leader Cluster (Centered)
    renderTopLeader(tPlayer, tPid === active, topCanAct);

    // 2. Bottom Leader Cluster (Centered behind hand)
    renderBottomLeader(bPlayer, bPid === active, botCanAct);

    // 3. Crests (Top-Right row + Bottom-Left 2+3 Hexagonal Cluster!)
    renderTopCrests(tPlayer);
    renderBottomCrests(bPlayer);

    // 4. Compact Counter Pills + Deck visuals (with custom card back + Victory Card indicator!)
    renderCounters($("top-counters"), tPlayer);
    renderCounters($("bottom-counters"), bPlayer);
    const topDeckEl = $("top-deck-visual");
    const botDeckEl = $("bottom-deck-visual");
    topDeckEl.style.setProperty("--deck-back", `url('${cardBackUrl(tPlayer)}')`);
    botDeckEl.style.setProperty("--deck-back", `url('${cardBackUrl(bPlayer)}')`);
    topDeckEl.innerHTML = `<span class="deck-cnt-pill">${tPlayer.has_victory_card ? `★${tPlayer.deck_count}` : `${tPlayer.deck_count}`}</span>`;
    topDeckEl.classList.toggle("victory-deck", Boolean(tPlayer.has_victory_card));
    botDeckEl.innerHTML = `<span class="deck-cnt-pill">${bPlayer.has_victory_card ? `★${bPlayer.deck_count}` : `${bPlayer.deck_count}`}</span>`;
    botDeckEl.classList.toggle("victory-deck", Boolean(bPlayer.has_victory_card));

    // 5. Right-Edge Iconic BYD Turn Orb + Top/Bottom Emerald PP Plates + Bonus PP
    renderRightTower(tPlayer, bPlayer, active);

    // 6. Hands
    renderHand($("top-hand"), tPlayer, topFaceUp, topCanAct);
    renderHand($("bottom-hand"), bPlayer, botFaceUp, botCanAct);

    // 7. Boards (Arched Shadowverse Follower Tokens)
    renderBoard($("top-board"), tPlayer, topCanAct);
    renderBoard($("bottom-board"), bPlayer, botCanAct);

    if (!pending) {
      if (pvp && state.phase === "MULLIGAN" && state.mulligan_player !== myS) {
        setPrompt(t("pvpWaitMulligan"));
      } else if (ai && state.phase !== "GAME_OVER" && dp === aiSeat()) {
        setPrompt(t("aiThinking"));
      } else {
        setPrompt("");
      }
    }

    renderLog();
    renderMulliganModal();
    renderGameOverModal();
    if (activeStatsPid !== null && !$("stats-modal")?.classList.contains("hidden")) {
      renderStatsModal();
    }
  }

  function _evoOrbMeta(p, canAct) {
    const isMain = state.phase === "MAIN" && canAct;
    const evoActs = isMain ? findLegalActions((a) => a.action_type === "EVOLVE" && a.player === p.player_id) : [];
    const sevoActs = isMain ? findLegalActions((a) => a.action_type === "SUPER_EVOLVE" && a.player === p.player_id) : [];
    const epPicking = Boolean(
      pending && pending.kind === "pick_evo_unit" && pending.player === p.player_id && pending.evoType === "EVOLVE"
    );
    const sepPicking = Boolean(
      pending && pending.kind === "pick_evo_unit" && pending.player === p.player_id && pending.evoType === "SUPER_EVOLVE"
    );
    return { evoActs, sevoActs, epPicking, sepPicking };
  }

  function _bindEvoOrbControls(host, p, epSelector, sepSelector, meta) {
    const toggle = (evoType, acts) => {
      if (!acts.length) return;
      if (pending && pending.kind === "pick_evo_unit" && pending.player === p.player_id && pending.evoType === evoType) {
        pending = null;
        setPrompt("");
      } else {
        pending = {
          kind: "pick_evo_unit",
          player: p.player_id,
          evoType,
          acts,
          validTargets: new Set(acts.map((a) => a.source_id)),
        };
        setPrompt(t("promptPickEvo", evoType === "SUPER_EVOLVE"));
      }
      hideTargetArrow();
      render();
    };
    const bindOrb = (selector, evoType, acts) => {
      const orbEl = host.querySelector(selector);
      if (!orbEl || !acts.length) return;
      orbEl.setAttribute("draggable", "false");
      orbEl.addEventListener("pointerdown", (ev) => {
        if (ev.pointerType === "mouse" && ev.button !== 0) return;
        if (!state || state.phase !== "MAIN" || pending) return;
        if (dragState) cleanupDrag(dragState.started);
        const r = orbEl.getBoundingClientRect();
        dragState = {
          mode: "evo",
          pointerId: ev.pointerId,
          pointerType: ev.pointerType || "",
          startX: ev.clientX,
          startY: ev.clientY,
          startCx: r.left + r.width / 2,
          startCy: r.top + r.height / 2,
          started: false,
          srcEl: orbEl,
          pid: p.player_id,
          evoType,
          evoActs: acts,
          validTargets: new Set(acts.map((a) => a.source_id)),
        };
      });
      orbEl.addEventListener("click", (ev) => {
        ev.stopPropagation();
        toggle(evoType, acts);
      });
    };
    bindOrb(epSelector, "EVOLVE", meta.evoActs);
    bindOrb(sepSelector, "SUPER_EVOLVE", meta.sevoActs);
  }

  function _leaderStageHtml(p, isActive, targetable) {
    const fallbackName = p.name.replace(/^P\d\s*(?:先手|后手|1st|2nd|先攻|後攻)\s*·\s*/, "");
    const skinName = leaderSkinDisplayName(p) || fallbackName;
    return `
      <div class="leader-stage" data-leader="${p.player_id}">
        <div class="leader-portrait ${isActive && state.phase === "MAIN" ? "is-active" : ""} ${p.leader_barrier ? "has-barrier" : ""} ${targetable ? "targetable" : ""}" data-leader="${p.player_id}">
          <img src="${leaderFaceUrl(p)}" alt="${escapeHtml(skinName)}" />
          <div class="leader-name-plate">${escapeHtml(skinName)}</div>
        </div>
        <img class="leader-craft-ico" src="${classIconUrl(p.craft)}" alt="" />
        <div class="hp-shield" title="HP ${p.life}">${p.life}</div>
      </div>
    `;
  }

  function renderTopLeader(p, isActive, canAct = false) {
    const host = $("top-leader-cluster");
    const targetable = isLeaderTargetable(p.player_id);
    const epBeads = [0, 1].map((i) => `<span class="ep-bead ${i < p.ep ? "filled" : ""}"></span>`).join("");
    const sepBeads = [0, 1].map((i) => `<span class="sep-bead ${i < p.sep ? "filled" : ""}"></span>`).join("");
    const evoMeta = _evoOrbMeta(p, canAct);
    const epTitle = t("epOrbTitle", p.ep, p.evolve_unlocked, evoMeta.evoActs.length > 0, evoMeta.epPicking);
    const sepTitle = t("sepOrbTitle", p.sep, p.super_evolve_unlocked, evoMeta.sevoActs.length > 0, evoMeta.sepPicking);
    const statusText =
      state.phase === "MAIN"
        ? isActive
          ? t("turnStatus", p.player_id, p.turn_count)
          : t("waitingOpp")
        : state.phase === "MULLIGAN"
        ? t("mulliganing")
        : state.phase === "AWAITING_CHOICE"
        ? (decisionPlayerId() === p.player_id ? t("choiceTitle") : t("waitingOpp"))
        : t("gameEnded");

    host.innerHTML = `
      <div class="top-leader-row">
        <div class="top-pp-shield" title="PP ${p.pp}/${p.max_pp}">
          <span class="pp-lbl">PP</span>
          <span class="pp-cur">${p.pp}</span>
          <span class="pp-sep"></span>
          <span class="pp-max">${p.max_pp}</span>
        </div>

        <div class="top-evo-socket ep ${p.evolve_unlocked ? "" : "locked"} ${evoMeta.evoActs.length ? "can-click" : ""} ${evoMeta.epPicking ? "active-evo" : ""}" title="${escapeHtml(epTitle)}">${epBeads}</div>

        ${_leaderStageHtml(p, isActive, targetable)}

        <div class="top-evo-socket sep ${p.super_evolve_unlocked ? "" : "locked"} ${evoMeta.sevoActs.length ? "can-click" : ""} ${evoMeta.sepPicking ? "active-evo" : ""}" title="${escapeHtml(sepTitle)}">${sepBeads}</div>
      </div>
      <div class="top-status-ribbon">${escapeHtml(statusText)}</div>
    `;

    _bindEvoOrbControls(host, p, ".top-evo-socket.ep", ".top-evo-socket.sep", evoMeta);
    if (targetable) {
      host.querySelector(".leader-portrait").addEventListener("click", () => handleLeaderClick(p.player_id));
    }
  }

  function renderBottomLeader(p, isActive, canAct = false) {
    const host = $("bottom-leader-cluster");
    const targetable = isLeaderTargetable(p.player_id);
    const epBeads = [0, 1].map((i) => `<span class="ep-bead ${i < p.ep ? "filled" : ""}"></span>`).join("");
    const sepBeads = [0, 1].map((i) => `<span class="sep-bead ${i < p.sep ? "filled" : ""}"></span>`).join("");
    const evoMeta = _evoOrbMeta(p, canAct);
    const epTitle = t("epOrbTitle", p.ep, p.evolve_unlocked, evoMeta.evoActs.length > 0, evoMeta.epPicking);
    const sepTitle = t("sepOrbTitle", p.sep, p.super_evolve_unlocked, evoMeta.sevoActs.length > 0, evoMeta.sepPicking);

    host.innerHTML = `
      <div class="wing-orb-ring ep ${p.evolve_unlocked ? "" : "locked"} ${evoMeta.evoActs.length ? "can-click" : ""} ${evoMeta.epPicking ? "active-evo" : ""}" title="${escapeHtml(epTitle)}">
        <span class="ring-lbl">EP</span>
        <div class="ring-gems">${epBeads}</div>
      </div>

      ${_leaderStageHtml(p, isActive, targetable)}

      <div class="wing-orb-ring sep ${p.super_evolve_unlocked ? "" : "locked"} ${evoMeta.sevoActs.length ? "can-click" : ""} ${evoMeta.sepPicking ? "active-evo" : ""}" title="${escapeHtml(sepTitle)}">
        <span class="ring-lbl">SEP</span>
        <div class="ring-gems">${sepBeads}</div>
      </div>
    `;

    _bindEvoOrbControls(host, p, ".wing-orb-ring.ep", ".wing-orb-ring.sep", evoMeta);
    if (targetable) {
      host.querySelector(".leader-portrait").addEventListener("click", () => handleLeaderClick(p.player_id));
    }
  }

  function makeCrestEl(crest) {
    const div = document.createElement("div");
    if (!crest) {
      div.className = "crest-medallion";
      div.title = t("emptyCrest");
      div.innerHTML = `<span class="crest-empty-rune">❖</span>`;
      return div;
    }
    div.className = "crest-medallion filled";
    const cdHtml = crest.countdown !== null ? `<span class="crest-cd">${crest.countdown}</span>` : "";
    div.innerHTML = `<img src="${crestArtUrl(crest.art_base_id)}" alt="${escapeHtml(crest.name)}" />${cdHtml}`;
    div.addEventListener("mouseenter", () => { if (!isTouchPreviewMode() && !pinnedTip) showCrestTooltip(crest); });
    div.addEventListener("mouseleave", () => { if (!isTouchPreviewMode() && !pinnedTip) hideTooltip(); });
    div.addEventListener("click", (ev) => {
      ev.stopPropagation();
      pinnedTip = { kind: "crest" };
      showCrestTooltip(crest, true);
    });
    return div;
  }

  function makeFaithEl(faith) {
    const div = document.createElement("div");
    div.className = "crest-medallion faith-medallion filled";
    div.innerHTML = `<img src="${crestArtUrl(faith.art_base_id)}" alt="${escapeHtml(faith.name)}" /><span class="crest-cd faith-val">${faith.faith_value}</span>`;
    div.addEventListener("mouseenter", () => { if (!isTouchPreviewMode() && !pinnedTip) showFaithTooltip(faith); });
    div.addEventListener("mouseleave", () => { if (!isTouchPreviewMode() && !pinnedTip) hideTooltip(); });
    div.addEventListener("click", (ev) => {
      ev.stopPropagation();
      pinnedTip = { kind: "faith" };
      showFaithTooltip(faith, true);
    });
    return div;
  }

  function renderTopCrests(p) {
    const box = $("top-crests");
    box.innerHTML = "";
    const faiths = p.faiths || [];
    const list = p.crests || [];
    faiths.forEach((ft) => box.appendChild(makeFaithEl(ft)));
    if (list.length === 0 && faiths.length === 0) {
      box.appendChild(makeCrestEl(null));
    } else {
      list.forEach((cr) => box.appendChild(makeCrestEl(cr)));
    }
  }

  function renderBottomCrests(p) {
    const box = $("bottom-crests");
    box.innerHTML = "";
    const faiths = p.faiths || [];
    const list = p.crests || [];
    const slots = Array.from({ length: 5 }, (_, i) => list[i] || null);

    const rowTop = document.createElement("div");
    rowTop.className = "crest-row crest-row-top";
    faiths.forEach((ft) => rowTop.appendChild(makeFaithEl(ft)));
    [slots[0], slots[1]].forEach((cr) => rowTop.appendChild(makeCrestEl(cr)));

    const rowBot = document.createElement("div");
    rowBot.className = "crest-row";
    [slots[2], slots[3], slots[4]].forEach((cr) => rowBot.appendChild(makeCrestEl(cr)));

    box.appendChild(rowTop);
    box.appendChild(rowBot);
  }

  function renderCounters(container, p) {
    const ms = p.match_stats || {};
    const evoCount = ms.evolve_count ?? p.evolve_count ?? 0;
    const summaryTitle = `${t("statsCombo")} ${p.combo_count} · ${t("statsRally")} ${p.rally_count} · ${t("evoCountTitle")} ${evoCount} · ${t("cntOpenStats")}`;
    container.title = summaryTitle;
    container.innerHTML = `
      <span class="cnt-item" title="${escapeHtml(t("cntHand"))}"><span class="cnt-ico">🂠</span>${p.hand.length}</span>
      <span class="cnt-item" title="${escapeHtml(t("cntDeck"))}"><span class="cnt-ico">▤</span>${p.deck_count}</span>
      <span class="cnt-item" title="${escapeHtml(t("cntGrave"))}"><span class="cnt-ico">💀</span>${p.cemetery_count}</span>
      <span class="cnt-item cnt-evo" title="${escapeHtml(t("evoCountTitle"))}"><span class="cnt-ico">✦</span>${evoCount}</span>
    `;
    container.onclick = (ev) => {
      ev.stopPropagation();
      openStatsModal(p.player_id);
    };
  }

  function _statsSectionHtml(title, list, secKey) {
    if (!list || !list.length) {
      return `
        <div>
          <div class="stats-sec-title">${escapeHtml(title)} (0)</div>
          <div class="stats-empty">${escapeHtml(t("statsEmpty"))}</div>
        </div>
      `;
    }
    const total = list.reduce((s, x) => s + (x.count || 0), 0);
    return `
      <div>
        <div class="stats-sec-title">${escapeHtml(title)} (${total})</div>
        <div class="stats-thumbs">
          ${list.map((it, i) => `
            <div class="stats-thumb" data-sec="${secKey}" data-idx="${i}" title="${escapeHtml(it.name)}">
              <img src="${cardImgUrl(it.base_id, false)}" alt="${escapeHtml(it.name)}" />
              ${it.count > 1 ? `<span class="stats-thumb-cnt">×${it.count}</span>` : ""}
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  function renderStatsModal() {
    if (!state || activeStatsPid === null) return;
    const p = state.players?.[activeStatsPid];
    if (!p) return;
    const ms = p.match_stats || {};
    $("stats-title").textContent = t("statsTitle", p.name);
    const body = $("stats-body");
    if (!body) return;
    const evoCount = ms.evolve_count ?? p.evolve_count ?? 0;
    const graveCount = ms.graveyard_count ?? p.cemetery_count ?? 0;
    const enteredList = ms.entered_followers || [];
    const playedList = ms.played_cards || [];
    const graveList = ms.graveyard || [];

    body.innerHTML = `
      <div class="stats-rows">
        <div class="stats-metric"><span>${escapeHtml(t("statsEvolve"))}</span><strong>${evoCount}</strong></div>
        <div class="stats-metric"><span>${escapeHtml(t("statsCombo"))}</span><strong>${p.combo_count ?? 0}</strong></div>
        <div class="stats-metric"><span>${escapeHtml(t("statsRally"))}</span><strong>${p.rally_count ?? 0}</strong></div>
        <div class="stats-metric"><span>${escapeHtml(t("statsAttacks"))}</span><strong>${ms.follower_attacks_this_turn ?? 0}</strong></div>
        <div class="stats-metric"><span>${escapeHtml(t("statsDestroyed"))}</span><strong>${ms.followers_destroyed_this_turn ?? 0}</strong></div>
        <div class="stats-metric"><span>${escapeHtml(t("statsCemetery"))}</span><strong>${graveCount}</strong></div>
      </div>
      ${_statsSectionHtml(t("statsEntered"), enteredList, "entered")}
      ${_statsSectionHtml(t("statsPlayed"), playedList, "played")}
      ${_statsSectionHtml(t("statsGraveyard"), graveList, "graveyard")}
    `;

    const secMap = { entered: enteredList, played: playedList, graveyard: graveList };
    body.querySelectorAll(".stats-thumb").forEach((thumb) => {
      thumb.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const list = secMap[thumb.dataset.sec];
        const entry = list && list[Number(thumb.dataset.idx)];
        if (!entry) return;
        const cached = knownCardsById.get(Number(entry.base_id));
        const cardData = cached || {
          base_id: entry.base_id,
          name: entry.name,
          card_type: entry.card_type || "FOLLOWER",
          cost: "?",
          effective_cost: "?",
          atk: "?",
          life: "?",
          max_life: "?",
          skill_text: "",
        };
        pinnedTip = { kind: "stats", baseId: entry.base_id };
        showCardTooltip(cardData, { interactive: true, aboveModal: true, ownerPid: p.player_id });
      });
    });
  }

  function openStatsModal(pid) {
    activeStatsPid = pid;
    hideTooltip();
    renderStatsModal();
    $("stats-modal")?.classList.remove("hidden");
  }

  function renderPpGemsHtml(p) {
    const count = Math.max(p.max_pp, p.pp, 1);
    return Array.from({ length: Math.min(count, 10) }, (_, i) => {
      const isBonus = i >= p.max_pp && i < p.pp;
      const cls = isBonus ? "bonus" : i < p.pp ? "filled" : "";
      return `<span class="pp-gem ${cls}"></span>`;
    }).join("");
  }

  function renderRightTower(tPlayer, bPlayer, active) {
    // Top & Bottom Emerald PP Plates
    $("tower-top-pp").innerHTML = `
      <div class="tower-pp-num"><span class="pp-tag">PP</span>${tPlayer.pp}<span class="pp-slash">/${tPlayer.max_pp}</span></div>
      <div class="tower-pp-gems">${renderPpGemsHtml(tPlayer)}</div>
    `;
    $("tower-bottom-pp").innerHTML = `
      <div class="tower-pp-num"><span class="pp-tag">PP</span>${bPlayer.pp}<span class="pp-slash">/${bPlayer.max_pp}</span></div>
      <div class="tower-pp-gems">${renderPpGemsHtml(bPlayer)}</div>
    `;

    // Giant Circular Turn Orb
    const orb = $("btn-end-turn");
    const pvp = isPvpMode();
    const ai = isAiMode();
    const myTurn = (!pvp || active === mySeat()) && (!ai || (active === humanSeat() && decisionPlayerId() === humanSeat()));
    orb.disabled = state.phase !== "MAIN" || !myTurn;
    orb.classList.toggle("p2-turn", active === 1);
    $("turn-orb-label").innerHTML =
      state.phase !== "MAIN"
        ? t("turnWaitHtml")
        : !myTurn
        ? t("oppTurnHtml")
        : active === 0
        ? t("turnEndHtml")
        : ((pvp || ai) ? t("turnEndHtml") : t("turnP2EndHtml"));

    // Single-Orb Bonus PP Plaque (placed ABOVE top PP plate if P2 is on top; BELOW bottom PP plate if P2 is on bottom!)
    const topSlot = $("bonus-pp-top-slot");
    const botSlot = $("bonus-pp-bottom-slot");
    topSlot.innerHTML = "";
    botSlot.innerHTML = "";

    const p2 = state.players[1];
    const targetSlot = tPlayer.player_id === 1 ? topSlot : botSlot;
    const myTurnP2 =
      state.phase === "MAIN" &&
      active === 1 &&
      (!pvp || mySeat() === 1) &&
      (!ai || humanSeat() === 1) &&
      decisionPlayerId() === 1;
    const canUse = myTurnP2 && Boolean(p2.can_use_bonus_pp);
    const canCancel = myTurnP2 && Boolean(p2.can_cancel_bonus_pp);
    const isPending = Boolean(p2.bonus_pp_pending);
    const hasOrb =
      isPending ||
      (p2.extra_pp_available !== undefined
        ? Boolean(p2.extra_pp_available)
        : Boolean(p2.bonus_pp_early_available));

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className =
      "bonus-plaque" +
      (hasOrb ? " has-orb" : "") +
      (canUse ? " ready" : "") +
      (canCancel ? " can-cancel" : "");
    btn.disabled = !(canUse || canCancel);
    btn.title = isPending ? t("bonusPendingTitle") : t("bonusTitle");
    btn.innerHTML = `
      <span class="bonus-plaque-frame"><span class="bonus-plaque-fill"></span></span>
      <span class="bonus-orb-socket ${hasOrb ? "has-orb" : ""} ${isPending ? "is-pending" : ""}">
        <span class="bonus-orb-core"></span>
      </span>
      <span class="bonus-plaque-txt">${escapeHtml(t("bonusBtnLabel"))}</span>
    `;
    if (canCancel) {
      btn.addEventListener("click", () => sendAction({ action_type: "CANCEL_BONUS_PP", player: 1 }));
    } else if (canUse) {
      btn.addEventListener("click", () => sendAction({ action_type: "USE_BONUS_PP", player: 1 }));
    }
    targetSlot.appendChild(btn);
  }

  function renderHand(container, p, faceUp, isActiveOwner) {
    const prevScroll = container.scrollLeft;
    container.innerHTML = "";
    requestAnimationFrame(() => {
      if (container.scrollWidth > container.clientWidth) container.scrollLeft = prevScroll;
    });
    const fusibleByHost = new Map();
    if (isActiveOwner) {
      for (const opt of state.fusible_options || []) {
        fusibleByHost.set(opt.host_index, opt);
      }
    }

    p.hand.forEach((c, idx) => {
      const el = document.createElement("div");
      el.className = "sv-hand-card";
      el.dataset.hidx = String(idx);
      el.dataset.owner = String(p.player_id);

      if (!faceUp || c.hidden) {
        el.classList.add("is-face-down");
        el.innerHTML = `<img class="sv-card-back-img" src="${cardBackUrl(p)}" alt="BYD" />`;
        container.appendChild(el);
        return;
      }

      const playActs = isActiveOwner
        ? findLegalActions((a) => a.action_type === "PLAY_CARD" && a.hand_index === idx)
        : [];
      const playable = state.phase === "MAIN" && playActs.length > 0;
      const fuseOpt = fusibleByHost.get(idx);
      const isSelected = pending && pending.handIndex === idx && isActiveOwner;
      const handTargetable = isHandCardTargetable(p.player_id, idx);

      if (handTargetable) {
        el.classList.add("targetable");
      } else if (playable) {
        el.classList.add(c.yellow_active || c.enhance_active ? "enhance-ready" : "playable");
      } else if (fuseOpt && state.phase === "MAIN") {
        el.classList.add("fusible-ready");
      }
      if (isSelected) el.classList.add("selected");
      if (pinnedTip && pinnedTip.kind === "hand" && pinnedTip.pid === p.player_id && pinnedTip.idx === idx) {
        el.classList.add("touch-preview");
      }

      const effCost = c.effective_cost ?? c.cost;
      const baseCost = c.base_cost ?? c.cost;
      const showModCost = !c.enhance_active && (effCost !== baseCost || Boolean(c.alt_play_mode));
      const fuseHtml = fuseOpt ? `<button class="hc-fuse-btn" title="${escapeHtml(t("fuseTitle"))}">${escapeHtml(t("fuseBtn"))}</button>` : "";
      const costCls = c.alt_play_mode
        ? "alt"
        : effCost < baseCost
        ? "cost-down"
        : effCost > baseCost
        ? "cost-up"
        : "";
      const modCostHtml = showModCost ? `<div class="hc-cost-mod ${costCls}">${effCost}</div>` : "";
      const altBadge =
        c.alt_play_mode === "ACCELERATE"
          ? `<span class="hc-alt-tag">${escapeHtml(t("accelBadge"))}</span>`
          : c.alt_play_mode === "CRYSTALLIZE"
          ? `<span class="hc-alt-tag">${escapeHtml(t("crystBadge"))}</span>`
          : "";

      el.setAttribute("draggable", "false");
      el.innerHTML = `
        <img class="sv-full-card-img" src="${cardImgUrl(c.base_id, false)}" alt="${escapeHtml(c.name)}" draggable="false" />
        ${modCostHtml}
        ${altBadge}
        ${fuseHtml}
      `;

      el.addEventListener("mouseenter", () => {
        if (!isTouchPreviewMode() && !pinnedTip) showCardTooltip(c, { ownerPid: p.player_id });
      });
      el.addEventListener("mouseleave", () => {
        if (!isTouchPreviewMode() && !pinnedTip) hideTooltip();
      });
      el.addEventListener("pointerdown", (ev) => {
        if (ev.pointerType === "mouse" && ev.button !== 0) return;
        if (!playable || state.phase !== "MAIN" || pending || handTargetable) return;
        if (ev.target.closest(".hc-fuse-btn")) return;
        if (dragState) cleanupDrag(dragState.started);
        const hasModes = Boolean(c.modes && c.modes.length > 0);
        const isSingleBoardTargetOnly =
          !hasModes &&
          playActs.length > 0 &&
          playActs.every((a) => a.target_id != null && a.target_id_2 == null && a.hand_target_index == null);
        dragState = {
          mode: "hand",
          pointerId: ev.pointerId,
          pointerType: ev.pointerType || "",
          startX: ev.clientX,
          startY: ev.clientY,
          started: false,
          srcEl: el,
          pid: p.player_id,
          idx,
          card: c,
          playActs,
          singleTargets: isSingleBoardTargetOnly ? new Set(playActs.map((a) => a.target_id)) : new Set(),
        };
      });
      el.addEventListener("click", (ev) => {
        if (isHandCardTargetable(p.player_id, idx)) {
          ev.stopPropagation();
          handleHandTargetClick(p.player_id, idx);
          return;
        }
        if (isSelected && pending && (pending.kind === "play_target" || pending.kind === "play_target_2" || pending.kind === "play_hand_target")) {
          pending = null;
          hideTargetArrow();
          hideTooltip();
          render();
          return;
        }
        if (ev.target.classList.contains("hc-fuse-btn") && fuseOpt) {
          ev.stopPropagation();
          hideTooltip();
          openFusionModal(fuseOpt, p);
          return;
        }
        ev.stopPropagation();
        if (pinnedTip && pinnedTip.kind === "hand" && pinnedTip.pid === p.player_id && pinnedTip.idx === idx) {
          hideTooltip();
          return;
        }
        const canFuseNow = Boolean(fuseOpt && state.phase === "MAIN");
        const actions = [];
        if (canFuseNow) {
          actions.push({
            label: t("ttFuseBtn"),
            cls: "tt-act-fuse",
            onClick: () => {
              hideTooltip();
              openFusionModal(fuseOpt, p);
            },
          });
        }
        document.querySelectorAll(".sv-hand-card.touch-preview").forEach((n) => n.classList.remove("touch-preview"));
        el.classList.add("touch-preview");
        pinnedTip = { kind: "hand", pid: p.player_id, idx };
        showCardTooltip(c, {
          interactive: true,
          actions,
          hint: playable ? t("ttDragHint") : "",
          ownerPid: p.player_id,
        });
      });

      container.appendChild(el);
    });
  }

  function renderBoard(container, p, isActiveOwner) {
    container.innerHTML = "";

    p.board.forEach((u) => {
      const el = document.createElement("div");
      el.className = "unit-token";
      el.dataset.iid = String(u.instance_id);
      el.setAttribute("draggable", "false");
      const { kwSet: kws } = normKeywords(u);

      if (u.card_type !== "FOLLOWER") el.classList.add("amulet");
      if (u.super_evolved) {
        el.classList.add("super-evolved");
        if (state.phase === "MAIN" && state.active_player === p.player_id) {
          el.classList.add("sevo-turn-immune");
        }
      } else if (u.evolved) {
        el.classList.add("evolved");
      }
      if (kws.has("AMBUSH")) el.classList.add("ambush");

      const atkActs = isActiveOwner
        ? findLegalActions((a) => a.action_type === "ATTACK" && a.source_id === u.instance_id)
        : [];
      const evoActs = isActiveOwner
        ? findLegalActions((a) => a.action_type === "EVOLVE" && a.source_id === u.instance_id)
        : [];
      const sevoActs = isActiveOwner
        ? findLegalActions((a) => a.action_type === "SUPER_EVOLVE" && a.source_id === u.instance_id)
        : [];
      const engageActs = isActiveOwner
        ? findLegalActions((a) => a.action_type === "ENGAGE" && a.source_id === u.instance_id)
        : [];

      // Mutually-exclusive Shadowverse attack/engage aura derived from legal actions:
      // Green = can attack enemy leader; Yellow = can only attack enemy followers (Rush); Cyan = Engage amulet.
      const canHitLeader = atkActs.some((a) => a.target_id === -1);
      if (state.phase === "MAIN" && atkActs.length > 0 && !pending) {
        el.classList.add(canHitLeader ? "can-attack-leader" : "can-attack-rush");
      } else if (state.phase === "MAIN" && engageActs.length > 0 && !pending) {
        el.classList.add("can-engage");
      }

      const isSelected = pending && pending.sourceId === u.instance_id;
      if (isSelected) el.classList.add("selected");

      const targetable = isUnitTargetable(u.instance_id);
      if (targetable) {
        el.classList.add("targetable");
        if (pending && pending.kind === "pick_evo_unit") {
          el.classList.add(pending.evoType === "SUPER_EVOLVE" ? "pick-sevo-target" : "pick-evo-target");
        }
      }

      // Iconic keyword visual overlays
      const wardOverlay = kws.has("WARD") && !kws.has("AMBUSH") && !kws.has("INTIMIDATE") ? `<div class="ward-shield-overlay"></div>` : "";
      const barrierOverlay = kws.has("BARRIER") ? `<div class="barrier-aura-overlay"></div>` : "";

      const iconDots = [];
      if (kws.has("BANE")) iconDots.push(`<span class="kw-icon-dot bane" title="毁灭">💀</span>`);
      if (kws.has("DRAIN")) iconDots.push(`<span class="kw-icon-dot drain" title="虹吸">♥</span>`);
      if (kws.has("STORM")) iconDots.push(`<span class="kw-icon-dot storm" title="疾驰">⚡</span>`);
      else if (kws.has("RUSH")) iconDots.push(`<span class="kw-icon-dot rush" title="突进">»</span>`);
      if (kws.has("AURA")) iconDots.push(`<span class="kw-icon-dot aura" title="灵气">✦</span>`);
      if (kws.has("INTIMIDATE")) iconDots.push(`<span class="kw-icon-dot intim" title="威慑">◈</span>`);
      if (kws.has("LURE_ONLY")) iconDots.push(`<span class="kw-icon-dot lure" title="对手能力只能选择本卡">◎</span>`);

      const amuletBadge =
        u.stack_count > 0
          ? `<div class="token-stack-badge">${kws.has("EARTH_SIGIL") ? t("earthShort") : t("evidShort")} ${u.stack_count}</div>`
          : u.countdown
          ? `<div class="token-cd-badge">${t("cdLbl")} ${u.countdown}</div>`
          : "";

      const defCls = u.life < u.max_life ? " is-damaged" : (u.life > u.max_life ? " is-buffed" : "");
      const statsHtml =
        u.card_type === "FOLLOWER"
          ? `<div class="token-atk">${u.atk}</div>
             <div class="token-def${defCls}">${u.life}</div>
             ${iconDots.length ? `<div class="token-kw-icons">${iconDots.join("")}</div>` : ""}`
          : amuletBadge;

      const evoCrown = u.super_evolved
        ? `<svg class="evo-crown sevo-crown" viewBox="0 0 180 42" aria-hidden="true">
             <defs>
               <linearGradient id="sevoWingG" x1="0%" y1="0%" x2="100%" y2="0%">
                 <stop offset="0%" stop-color="#67e8f9"/>
                 <stop offset="32%" stop-color="#f0abfc"/>
                 <stop offset="50%" stop-color="#fef08a"/>
                 <stop offset="68%" stop-color="#e879f9"/>
                 <stop offset="100%" stop-color="#38bdf8"/>
               </linearGradient>
             </defs>
             <path d="M8 38 L22 14 L46 25 L64 9 L90 22 L116 9 L134 25 L158 14 L172 38 L146 33 L122 24 L90 34 L58 24 L34 33 Z" fill="url(#sevoWingG)" stroke="#ffffff" stroke-width="1.6"/>
             <polygon points="90,2 99,16 90,28 81,16" fill="#fffbeb" stroke="#e879f9" stroke-width="1.6"/>
             <polygon points="48,11 55,22 45,27" fill="#a5f3fc"/>
             <polygon points="132,11 125,22 135,27" fill="#f5d0fe"/>
           </svg>
           <div class="sevo-side-fin left" aria-hidden="true"></div>
           <div class="sevo-side-fin right" aria-hidden="true"></div>`
        : u.evolved
        ? `<svg class="evo-crown normal-evo-crown" viewBox="0 0 120 32" aria-hidden="true">
             <defs>
               <linearGradient id="evoWingG" x1="0%" y1="0%" x2="100%" y2="0%">
                 <stop offset="0%" stop-color="#38bdf8"/>
                 <stop offset="50%" stop-color="#f0abfc"/>
                 <stop offset="100%" stop-color="#818cf8"/>
               </linearGradient>
             </defs>
             <path d="M22 29 L37 9 L53 21 L60 12 L67 21 L83 9 L98 29 L80 24 L60 28 L40 24 Z" fill="url(#evoWingG)" stroke="#f8fafc" stroke-width="1.4"/>
             <polygon points="60,4 66,14 60,23 54,14" fill="#fef9c3" stroke="#c084fc" stroke-width="1.2"/>
           </svg>`
        : "";

      el.innerHTML = `
        ${wardOverlay}
        ${barrierOverlay}
        ${evoCrown}
        <div class="unit-frame">
          <img class="unit-art" src="${cardArtUrl(u.base_id, Boolean(u.evolved || u.super_evolved))}" alt="${escapeHtml(u.name)}" draggable="false" />
        </div>
        ${statsHtml}
      `;

      el.addEventListener("mouseenter", () => {
        if (!isTouchPreviewMode() && !pinnedTip) showCardTooltip(u, { ownerPid: p.player_id });
      });
      el.addEventListener("mouseleave", () => {
        if (!isTouchPreviewMode() && !pinnedTip) hideTooltip();
      });

      el.addEventListener("pointerdown", (ev) => {
        if (ev.pointerType === "mouse" && ev.button !== 0) return;
        if (!isActiveOwner || state.phase !== "MAIN" || pending || atkActs.length === 0) return;
        if (dragState) cleanupDrag(dragState.started);
        const r = el.getBoundingClientRect();
        dragState = {
          mode: "attack",
          pointerId: ev.pointerId,
          pointerType: ev.pointerType || "",
          startX: ev.clientX,
          startY: ev.clientY,
          startCx: r.left + r.width / 2,
          startCy: r.top + r.height / 2,
          started: false,
          srcEl: el,
          pid: p.player_id,
          sourceId: u.instance_id,
          validTargets: new Set(atkActs.map((a) => a.target_id)),
        };
      });

      el.addEventListener("click", (ev) => {
        if (targetable) {
          ev.stopPropagation();
          hideTooltip();
          handleUnitTargetClick(u.instance_id);
          return;
        }
        ev.stopPropagation();
        if (pinnedTip && pinnedTip.kind === "unit" && pinnedTip.iid === u.instance_id) {
          hideTooltip();
          return;
        }
        const actions = [];
        if (isActiveOwner && state.phase === "MAIN") {
          if (evoActs.length) {
            actions.push({
              label: t("evoPop"),
              cls: "tt-act-evo",
              onClick: () => {
                hideTooltip();
                handleEvolveClick(p.player_id, u, "EVOLVE", evoActs);
              },
            });
          }
          if (sevoActs.length) {
            actions.push({
              label: t("sevoPop"),
              cls: "tt-act-sevo",
              onClick: () => {
                hideTooltip();
                handleEvolveClick(p.player_id, u, "SUPER_EVOLVE", sevoActs);
              },
            });
          }
          if (engageActs.length) {
            const costLbl = u.engage_cost > 0 ? ` (${u.engage_cost}PP)` : "";
            actions.push({
              label: `${t("engPop")}${costLbl}`,
              cls: "tt-act-eng",
              onClick: () => {
                hideTooltip();
                handleEngageClick(p.player_id, u, engageActs);
              },
            });
          }
        }
        pinnedTip = { kind: "unit", iid: u.instance_id };
        showCardTooltip(u, { interactive: true, actions, ownerPid: p.player_id });
      });

      container.appendChild(el);
    });
  }

  function _startPlayTargetPending(pid, handIdx, card, matchedActs, modeIndex) {
    if (
      matchedActs.length === 1 &&
      matchedActs[0].target_id == null &&
      matchedActs[0].hand_target_index == null
    ) {
      sendAction(matchedActs[0]);
      return;
    }
    const handOpts = matchedActs
      .map((a) => a.hand_target_index)
      .filter((x) => x !== null && x !== undefined);
    if (handOpts.length > 0) {
      pending = {
        kind: "play_hand_target",
        player: pid,
        handIndex: handIdx,
        modeIndex,
        validHandTargets: new Set(handOpts),
      };
      setPrompt(t("promptHandTarget", card.name));
      render();
      return;
    }
    const needsTwo = matchedActs.some((a) => a.target_id_2 != null);
    const firstTargets = new Set();
    matchedActs.forEach((a) => {
      if (a.target_id != null) firstTargets.add(a.target_id);
      if (a.target_id_2 != null) firstTargets.add(a.target_id_2);
    });
    pending = {
      kind: needsTwo ? "play_target_2" : "play_target",
      player: pid,
      handIndex: handIdx,
      modeIndex,
      pickedFirst: null,
      validTargets: firstTargets,
    };
    setPrompt(needsTwo ? t("promptPlay2First", card.name) : t("promptPlayTarget", card.name));
    render();
  }

  function handleHandCardClick(pid, handIdx, card, playActs) {
    if (card.modes && card.modes.length > 0) {
      openModeModal(pid, handIdx, card, playActs);
      return;
    }
    _startPlayTargetPending(pid, handIdx, card, playActs, null);
  }

  function openModeModal(pid, handIdx, card, playActs) {
    $("mode-title").textContent = t("promptModeTitle", card.name);
    const box = $("mode-options");
    box.innerHTML = "";
    let pickedModeIdx = null;
    const confirmBtn = $("btn-mode-confirm");
    if (confirmBtn) confirmBtn.disabled = true;

    card.modes.forEach((label, mIdx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sv-mode-row";
      btn.innerHTML = `
        <span class="sv-mode-lamp" aria-hidden="true"></span>
        <span class="sv-mode-badge">${escapeHtml(t("modeBadge", mIdx + 1))}</span>
        <span class="sv-mode-text">${escapeHtml(label)}</span>
      `;
      btn.addEventListener("click", () => {
        if (pickedModeIdx === mIdx) {
          pickedModeIdx = null;
        } else {
          pickedModeIdx = mIdx;
        }
        box.querySelectorAll(".sv-mode-row").forEach((r, i) => r.classList.toggle("is-selected", i === pickedModeIdx));
        if (confirmBtn) confirmBtn.disabled = pickedModeIdx === null;
      });
      box.appendChild(btn);
    });
    if (confirmBtn) {
      confirmBtn.onclick = () => {
        if (pickedModeIdx === null) return;
        const mIdx = pickedModeIdx;
        $("mode-modal").classList.add("hidden");
        const matched = playActs.filter((a) => a.mode_index === mIdx);
        if (matched.length > 0) {
          _startPlayTargetPending(pid, handIdx, card, matched, mIdx);
        }
      };
    }
    $("mode-modal").classList.remove("hidden");
  }

  function handleHandTargetClick(ownerPid, handTargetIdx) {
    if (!pending) return;
    if (pending.kind === "choice_hand" && pending.handOptByKey) {
      const optId = pending.handOptByKey.get(`${ownerPid}:${handTargetIdx}`);
      if (optId) {
        sendAction({ action_type: "CHOOSE", player: pending.player, option_id: optId });
      }
      return;
    }
    if (pending.kind !== "play_hand_target") return;
    sendAction({
      action_type: "PLAY_CARD",
      player: pending.player,
      hand_index: pending.handIndex,
      hand_target_index: handTargetIdx,
      mode_index: pending.modeIndex,
    });
  }

  function handleEvolveClick(pid, unit, evoType, acts) {
    if (acts.length === 1 && acts[0].target_id == null) {
      sendAction(acts[0]);
      return;
    }
    const needsTwo = acts.some((a) => a.target_id_2 != null);
    const firstTargets = new Set();
    acts.forEach((a) => {
      if (a.target_id != null) firstTargets.add(a.target_id);
      if (a.target_id_2 != null) firstTargets.add(a.target_id_2);
    });
    pending = {
      kind: needsTwo ? "sevo_target_2" : "evo_target",
      player: pid,
      evoType,
      sourceId: unit.instance_id,
      acts,
      pickedFirst: null,
      validTargets: firstTargets,
    };
    setPrompt(
      needsTwo
        ? t("promptSevo1", unit.name)
        : t("promptEvoTarget", unit.name, evoType === "EVOLVE")
    );
    render();
  }

  function handleEngageClick(pid, unit, acts) {
    if (acts.length === 1 && acts[0].target_id == null) {
      sendAction(acts[0]);
      return;
    }
    pending = {
      kind: "engage_target",
      player: pid,
      sourceId: unit.instance_id,
      validTargets: new Set(acts.map((a) => a.target_id)),
    };
    setPrompt(t("promptEngTarget", unit.name));
    render();
  }

  function handleLeaderClick(leaderPid) {
    if (!pending) return;
    if (pending.kind === "choice_board" && pending.leaderOptByPid) {
      const optId = pending.leaderOptByPid.get(leaderPid);
      if (optId) {
        sendAction({ action_type: "CHOOSE", player: pending.player, option_id: optId });
      }
      return;
    }
    if (
      pending.kind === "attack" ||
      pending.kind === "play_target" ||
      pending.kind === "play_target_2" ||
      pending.kind === "engage_target" ||
      pending.kind === "evo_target" ||
      pending.kind === "sevo_target_2"
    ) {
      hideTooltip();
      handleUnitTargetClick(-1);
    }
  }

  function handleUnitTargetClick(targetId) {
    if (!pending) return;
    if (pending.kind === "choice_board" && pending.boardOptByEntity) {
      const optId = pending.boardOptByEntity.get(targetId);
      if (optId) {
        sendAction({ action_type: "CHOOSE", player: pending.player, option_id: optId });
      }
      return;
    }
    if (pending.kind === "attack") {
      sendAction({ action_type: "ATTACK", player: pending.player, source_id: pending.sourceId, target_id: targetId });
    } else if (pending.kind === "play_target") {
      sendAction({
        action_type: "PLAY_CARD",
        player: pending.player,
        hand_index: pending.handIndex,
        target_id: targetId,
        mode_index: pending.modeIndex,
      });
    } else if (pending.kind === "play_target_2") {
      if (pending.pickedFirst === null) {
        pending.pickedFirst = targetId;
        pending.validTargets.delete(targetId);
        setPrompt(t("promptPlay2Second"));
        render();
      } else {
        sendAction({
          action_type: "PLAY_CARD",
          player: pending.player,
          hand_index: pending.handIndex,
          target_id: pending.pickedFirst,
          target_id_2: targetId,
          mode_index: pending.modeIndex,
        });
      }
    } else if (pending.kind === "pick_evo_unit") {
      const ownerP = state.players[pending.player];
      const unit = ownerP && (ownerP.board || []).find((x) => x.instance_id === targetId);
      const matchedActs = (pending.acts || []).filter((a) => a.source_id === targetId);
      if (unit && matchedActs.length) {
        handleEvolveClick(pending.player, unit, pending.evoType, matchedActs);
      }
    } else if (pending.kind === "engage_target") {
      sendAction({ action_type: "ENGAGE", player: pending.player, source_id: pending.sourceId, target_id: targetId });
    } else if (pending.kind === "evo_target") {
      sendAction({ action_type: pending.evoType, player: pending.player, source_id: pending.sourceId, target_id: targetId });
    } else if (pending.kind === "sevo_target_2") {
      if (pending.pickedFirst === null) {
        pending.pickedFirst = targetId;
        pending.validTargets.delete(targetId);
        setPrompt(t("promptSevo2"));
        render();
      } else {
        sendAction({
          action_type: pending.evoType,
          player: pending.player,
          source_id: pending.sourceId,
          target_id: pending.pickedFirst,
          target_id_2: targetId,
        });
      }
    }
  }

  // ---- Fusion Modal ----
  function openFusionModal(opt, player) {
    fusionCtx = { opt, player, picked: new Set() };
    $("fusion-title").textContent = t("fuseModalTitle", opt.host_name);
    $("fusion-hint").textContent = opt.multi_select
      ? t("fuseHintMulti")
      : t("fuseHintSingle");
    renderFusionItems();
    $("fusion-modal").classList.remove("hidden");
  }

  function renderFusionItems() {
    const { opt, player, picked } = fusionCtx;
    const box = $("fusion-materials");
    box.innerHTML = "";
    opt.valid_material_indices.forEach((mi) => {
      const c = player.hand[mi];
      const div = document.createElement("div");
      div.className = "mulligan-item" + (picked.has(mi) ? " fuse-picked" : "");
      div.innerHTML = `
        <img src="${cardImgUrl(c.base_id, false)}" alt="${escapeHtml(c.name)}" />
        <div class="m-label">${escapeHtml(c.name)} <span style="white-space:nowrap">(${c.cost}${t("costUnit")})</span></div>
        <div class="m-tag">${picked.has(mi) ? t("pickedMat") : t("clickPick")}</div>
      `;
      div.addEventListener("click", () => {
        const wasPicked = picked.has(mi);
        if (!opt.multi_select) picked.clear();
        if (!wasPicked) picked.add(mi);
        else if (opt.multi_select) picked.delete(mi);
        renderFusionItems();
      });
      box.appendChild(div);
    });

    const selectedCards = Array.from(picked).map((i) => player.hand[i]);
    const totalCost = selectedCards.reduce((s, c) => s + c.cost, 0);
    let preview = "";
    if (selectedCards.length > 0) {
      if (opt.host_base_id === 90071210) preview = "将变身为：攻击创造物 (3费 5/1 突进)";
      else if (opt.host_base_id === 90071220) preview = "将变身为：城堡创造物 (3费 1/5 守护)";
      else if (opt.host_base_id === 90072110 || opt.host_base_id === 90072120) {
        const res = totalCost <= 1 ? "毁灭创造物α (5费 3/5 回血3)" : totalCost === 2 ? "毁灭创造物β (5费 4/4 打脸3)" : "毁灭创造物γ (5费 5/3 清场3)";
        preview = `素材总费用 ${totalCost} → 变身为：${res}`;
      } else if (opt.host_base_id === 90073110) {
        preview = "融合至毁灭创造物α（集齐 β 与 γ 后变身为 卓越创造物Ω 10/10！）";
      }
    }
    $("fusion-preview").textContent = preview;
    $("btn-fusion-confirm").disabled = selectedCards.length === 0;
  }

  // ---- Mulligan & GameOver ----
  function renderMulliganModal() {
    const modal = $("mulligan-modal");
    if (state.phase !== "MULLIGAN") {
      modal.classList.add("hidden");
      mulliganPicked.clear();
      return;
    }
    const mp = state.mulligan_player;
    if ((isPvpMode() && mp !== mySeat()) || (isAiMode() && mp === aiSeat())) {
      modal.classList.add("hidden");
      return;
    }
    const p = state.players[mp];
    $("mulligan-title").textContent = t("mulliganTitle", p.name);
    const mCard = modal.querySelector(".modal-card");
    if (mCard) {
      mCard.style.setProperty("--mull-bg", `url('${OF.bgSmall(p.craft)}')`);
      mCard.style.setProperty("--mull-bust", `url('${leaderFaceUrl(p)}')`);
      mCard.style.setProperty("--c", OF.color(p.craft));
    }
    const box = $("mulligan-cards");
    box.innerHTML = "";
    p.hand.forEach((c, idx) => {
      if (c.hidden) return;
      const div = document.createElement("div");
      div.className = "mulligan-item" + (mulliganPicked.has(idx) ? " picked" : "");
      div.innerHTML = `
        <img src="${cardImgUrl(c.base_id, false)}" alt="${escapeHtml(c.name)}" />
        <div class="m-label">${escapeHtml(c.name)} <span style="white-space:nowrap">(${c.cost}${t("costUnit")})</span></div>
        <div class="m-tag">${mulliganPicked.has(idx) ? t("mullReplace") : t("mullKeep")}</div>
      `;
      div.addEventListener("mouseenter", () => { if (!isTouchPreviewMode() && !pinnedTip) showCardTooltip(c, { aboveModal: true }); });
      div.addEventListener("mouseleave", () => { if (!isTouchPreviewMode() && !pinnedTip) hideTooltip(); });
      div.addEventListener("click", () => {
        if (mulliganPicked.has(idx)) mulliganPicked.delete(idx);
        else mulliganPicked.add(idx);
        renderMulliganModal();
      });
      box.appendChild(div);
    });
    modal.classList.remove("hidden");
  }

  function renderGameOverModal() {
    const modal = $("gameover-modal");
    if (state.phase !== "GAME_OVER") {
      modal.classList.add("hidden");
      return;
    }
    const winner = state.players[state.winner];
    const emb = $("gameover-emblem");
    if (emb) {
      const lostSide = (isPvpMode() && state.winner !== mySeat()) || (isAiMode() && state.winner !== humanSeat());
      emb.textContent = lostSide ? "DEFEAT" : "VICTORY";
      emb.classList.toggle("defeat", lostSide);
    }
    $("gameover-title").textContent = t("winTitle", winner ? winner.name : "");
    $("gameover-reason").textContent = state.win_reason || "";
    const art = $("gameover-art");
    if (art && winner) {
      const lost = (isPvpMode() && state.winner !== mySeat()) || (isAiMode() && state.winner !== humanSeat());
      const focus = lost ? state.players[isAiMode() ? humanSeat() : mySeat()] : winner;
      const fcId = resolvePlayerCosmetics(focus).leader_id;
      const defLid = WB?.defaultLeaderByCraft?.[String(focus.craft || "PORTAL").toUpperCase()];
      const goSrc = (fcId && defLid && fcId !== defLid) ? leaderFaceUrl(focus) : OF.bust(focus.craft, true);
      art.style.setProperty("--go-bg", `url('${OF.bgSmall(focus.craft)}')`);
      art.innerHTML = `<img class="go-bust" src="${goSrc}" alt="" />`;
      art.classList.toggle("lost", lost);
    }
    modal.classList.remove("hidden");
  }

  function renderLog() {
    const box = $("battle-log");
    box.innerHTML = "";
    for (const item of state.log || []) {
      const div = document.createElement("div");
      div.className = `log-item ${item.kind || ""}`;
      div.textContent = item.text;
      box.appendChild(div);
    }
    box.scrollTop = box.scrollHeight;
  }

  // ---- Controls & Hotkeys ----
  function toggleLog() {
    $("log-drawer").classList.toggle("hidden");
  }
  async function doUndo() {
    if (!state || !state.can_undo) return;
    try {
      clearAiTimer();
      flushActiveVfx();
      vfxBusyUntil = 0;
      pending = null;
      modeSelectCtx = null;
      closeChoiceModal();
      state = await apiPost(withRoom("/api/undo"));
      $("menu-modal").classList.add("hidden");
      render();
      scheduleAiTurn();
    } catch (e) {
      setPrompt("⚠ " + e.message);
    }
  }
  async function startNewGame() {
    try {
      clearAiTimer();
      flushActiveVfx();
      vfxBusyUntil = 0;
      pending = null;
      modeSelectCtx = null;
      closeChoiceModal();
      mulliganPicked.clear();
      $("menu-modal").classList.add("hidden");
      const d0Id = $("deck0-select").value;
      const d1Id = $("deck1-select").value;
      const d0Obj = decks.find((d) => d.id === d0Id);
      const d1Obj = decks.find((d) => d.id === d1Id);
      const modeVal = $("menu-mode-select") ? $("menu-mode-select").value : "2p";
      const aiSeatVal = modeVal === "ai_p1" ? 1 : modeVal === "ai_p2" ? 0 : null;
      const body = { deck0_id: d0Id, deck1_id: d1Id, ai_seat: aiSeatVal };
      if (d0Obj && !d0Obj.is_preset) {
        body.deck0 = { id: d0Obj.id, name: d0Obj.name, craft: d0Obj.craft, format: d0Obj.format, cards: d0Obj.cards };
      }
      if (d1Obj && !d1Obj.is_preset) {
        body.deck1 = { id: d1Obj.id, name: d1Obj.name, craft: d1Obj.craft, format: d1Obj.format, cards: d1Obj.cards };
      }
      if (aiSeatVal === 0) {
        body.cosmetics1 = seatCosmeticsPayload(d1Obj?.craft || "PORTAL", 1);
      } else if (aiSeatVal === 1) {
        body.cosmetics0 = seatCosmeticsPayload(d0Obj?.craft || "PORTAL", 0);
      } else {
        body.cosmetics0 = seatCosmeticsPayload(d0Obj?.craft || "PORTAL", 0);
      }
      state = await apiPost(withRoom("/api/new_game"), body);
      lastSeenEventId = (state.events && state.events.length) ? state.events[state.events.length - 1].id : 0;
      try { sessionStorage.removeItem(vsIntroKey()); } catch {}
      stageCraftKey = "";
      render();
      scheduleAiTurn();
    } catch (e) {
      setPrompt("⚠ " + e.message);
    }
  }

  $("btn-end-turn").addEventListener("click", () => {
    if (!state || state.phase !== "MAIN") return;
    if (isPvpMode() && state.active_player !== mySeat()) return;
    if (isAiMode() && (state.active_player !== humanSeat() || decisionPlayerId() !== humanSeat())) return;
    sendAction({ action_type: "END_TURN", player: state.active_player });
  });
  $("btn-cancel-mode").addEventListener("click", () => {
    cancelActiveSelection();
  });
  $("btn-choice-cancel")?.addEventListener("click", () => {
    cancelActiveSelection();
  });
  $("stage")?.addEventListener("click", (ev) => {
    const ttOpen = $("card-tooltip") && !$("card-tooltip").classList.contains("hidden");
    const hasPending = Boolean(pending && !pending.nonCancellable);
    const hasChoice = Boolean(state && state.phase === "AWAITING_CHOICE" && state.can_cancel_choice);
    if (!ttOpen && !hasPending && !hasChoice) return;
    if (
      ev.target.closest(
        ".card-tooltip, .unit-token, .sv-hand-card, .crest-medallion, .leader-portrait, .wing-orb-ring, .top-evo-socket, .counter-pill, .bonus-plaque, button, select, a, .modal-card, .log-drawer, .icon-plate"
      )
    ) {
      return;
    }
    if (ttOpen) hideTooltip();
    if (hasPending || hasChoice) cancelActiveSelection();
  });
  $("btn-stats-close")?.addEventListener("click", () => {
    activeStatsPid = null;
    $("stats-modal")?.classList.add("hidden");
    hideTooltip();
  });
  $("stats-modal")?.addEventListener("click", (ev) => {
    if (ev.target === $("stats-modal")) {
      activeStatsPid = null;
      $("stats-modal")?.classList.add("hidden");
      hideTooltip();
    } else if (!ev.target.closest(".stats-thumb, .card-tooltip")) {
      hideTooltip();
    }
  });
  $("stage")?.addEventListener("contextmenu", (ev) => {
    if ((pending && !pending.nonCancellable) || (state && state.phase === "AWAITING_CHOICE" && state.can_cancel_choice)) {
      ev.preventDefault();
      cancelActiveSelection();
    }
  });

  // Exit Match Modal (Always accessible!)
  function openExitModal() {
    $("menu-modal").classList.add("hidden");
    const desc = $("exit-modal-desc");
    if (desc) desc.textContent = isPvpMode() ? t("exitModalPvpDesc") : t("exitModalDesc");
    $("exit-modal").classList.remove("hidden");
  }
  $("btn-exit-match")?.addEventListener("click", openExitModal);
  $("btn-menu-exit")?.addEventListener("click", openExitModal);
  $("btn-exit-cancel")?.addEventListener("click", () => $("exit-modal").classList.add("hidden"));
  $("btn-exit-confirm")?.addEventListener("click", async () => {
    if (isPvpMode() && roomId && pvpToken) {
      try { await apiPost("/api/pvp/leave", { room_id: roomId, token: pvpToken }); } catch {}
    }
    window.location.href = "/";
  });
  $("btn-gameover-home")?.addEventListener("click", () => { window.location.href = "/"; });
  async function refreshDeckSelectors() {
    const deckRes = await apiGet(withLang("/api/decks"));
    const srvDecks = deckRes.decks || [];
    const presets = srvDecks.filter((d) => d.is_preset);
    const byId = new Map();
    for (const d of srvDecks.filter((x) => !x.is_preset)) byId.set(d.id, d);
    for (const d of loadLocalUserDecks()) {
      const prev = byId.get(d.id);
      if (!prev || (d.updated_at || 0) >= (prev.updated_at || 0)) byId.set(d.id, d);
    }
    const merged = [...byId.values(), ...presets];
    decks = merged.filter((d) => d.battle_ready !== false && (!d.cards || d.cards.length === 40));
    const optsHtml = decks.map((d) => {
      const prefix = d.is_preset ? t("tagPreset") : t("tagMine");
      const suffix = d.craft_cn ? ` (${d.craft_cn})` : "";
      return `<option value="${escapeHtml(d.id)}">${escapeHtml(prefix + d.name + suffix)}</option>`;
    }).join("");
    for (const selId of ["deck0-select", "deck1-select"]) {
      $(selId).innerHTML = optsHtml;
    }
    if (state) {
      if (decks.some((d) => d.id === state.deck0_id)) $("deck0-select").value = state.deck0_id;
      if (decks.some((d) => d.id === state.deck1_id)) $("deck1-select").value = state.deck1_id;
    }
    const modeRow = $("menu-ai-mode-row");
    if (modeRow) modeRow.classList.toggle("hidden", isPvpMode());
    const modeSel = $("menu-mode-select");
    if (modeSel && state) {
      if (state.ai_seat === 1) modeSel.value = "ai_p1";
      else if (state.ai_seat === 0) modeSel.value = "ai_p2";
      else modeSel.value = "2p";
    }
    if ($("menu-room-id")) $("menu-room-id").textContent = roomId;
  }

  async function switchLanguage(nextLang) {
    const norm = normalizeLang(nextLang);
    if (norm === currentLang) return;
    currentLang = norm;
    try { localStorage.setItem(LS_LANG_KEY, currentLang); } catch {}
    applyI18n();
    try {
      const [cfg, st] = await Promise.all([
        apiGet(withLang("/api/config")).catch(() => ({})),
        apiGet(withRoom("/api/state")),
      ]);
      runtimeCfg = { ...runtimeCfg, ...cfg };
      state = st;
      await refreshDeckSelectors();
      render();
    } catch (e) {
      setPrompt("⚠ " + e.message);
    }
  }

  $("lang-select")?.addEventListener("change", (ev) => switchLanguage(ev.target.value));
  $("menu-lang-select")?.addEventListener("change", (ev) => switchLanguage(ev.target.value));

  $("btn-copy-room")?.addEventListener("click", async () => {
    try {
      if (roomId === "default") {
        const res = await apiPost(withLang("/api/rooms"), { deck0_id: state?.deck0_id || "portal_puppet_artifact", deck1_id: state?.deck1_id || "sword_midrange" });
        roomId = res.room_id;
        state = res.state;
        const nextUrl = `${window.location.origin}/?room=${encodeURIComponent(roomId)}`;
        window.history.replaceState({}, "", nextUrl);
        if ($("menu-room-id")) $("menu-room-id").textContent = roomId;
        render();
      }
      const shareUrl = `${window.location.origin}/?room=${encodeURIComponent(roomId)}`;
      await navigator.clipboard.writeText(shareUrl);
      setPrompt(t("roomCopied", shareUrl));
      $("menu-modal").classList.add("hidden");
    } catch {
      setPrompt(t("roomManual", roomId));
    }
  });

  $("btn-new-room")?.addEventListener("click", async () => {
    try {
      const res = await apiPost(withLang("/api/rooms"), {});
      window.location.href = `/?room=${encodeURIComponent(res.room_id)}`;
    } catch (e) {
      setPrompt("⚠ " + e.message);
    }
  });

  $("btn-menu").addEventListener("click", async () => {
    try { await refreshDeckSelectors(); } catch {}
    $("menu-modal").classList.remove("hidden");
  });
  // ---- Cosmetics Customizer & Server Sync ----
  let cosState = { tab: "leaders", craft: "PORTAL", cat: "all", q: "" };

  async function syncLocalCosmetics(targetSeat) {
    if (!state) return;
    const pid = typeof targetSeat === "number" ? targetSeat : (isAiMode() ? humanSeat() : mySeat());
    const p = state.players[pid];
    if (!p) return;
    try {
      const fresh = await apiPost(withRoom("/api/cosmetics"), {
        seat: pid,
        cosmetics: seatCosmeticsPayload(p.craft, pid),
      });
      if (fresh && fresh.players) {
        state = fresh;
        render();
      }
    } catch {}
  }

  function _cosItemName(it) {
    if (!it) return "";
    if (currentLang === "en") return it.en || it.chs || it.id || "";
    if (currentLang === "ja") return it.ja || it.chs || it.id || "";
    return it.chs || it.en || it.id || "";
  }

  function _cosCatLabel(it) {
    if (!it) return "";
    if (currentLang === "en") return it.catEn || it.cat || "";
    if (currentLang === "ja") return it.catJa || it.cat || "";
    return it.catChs || it.cat || "";
  }

  function _updateCosCurrentBar() {
    const bar = $("cos-current-bar");
    if (!bar || !WB) return;
    const cr = cosState.craft || "PORTAL";
    const lid = localCosmetics.leaders[cr] || WB.defaultLeaderByCraft?.[cr] || "";
    const lInfo = WB.leaderInfo(cr, lid);
    const sid = localCosmetics.sleeve && localCosmetics.sleeve !== "auto" ? localCosmetics.sleeve : "";
    const sInfo = sid ? WB.sleeveById?.get(sid) : null;
    const lTxt = _cosItemName(lInfo) || lid;
    const sTxt = sInfo ? _cosItemName(sInfo) : t("cosDefaultSleeve");
    bar.innerHTML = `
      <span><b>${escapeHtml(t("cosCurLeader"))} (${escapeHtml(OF.craftName(cr, currentLang))}):</b> ${escapeHtml(lTxt)}</span>
      <span>· <b>${escapeHtml(t("cosCurSleeve"))}:</b> ${escapeHtml(sTxt)}</span>
    `;
  }

  function renderCosmeticsModal() {
    if (!WB) return;
    if (cosState.tab !== "sleeves" && cosState.tab !== "leaders") cosState.tab = "leaders";
    $("cos-tabs")?.querySelectorAll(".cos-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === cosState.tab);
    });
    const craftPills = $("cos-craft-pills");
    const catSel = $("cos-cat-select");
    const searchEl = $("cos-search");
    const grid = $("cos-grid");
    if (!grid) return;

    _updateCosCurrentBar();
    grid.innerHTML = "";

    if (cosState.tab === "leaders") {
      craftPills?.classList.remove("hidden");
      catSel?.classList.add("hidden");
      searchEl?.classList.add("hidden");
      if (craftPills) {
        craftPills.innerHTML = (OF?.CRAFT_ORDER || ["FOREST", "SWORD", "RUNE", "DRAGON", "ABYSS", "HAVEN", "PORTAL"])
          .map((cr) => `
            <button type="button" class="cos-craft-pill ${cr === cosState.craft ? "active" : ""}" data-craft="${cr}">
              <img src="${classIconUrl(cr)}" alt="" />
              <span>${escapeHtml(OF?.craftName(cr, currentLang) || cr)}</span>
            </button>
          `)
          .join("");
        craftPills.querySelectorAll(".cos-craft-pill").forEach((btn) => {
          btn.addEventListener("click", () => {
            cosState.craft = btn.dataset.craft;
            renderCosmeticsModal();
          });
        });
      }

      const activeId = localCosmetics.leaders[cosState.craft] || WB.defaultLeaderByCraft?.[cosState.craft] || "";
      const list = WB.leaders?.[cosState.craft] || [];
      for (const l of list) {
        const item = document.createElement("button");
        item.type = "button";
        item.className = `cos-item ${l.id === activeId ? "active" : ""}`;
        const label = _cosItemName(l);
        item.innerHTML = `
          <img loading="lazy" decoding="async" src="${WB.BASE}/leader-preview/${l.id}.webp" alt="${escapeHtml(label)}" />
          <div class="cos-item-name">${escapeHtml(label)}</div>
        `;
        item.addEventListener("click", () => {
          const next = { ...localCosmetics, leaders: { ...localCosmetics.leaders, [cosState.craft]: l.id } };
          saveLocalCosmetics(next);
          renderCosmeticsModal();
          render();
          syncLocalCosmetics();
        });
        grid.appendChild(item);
      }
      return;
    }

    craftPills?.classList.add("hidden");
    catSel?.classList.remove("hidden");
    searchEl?.classList.remove("hidden");

    const source = cosState.tab === "sleeves" ? (WB.sleeves || []) : (WB.emblems || []);
    if (catSel) {
      const seen = new Map();
      for (const it of source) {
        const k = String(it.cat ?? "");
        if (!seen.has(k)) seen.set(k, _cosCatLabel(it) || k);
      }
      catSel.innerHTML = `<option value="all">${escapeHtml(t("cosAllCats"))}</option>` +
        Array.from(seen.entries())
          .map(([k, lbl]) => `<option value="${escapeHtml(k)}">${escapeHtml(lbl)}</option>`)
          .join("");
      if (!seen.has(cosState.cat)) cosState.cat = "all";
      catSel.value = cosState.cat;
    }

    const q = (cosState.q || "").trim().toLowerCase();
    const filtered = source.filter((it) => {
      if (cosState.cat !== "all" && String(it.cat ?? "") !== cosState.cat) return false;
      if (!q) return true;
      return `${it.id} ${it.chs || ""} ${it.en || ""} ${it.ja || ""}`.toLowerCase().includes(q);
    });

    if (cosState.tab === "sleeves") {
      const resetTile = document.createElement("button");
      resetTile.type = "button";
      resetTile.className = `cos-item is-sleeve ${localCosmetics.sleeve === "auto" ? "active" : ""}`;
      resetTile.innerHTML = `
        <img loading="lazy" decoding="async" src="${WB.cardBackUrl("auto", cosState.craft)}" alt="${escapeHtml(t("cosDefaultSleeve"))}" />
        <div class="cos-item-name">${escapeHtml(t("cosDefaultSleeve"))}</div>
      `;
      resetTile.addEventListener("click", () => {
        saveLocalCosmetics({ ...localCosmetics, sleeve: "auto" });
        renderCosmeticsModal();
        render();
        syncLocalCosmetics();
      });
      grid.appendChild(resetTile);

      for (const s of filtered) {
        const item = document.createElement("button");
        item.type = "button";
        item.className = `cos-item is-sleeve ${localCosmetics.sleeve === s.id ? "active" : ""}`;
        const label = _cosItemName(s);
        item.innerHTML = `
          <img loading="lazy" decoding="async" src="${WB.BASE}/card-back/${s.id}.webp" alt="${escapeHtml(label)}" />
          <div class="cos-item-name">${escapeHtml(label)}</div>
        `;
        item.addEventListener("click", () => {
          saveLocalCosmetics({ ...localCosmetics, sleeve: s.id });
          renderCosmeticsModal();
          render();
          syncLocalCosmetics();
        });
        grid.appendChild(item);
      }
    } else {
      const resetTile = document.createElement("button");
      resetTile.type = "button";
      resetTile.className = `cos-item ${!localCosmetics.emblem ? "active" : ""}`;
      resetTile.innerHTML = `
        <div class="cos-item-reset">✕</div>
        <div class="cos-item-name">${escapeHtml(t("cosNoEmblem"))}</div>
      `;
      resetTile.addEventListener("click", () => {
        saveLocalCosmetics({ ...localCosmetics, emblem: "" });
        renderCosmeticsModal();
        render();
        syncLocalCosmetics();
      });
      grid.appendChild(resetTile);

      for (const e of filtered) {
        const item = document.createElement("button");
        item.type = "button";
        item.className = `cos-item ${localCosmetics.emblem === e.id ? "active" : ""}`;
        const label = _cosItemName(e);
        item.innerHTML = `
          <img loading="lazy" decoding="async" src="${WB.BASE}/emblem/${e.id}.webp" alt="${escapeHtml(label)}" />
          <div class="cos-item-name">${escapeHtml(label)}</div>
        `;
        item.addEventListener("click", () => {
          saveLocalCosmetics({ ...localCosmetics, emblem: e.id });
          renderCosmeticsModal();
          render();
          syncLocalCosmetics();
        });
        grid.appendChild(item);
      }
    }
  }

  function openCosmeticsModal() {
    const hp = state?.players?.[isAiMode() ? humanSeat() : mySeat()];
    if (hp?.craft) cosState.craft = String(hp.craft).toUpperCase();
    cosState.cat = "all";
    cosState.q = "";
    const sEl = $("cos-search");
    if (sEl) sEl.value = "";
    $("menu-modal")?.classList.add("hidden");
    $("cosmetics-modal")?.classList.remove("hidden");
    renderCosmeticsModal();
  }

  $("btn-cosmetics")?.addEventListener("click", openCosmeticsModal);
  $("btn-menu-cosmetics")?.addEventListener("click", openCosmeticsModal);
  $("btn-cos-close")?.addEventListener("click", () => $("cosmetics-modal")?.classList.add("hidden"));
  $("btn-cos-done")?.addEventListener("click", () => $("cosmetics-modal")?.classList.add("hidden"));
  $("cosmetics-modal")?.addEventListener("click", (ev) => {
    if (ev.target === $("cosmetics-modal")) $("cosmetics-modal").classList.add("hidden");
  });
  $("cos-tabs")?.querySelectorAll(".cos-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      cosState.tab = btn.dataset.tab || "leaders";
      cosState.cat = "all";
      cosState.q = "";
      const sEl = $("cos-search");
      if (sEl) sEl.value = "";
      renderCosmeticsModal();
    });
  });
  $("cos-cat-select")?.addEventListener("change", (ev) => {
    cosState.cat = ev.target.value || "all";
    renderCosmeticsModal();
  });
  $("cos-search")?.addEventListener("input", (ev) => {
    cosState.q = ev.target.value || "";
    renderCosmeticsModal();
  });

  $("btn-menu-close").addEventListener("click", () => $("menu-modal").classList.add("hidden"));
  $("btn-log-toggle").addEventListener("click", toggleLog);
  $("btn-log-mini").addEventListener("click", toggleLog);
  $("btn-log-close").addEventListener("click", () => $("log-drawer").classList.add("hidden"));
  $("btn-undo").addEventListener("click", doUndo);
  $("btn-menu-undo").addEventListener("click", doUndo);
  $("btn-gameover-undo").addEventListener("click", doUndo);
  $("btn-new-game").addEventListener("click", startNewGame);
  $("btn-gameover-restart").addEventListener("click", startNewGame);
  $("god-view").addEventListener("change", () => { userTouchedGodView = true; render(); });
  $("auto-flip").addEventListener("change", render);

  $("btn-mulligan-confirm").addEventListener("click", () => {
    const mp = state.mulligan_player;
    const indices = Array.from(mulliganPicked);
    mulliganPicked.clear();
    sendAction({ action_type: "MULLIGAN", player: mp, indices });
  });
  $("btn-mode-cancel").addEventListener("click", () => $("mode-modal").classList.add("hidden"));
  $("btn-fusion-cancel").addEventListener("click", () => { fusionCtx = null; $("fusion-modal").classList.add("hidden"); });
  $("btn-fusion-confirm").addEventListener("click", () => {
    if (!fusionCtx || fusionCtx.picked.size === 0) return;
    const action = {
      action_type: "FUSE",
      player: state.active_player,
      hand_index: fusionCtx.opt.host_index,
      indices: Array.from(fusionCtx.picked),
    };
    fusionCtx = null;
    $("fusion-modal").classList.add("hidden");
    sendAction(action);
  });

  // Keyboard shortcuts matching screenshot hints: Space = End Turn, Tab = Battle Log, Z = Undo, Esc = Cancel
  window.addEventListener("keydown", (ev) => {
    if (ev.target && ["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName)) return;
    if (ev.code === "Space" && state && state.phase === "MAIN") {
      if (isPvpMode() && state.active_player !== mySeat()) return;
      if (isAiMode() && (state.active_player !== humanSeat() || decisionPlayerId() !== humanSeat())) return;
      ev.preventDefault();
      sendAction({ action_type: "END_TURN", player: state.active_player });
    } else if (ev.code === "Tab") {
      ev.preventDefault();
      toggleLog();
    } else if (ev.key === "z" || ev.key === "Z") {
      doUndo();
    } else if (ev.key === "Escape") {
      if (dragState) {
        cleanupDrag(dragState.started);
        return;
      }
      $("menu-modal").classList.add("hidden");
      $("mode-modal").classList.add("hidden");
      $("fusion-modal").classList.add("hidden");
      $("cosmetics-modal")?.classList.add("hidden");
      $("exit-modal")?.classList.add("hidden");
      activeStatsPid = null;
      $("stats-modal")?.classList.add("hidden");
      if (pinnedTip?.kind === "stats") hideTooltip();
      if (!cancelActiveSelection()) render();
    }
  });

  // ---- Init ----
  window.__bydVfx = {
    evolve: (name, baseId, sevo) => spawnEvolveCutin({ name, base_id: baseId }, Boolean(sevo)),
    turn: (pid, n, label) => spawnTurnBanner(pid, n, label),
    vs: () => state && spawnVsIntro(state.players[bottomPlayerId()], state.players[1 - bottomPlayerId()]),
  };
  (async function init() {
    applyI18n();
    try {
      const cfg = await apiGet(withLang("/api/config"));
      runtimeCfg = { ...runtimeCfg, ...cfg };
    } catch {}
    // In cloud mode without an explicit ?room= param, auto-create an isolated room per visitor!
    if (runtimeCfg.cloud_mode && !new URLSearchParams(window.location.search).get("room")) {
      try {
        const res = await apiPost(withLang("/api/rooms"), {
          cosmetics0: seatCosmeticsPayload("PORTAL", 0),
        });
        roomId = res.room_id;
        state = res.state;
        window.history.replaceState({}, "", `/?room=${encodeURIComponent(roomId)}`);
      } catch {
        state = await apiGet(withRoom("/api/state"));
      }
    } else {
      state = await apiGet(withRoom("/api/state"));
    }
    await refreshDeckSelectors();
    if (state) {
      const hpIdx = isPvpMode() ? mySeat() : (isAiMode() ? humanSeat() : 0);
      const hp = state.players?.[hpIdx];
      if (hp) {
        const cr = String(hp.craft || "PORTAL").toUpperCase();
        const desired = seatCosmeticsPayload(cr, hpIdx);
        const srv = hp.cosmetics || {};
        const customLead = localCosmetics.leaders?.[cr];
        const needsSync =
          (customLead && customLead !== WB?.defaultLeaderByCraft?.[cr] && customLead !== srv.leader_id) ||
          (desired.sleeve_id && desired.sleeve_id !== (srv.sleeve_id || "")) ||
          (desired.emblem_id && desired.emblem_id !== (srv.emblem_id || ""));
        if (needsSync) syncLocalCosmetics(hpIdx);
      }
    }
    lastSeenEventId = (state.events && state.events.length) ? state.events[state.events.length - 1].id : 0;
    render();
    scheduleAiTurn();

    // Real-time room sync poll (900ms for Online PvP, 2.5s for shared local rooms) + remote VFX playback!
    const pollMs = isPvpMode() ? 900 : 2500;
    setInterval(async () => {
      if (!state || roomId === "default" || document.hidden) return;
      if (dragState?.started) return;
      if (performance.now() < vfxBusyUntil) return;
      if (isAiMode()) return;
      if (!isPvpMode() && pending) return;
      try {
        const fresh = await apiGet(withRoom("/api/state"));
        if (fresh.step_count !== state.step_count || fresh.phase !== state.phase) {
          const prev = state;
          const prevRects = captureSceneRects();
          const prevDomSnaps = captureSceneDomSnapshots();
          state = fresh;
          render();
          playTransitionVfx(prev, state, null, prevRects, prevDomSnaps);
        }
      } catch {}
    }, pollMs);
  })();
})();
