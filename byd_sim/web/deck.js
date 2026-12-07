(() => {
  const CRAFT_SVG = {
    NEUTRAL: `<svg viewBox="0 0 24 24" width="20" height="20"><rect x="6" y="3" width="12" height="18" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/><polygon points="12,7 15,12 12,17 9,12" fill="currentColor" opacity="0.85"/></svg>`,
    FOREST:  `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 3 C17 6 19 12 12 21 C5 12 7 6 12 3 Z" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 6 V19 M12 11 L8.5 8.5 M12 14 L15.5 11.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>`,
    SWORD:   `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 3 L14.5 14 L12 17 L9.5 14 Z" fill="currentColor" opacity="0.85"/><path d="M6 14 H18 M12 16 V21 M9.5 21 H14.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
    RUNE:    `<svg viewBox="0 0 24 24" width="22" height="22"><polygon points="12,2.5 14.4,9.2 21.5,12 14.4,14.8 12,21.5 9.6,14.8 2.5,12 9.6,9.2" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="2.2" fill="currentColor"/></svg>`,
    DRAGON:  `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M4 17 C6 9 11 5 18 4 C15 8 15 11 19 13 C15 14 14 17 16 20 C11 19 8 16 4 17 Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`,
    ABYSS:   `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M16.5 4.5 A8 8 0 1 0 19.5 16.5 A6.2 6.2 0 1 1 16.5 4.5 Z" fill="currentColor" opacity="0.88"/><circle cx="16.5" cy="9.5" r="1.4" fill="currentColor"/></svg>`,
    HAVEN:   `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 3 C9 7 5 9 4 15 C8 14 10 15 12 20 C14 15 16 14 20 15 C19 9 15 7 12 3 Z" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 6 V17 M8.5 11.5 H15.5" stroke="currentColor" stroke-width="1.5"/></svg>`,
    PORTAL:  `<svg viewBox="0 0 24 24" width="22" height="22"><circle cx="12" cy="12" r="7.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-dasharray="14 4"/><polygon points="12,5 15.5,12 12,19 8.5,12" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="12" cy="12" r="2" fill="currentColor"/></svg>`,
  };
  const ZOOM_SVG = `<svg viewBox="0 0 20 20" width="16" height="16"><circle cx="8.5" cy="8.5" r="5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12.5 12.5 L17 17" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`;
  const STYLE_SVG = `<svg viewBox="0 0 20 20" width="15" height="15"><rect x="4" y="3" width="12" height="14" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7.5 10 A2.5 2.5 0 0 1 12.5 8.5 M12.5 10 A2.5 2.5 0 0 1 7.5 11.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>`;

  const CRAFT_META = {
    FOREST: { id: 1, names: { chs: "精灵", en: "Forestcraft", ja: "エルフ" }, sym: "✿", art: 10114110, color: "#5fe07d" },
    SWORD:  { id: 2, names: { chs: "皇家护卫", en: "Swordcraft", ja: "ロイヤル" }, sym: "⚔", art: 10124110, color: "#f0c14b" },
    RUNE:   { id: 3, names: { chs: "巫师", en: "Runecraft", ja: "ウィッチ" }, sym: "✧", art: 10134110, color: "#7aa8ff" },
    DRAGON: { id: 4, names: { chs: "龙族", en: "Dragoncraft", ja: "ドラゴン" }, sym: "❖", art: 10144120, color: "#ff8c52" },
    ABYSS:  { id: 5, names: { chs: "梦魇", en: "Abysscraft", ja: "ナイトメア" }, sym: "☾", art: 10154110, color: "#eb66b4" },
    HAVEN:  { id: 6, names: { chs: "主教", en: "Havencraft", ja: "ビショップ" }, sym: "✚", art: 10164120, color: "#ffe994" },
    PORTAL: { id: 7, names: { chs: "超越者", en: "Portalcraft", ja: "ネメシス" }, sym: "◈", art: 10174120, color: "#3ad8f5" },
  };
  const CRAFT_ORDER = ["FOREST", "SWORD", "RUNE", "DRAGON", "ABYSS", "HAVEN", "PORTAL"];
  const OF = window.SVOfficial || null;
  // Swap the hand-drawn SVG glyphs for the official class emblems everywhere they are used
  if (OF) {
    for (const code of Object.keys(CRAFT_SVG)) {
      CRAFT_SVG[code] = `<img class="craft-ico-img" src="${OF.icon(code)}" alt="" width="22" height="22" />`;
    }
  }
  function paintCraftBackdrop(code) {
    if (!OF || !OF.meta(code)) return;
    document.body.style.setProperty("--page-craft-bg", `url('${OF.bg(code)}')`);
    document.body.style.setProperty("--page-craft", OF.color(code));
    document.body.classList.add("has-craft-bg");
  }
  const FORMAT_LABELS = {
    chs: { rotation: "指定系列", unlimited: "无限制", basic: "基础系列" },
    en:  { rotation: "Rotation", unlimited: "Unlimited", basic: "Basic" },
    ja:  { rotation: "ローテーション", unlimited: "アンリミテッド", basic: "ベーシック" },
  };
  const LANG_IMG_FOLDER = { chs: "chs", en: "eng", ja: "jpn" };
  const COST_BUCKETS = ["<1", "2", "3", "4", "5", "6", "7", "8>"];

  const LS_DECKS_KEY = "byd_sim_my_decks_v1";
  const LS_LANG_KEY = "byd_sim_lang";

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
      pageTitle: "Shadowverse: Worlds Beyond — 牌组编辑器",
      brandSubPortal: "WORLDS BEYOND · 牌组编辑器",
      brandSubSetup: "选择形式与职业",
      navHome: "首页",
      navCards: "卡牌",
      navMyDecks: "我的牌组",
      navBuild: "制作牌组",
      navBattle: "⚔ 进入对战桌",
      heroTitle: "牌组编辑器",
      heroDesc: "收录全 11 弹官方最新卡池（982 张卡牌 · 原版高清卡图），自由配卡、永久本地存档、牌组代码互导，一键带入对战桌。",
      btnCreateNew: "制作新牌组",
      btnCreateSub: "按形式与职业自由构筑 40 张牌组",
      codeImportTitle: "输入牌组代码进行编辑",
      codeInputPh: "4位码 / BYD1 / 官方分享链接 ?hash=",
      btnConfirm: "决定",
      btnScanQr: "📷 扫码导入",
      fmtAll: "全部形式",
      fmtRotation: "指定系列",
      fmtUnlimited: "无限制",
      fmtBasic: "基础系列",
      fmtRotShort: "指定",
      fmtUnlShort: "无限",
      fmtBasShort: "基础",
      fmtLockShort: "锁定",
      fmtNoBan: "无禁止",
      fmtRotDesc: "最新指定卡池（516 张可用）",
      fmtUnlDesc: "全系列全部卡牌（887 张可用）",
      fmtBasDesc: "基础卡牌限定（56 张可用）",
      fmtNoBanDesc: "出现禁止·限制卡牌后将会解锁",
      secMyDecks: "我的牌组一览",
      btnNewShort: "+ 新建牌组",
      secPresets: "内置示范牌组（完整实战脚本）",
      secPresetsHint: "可直接进入对战，或点击「复制到我的牌组」自由微调",
      setupChooseFmt: "选择形式",
      setupChooseCraft: "选择职业",
      setupCodeTitle: "通过牌组代码导入编辑",
      craftNeutral: "中立",
      searchPh: "请输入关键词",
      btnResetAll: "全部重置",
      btnSearch: "搜索",
      btnDetailSearch: "⚙ 详细搜索",
      ddSets: "卡包（全 11 弹）",
      ddReset: "重置 ×",
      ddCost: "费用",
      ddType: "种类",
      ddRarity: "稀有度",
      ddStats: "攻击力 / 生命值",
      statAtk: "攻击",
      statLife: "生命",
      ddTraitSkill: "类型 / 能力关键词",
      ddOnlyStyle: "仅显示拥有卡牌风格（异画）的卡牌",
      ddOnlyScripted: "仅显示已编写完整对战脚本的卡牌",
      btnCloseDrawer: "收起详细搜索",
      typeFollower: "随从",
      typeSpell: "法术",
      typeAmulet: "护符",
      rar1: "铜卡",
      rar2: "银卡",
      rar3: "金卡",
      rar4: "虹卡",
      countPrefix: "共",
      countSuffix: "张",
      catalogTip: "左键卡面 +1 · 右键 -1 · 点击放大镜查看详情/进化/异画",
      btnStripIllegal: "一键移除",
      btnClearAll: "全部删除",
      btnPrevCard: "‹ 上一张",
      btnNextCard: "下一张 ›",
      dtRelated: "关联卡牌",
      svCoverHint: "点击下方任意卡牌设为牌组封面（当前封面带金框）",
      svDeckName: "牌组名称",
      svNamePh: "请将字数控制在 24 字以内",
      svSaveAsNew: "另存为新牌组（不覆盖原牌组）",
      svShortCodeLbl: "4 位本地快捷码：",
      svPortableCodeLbl: "便携分享代码：",
      svOfficialUrlLbl: "官方分享链接：",
      btnCopy: "复制",
      btnIssueCode: "发行牌组代码",
      btnSaveBattle: "⚔ 保存并进入对战",
      btnSaveDeck: "保存牌组",
      clrTitle: "删除牌组内的所有卡牌",
      clrDesc: "确定要删除当前牌组内的所有卡牌吗？",
      btnCancel: "取消",
      btnDelete: "删除",
      btTitle: "选择对战双方牌组",
      btSub: "仅显示已满 40 张且符合规则的牌组（含你的自建牌组与内置预设）。",
      btP1: "P1 先手牌组（下方）",
      btP2: "P2 后手牌组（上方）",
      btLaunch: "⚔ 立即开始对战",
      impTitle: "导入牌组代码 / 二维码",
      impDesc: "输入 4 位本地码、BYD1-... 便携码或官方分享链接（shadowverse-wb.com / 163.com），亦可扫码导入：",
      impPh: "A7K2 / BYD1-... / https://shadowverse-wb.com/...?hash=...",
      impQrHint: "支持官方二维码截图（可拖拽或 Ctrl+V 直接粘贴图片）",
      btnLoadDeck: "载入牌组",
      // Dynamic strings
      allCrafts: "全部职业",
      emptyMyDecks: "还没有符合筛选条件的自建牌组。<br/>点击上方 <strong>「制作新牌组」</strong> 从 982 张官方卡牌自由构筑，或把下方内置示范牌组 <strong>「复制到我的牌组」</strong> 开始调整！",
      emptyPresets: "当前筛选下无内置预设牌组。",
      draftCount: (n) => `草稿 ${n} / 40`,
      codeTitle: "4位本地牌组码",
      statsLine: (f, s, a) => `随从 ${f} · 法术 ${s} · 护符 ${a}`,
      battleReady: "✓ 可直接对战",
      need40: "需补足 40 张",
      btnCopyToMine: "复制到我的牌组",
      btnInspectEditor: "在编辑器查看",
      btnEdit: "编辑",
      btnDup: "复制",
      btnCode: "代码",
      btnBattleShort: "⚔ 对战",
      copySuffix: " 副本",
      editCopySuffix: " 改",
      confirmDelDeck: (name) => `确定要永久删除牌组『${name}』吗？`,
      toastCopiedDeck: (name) => `已复制『${name}』到我的牌组`,
      toastCreatedCopy: (name) => `已创建副本『${name}』`,
      toastDeletedDeck: (name) => `已删除『${name}』`,
      toastCopiedClip: "已复制到剪贴板",
      toastCopyFail: "复制失败，请手动选中复制",
      toastMaxCopy: (name, max) => `『${name}』（含复刻同名卡）最多编入 ${max} 张`,
      anyOption: "不选择",
      traitAny: "类型：不选择",
      skillAny: "能力关键词：不选择",
      tileTitle: (name) => `${name}（左键 +1 / 右键 -1）`,
      tileStyleTitle: (n) => `查看 ${n} 种异画风格`,
      tileZoomTitle: "查看卡牌详情",
      scriptBadge: "✦ 脚本",
      newDeckUnsaved: "新牌组（未保存）",
      illegalBanner: (n, fmt) => `含 ${n} 种非${fmt}卡牌`,
      saveComplete: "保存牌组",
      saveTemp: "暂时保存牌组",
      sbEmptyHint: "请在左侧卡牌一览中点击想要追加的卡牌。",
      removeAllTitle: "移除全部",
      noEffect: "（无特殊效果）",
      metaTrait: "类型：",
      metaTraitShort: "类型",
      metaSkillShort: "能力关键词",
      metaCraft: "职业：",
      metaSet: "卡包：",
      metaRarity: "稀有度：",
      metaCv: "声优：",
      setToken: "衍生",
      metaScripted: "✦ 完整对战脚本",
      evoBefore: "↻ 进化前",
      evoBtn: "↻ 进化",
      styleDefault: (tot) => `默认风格 (1/${tot})`,
      styleAlt: (i, tot) => `卡牌风格 ${i} (${i + 1}/${tot})`,
      specCost: (c) => `（费用 ${c}）`,
      relatedCount: (n) => `${n} 张`,
      noRelated: "无关联衍生卡",
      toastNeedCard: "请先至少添加 1 张卡牌再保存",
      toastIllegalSave: (n, fmt) => `牌组包含 ${n} 种非${fmt}卡牌，请先切换形式或移除`,
      svTitleDraft: "暂时保存牌组（草稿）",
      svBadgeReady: "40 / 40 · 可对战",
      svBadgeDraft: (n) => `${n} / 40 · 草稿`,
      svThumbTitle: (name) => `${name}（点击设为牌组封面）`,
      defaultDeckSuffix: "牌组",
      toastSaved: (name, sc) => `牌组『${name}』已保存（本地码 #${sc}）`,
      toastNoReady: "暂无满 40 张的可对战牌组",
      tagPreset: "[预设]",
      tagMine: "[我的]",
      toastEnterCode: "请输入 4 位码、BYD1-... 代码或官方分享链接",
      toastImported: (name, n) => `已成功导入牌组『${name}』（${n} 张）`,
      toastQrDecoding: "正在扫描识别二维码...",
      toastQrNotFound: "未能在图片中识别到有效二维码，请上传更清晰的截图或直接粘贴官方分享链接",
      toastStripped: (n) => `已移除 ${n} 种不合规卡牌`,
      toastCleared: "已清空当前牌组",
      toastSaveBeforeBattle: "请先保存当前 40 张牌组后再进入对战",
      toastCodeIssued: "已生成牌组代码",
      toastLangSwitched: "已切换至简体中文",
      initFailed: "牌组编辑器初始化失败：",
      reqFailed: "请求失败",
      opFailed: "操作失败",
    },
    en: {
      htmlLang: "en",
      pageTitle: "Shadowverse: Worlds Beyond — Deck Builder",
      brandSubPortal: "WORLDS BEYOND · DECK BUILDER",
      brandSubSetup: "SELECT FORMAT & CLASS",
      navHome: "Home",
      navCards: "Cards",
      navMyDecks: "My Decks",
      navBuild: "Create Deck",
      navBattle: "⚔ Battle Arena",
      heroTitle: "Deck Builder",
      heroDesc: "Full 11-set official card pool (982 cards · HD artwork). Build freely, save locally, share deck codes, and jump straight into battle.",
      btnCreateNew: "Create New Deck",
      btnCreateSub: "Build a 40-card deck by format & class",
      codeImportTitle: "Edit from Deck Code",
      codeInputPh: "4-char / BYD1 / Official ?hash= URL",
      btnConfirm: "Go",
      btnScanQr: "📷 Scan QR",
      fmtAll: "All Formats",
      fmtRotation: "Rotation",
      fmtUnlimited: "Unlimited",
      fmtBasic: "Basic",
      fmtRotShort: "Rot",
      fmtUnlShort: "Unl",
      fmtBasShort: "Basic",
      fmtLockShort: "Locked",
      fmtNoBan: "No Bans",
      fmtRotDesc: "Latest Rotation pool (516 cards)",
      fmtUnlDesc: "All sets & cards (887 cards)",
      fmtBasDesc: "Basic set only (56 cards)",
      fmtNoBanDesc: "Unlocks once bans/restrictions exist",
      secMyDecks: "My Saved Decks",
      btnNewShort: "+ New Deck",
      secPresets: "Built-in Preset Decks (Full Battle Scripts)",
      secPresetsHint: "Battle immediately or click 'Copy to My Decks' to customize",
      setupChooseFmt: "Select Format",
      setupChooseCraft: "Select Class",
      setupCodeTitle: "Import via Deck Code",
      craftNeutral: "Neutral",
      searchPh: "Search keyword",
      btnResetAll: "Reset All",
      btnSearch: "Search",
      btnDetailSearch: "⚙ Filters",
      ddSets: "Card Sets (All 11 Sets)",
      ddReset: "Reset ×",
      ddCost: "Cost",
      ddType: "Card Type",
      ddRarity: "Rarity",
      ddStats: "Attack / Defense",
      statAtk: "ATK",
      statLife: "DEF",
      ddTraitSkill: "Trait / Keyword",
      ddOnlyStyle: "Only cards with alternate Card Styles",
      ddOnlyScripted: "Only cards with full battle scripts",
      btnCloseDrawer: "Hide Filters",
      typeFollower: "Follower",
      typeSpell: "Spell",
      typeAmulet: "Amulet",
      rar1: "Bronze",
      rar2: "Silver",
      rar3: "Gold",
      rar4: "Legendary",
      countPrefix: "Showing",
      countSuffix: "cards",
      catalogTip: "Left-click +1 · Right-click -1 · Click magnifier for details/evo/styles",
      btnStripIllegal: "Remove",
      btnClearAll: "Clear All",
      btnPrevCard: "‹ Prev",
      btnNextCard: "Next ›",
      dtRelated: "Related Cards",
      svCoverHint: "Click any card below to set as deck cover (gold border)",
      svDeckName: "Deck Name",
      svNamePh: "Up to 24 characters",
      svSaveAsNew: "Save as new deck (keep original)",
      svShortCodeLbl: "4-Char Local Code:",
      svPortableCodeLbl: "Portable Deck Code:",
      svOfficialUrlLbl: "Official Share URL:",
      btnCopy: "Copy",
      btnIssueCode: "Generate Code",
      btnSaveBattle: "⚔ Save & Battle",
      btnSaveDeck: "Save Deck",
      clrTitle: "Clear All Cards",
      clrDesc: "Remove every card from the current deck?",
      btnCancel: "Cancel",
      btnDelete: "Delete",
      btTitle: "Select Battle Decks",
      btSub: "Only complete, legal 40-card decks are shown (your decks & built-in presets).",
      btP1: "P1 Going 1st (Bottom)",
      btP2: "P2 Going 2nd (Top)",
      btLaunch: "⚔ Start Battle",
      impTitle: "Import Code / QR Screenshot",
      impDesc: "Enter a 4-char code, BYD1-... code, or official share URL (?hash=), or scan a QR screenshot:",
      impPh: "A7K2 / BYD1-... / https://shadowverse-wb.com/...?hash=...",
      impQrHint: "Drop or Ctrl+V an official deck QR screenshot",
      btnLoadDeck: "Load Deck",
      allCrafts: "All Classes",
      emptyMyDecks: "No saved decks match the current filter.<br/>Click <strong>Create New Deck</strong> above to build from all 982 official cards, or copy a preset deck below!",
      emptyPresets: "No preset decks match the current filter.",
      draftCount: (n) => `Draft ${n} / 40`,
      codeTitle: "4-char local code",
      statsLine: (f, s, a) => `Follower ${f} · Spell ${s} · Amulet ${a}`,
      battleReady: "✓ Battle Ready",
      need40: "Needs 40 cards",
      btnCopyToMine: "Copy to My Decks",
      btnInspectEditor: "View in Editor",
      btnEdit: "Edit",
      btnDup: "Duplicate",
      btnCode: "Code",
      btnBattleShort: "⚔ Battle",
      copySuffix: " Copy",
      editCopySuffix: " Mod",
      confirmDelDeck: (name) => `Permanently delete deck "${name}"?`,
      toastCopiedDeck: (name) => `Copied "${name}" to My Decks`,
      toastCreatedCopy: (name) => `Created copy "${name}"`,
      toastDeletedDeck: (name) => `Deleted "${name}"`,
      toastCopiedClip: "Copied to clipboard",
      toastCopyFail: "Copy failed — please copy manually",
      toastMaxCopy: (name, max) => `"${name}" (including reprints) is limited to ${max} copies`,
      anyOption: "Any",
      traitAny: "Trait: Any",
      skillAny: "Keyword: Any",
      tileTitle: (name) => `${name} (Left-click +1 / Right-click -1)`,
      tileStyleTitle: (n) => `View ${n} alternate style(s)`,
      tileZoomTitle: "Card details",
      scriptBadge: "✦ Script",
      newDeckUnsaved: "New Deck (Unsaved)",
      illegalBanner: (n, fmt) => `${n} card(s) not legal in ${fmt}`,
      saveComplete: "Save Deck",
      saveTemp: "Save Draft",
      sbEmptyHint: "Click cards on the left to add them to your deck.",
      removeAllTitle: "Remove all copies",
      noEffect: "(No special effect)",
      metaTrait: "Trait: ",
      metaTraitShort: "Trait",
      metaSkillShort: "Keyword",
      metaCraft: "Class: ",
      metaSet: "Set: ",
      metaRarity: "Rarity: ",
      metaCv: "VA: ",
      setToken: "Token",
      metaScripted: "✦ Full Battle Script",
      evoBefore: "↻ Base",
      evoBtn: "↻ Evolved",
      styleDefault: (tot) => `Default Style (1/${tot})`,
      styleAlt: (i, tot) => `Card Style ${i} (${i + 1}/${tot})`,
      specCost: (c) => ` (Cost ${c})`,
      relatedCount: (n) => `${n}`,
      noRelated: "No related cards",
      toastNeedCard: "Add at least 1 card before saving",
      toastIllegalSave: (n, fmt) => `Deck has ${n} card(s) not legal in ${fmt}. Switch format or remove them.`,
      svTitleDraft: "Save Draft Deck",
      svBadgeReady: "40 / 40 · Battle Ready",
      svBadgeDraft: (n) => `${n} / 40 · Draft`,
      svThumbTitle: (name) => `${name} (click to set as cover)`,
      defaultDeckSuffix: " Deck",
      toastSaved: (name, sc) => `Saved "${name}" (code #${sc})`,
      toastNoReady: "No battle-ready 40-card decks available",
      tagPreset: "[Preset]",
      tagMine: "[Mine]",
      toastEnterCode: "Enter a 4-char code, BYD1-... code, or official URL",
      toastImported: (name, n) => `Imported "${name}" (${n} cards)`,
      toastQrDecoding: "Scanning QR code from image...",
      toastQrNotFound: "No valid QR code found in image. Use a clearer screenshot or paste the share URL.",
      toastStripped: (n) => `Removed ${n} illegal card(s)`,
      toastCleared: "Cleared current deck",
      toastSaveBeforeBattle: "Save this 40-card deck first before battling",
      toastCodeIssued: "Deck code generated",
      toastLangSwitched: "Switched to English",
      initFailed: "Deck Builder failed to initialize: ",
      reqFailed: "Request failed",
      opFailed: "Operation failed",
    },
    ja: {
      htmlLang: "ja",
      pageTitle: "Shadowverse: Worlds Beyond — デッキ編成",
      brandSubPortal: "WORLDS BEYOND · デッキ編成",
      brandSubSetup: "フォーマット・クラス選択",
      navHome: "ホーム",
      navCards: "カード",
      navMyDecks: "マイデッキ",
      navBuild: "デッキ作成",
      navBattle: "⚔ バトルへ",
      heroTitle: "デッキ編成",
      heroDesc: "公式全11弾（982枚・高画質カード画像）を完全収録。自由なデッキ構築・ローカル保存・デッキコード共有からそのまま対戦へ。",
      btnCreateNew: "新規デッキ作成",
      btnCreateSub: "フォーマットとクラスを選んで40枚編成",
      codeImportTitle: "デッキコードから編集",
      codeInputPh: "4桁 / BYD1 / 公式URL ?hash=",
      btnConfirm: "決定",
      btnScanQr: "📷 QR読込",
      fmtAll: "すべて",
      fmtRotation: "ローテーション",
      fmtUnlimited: "アンリミテッド",
      fmtBasic: "ベーシック",
      fmtRotShort: "ローテ",
      fmtUnlShort: "アンリミ",
      fmtBasShort: "ベーシック",
      fmtLockShort: "ロック",
      fmtNoBan: "制限なし",
      fmtRotDesc: "最新ローテーションプール（516枚）",
      fmtUnlDesc: "全弾すべてのカード（887枚）",
      fmtBasDesc: "ベーシックカード限定（56枚）",
      fmtNoBanDesc: "禁止・制限カード実装時に解放",
      secMyDecks: "マイデッキ一覧",
      btnNewShort: "+ 新規作成",
      secPresets: "公式サンプルデッキ（対戦スクリプト対応）",
      secPresetsHint: "そのまま対戦、または「マイデッキにコピー」して調整できます",
      setupChooseFmt: "フォーマット選択",
      setupChooseCraft: "クラス選択",
      setupCodeTitle: "デッキコードからインポート",
      craftNeutral: "ニュートラル",
      searchPh: "キーワードを入力",
      btnResetAll: "リセット",
      btnSearch: "検索",
      btnDetailSearch: "⚙ 詳細検索",
      ddSets: "カードパック（全11弾）",
      ddReset: "リセット ×",
      ddCost: "コスト",
      ddType: "種類",
      ddRarity: "レアリティ",
      ddStats: "攻撃力 / 体力",
      statAtk: "攻撃",
      statLife: "体力",
      ddTraitSkill: "タイプ / 能力キーワード",
      ddOnlyStyle: "カードスタイル（イラスト違い）所持カードのみ",
      ddOnlyScripted: "対戦スクリプト実装済みカードのみ",
      btnCloseDrawer: "詳細検索を閉じる",
      typeFollower: "フォロワー",
      typeSpell: "スペル",
      typeAmulet: "アミュレット",
      rar1: "ブロンズ",
      rar2: "シルバー",
      rar3: "ゴールド",
      rar4: "レジェンド",
      countPrefix: "全",
      countSuffix: "枚",
      catalogTip: "左クリック +1 · 右クリック -1 · 虫眼鏡で詳細/進化/スタイル確認",
      btnStripIllegal: "一括削除",
      btnClearAll: "すべて削除",
      btnPrevCard: "‹ 前へ",
      btnNextCard: "次へ ›",
      dtRelated: "関連カード",
      svCoverHint: "下のカードをクリックして表紙に設定（金枠が現在の表紙）",
      svDeckName: "デッキ名",
      svNamePh: "24文字以内で入力してください",
      svSaveAsNew: "別名で新規保存（元のデッキを上書きしない）",
      svShortCodeLbl: "4桁ローカルコード：",
      svPortableCodeLbl: "共有デッキコード：",
      svOfficialUrlLbl: "公式共有URL：",
      btnCopy: "コピー",
      btnIssueCode: "デッキコード発行",
      btnSaveBattle: "⚔ 保存してバトル",
      btnSaveDeck: "デッキを保存",
      clrTitle: "デッキ内のカードをすべて削除",
      clrDesc: "現在のデッキ内のカードをすべて削除しますか？",
      btnCancel: "キャンセル",
      btnDelete: "削除",
      btTitle: "対戦デッキを選択",
      btSub: "40枚揃ったルール適合デッキのみ表示されます（マイデッキ・サンプル含む）。",
      btP1: "P1 先攻デッキ（下側）",
      btP2: "P2 後攻デッキ（上側）",
      btLaunch: "⚔ バトル開始",
      impTitle: "デッキコード・QR読込",
      impDesc: "4桁コード・BYD1-... コード・公式共有URL（?hash=）を入力、またはQR画像を読み込んでください：",
      impPh: "A7K2 / BYD1-... / https://shadowverse-wb.com/...?hash=...",
      impQrHint: "公式QRスクショ対応（ドロップまたは Ctrl+V 貼付）",
      btnLoadDeck: "読み込む",
      allCrafts: "全クラス",
      emptyMyDecks: "条件に合うマイデッキがありません。<br/>上の <strong>「新規デッキ作成」</strong> から982枚のカードで作成するか、サンプルデッキをコピーしましょう！",
      emptyPresets: "条件に合うサンプルデッキがありません。",
      draftCount: (n) => `編集中 ${n} / 40`,
      codeTitle: "4桁ローカルコード",
      statsLine: (f, s, a) => `フォロワー ${f} · スペル ${s} · アミュレット ${a}`,
      battleReady: "✓ 対戦可能",
      need40: "40枚必要",
      btnCopyToMine: "マイデッキにコピー",
      btnInspectEditor: "エディタで確認",
      btnEdit: "編集",
      btnDup: "複製",
      btnCode: "コード",
      btnBattleShort: "⚔ 対戦",
      copySuffix: " コピー",
      editCopySuffix: " 改",
      confirmDelDeck: (name) => `デッキ「${name}」を完全に削除しますか？`,
      toastCopiedDeck: (name) => `「${name}」をマイデッキにコピーしました`,
      toastCreatedCopy: (name) => `複製「${name}」を作成しました`,
      toastDeletedDeck: (name) => `「${name}」を削除しました`,
      toastCopiedClip: "クリップボードにコピーしました",
      toastCopyFail: "コピーに失敗しました",
      toastMaxCopy: (name, max) => `「${name}」（再録含む）は最大 ${max} 枚までです`,
      anyOption: "指定なし",
      traitAny: "タイプ：指定なし",
      skillAny: "能力：指定なし",
      tileTitle: (name) => `${name}（左クリック +1 / 右クリック -1）`,
      tileStyleTitle: (n) => `${n} 種のカードスタイルを表示`,
      tileZoomTitle: "カード詳細を見る",
      scriptBadge: "✦ 実装済",
      newDeckUnsaved: "新規デッキ（未保存）",
      illegalBanner: (n, fmt) => `${fmt}非対応カードが ${n} 種含まれています`,
      saveComplete: "デッキを保存",
      saveTemp: "一時保存",
      sbEmptyHint: "左のカード一覧から追加したいカードをクリックしてください。",
      removeAllTitle: "すべて外す",
      noEffect: "（能力なし）",
      metaTrait: "タイプ：",
      metaTraitShort: "タイプ",
      metaSkillShort: "能力",
      metaCraft: "クラス：",
      metaSet: "パック：",
      metaRarity: "レアリティ：",
      metaCv: "CV：",
      setToken: "トークン",
      metaScripted: "✦ 対戦スクリプト実装済",
      evoBefore: "↻ 進化前",
      evoBtn: "↻ 進化後",
      styleDefault: (tot) => `通常スタイル (1/${tot})`,
      styleAlt: (i, tot) => `スタイル ${i} (${i + 1}/${tot})`,
      specCost: (c) => `（コスト ${c}）`,
      relatedCount: (n) => `${n} 枚`,
      noRelated: "関連カードなし",
      toastNeedCard: "保存するには1枚以上追加してください",
      toastIllegalSave: (n, fmt) => `${fmt}非対応カードが ${n} 種含まれています`,
      svTitleDraft: "一時保存（ドラフト）",
      svBadgeReady: "40 / 40 · 対戦可能",
      svBadgeDraft: (n) => `${n} / 40 · 編集中`,
      svThumbTitle: (name) => `${name}（クリックで表紙に設定）`,
      defaultDeckSuffix: "デッキ",
      toastSaved: (name, sc) => `デッキ「${name}」を保存しました（#${sc}）`,
      toastNoReady: "40枚揃った対戦可能デッキがありません",
      tagPreset: "[公式]",
      tagMine: "[マイ]",
      toastEnterCode: "4桁コード・BYD1-...・公式共有URLを入力してください",
      toastImported: (name, n) => `「${name}」を読み込みました（${n}枚）`,
      toastQrDecoding: "QRコードをスキャン中...",
      toastQrNotFound: "画像から有効なQRコードを検出できませんでした。鮮明な画像または公式URLをご利用ください",
      toastStripped: (n) => `ルール非対応カード ${n} 種を削除しました`,
      toastCleared: "デッキを空にしました",
      toastSaveBeforeBattle: "対戦前にこの40枚デッキを保存してください",
      toastCodeIssued: "デッキコードを発行しました",
      toastLangSwitched: "日本語に切り替えました",
      initFailed: "デッキ編成の初期化に失敗しました：",
      reqFailed: "リクエスト失敗",
      opFailed: "操作に失敗しました",
    },
  };

  function t(key, ...args) {
    const dict = I18N[currentLang] || I18N.chs;
    const val = dict[key] ?? I18N.chs[key] ?? key;
    return typeof val === "function" ? val(...args) : val;
  }

  function craftName(code) {
    const m = CRAFT_META[code];
    return m ? (m.names[currentLang] || m.names.chs) : code;
  }

  function formatLabel(fmt) {
    return (FORMAT_LABELS[currentLang] || FORMAT_LABELS.chs)[fmt] || fmt;
  }

  function applyI18n() {
    document.documentElement.lang = t("htmlLang");
    document.title = t("pageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      el.placeholder = t(el.dataset.i18nPh);
    });
    document.querySelectorAll("[data-lang-select]").forEach((sel) => {
      sel.value = currentLang;
    });
  }

  function withLang(url) {
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}lang=${encodeURIComponent(currentLang)}`;
  }

  // Global app data
  let runtimeCfg = { card_img_base_url: "", card_img_ext: "webp", cloud_mode: false, img_map: {} };
  let catalog = null;
  let cardById = new Map();
  let tokenById = new Map();
  let allDecks = [];

  function cardImgUrl(baseId, variant = "card", styleIdx = -1) {
    const base = runtimeCfg.card_img_base_url;
    if (base) {
      const ext = runtimeCfg.card_img_ext || "webp";
      const prefix = currentLang === "chs" ? base : `${base}/${LANG_IMG_FOLDER[currentLang] || "chs"}`;
      const cd = cardById.get(Number(baseId)) || tokenById.get(Number(baseId));
      if (cd) {
        if (styleIdx >= 0 && cd.style_cards && cd.style_cards[styleIdx]) {
          const st = cd.style_cards[styleIdx];
          const h = (variant === "evo" || variant === "evo_list") ? (st.evo_hash || st.hash) : st.hash;
          if (h) return `${prefix}/card/${h}.${ext}`;
        }
        const hashes = cd.img_hashes || {};
        if (variant === "list") {
          const h = hashes.list || hashes.card;
          if (h) return `${prefix}/${hashes.list ? "list" : "card"}/${h}.${ext}`;
        } else if (variant === "evo") {
          const h = hashes.evo || hashes.card;
          if (h) return `${prefix}/card/${h}.${ext}`;
        } else {
          if (hashes.card) return `${prefix}/card/${hashes.card}.${ext}`;
        }
      }
      const m = runtimeCfg.img_map && runtimeCfg.img_map[String(baseId)];
      if (m) {
        if (variant === "list" && m.list) return `${prefix}/list/${m.list}.${ext}`;
        if (variant === "evo" && m.evo) return `${prefix}/card/${m.evo}.${ext}`;
        if (m.card) return `${prefix}/card/${m.card}.${ext}`;
      }
    }
    const q = [`lang=${encodeURIComponent(currentLang)}`];
    if (variant && variant !== "card") q.push(`variant=${encodeURIComponent(variant)}`);
    if (styleIdx >= 0) q.push(`style=${styleIdx}`);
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

  function saveLocalUserDecks(decksList) {
    try {
      const onlyUser = (decksList || []).filter((d) => d && d.id && !d.is_preset);
      localStorage.setItem(LS_DECKS_KEY, JSON.stringify(onlyUser));
    } catch {}
  }

  function mergeDecks(serverDecks, localDecks) {
    const presets = (serverDecks || []).filter((d) => d.is_preset);
    const byId = new Map();
    for (const d of (serverDecks || []).filter((x) => !x.is_preset)) byId.set(d.id, d);
    for (const d of (localDecks || [])) {
      const prev = byId.get(d.id);
      if (!prev || (d.updated_at || 0) >= (prev.updated_at || 0)) {
        byId.set(d.id, d);
      }
    }
    const userMerged = [...byId.values()]
      .map((d) => ({ ...d, craft_cn: craftName(d.craft), format_cn: formatLabel(d.format) }))
      .sort((a, b) => (b.updated_at || 0) - (a.updated_at || 0));
    return [...userMerged, ...presets];
  }

  // Portal state
  let portalFmtFilter = "all";
  let portalCraftFilter = "ALL";
  let portalSearchKw = "";

  // Setup state
  let setupFormat = "rotation";
  let setupCraft = "PORTAL";

  // Editor state
  let editor = {
    deckId: null,       // existing user deck id (null if new or copied from preset)
    shortCode: "",
    name: "",
    craft: "PORTAL",
    format: "rotation",
    coverCardId: null,
    counts: new Map(),  // base_id -> qty (1..3)
    showNeutral: true,
    showClass: true,
    keyword: "",
    selectedSets: new Set(),
    selectedCosts: new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]),
    selectedTypes: new Set(["FOLLOWER", "SPELL", "AMULET"]),
    selectedRarities: new Set([1, 2, 3, 4]),
    atkMin: "",
    atkMax: "",
    lifeMin: "",
    lifeMax: "",
    tribeId: "",
    skillName: "",
    onlyStyle: false,
    onlyScripted: false,
    filteredCards: [],
  };

  // Detail modal state
  let detailCtx = {
    cardId: null,
    isToken: false,
    showEvo: false,
    styleIdx: -1, // -1 = default, 0..N-1 = style_cards index
  };

  let toastTimer = null;
  const $ = (id) => document.getElementById(id);

  function escapeHtml(s) {
    return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function showToast(msg, isError = false) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.toggle("error", Boolean(isError));
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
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
    if (!r.ok) throw new Error(data.error || t("opFailed"));
    return data;
  }

  async function copyText(txt) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(txt);
      } else {
        const ta = document.createElement("textarea");
        ta.value = txt;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        ta.remove();
      }
      showToast(t("toastCopiedClip"));
    } catch {
      showToast(t("toastCopyFail"), true);
    }
  }

  // ==================== VIEW SWITCHING ====================
  function showView(viewName, { pushUrl = true } = {}) {
    $("view-portal").classList.toggle("hidden", viewName !== "portal");
    $("view-setup").classList.toggle("hidden", viewName !== "setup");
    $("view-editor").classList.toggle("hidden", viewName !== "editor");
    $("deck-sidebar")?.classList.remove("mobile-open");
    $("mobile-sb-backdrop")?.classList.add("hidden");
    document.querySelectorAll(".site-nav-link[data-nav]").forEach((b) => {
      b.classList.toggle("active", b.dataset.nav === viewName);
    });
    if (pushUrl) {
      const curPath = window.location.pathname.replace(/\/+$/, "");
      if (viewName === "setup" && curPath !== "/deck/build") {
        window.history.replaceState({}, "", "/deck/build");
      } else if (viewName === "portal" && curPath === "/deck/build") {
        window.history.replaceState({}, "", "/deck");
      }
    }
    window.SVHeader?.refreshActive();
    if (viewName === "portal") renderPortal();
    if (viewName === "setup") renderSetup();
    if (viewName === "editor") renderEditorAll();
  }

  // ==================== PORTAL VIEW ====================
  function renderPortal() {
    // Craft filter chips
    const strip = $("portal-craft-strip");
    strip.innerHTML = "";
    const allChip = document.createElement("button");
    allChip.className = "craft-chip" + (portalCraftFilter === "ALL" ? " active" : "");
    allChip.textContent = t("allCrafts");
    allChip.onclick = () => { portalCraftFilter = "ALL"; renderPortal(); };
    strip.appendChild(allChip);

    for (const code of CRAFT_ORDER) {
      const m = CRAFT_META[code];
      const chip = document.createElement("button");
      chip.className = "craft-chip" + (portalCraftFilter === code ? " active" : "");
      chip.innerHTML = `<span style="color:${m.color};display:inline-flex">${CRAFT_SVG[code]}</span><span>${escapeHtml(craftName(code))}</span>`;
      chip.onclick = () => { portalCraftFilter = code; renderPortal(); };
      strip.appendChild(chip);
    }

    const kw = portalSearchKw.trim().toLowerCase();
    const filterDeck = (d) => {
      if (portalFmtFilter !== "all" && d.format !== portalFmtFilter) return false;
      if (portalCraftFilter !== "ALL" && d.craft !== portalCraftFilter) return false;
      if (kw) {
        const hay = `${d.name || ""} ${d.short_code || ""} ${craftName(d.craft) || ""}`.toLowerCase();
        if (!hay.includes(kw)) return false;
      }
      return true;
    };

    const myDecks = allDecks.filter((d) => !d.is_preset && filterDeck(d));
    const presetDecks = allDecks.filter((d) => d.is_preset && filterDeck(d));
    $("my-deck-count").textContent = String(myDecks.length);

    const myGrid = $("my-decks-grid");
    if (!myDecks.length) {
      myGrid.innerHTML = `<div class="empty-decks-box">${t("emptyMyDecks")}</div>`;
    } else {
      myGrid.innerHTML = "";
      for (const d of myDecks) myGrid.appendChild(buildDeckPreviewCard(d));
    }

    const preGrid = $("preset-decks-grid");
    if (!presetDecks.length) {
      preGrid.innerHTML = `<div class="empty-decks-box">${t("emptyPresets")}</div>`;
    } else {
      preGrid.innerHTML = "";
      for (const d of presetDecks) preGrid.appendChild(buildDeckPreviewCard(d));
    }
  }

  function buildDeckPreviewCard(d) {
    const m = CRAFT_META[d.craft] || { sym: "❖", art: 10174120 };
    const cLabel = craftName(d.craft) || d.craft_cn;
    const coverId = d.cover_card_id || m.art;
    const el = document.createElement("article");
    el.className = "deck-preview-card";

    // Build top 6 unique cards by rarity/cost for visual preview
    const entries = Object.entries(d.counts || {})
      .map(([bid, qty]) => ({ bid: Number(bid), qty, cd: cardById.get(Number(bid)) }))
      .sort((a, b) => ((b.cd?.rarity || 0) - (a.cd?.rarity || 0)) || ((b.cd?.cost || 0) - (a.cd?.cost || 0)) || (a.bid - b.bid))
      .slice(0, 6);

    const countCls = d.count === 40 ? "ok" : d.count > 40 ? "over" : "draft";
    const countTxt = d.count === 40 ? "40 / 40" : t("draftCount", d.count);
    const tc = d.type_counts || { FOLLOWER: 0, SPELL: 0, AMULET: 0 };

    el.innerHTML = `
      <div class="dpc-banner" style="background-image:url('${cardImgUrl(coverId, "list")}')">
        <div class="dpc-top-row">
          <div class="dpc-badges">
            <span class="dpc-craft-tag">${OF && OF.meta(d.craft) ? CRAFT_SVG[d.craft] : m.sym} ${escapeHtml(cLabel)}</span>
            <span class="fmt-pill fmt-${d.format}">${escapeHtml(formatLabel(d.format))}</span>
          </div>
          <span class="dpc-code-pill" title="${escapeHtml(t("codeTitle"))}">#${escapeHtml(d.short_code)}</span>
        </div>
        <div class="dpc-title-row">
          <span class="dpc-title" title="${escapeHtml(d.name)}">${escapeHtml(d.name)}</span>
          <span class="dpc-count ${countCls}">${countTxt}</span>
        </div>
      </div>
      <div class="dpc-thumbs">
        ${entries.map((it) => `
          <div class="dpc-thumb" title="${escapeHtml(it.cd?.name || it.bid)}">
            <img src="${cardImgUrl(it.bid)}" loading="lazy" alt="" />
            <span class="qty-badge">×${it.qty}</span>
          </div>
        `).join("")}
      </div>
      <div class="dpc-stats-line">
        <span>${escapeHtml(t("statsLine", tc.FOLLOWER, tc.SPELL, tc.AMULET))}</span>
        <span>${escapeHtml(d.battle_ready ? t("battleReady") : t("need40"))}</span>
      </div>
      <div class="dpc-actions"></div>
    `;

    const actions = el.querySelector(".dpc-actions");
    if (d.is_preset) {
      const btnCopy = document.createElement("button");
      btnCopy.className = "sv-btn sv-btn-primary";
      btnCopy.textContent = t("btnCopyToMine");
      btnCopy.onclick = async () => {
        try {
          const res = await apiPost(withLang("/api/decks/duplicate"), { source_id: d.id });
          allDecks = mergeDecks(res.decks, [...loadLocalUserDecks(), res.deck]);
          saveLocalUserDecks(allDecks);
          showToast(t("toastCopiedDeck", res.deck.name));
          renderPortal();
        } catch (err) { showToast(err.message, true); }
      };
      actions.appendChild(btnCopy);

      const btnInspect = document.createElement("button");
      btnInspect.className = "sv-btn sv-btn-slate";
      btnInspect.textContent = t("btnInspectEditor");
      btnInspect.onclick = () => openDeckInEditor(d, { asCopy: true });
      actions.appendChild(btnInspect);
    } else {
      const btnEdit = document.createElement("button");
      btnEdit.className = "sv-btn sv-btn-primary";
      btnEdit.textContent = t("btnEdit");
      btnEdit.onclick = () => openDeckInEditor(d, { asCopy: false });
      actions.appendChild(btnEdit);

      const btnDup = document.createElement("button");
      btnDup.className = "sv-btn sv-btn-slate";
      btnDup.textContent = t("btnDup");
      btnDup.onclick = async () => {
        try {
          const res = await apiPost(withLang("/api/decks"), {
            name: `${d.name}${t("copySuffix")}`.slice(0, 24),
            craft: d.craft,
            format: d.format,
            cards: d.cards,
            cover_card_id: d.cover_card_id,
          });
          allDecks = mergeDecks(res.decks, [...loadLocalUserDecks(), res.deck]);
          saveLocalUserDecks(allDecks);
          showToast(t("toastCreatedCopy", res.deck.name));
          renderPortal();
        } catch (err) { showToast(err.message, true); }
      };
      actions.appendChild(btnDup);

      const btnDel = document.createElement("button");
      btnDel.className = "sv-btn sv-btn-crimson";
      btnDel.textContent = t("btnDelete");
      btnDel.onclick = async () => {
        if (!confirm(t("confirmDelDeck", d.name))) return;
        try {
          const remainingLocal = loadLocalUserDecks().filter((x) => x.id !== d.id);
          saveLocalUserDecks(remainingLocal);
          let srvDecks = allDecks.filter((x) => x.id !== d.id);
          try {
            const res = await apiPost(withLang("/api/decks/delete"), { id: d.id });
            srvDecks = res.decks;
          } catch {}
          allDecks = mergeDecks(srvDecks, remainingLocal);
          showToast(t("toastDeletedDeck", d.name));
          renderPortal();
        } catch (err) { showToast(err.message, true); }
      };
      actions.appendChild(btnDel);
    }

    const btnCode = document.createElement("button");
    btnCode.className = "sv-btn sv-btn-slate";
    btnCode.textContent = t("btnCode");
    btnCode.onclick = () => copyText(d.deck_code);
    actions.appendChild(btnCode);

    if (d.battle_ready) {
      const btnBattle = document.createElement("button");
      btnBattle.className = "sv-btn sv-btn-gold";
      btnBattle.textContent = t("btnBattleShort");
      btnBattle.onclick = () => openBattleModal(d.id);
      actions.appendChild(btnBattle);
    }
    return el;
  }

  // ==================== SETUP VIEW ====================
  function renderSetup() {
    document.querySelectorAll("#setup-format-grid .setup-fmt-card[data-fmt]").forEach((btn) => {
      btn.classList.toggle("selected", btn.dataset.fmt === setupFormat);
    });
    const grid = $("setup-craft-grid");
    grid.innerHTML = "";
    for (const code of CRAFT_ORDER) {
      const m = CRAFT_META[code];
      const cname = craftName(code);
      const btn = document.createElement("button");
      btn.className = "craft-pick-card" + (setupCraft === code ? " selected" : "") + (OF ? " official-tab" : "");
      btn.innerHTML = OF
        ? `
        <img class="cp-tab cp-off" src="${OF.selectOff(code)}" alt="" />
        <img class="cp-tab cp-on" src="${OF.selectOn(code)}" alt="" />
        <strong>${escapeHtml(cname)}</strong>
      `
        : `
        <img src="${cardImgUrl(m.art)}" alt="${escapeHtml(cname)}" />
        <span class="cp-sym" style="color:${m.color}">${CRAFT_SVG[code]}</span>
        <strong>${escapeHtml(cname)}</strong>
      `;
      btn.onclick = () => {
        setupCraft = code;
        renderSetup();
      };
      grid.appendChild(btn);
    }
    paintCraftBackdrop(setupCraft);
  }

  // ==================== EDITOR INITIALIZATION & FILTERING ====================
  function resetAllFilters() {
    editor.showNeutral = true;
    editor.showClass = true;
    editor.keyword = "";
    editor.selectedSets = new Set(catalog.card_sets.map((s) => s.id));
    editor.selectedCosts = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    editor.selectedTypes = new Set(["FOLLOWER", "SPELL", "AMULET"]);
    editor.selectedRarities = new Set([1, 2, 3, 4]);
    editor.atkMin = "";
    editor.atkMax = "";
    editor.lifeMin = "";
    editor.lifeMax = "";
    editor.tribeId = "";
    editor.skillName = "";
    editor.onlyStyle = false;
    editor.onlyScripted = false;
    syncFilterControlsFromState();
  }

  function openNewDeckInEditor(craft, format) {
    editor.deckId = null;
    editor.shortCode = "";
    editor.name = "";
    editor.craft = craft;
    editor.format = format;
    editor.coverCardId = null;
    editor.counts = new Map();
    resetAllFilters();
    showView("editor");
  }

  function openDeckInEditor(deckObj, { asCopy = false } = {}) {
    editor.deckId = asCopy ? null : deckObj.id;
    editor.shortCode = asCopy ? "" : (deckObj.short_code || "");
    editor.name = asCopy ? `${deckObj.name}${t("editCopySuffix")}` : deckObj.name;
    editor.craft = deckObj.craft;
    editor.format = deckObj.format || "unlimited";
    editor.coverCardId = deckObj.cover_card_id || null;
    editor.counts = new Map();
    for (const bid of deckObj.cards || []) {
      const id = Number(bid);
      editor.counts.set(id, (editor.counts.get(id) || 0) + 1);
    }
    resetAllFilters();
    showView("editor");
  }

  function buildFilterDrawerControls() {
    // Card sets (11 official expansions)
    const setsEl = $("dd-sets");
    setsEl.innerHTML = "";
    for (const s of catalog.card_sets) {
      const lbl = document.createElement("label");
      lbl.className = "dd-chk";
      lbl.innerHTML = `<input type="checkbox" name="f-set" value="${s.id}" checked /><span>${escapeHtml(s.name)}</span>`;
      lbl.querySelector("input").onchange = () => { readFiltersAndRender(); };
      setsEl.appendChild(lbl);
    }

    // Cost pills (0..9, 10+)
    const costsEl = $("dd-costs");
    costsEl.innerHTML = "";
    for (let c = 0; c <= 10; c++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cost-pill active";
      btn.dataset.cost = String(c);
      btn.textContent = c === 10 ? "10+" : String(c);
      btn.onclick = () => {
        if (editor.selectedCosts.has(c)) editor.selectedCosts.delete(c);
        else editor.selectedCosts.add(c);
        btn.classList.toggle("active", editor.selectedCosts.has(c));
        renderCardGrid();
      };
      costsEl.appendChild(btn);
    }

    // Attack & Health min-max dropdowns
    const fillRange = (selId, start, end) => {
      const sel = $(selId);
      sel.innerHTML = `<option value="">${escapeHtml(t("anyOption"))}</option>`;
      for (let v = start; v <= end; v++) {
        sel.innerHTML += `<option value="${v}">${v}</option>`;
      }
      sel.onchange = () => readFiltersAndRender();
    };
    fillRange("f-atk-min", 0, 13);
    fillRange("f-atk-max", 0, 13);
    fillRange("f-life-min", 1, 20);
    fillRange("f-life-max", 1, 20);

    // Tribes dropdown
    const tribeSel = $("f-tribe");
    tribeSel.innerHTML = `<option value="">${escapeHtml(t("traitAny"))}</option>`;
    for (const tObj of catalog.tribes) {
      tribeSel.innerHTML += `<option value="${tObj.id}">${escapeHtml(tObj.name)}</option>`;
    }
    tribeSel.onchange = () => readFiltersAndRender();

    // Ability Keyword dropdown
    const skillSel = $("f-skill");
    skillSel.innerHTML = `<option value="">${escapeHtml(t("skillAny"))}</option>`;
    for (const sk of catalog.skills) {
      skillSel.innerHTML += `<option value="${escapeHtml(sk.name)}">${escapeHtml(sk.name)}</option>`;
    }
    skillSel.onchange = () => readFiltersAndRender();

    // Type & Rarity & Special checkboxes
    document.querySelectorAll('input[name="f-type"], input[name="f-rarity"]').forEach((el) => {
      el.onchange = () => readFiltersAndRender();
    });
    $("f-only-style").onchange = () => readFiltersAndRender();
    $("f-only-scripted").onchange = () => readFiltersAndRender();
  }

  function syncFilterControlsFromState() {
    $("ed-keyword").value = editor.keyword;
    $("ed-format-select").value = editor.format;
    if ($("ed-format-hex")) $("ed-format-hex").className = `fmt-dot fmt-dot-${editor.format}`;
    $("tog-neutral").classList.toggle("active", editor.showNeutral);
    $("tog-class").classList.toggle("active", editor.showClass);
    if ($("tog-neutral-svg")) $("tog-neutral-svg").innerHTML = CRAFT_SVG.NEUTRAL;
    $("tog-class-icon").innerHTML = CRAFT_SVG[editor.craft] || CRAFT_SVG.PORTAL;
    $("tog-class-name").textContent = craftName(editor.craft);

    document.querySelectorAll('input[name="f-set"]').forEach((cb) => {
      cb.checked = editor.selectedSets.has(Number(cb.value));
    });
    document.querySelectorAll("#dd-costs .cost-pill").forEach((btn) => {
      btn.classList.toggle("active", editor.selectedCosts.has(Number(btn.dataset.cost)));
    });
    document.querySelectorAll('input[name="f-type"]').forEach((cb) => {
      cb.checked = editor.selectedTypes.has(cb.value);
    });
    document.querySelectorAll('input[name="f-rarity"]').forEach((cb) => {
      cb.checked = editor.selectedRarities.has(Number(cb.value));
    });
    $("f-atk-min").value = editor.atkMin;
    $("f-atk-max").value = editor.atkMax;
    $("f-life-min").value = editor.lifeMin;
    $("f-life-max").value = editor.lifeMax;
    $("f-tribe").value = editor.tribeId;
    $("f-skill").value = editor.skillName;
    $("f-only-style").checked = editor.onlyStyle;
    $("f-only-scripted").checked = editor.onlyScripted;
  }

  function readFiltersAndRender() {
    editor.keyword = $("ed-keyword").value.trim();
    editor.selectedSets = new Set(
      [...document.querySelectorAll('input[name="f-set"]:checked')].map((x) => Number(x.value))
    );
    editor.selectedTypes = new Set(
      [...document.querySelectorAll('input[name="f-type"]:checked')].map((x) => x.value)
    );
    editor.selectedRarities = new Set(
      [...document.querySelectorAll('input[name="f-rarity"]:checked')].map((x) => Number(x.value))
    );
    editor.atkMin = $("f-atk-min").value;
    editor.atkMax = $("f-atk-max").value;
    editor.lifeMin = $("f-life-min").value;
    editor.lifeMax = $("f-life-max").value;
    editor.tribeId = $("f-tribe").value;
    editor.skillName = $("f-skill").value;
    editor.onlyStyle = $("f-only-style").checked;
    editor.onlyScripted = $("f-only-scripted").checked;
    renderCardGrid();
  }

  function hasActiveDetailFilters() {
    if (editor.selectedSets.size < catalog.card_sets.length) return true;
    if (editor.selectedCosts.size < 11) return true;
    if (editor.selectedTypes.size < 3) return true;
    if (editor.selectedRarities.size < 4) return true;
    if (editor.atkMin || editor.atkMax || editor.lifeMin || editor.lifeMax) return true;
    if (editor.tribeId || editor.skillName || editor.onlyStyle || editor.onlyScripted) return true;
    return false;
  }

  function cardAllowedInCurrentFormat(cd) {
    if (editor.format === "rotation" && !cd.is_include_rotation) return false;
    if (editor.format === "basic" && cd.card_set_id !== 10000) return false;
    return true;
  }

  function computeFilteredCards() {
    const kw = editor.keyword.toLowerCase();
    const atkMin = editor.atkMin !== "" ? Number(editor.atkMin) : null;
    const atkMax = editor.atkMax !== "" ? Number(editor.atkMax) : null;
    const lifeMin = editor.lifeMin !== "" ? Number(editor.lifeMin) : null;
    const lifeMax = editor.lifeMax !== "" ? Number(editor.lifeMax) : null;
    const tribeFilter = editor.tribeId !== "" ? Number(editor.tribeId) : null;

    return catalog.cards.filter((c) => {
      // Craft visibility
      const isClass = c.craft === editor.craft;
      const isNeutral = c.craft === "NEUTRAL";
      if (!((isClass && editor.showClass) || (isNeutral && editor.showNeutral))) return false;
      // Format
      if (!cardAllowedInCurrentFormat(c)) return false;
      // Sets
      if (!editor.selectedSets.has(c.card_set_id)) return false;
      // Cost
      const costBucket = c.cost >= 10 ? 10 : c.cost;
      if (!editor.selectedCosts.has(costBucket)) return false;
      // Type
      const normType = c.card_type === "AMULET_COUNTDOWN" ? "AMULET" : c.card_type;
      if (!editor.selectedTypes.has(normType)) return false;
      // Rarity
      if (!editor.selectedRarities.has(c.rarity)) return false;
      // Attack / Health (only followers if range set)
      if (atkMin !== null && (c.card_type !== "FOLLOWER" || c.atk < atkMin)) return false;
      if (atkMax !== null && (c.card_type !== "FOLLOWER" || c.atk > atkMax)) return false;
      if (lifeMin !== null && (c.card_type !== "FOLLOWER" || c.life < lifeMin)) return false;
      if (lifeMax !== null && (c.card_type !== "FOLLOWER" || c.life > lifeMax)) return false;
      // Tribe
      if (tribeFilter !== null && !(c.tribes || []).includes(tribeFilter)) return false;
      // Skill keyword
      if (editor.skillName && !(c.skill_keywords || []).includes(editor.skillName)) return false;
      // Style / Scripted
      if (editor.onlyStyle && c.style_count <= 0) return false;
      if (editor.onlyScripted && !c.scripted) return false;
      // Free-text keyword
      if (kw) {
        const hay = `${c.name} ${c.en_name} ${c.skill_text} ${(c.tribe_names || []).join(" ")} ${c.cv} ${c.illustrator} ${c.card_set_name}`.toLowerCase();
        if (!hay.includes(kw)) return false;
      }
      return true;
    });
  }

  // ==================== DECK MUTATION ====================
  function deckTotalCount() {
    let n = 0;
    for (const q of editor.counts.values()) n += q;
    return n;
  }

  function deckCardsFlatArray() {
    const out = [];
    const entries = [...editor.counts.entries()].sort((a, b) => {
      const ca = cardById.get(a[0]);
      const cb = cardById.get(b[0]);
      return ((ca?.cost ?? 99) - (cb?.cost ?? 99)) || ((ca?.craft === "NEUTRAL" ? 1 : 0) - (cb?.craft === "NEUTRAL" ? 1 : 0)) || (a[0] - b[0]);
    });
    for (const [bid, qty] of entries) {
      for (let i = 0; i < qty; i++) out.push(bid);
    }
    return out;
  }

  function groupQtyFor(cd) {
    const gid = cd.reprint_group_id || cd.base_id;
    let total = 0;
    for (const [bid, q] of editor.counts.entries()) {
      const c = cardById.get(bid);
      if (c && (c.reprint_group_id || c.base_id) === gid) total += q;
    }
    return total;
  }

  function changeCardQty(bid, delta) {
    const cd = cardById.get(bid);
    if (!cd) return;
    const maxCopy = cd.deck_enabled_num || 3;
    const cur = editor.counts.get(bid) || 0;
    if (delta > 0 && groupQtyFor(cd) >= maxCopy) {
      showToast(t("toastMaxCopy", cd.name, maxCopy), true);
      return;
    }
    const next = Math.max(0, Math.min(maxCopy, cur + delta));
    if (next === cur) return;
    if (next === 0) {
      editor.counts.delete(bid);
      if (editor.coverCardId === bid) editor.coverCardId = null;
    } else {
      editor.counts.set(bid, next);
    }
    updateTileVisual(bid);
    renderSidebar();
    if (!$("modal-detail").classList.contains("hidden") && detailCtx.cardId === bid && !detailCtx.isToken) {
      updateDetailStepper();
    }
  }

  function removeCardCompletely(bid) {
    editor.counts.delete(bid);
    if (editor.coverCardId === bid) editor.coverCardId = null;
    updateTileVisual(bid);
    renderSidebar();
  }

  function updateTileVisual(bid) {
    const tile = document.querySelector(`.card-tile[data-bid="${bid}"]`);
    if (!tile) return;
    const cd = cardById.get(bid);
    const maxCopy = cd?.deck_enabled_num || 3;
    const qty = editor.counts.get(bid) || 0;
    tile.classList.toggle("in-deck", qty > 0);
    tile.classList.toggle("maxed", qty >= maxCopy);
    tile.querySelector(".step-qty").textContent = String(qty);
    tile.querySelector(".btn-step-minus").disabled = qty <= 0;
    tile.querySelector(".btn-step-plus").disabled = qty >= maxCopy;
  }

  // ==================== RENDER EDITOR ====================
  function renderEditorAll() {
    syncFilterControlsFromState();
    renderCardGrid();
    renderSidebar();
  }

  function renderCardGrid() {
    editor.filteredCards = computeFilteredCards();
    $("ed-result-count").textContent = String(editor.filteredCards.length);
    $("filter-active-dot").classList.toggle("hidden", !hasActiveDetailFilters());

    const grid = $("ed-card-grid");
    grid.innerHTML = "";
    const frag = document.createDocumentFragment();

    for (const c of editor.filteredCards) {
      const qty = editor.counts.get(c.base_id) || 0;
      const maxCopy = c.deck_enabled_num || 3;
      const tile = document.createElement("div");
      tile.className = "card-tile" + (qty > 0 ? " in-deck" : "") + (qty >= maxCopy ? " maxed" : "");
      tile.dataset.bid = String(c.base_id);

      tile.innerHTML = `
        <div class="card-art-wrap" title="${escapeHtml(t("tileTitle", c.name))}">
          <img src="${cardImgUrl(c.base_id)}" loading="lazy" alt="${escapeHtml(c.name)}" />
          ${c.style_count > 0 ? `<button type="button" class="tile-style-btn" title="${escapeHtml(t("tileStyleTitle", c.style_count))}">${STYLE_SVG}</button>` : ""}
          <button type="button" class="tile-zoom-btn" title="${escapeHtml(t("tileZoomTitle"))}">${ZOOM_SVG}</button>
          ${c.scripted ? `<span class="tile-script-badge">${escapeHtml(t("scriptBadge"))}</span>` : ""}
        </div>
        <div class="tile-stepper">
          <button type="button" class="step-btn btn-step-minus" ${qty <= 0 ? "disabled" : ""}>−</button>
          <span class="step-qty">${qty}</span>
          <button type="button" class="step-btn btn-step-plus" ${qty >= maxCopy ? "disabled" : ""}>+</button>
        </div>
      `;

      const artWrap = tile.querySelector(".card-art-wrap");
      artWrap.onclick = (e) => {
        if (e.target.closest(".tile-zoom-btn") || e.target.closest(".tile-style-btn")) return;
        changeCardQty(c.base_id, +1);
      };
      artWrap.oncontextmenu = (e) => {
        e.preventDefault();
        changeCardQty(c.base_id, -1);
      };
      tile.querySelector(".tile-zoom-btn").onclick = (e) => {
        e.stopPropagation();
        openDetailModal(c.base_id, { isToken: false, styleIdx: -1 });
      };
      const stBtn = tile.querySelector(".tile-style-btn");
      if (stBtn) {
        stBtn.onclick = (e) => {
          e.stopPropagation();
          openDetailModal(c.base_id, { isToken: false, styleIdx: 0 });
        };
      }
      tile.querySelector(".btn-step-minus").onclick = () => changeCardQty(c.base_id, -1);
      tile.querySelector(".btn-step-plus").onclick = () => changeCardQty(c.base_id, +1);

      frag.appendChild(tile);
    }
    grid.appendChild(frag);
  }

  function renderSidebar() {
    const cm = CRAFT_META[editor.craft];
    $("sb-craft-emblem").innerHTML = CRAFT_SVG[editor.craft] || CRAFT_SVG.PORTAL;
    $("sb-craft-emblem").style.color = cm.color;
    $("sb-craft-name").textContent = craftName(editor.craft);
    paintCraftBackdrop(editor.craft);

    if ($("sb-format-hex")) $("sb-format-hex").className = `fmt-dot fmt-dot-${editor.format}`;
    const fmtBadge = $("sb-format-badge");
    fmtBadge.textContent = formatLabel(editor.format);
    fmtBadge.className = "sb-format-text";

    $("sb-deck-name-preview").textContent = editor.name || t("newDeckUnsaved");
    const scTag = $("sb-short-code-tag");
    if (editor.shortCode) {
      scTag.textContent = `#${editor.shortCode}`;
      scTag.classList.remove("hidden");
    } else {
      scTag.classList.add("hidden");
    }

    // Analytics: curve, type counts, total, illegal cards
    const curve = [0, 0, 0, 0, 0, 0, 0, 0];
    let nF = 0, nS = 0, nA = 0, total = 0;
    const illegalIds = [];

    const rows = [...editor.counts.entries()]
      .map(([bid, qty]) => ({ bid, qty, cd: cardById.get(bid) }))
      .filter((r) => r.cd)
      .sort((a, b) => (a.cd.cost - b.cd.cost) || ((a.cd.craft === "NEUTRAL" ? 1 : 0) - (b.cd.craft === "NEUTRAL" ? 1 : 0)) || (a.bid - b.bid));

    for (const r of rows) {
      total += r.qty;
      const bkt = r.cd.cost <= 1 ? 0 : (r.cd.cost >= 8 ? 7 : r.cd.cost - 1);
      curve[bkt] += r.qty;
      if (r.cd.card_type === "FOLLOWER") nF += r.qty;
      else if (r.cd.card_type === "SPELL") nS += r.qty;
      else nA += r.qty;
      if (!cardAllowedInCurrentFormat(r.cd)) illegalIds.push(r.bid);
    }

    // Render 8-column lime mana curve
    const maxCurve = Math.max(8, ...curve);
    const curveEl = $("sb-mana-curve");
    curveEl.innerHTML = "";
    for (let i = 0; i < 8; i++) {
      const pct = Math.round((curve[i] / maxCurve) * 100);
      const col = document.createElement("div");
      col.className = "mc-col";
      col.innerHTML = `
        <span class="mc-num">${curve[i]}</span>
        <div class="mc-track"><div class="mc-bar" style="height:${pct}%"></div></div>
        <span class="mc-lbl">${COST_BUCKETS[i]}</span>
      `;
      curveEl.appendChild(col);
    }

    // Counter color (white <40, cyan =40, crimson >40)
    $("sb-count-num").textContent = String(total);
    const mobFabTxt = $("mob-deck-fab-txt");
    if (mobFabTxt) mobFabTxt.textContent = `▤ ${total}/40`;
    const counterEl = $("sb-total-counter");
    counterEl.classList.toggle("exact", total === 40 && illegalIds.length === 0);
    counterEl.classList.toggle("over", total > 40);
    $("sb-type-follower").textContent = String(nF);
    $("sb-type-spell").textContent = String(nS);
    $("sb-type-amulet").textContent = String(nA);

    // Illegal format bar
    const illBar = $("sb-illegal-bar");
    if (illegalIds.length > 0) {
      $("sb-illegal-text").textContent = t("illegalBanner", illegalIds.length, formatLabel(editor.format));
      illBar.classList.remove("hidden");
    } else {
      illBar.classList.add("hidden");
    }

    // Save & Clear button state (official BYD behavior: dim when 0 cards, active glow when populated)
    const clearBtn = $("btn-clear-all");
    clearBtn.classList.toggle("inactive", total === 0);
    const saveBtn = $("btn-save-open");
    const isComplete = total === 40 && illegalIds.length === 0;
    saveBtn.textContent = isComplete ? t("saveComplete") : t("saveTemp");
    saveBtn.classList.toggle("ready", isComplete);
    saveBtn.classList.toggle("inactive", total === 0);

    // Deck row list
    const listEl = $("sb-deck-list");
    if (!rows.length) {
      listEl.innerHTML = `<div class="sb-empty-hint">${escapeHtml(t("sbEmptyHint"))}</div>`;
      return;
    }

    listEl.innerHTML = "";
    const frag = document.createDocumentFragment();
    for (const r of rows) {
      const c = r.cd;
      const maxCopy = c.deck_enabled_num || 3;
      const illegal = !cardAllowedInCurrentFormat(c);
      const row = document.createElement("div");
      row.className = "deck-row" + (illegal ? " illegal-row" : "");
      row.style.backgroundImage = `url('${cardImgUrl(c.base_id, "list")}')`;
      row.innerHTML = `
        <div class="dr-left">
          <div class="dr-cost-col">
            <span class="dr-cost-orb">${c.cost}</span>
            <span class="dr-rar rar-${c.rarity}">${escapeHtml(c.rarity_cn)}</span>
          </div>
          <div class="dr-name-col">
            <span class="dr-name">${escapeHtml(c.name)}</span>
            <div class="dr-mini-stepper">
              <button type="button" class="step-btn btn-r-minus">−</button>
              <span class="step-qty">${r.qty}</span>
              <button type="button" class="step-btn btn-r-plus" ${r.qty >= maxCopy ? "disabled" : ""}>+</button>
            </div>
          </div>
        </div>
        <button type="button" class="dr-remove-btn" title="${escapeHtml(t("removeAllTitle"))}">×</button>
      `;
      row.querySelector(".dr-left").onclick = (e) => {
        if (e.target.closest(".step-btn")) return;
        openDetailModal(c.base_id, { isToken: false, styleIdx: -1 });
      };
      row.querySelector(".btn-r-minus").onclick = (e) => { e.stopPropagation(); changeCardQty(c.base_id, -1); };
      row.querySelector(".btn-r-plus").onclick = (e) => { e.stopPropagation(); changeCardQty(c.base_id, +1); };
      row.querySelector(".dr-remove-btn").onclick = (e) => { e.stopPropagation(); removeCardCompletely(c.base_id); };
      frag.appendChild(row);
    }
    listEl.appendChild(frag);
  }

  // ==================== CARD DETAIL MODAL (1:1 Official Style) ====================
  function highlightKeywords(text) {
    return escapeHtml(text || t("noEffect")).replace(/(【[^】]+】|『[^』]+』|「[^」]+」)/g, `<span class="kw-hl">$1</span>`);
  }

  function openDetailModal(bid, { isToken = false, styleIdx = -1 } = {}) {
    const cd = isToken ? (tokenById.get(bid) || cardById.get(bid)) : (cardById.get(bid) || tokenById.get(bid));
    if (!cd) return;
    detailCtx = {
      cardId: bid,
      isToken: Boolean(cd.is_token),
      showEvo: false,
      styleIdx: styleIdx >= 0 && styleIdx < (cd.style_cards || []).length ? styleIdx : -1,
    };
    renderDetailModal();
    $("modal-detail").classList.remove("hidden");
  }

  function renderDetailModal() {
    const cd = detailCtx.isToken
      ? (tokenById.get(detailCtx.cardId) || cardById.get(detailCtx.cardId))
      : (cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId));
    if (!cd) return;

    const styles = cd.style_cards || [];
    const activeStyle = detailCtx.styleIdx >= 0 ? styles[detailCtx.styleIdx] : null;
    $("dt-name").textContent = (activeStyle && activeStyle.name) ? activeStyle.name : cd.name;

    const tribesTxt = (cd.tribe_names && cd.tribe_names.length) ? cd.tribe_names.join("·") : "-";
    const cvTxt = (activeStyle && activeStyle.cv) || cd.cv || "-";
    const metaParts = [
      `${t("metaTrait")}${tribesTxt}`,
      `${t("metaCraft")}${cd.craft_cn}`,
      `${t("metaSet")}${cd.card_set_name || t("setToken")}`,
      `${t("metaRarity")}${cd.rarity_cn}`,
      `${t("metaCv")}${cvTxt}`,
    ];
    if (cd.scripted) metaParts.push(t("metaScripted"));
    $("dt-meta").innerHTML = metaParts.map((p) => `<span>${escapeHtml(p)}</span>`).join("<span>|</span>");

    // Image URL (normal / evo / alternate style, supports direct R2 CDN!)
    const variant = (detailCtx.showEvo && cd.has_evo) ? "evo" : "card";
    $("dt-img").src = cardImgUrl(cd.base_id, variant, detailCtx.styleIdx);

    // Evo button
    const evoBtn = $("btn-dt-evo");
    if (cd.has_evo) {
      evoBtn.classList.remove("hidden");
      evoBtn.classList.toggle("active", detailCtx.showEvo);
      evoBtn.textContent = detailCtx.showEvo ? t("evoBefore") : t("evoBtn");
    } else {
      evoBtn.classList.add("hidden");
    }

    // Style carousel
    const stBar = $("dt-style-bar");
    if (styles.length > 0) {
      stBar.classList.remove("hidden");
      $("dt-style-label").textContent =
        detailCtx.styleIdx < 0 ? t("styleDefault", styles.length + 1) : t("styleAlt", detailCtx.styleIdx + 1, styles.length + 1);
    } else {
      stBar.classList.add("hidden");
    }

    // Skill & Flavour text
    const skillTxt = (detailCtx.showEvo && cd.evo_skill_text) ? cd.evo_skill_text : cd.skill_text;
    $("dt-skill").innerHTML = highlightKeywords(skillTxt);

    // Specific Effect sub-boxes (Faith / Crest / Crystallize / Accelerate — matches final_step_62.png!)
    const specBox = $("dt-specific-boxes");
    specBox.innerHTML = "";
    for (const se of cd.specific_effects || []) {
      const box = document.createElement("div");
      box.className = "spec-subbox";
      box.innerHTML = `
        <div class="spec-subbox-head">${escapeHtml(se.type_label)}${se.cost > 0 ? escapeHtml(t("specCost", se.cost)) : ""}</div>
        <div class="spec-subbox-body">${highlightKeywords(se.skill_text)}</div>
      `;
      specBox.appendChild(box);
    }

    const flav = detailCtx.showEvo
      ? ((activeStyle && activeStyle.evo_flavour_text) || cd.evo_flavour_text || cd.flavour_text)
      : ((activeStyle && activeStyle.flavour_text) || cd.flavour_text);
    $("dt-flavour").textContent = flav || "";
    $("dt-flavour").classList.toggle("hidden", !flav);

    // Prev/Next navigation across filtered list
    const idx = editor.filteredCards.findIndex((x) => x.base_id === cd.base_id);
    $("btn-dt-prev").disabled = idx <= 0;
    $("btn-dt-next").disabled = idx < 0 || idx >= editor.filteredCards.length - 1;

    // Stepper (only for deck-legal non-token cards while in editor)
    const canEditQty = !cd.is_token && !$("view-editor").classList.contains("hidden");
    $("dt-stepper").classList.toggle("hidden", !canEditQty);
    if (canEditQty) updateDetailStepper();

    // Right Linked Cards rail (关联卡牌)
    const relIds = cd.related_ids || [];
    $("dt-related-count").textContent = t("relatedCount", relIds.length);
    const railList = $("dt-related-list");
    railList.innerHTML = "";
    if (!relIds.length) {
      railList.innerHTML = `<div style="font-size:11px;color:#6e7c96;text-align:center;padding:18px 4px;">${escapeHtml(t("noRelated"))}</div>`;
    } else {
      for (const rid of relIds) {
        const rc = tokenById.get(rid) || cardById.get(rid);
        if (!rc) continue;
        const item = document.createElement("div");
        item.className = "rail-card";
        item.innerHTML = `<img src="${cardImgUrl(rid)}" alt="" /><span>${escapeHtml(rc.name)}</span>`;
        item.onclick = () => openDetailModal(rid, { isToken: Boolean(rc.is_token) });
        railList.appendChild(item);
      }
    }
  }

  function updateDetailStepper() {
    const cd = cardById.get(detailCtx.cardId);
    if (!cd) return;
    const qty = editor.counts.get(cd.base_id) || 0;
    const maxCopy = cd.deck_enabled_num || 3;
    $("dt-qty").textContent = String(qty);
    $("btn-dt-minus").disabled = qty <= 0;
    $("btn-dt-plus").disabled = qty >= maxCopy;
  }

  // ==================== SAVE & DECK CODE MODAL ====================
  function openSaveModal() {
    const total = deckTotalCount();
    const cards = deckCardsFlatArray();
    if (!cards.length) {
      showToast(t("toastNeedCard"), true);
      return;
    }
    const illegal = [...editor.counts.keys()].filter((bid) => {
      const cd = cardById.get(bid);
      return cd && !cardAllowedInCurrentFormat(cd);
    });
    if (illegal.length > 0) {
      showToast(t("toastIllegalSave", illegal.length, formatLabel(editor.format)), true);
      return;
    }

    const isExact40 = total === 40;
    $("sv-title").textContent = isExact40 ? t("saveComplete") : t("svTitleDraft");
    const badge = $("sv-status-badge");
    badge.textContent = isExact40 ? t("svBadgeReady") : t("svBadgeDraft", total);
    badge.className = "sv-status-badge" + (total > 40 ? " over" : !isExact40 ? " draft" : "");

    $("sv-name-input").value = editor.name || `${craftName(editor.craft)} · ${formatLabel(editor.format)}`;
    $("sv-name-len").textContent = `${$("sv-name-input").value.length} / 24`;

    const saveAsWrap = $("sv-save-as-wrap");
    if (editor.deckId) {
      saveAsWrap.classList.remove("hidden");
      $("sv-save-as-new").checked = false;
    } else {
      saveAsWrap.classList.add("hidden");
    }

    $("btn-sv-battle").classList.toggle("hidden", !isExact40);
    $("sv-code-box").classList.add("hidden");

    // Render 8-col cover picker grid
    const grid = $("sv-thumb-grid");
    grid.innerHTML = "";
    const entries = [...editor.counts.entries()]
      .map(([bid, qty]) => ({ bid, qty, cd: cardById.get(bid) }))
      .filter((r) => r.cd)
      .sort((a, b) => (a.cd.cost - b.cd.cost) || (a.bid - b.bid));

    if (!editor.coverCardId || !editor.counts.has(editor.coverCardId)) {
      const best = [...entries].sort((a, b) => (b.cd.rarity - a.cd.rarity) || (b.cd.cost - a.cd.cost))[0];
      editor.coverCardId = best ? best.bid : entries[0].bid;
    }

    for (const r of entries) {
      const th = document.createElement("div");
      th.className = "sv-thumb" + (editor.coverCardId === r.bid ? " cover" : "");
      th.title = t("svThumbTitle", r.cd.name);
      th.innerHTML = `<img src="${cardImgUrl(r.bid)}" alt="" /><span>×${r.qty}</span>`;
      th.onclick = () => {
        editor.coverCardId = r.bid;
        grid.querySelectorAll(".sv-thumb").forEach((x) => x.classList.remove("cover"));
        th.classList.add("cover");
      };
      grid.appendChild(th);
    }

    $("modal-save").classList.remove("hidden");
  }

  async function persistCurrentDeck({ launchBattle = false } = {}) {
    const name = $("sv-name-input").value.trim() || `${craftName(editor.craft)}${t("defaultDeckSuffix")}`;
    const saveAsNew = $("sv-save-as-new").checked;
    const payload = {
      id: (editor.deckId && !saveAsNew) ? editor.deckId : null,
      name,
      craft: editor.craft,
      format: editor.format,
      cards: deckCardsFlatArray(),
      cover_card_id: editor.coverCardId,
    };
    const res = await apiPost(withLang("/api/decks"), payload);
    const prevLocal = loadLocalUserDecks().filter((x) => x.id !== res.deck.id);
    allDecks = mergeDecks(res.decks, [res.deck, ...prevLocal]);
    saveLocalUserDecks(allDecks);
    editor.deckId = res.deck.id;
    editor.shortCode = res.deck.short_code;
    editor.name = res.deck.name;
    editor.coverCardId = res.deck.cover_card_id;
    renderSidebar();

    // Show issued codes immediately after save
    $("sv-short-code-row").classList.remove("hidden");
    $("sv-short-code-val").textContent = res.deck.short_code;
    $("sv-portable-code-val").value = res.deck.deck_code;
    if ($("sv-official-url-val") && $("sv-official-url-row")) {
      $("sv-official-url-val").value = res.deck.official_url || "";
      $("sv-official-url-row").classList.toggle("hidden", !res.deck.official_url);
    }
    $("sv-code-box").classList.remove("hidden");
    showToast(t("toastSaved", res.deck.name, res.deck.short_code));

    if (launchBattle && res.deck.battle_ready) {
      $("modal-save").classList.add("hidden");
      openBattleModal(res.deck.id);
    }
    return res.deck;
  }

  // ==================== BATTLE LAUNCH MODAL ====================
  function openBattleModal(preferredDeck0Id = null) {
    if (window.SVHeader) {
      window.SVHeader.openBattleModal("pvp", preferredDeck0Id);
      return;
    }
    const ready = allDecks.filter((d) => d.battle_ready);
    if (!ready.length) {
      showToast(t("toastNoReady"), true);
      return;
    }
    const sel0 = $("bt-deck0");
    const sel1 = $("bt-deck1");
    const optsHtml = ready.map((d) => {
      const tag = d.is_preset ? t("tagPreset") : t("tagMine");
      return `<option value="${escapeHtml(d.id)}">${tag} ${escapeHtml(d.name)} (${escapeHtml(craftName(d.craft))} · ${escapeHtml(formatLabel(d.format))})</option>`;
    }).join("");
    sel0.innerHTML = optsHtml;
    sel1.innerHTML = optsHtml;

    if (preferredDeck0Id && ready.some((d) => d.id === preferredDeck0Id)) {
      sel0.value = preferredDeck0Id;
    }
    // Default P2 to a different deck if possible
    const other = ready.find((d) => d.id !== sel0.value);
    if (other) sel1.value = other.id;
    $("modal-battle").classList.remove("hidden");
  }

  // ==================== QR SCREENSHOT DECODER & DECK CODE IMPORT ====================
  async function decodeQrFromImageFile(file) {
    if (!file) throw new Error(t("toastQrNotFound"));

    // 1. Native BarcodeDetector when available
    if (typeof window.BarcodeDetector === "function" && typeof window.createImageBitmap === "function") {
      try {
        const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
        const bmp = await window.createImageBitmap(file);
        try {
          const hits = await detector.detect(bmp);
          const raw = hits && hits[0] && hits[0].rawValue ? String(hits[0].rawValue).trim() : "";
          if (raw) return raw;
        } finally {
          bmp.close?.();
        }
      } catch {}
    }

    // 2. Pure-JS jsQR multi-scale + corner-crop scan for uncropped screenshots
    if (typeof window.jsQR !== "function") {
      throw new Error(t("toastQrNotFound"));
    }
    const objUrl = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.decoding = "sync";
      await new Promise((resolve, reject) => {
        img.onload = resolve;
        img.onerror = () => reject(new Error(t("toastQrNotFound")));
        img.src = objUrl;
      });
      const nw = img.naturalWidth || img.width;
      const nh = img.naturalHeight || img.height;
      if (!nw || !nh) throw new Error(t("toastQrNotFound"));

      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.imageSmoothingEnabled = false;

      const scanRegion = (sx, sy, sw, sh, dstW, dstH) => {
        const w = Math.max(16, Math.round(dstW));
        const h = Math.max(16, Math.round(dstH));
        canvas.width = w;
        canvas.height = h;
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, w, h);
        ctx.drawImage(img, sx, sy, sw, sh, 0, 0, w, h);
        const id = ctx.getImageData(0, 0, w, h);
        const res = window.jsQR(id.data, w, h, { inversionAttempts: "attemptBoth" });
        return res && res.data ? String(res.data).trim() : "";
      };

      const maxDim = Math.max(nw, nh);
      const targetMaxSizes = [1200, 1800, maxDim <= 2600 ? maxDim : 2400];
      for (const tmax of targetMaxSizes) {
        const sc = Math.min(1, tmax / maxDim);
        const hit = scanRegion(0, 0, nw, nh, nw * sc, nh * sc);
        if (hit) return hit;
      }

      const crops = [
        [0.55, 0.50, 0.45, 0.50, 1.0],
        [0.65, 0.65, 0.35, 0.35, 1.5],
        [0.00, 0.50, 0.45, 0.50, 1.0],
        [0.55, 0.00, 0.45, 0.50, 1.0],
        [0.00, 0.65, 1.00, 0.35, 1.0],
        [0.00, 0.00, 0.45, 0.50, 1.0],
        [0.20, 0.20, 0.60, 0.60, 1.0],
      ];
      for (const [rx, ry, rw, rh, upscale] of crops) {
        const sx = Math.floor(nw * rx);
        const sy = Math.floor(nh * ry);
        const sw = Math.max(16, Math.floor(nw * rw));
        const sh = Math.max(16, Math.floor(nh * rh));
        const scale = Math.min(upscale, 1200 / Math.max(sw, sh));
        const hit = scanRegion(sx, sy, sw, sh, sw * scale, sh * scale);
        if (hit) return hit;
      }
      throw new Error(t("toastQrNotFound"));
    } finally {
      URL.revokeObjectURL(objUrl);
    }
  }

  async function handleQrImageFile(file) {
    if (!file) return;
    showToast(t("toastQrDecoding"));
    try {
      const qrText = await decodeQrFromImageFile(file);
      if ($("imp-code-input")) $("imp-code-input").value = qrText;
      $("modal-import")?.classList.add("hidden");
      await importCodeAndEdit(qrText);
    } catch (err) {
      showToast(err.message || t("toastQrNotFound"), true);
    }
  }

  async function importCodeAndEdit(rawCode) {
    const code = (rawCode || "").trim();
    if (!code) {
      showToast(t("toastEnterCode"), true);
      return;
    }
    // Check browser-saved local decks first for 4-char quick code (works even on stateless Cloud Run!)
    if (code.length === 4) {
      const hit = allDecks.find((d) => String(d.short_code || "").toUpperCase() === code.toUpperCase());
      if (hit) {
        openDeckInEditor({
          id: null,
          name: hit.name,
          craft: hit.craft,
          format: hit.format,
          cards: hit.cards,
          cover_card_id: hit.cover_card_id,
        }, { asCopy: true });
        showToast(t("toastImported", hit.name, hit.cards.length));
        return;
      }
    }
    try {
      const res = await apiPost(withLang("/api/decks/decode"), { code });
      const d = res.decoded;
      openDeckInEditor({
        id: null,
        name: d.name,
        craft: d.craft,
        format: d.format,
        cards: d.cards,
        cover_card_id: d.cover_card_id,
      }, { asCopy: true });
      showToast(t("toastImported", d.name, d.cards.length));
    } catch (err) {
      showToast(err.message, true);
    }
  }

  // ==================== EVENT WIRING ====================
  function wireEvents() {
    // Portal & Setup top nav + unified SVHeader integration
    document.querySelectorAll(".site-nav-link[data-nav]").forEach((btn) => {
      btn.onclick = () => showView(btn.dataset.nav);
    });
    if ($("btn-logo-home")) $("btn-logo-home").onclick = () => showView("portal");
    if ($("btn-setup-back-home")) $("btn-setup-back-home").onclick = () => showView("portal");
    if ($("btn-editor-logo")) $("btn-editor-logo").onclick = () => showView("portal");
    if ($("btn-setup-goto-mine")) $("btn-setup-goto-mine").onclick = () => showView("portal");
    if ($("btn-portal-battle")) $("btn-portal-battle").onclick = () => openBattleModal();
    if ($("btn-setup-battle")) $("btn-setup-battle").onclick = () => openBattleModal();

    if ($("portal-deck-search")) {
      $("portal-deck-search").oninput = (e) => {
        portalSearchKw = e.target.value;
        renderPortal();
      };
    }

    if (window.SVHeader) {
      window.SVHeader.onDeckRoute = (route) => {
        if (route === "build") {
          window.history.pushState({}, "", "/deck/build");
          showView("setup", { pushUrl: false });
          window.scrollTo({ top: 0, behavior: "smooth" });
        } else if (route === "search") {
          window.history.pushState({}, "", "/deck/search");
          showView("portal", { pushUrl: false });
          $("deck-search-anchor")?.scrollIntoView({ behavior: "smooth" });
          setTimeout(() => $("portal-deck-search")?.focus(), 180);
        } else {
          window.history.pushState({}, "", "/deck");
          showView("portal", { pushUrl: false });
          window.scrollTo({ top: 0, behavior: "smooth" });
        }
      };
    }

    window.addEventListener("sv:langchange", (e) => {
      if (e.detail?.lang) switchLanguage(e.detail.lang);
    });

    $("btn-hero-create").onclick = () => showView("setup");
    $("btn-section-new").onclick = () => showView("setup");
    $("btn-portal-code-go").onclick = () => importCodeAndEdit($("portal-code-input").value);
    $("portal-code-input").onkeydown = (e) => { if (e.key === "Enter") importCodeAndEdit($("portal-code-input").value); };
    if ($("btn-portal-qr")) $("btn-portal-qr").onclick = () => $("qr-file-input")?.click();

    document.querySelectorAll("#portal-format-tabs .fmt-tab").forEach((btn) => {
      btn.onclick = () => {
        portalFmtFilter = btn.dataset.fmt;
        document.querySelectorAll("#portal-format-tabs .fmt-tab").forEach((b) => b.classList.toggle("active", b === btn));
        renderPortal();
      };
    });

    // Setup interactions
    document.querySelectorAll("#setup-format-grid .setup-fmt-card[data-fmt]").forEach((btn) => {
      btn.onclick = () => {
        setupFormat = btn.dataset.fmt;
        renderSetup();
      };
    });
    $("btn-start-build").onclick = () => openNewDeckInEditor(setupCraft, setupFormat);
    $("btn-setup-code-go").onclick = () => importCodeAndEdit($("setup-code-input").value);
    $("setup-code-input").onkeydown = (e) => { if (e.key === "Enter") importCodeAndEdit($("setup-code-input").value); };
    if ($("btn-setup-qr")) $("btn-setup-qr").onclick = () => $("qr-file-input")?.click();

    // Editor topbar
    $("btn-editor-back").onclick = () => showView("portal");
    $("tog-neutral").onclick = () => {
      editor.showNeutral = !editor.showNeutral;
      $("tog-neutral").classList.toggle("active", editor.showNeutral);
      renderCardGrid();
    };
    $("tog-class").onclick = () => {
      editor.showClass = !editor.showClass;
      $("tog-class").classList.toggle("active", editor.showClass);
      renderCardGrid();
    };
    $("ed-format-select").onchange = () => {
      editor.format = $("ed-format-select").value;
      if ($("ed-format-hex")) $("ed-format-hex").className = `fmt-dot fmt-dot-${editor.format}`;
      renderCardGrid();
      renderSidebar();
    };
    $("ed-keyword").oninput = () => readFiltersAndRender();
    $("btn-filter-apply").onclick = () => readFiltersAndRender();
    $("btn-filter-reset").onclick = () => {
      resetAllFilters();
      renderCardGrid();
    };
    $("btn-detail-drawer").onclick = () => {
      const dr = $("detail-search-drawer");
      const open = dr.classList.toggle("hidden");
      $("btn-detail-drawer").classList.toggle("open", !open);
    };
    $("btn-drawer-close").onclick = () => {
      $("detail-search-drawer").classList.add("hidden");
      $("btn-detail-drawer").classList.remove("open");
    };

    // Per-section reset links inside detailed search drawer
    document.querySelectorAll(".dd-reset-link").forEach((btn) => {
      btn.onclick = () => {
        const key = btn.dataset.reset;
        if (key === "sets") editor.selectedSets = new Set(catalog.card_sets.map((s) => s.id));
        if (key === "costs") editor.selectedCosts = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
        if (key === "types") editor.selectedTypes = new Set(["FOLLOWER", "SPELL", "AMULET"]);
        if (key === "rarities") editor.selectedRarities = new Set([1, 2, 3, 4]);
        if (key === "stats") { editor.atkMin = ""; editor.atkMax = ""; editor.lifeMin = ""; editor.lifeMax = ""; }
        if (key === "meta") { editor.tribeId = ""; editor.skillName = ""; }
        syncFilterControlsFromState();
        renderCardGrid();
      };
    });

    // Sidebar actions
    $("btn-strip-illegal").onclick = () => {
      let removed = 0;
      for (const bid of [...editor.counts.keys()]) {
        const cd = cardById.get(bid);
        if (cd && !cardAllowedInCurrentFormat(cd)) {
          editor.counts.delete(bid);
          removed++;
        }
      }
      renderCardGrid();
      renderSidebar();
      showToast(t("toastStripped", removed));
    };
    $("btn-clear-all").onclick = () => {
      if (deckTotalCount() === 0) return;
      $("modal-clear").classList.remove("hidden");
    };
    $("btn-clear-close").onclick = () => $("modal-clear").classList.add("hidden");
    $("btn-clear-cancel").onclick = () => $("modal-clear").classList.add("hidden");
    $("btn-clear-confirm").onclick = () => {
      editor.counts.clear();
      editor.coverCardId = null;
      $("modal-clear").classList.add("hidden");
      renderCardGrid();
      renderSidebar();
      showToast(t("toastCleared"));
    };

    $("btn-save-open").onclick = () => openSaveModal();
    const closeMobileSb = () => {
      $("deck-sidebar")?.classList.remove("mobile-open");
      $("mobile-sb-backdrop")?.classList.add("hidden");
    };
    if ($("btn-mobile-deck-drawer")) {
      $("btn-mobile-deck-drawer").onclick = () => {
        const sb = $("deck-sidebar");
        if (!sb) return;
        const opening = !sb.classList.contains("mobile-open");
        sb.classList.toggle("mobile-open", opening);
        $("mobile-sb-backdrop")?.classList.toggle("hidden", !opening);
      };
    }
    if ($("btn-sb-mobile-close")) $("btn-sb-mobile-close").onclick = closeMobileSb;
    if ($("mobile-sb-backdrop")) $("mobile-sb-backdrop").onclick = closeMobileSb;
    $("btn-sb-import").onclick = () => {
      $("imp-code-input").value = "";
      $("modal-import").classList.remove("hidden");
    };
    $("btn-sb-battle").onclick = () => {
      if (editor.deckId && deckTotalCount() === 40) {
        openBattleModal(editor.deckId);
      } else if (deckTotalCount() === 40) {
        openSaveModal();
        showToast(t("toastSaveBeforeBattle"));
      } else {
        openBattleModal();
      }
    };

    // Detail modal controls
    $("btn-detail-close").onclick = () => $("modal-detail").classList.add("hidden");
    $("modal-detail").onclick = (e) => { if (e.target === $("modal-detail")) $("modal-detail").classList.add("hidden"); };
    $("btn-dt-evo").onclick = () => { detailCtx.showEvo = !detailCtx.showEvo; renderDetailModal(); };
    $("btn-dt-style-prev").onclick = () => {
      const cd = cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId);
      const total = (cd?.style_cards?.length || 0) + 1;
      const pos = ((detailCtx.styleIdx + 1) - 1 + total) % total;
      detailCtx.styleIdx = pos - 1;
      renderDetailModal();
    };
    $("btn-dt-style-next").onclick = () => {
      const cd = cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId);
      const total = (cd?.style_cards?.length || 0) + 1;
      const pos = ((detailCtx.styleIdx + 1) + 1) % total;
      detailCtx.styleIdx = pos - 1;
      renderDetailModal();
    };
    $("btn-dt-prev").onclick = () => {
      const idx = editor.filteredCards.findIndex((x) => x.base_id === detailCtx.cardId);
      if (idx > 0) openDetailModal(editor.filteredCards[idx - 1].base_id);
    };
    $("btn-dt-next").onclick = () => {
      const idx = editor.filteredCards.findIndex((x) => x.base_id === detailCtx.cardId);
      if (idx >= 0 && idx < editor.filteredCards.length - 1) openDetailModal(editor.filteredCards[idx + 1].base_id);
    };
    $("btn-dt-minus").onclick = () => changeCardQty(detailCtx.cardId, -1);
    $("btn-dt-plus").onclick = () => changeCardQty(detailCtx.cardId, +1);

    // Save modal controls
    $("btn-save-close").onclick = () => $("modal-save").classList.add("hidden");
    $("sv-name-input").oninput = () => {
      $("sv-name-len").textContent = `${$("sv-name-input").value.length} / 24`;
    };
    $("btn-sv-submit").onclick = async () => {
      try { await persistCurrentDeck({ launchBattle: false }); }
      catch (err) { showToast(err.message, true); }
    };
    $("btn-sv-battle").onclick = async () => {
      try { await persistCurrentDeck({ launchBattle: true }); }
      catch (err) { showToast(err.message, true); }
    };
    $("btn-sv-issue-code").onclick = async () => {
      try {
        const res = await apiPost("/api/decks/encode", {
          craft: editor.craft,
          format: editor.format,
          cards: deckCardsFlatArray(),
        });
        $("sv-portable-code-val").value = res.deck_code;
        if ($("sv-official-url-val") && $("sv-official-url-row")) {
          $("sv-official-url-val").value = res.official_url || "";
          $("sv-official-url-row").classList.toggle("hidden", !res.official_url);
        }
        if (editor.shortCode) {
          $("sv-short-code-val").textContent = editor.shortCode;
          $("sv-short-code-row").classList.remove("hidden");
        } else {
          $("sv-short-code-row").classList.add("hidden");
        }
        $("sv-code-box").classList.remove("hidden");
        showToast(t("toastCodeIssued"));
      } catch (err) { showToast(err.message, true); }
    };
    document.querySelectorAll("[data-copy]").forEach((btn) => {
      btn.onclick = () => {
        const target = $(btn.dataset.copy);
        const val = target.tagName === "INPUT" ? target.value : target.textContent;
        copyText(val);
      };
    });

    // Import modal
    $("btn-import-close").onclick = () => $("modal-import").classList.add("hidden");
    $("btn-import-cancel").onclick = () => $("modal-import").classList.add("hidden");
    $("btn-import-confirm").onclick = async () => {
      $("modal-import").classList.add("hidden");
      await importCodeAndEdit($("imp-code-input").value);
    };
    if ($("btn-import-qr")) $("btn-import-qr").onclick = () => $("qr-file-input")?.click();
    if ($("qr-file-input")) {
      $("qr-file-input").onchange = async (e) => {
        const f = e.target.files && e.target.files[0];
        e.target.value = "";
        if (f) await handleQrImageFile(f);
      };
    }
    const dropEl = $("imp-qr-drop");
    if (dropEl) {
      dropEl.ondragover = (e) => { e.preventDefault(); dropEl.classList.add("dragover"); };
      dropEl.ondragleave = () => dropEl.classList.remove("dragover");
      dropEl.ondrop = async (e) => {
        e.preventDefault();
        dropEl.classList.remove("dragover");
        const f = e.dataTransfer?.files?.[0];
        if (f) await handleQrImageFile(f);
      };
    }
    document.addEventListener("paste", async (e) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const it of items) {
        if (it.kind === "file" && it.type.startsWith("image/")) {
          const f = it.getAsFile();
          if (f) {
            e.preventDefault();
            await handleQrImageFile(f);
            return;
          }
        }
      }
    });

    // Battle modal (creates isolated room + passes inline custom decks for Cloud Run statelessness!)
    $("btn-battle-close").onclick = () => $("modal-battle").classList.add("hidden");
    $("btn-battle-cancel").onclick = () => $("modal-battle").classList.add("hidden");
    $("btn-battle-launch").onclick = async () => {
      const d0Id = $("bt-deck0").value;
      const d1Id = $("bt-deck1").value;
      const d0Obj = allDecks.find((d) => d.id === d0Id);
      const d1Obj = allDecks.find((d) => d.id === d1Id);
      const payload = { deck0_id: d0Id, deck1_id: d1Id };
      if (d0Obj && !d0Obj.is_preset) {
        payload.deck0 = { id: d0Obj.id, name: d0Obj.name, craft: d0Obj.craft, format: d0Obj.format, cards: d0Obj.cards };
      }
      if (d1Obj && !d1Obj.is_preset) {
        payload.deck1 = { id: d1Obj.id, name: d1Obj.name, craft: d1Obj.craft, format: d1Obj.format, cards: d1Obj.cards };
      }
      try {
        const res = await apiPost(withLang("/api/rooms"), payload);
        window.location.href = `/battle?room=${encodeURIComponent(res.room_id)}&mode=local`;
      } catch (err) {
        showToast(err.message, true);
      }
    };

    // Language switchers across Portal / Setup / Editor topbars
    document.querySelectorAll("[data-lang-select]").forEach((sel) => {
      sel.onchange = () => switchLanguage(sel.value);
    });

    // Escape closes top modal
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      for (const mid of ["modal-detail", "modal-save", "modal-clear", "modal-battle", "modal-import"]) {
        if (!$(mid).classList.contains("hidden")) {
          $(mid).classList.add("hidden");
          return;
        }
      }
    });
  }

  async function loadLanguageData(lang) {
    currentLang = normalizeLang(lang);
    try { localStorage.setItem(LS_LANG_KEY, currentLang); } catch {}
    const [cfgRes, catRes, decksRes] = await Promise.all([
      apiGet(withLang("/api/config")).catch(() => ({})),
      apiGet(withLang("/api/cards")),
      apiGet(withLang("/api/decks")),
    ]);
    runtimeCfg = { ...runtimeCfg, ...cfgRes };
    catalog = catRes;
    allDecks = mergeDecks(decksRes.decks || [], loadLocalUserDecks());
    saveLocalUserDecks(allDecks);
    cardById = new Map(catalog.cards.map((c) => [c.base_id, c]));
    tokenById = new Map(Object.values(catalog.tokens || {}).map((tObj) => [tObj.base_id, tObj]));
  }

  async function switchLanguage(nextLang) {
    const norm = normalizeLang(nextLang);
    if (norm === currentLang) return;
    try {
      await loadLanguageData(norm);
      // Skill keyword names differ across languages; clear skill filter cleanly
      editor.skillName = "";
      if (!editor.selectedSets.size) {
        editor.selectedSets = new Set(catalog.card_sets.map((s) => s.id));
      }
      buildFilterDrawerControls();
      applyI18n();
      syncFilterControlsFromState();

      if (!$("view-portal").classList.contains("hidden")) renderPortal();
      if (!$("view-setup").classList.contains("hidden")) renderSetup();
      if (!$("view-editor").classList.contains("hidden")) renderEditorAll();
      if (!$("modal-detail").classList.contains("hidden")) renderDetailModal();
      showToast(t("toastLangSwitched"));
    } catch (err) {
      showToast(err.message, true);
    }
  }

  // ==================== BOOTSTRAP ====================
  async function init() {
    try {
      await loadLanguageData(currentLang);
      applyI18n();
      buildFilterDrawerControls();
      wireEvents();

      // Handle optional URL params: ?view=setup | ?edit=<deck_id> | ?format_1
      const sp = new URLSearchParams(window.location.search);
      if (sp.has("edit")) {
        const target = allDecks.find((d) => d.id === sp.get("edit"));
        if (target) {
          openDeckInEditor(target, { asCopy: Boolean(target.is_preset) });
          return;
        }
      }
      const qCraft = String(sp.get("craft") || "").toUpperCase();
      const curPath = window.location.pathname.replace(/\/+$/, "");
      if (CRAFT_META[qCraft]) {
        setupCraft = qCraft;
        showView("setup", { pushUrl: false });
      } else if (curPath === "/deck/build" || sp.get("view") === "setup") {
        showView("setup", { pushUrl: false });
      } else if (curPath === "/deck/search" || sp.get("view") === "search") {
        showView("portal", { pushUrl: false });
        setTimeout(() => {
          $("deck-search-anchor")?.scrollIntoView({ behavior: "smooth" });
          $("portal-deck-search")?.focus();
        }, 120);
      } else {
        showView("portal", { pushUrl: false });
      }
    } catch (err) {
      document.body.innerHTML = `<div style="padding:40px;color:#ff8a97;font-size:16px;">${escapeHtml(t("initFailed") + err.message)}</div>`;
    }
  }

  init();
})();
