/* Shared official-site asset registry (crafts, leaders, sets, brand) for every page. */
(function () {
  "use strict";
  const BASE = "/official";
  const CRAFT_ORDER = ["FOREST", "SWORD", "RUNE", "DRAGON", "ABYSS", "HAVEN", "PORTAL"];

  const CRAFTS = {
    FOREST: {
      slug: "forest", color: "#6fdc8c", glow: "rgba(111, 220, 140, 0.55)",
      names: { chs: "精灵", en: "Forestcraft", ja: "エルフ" },
      leader: { slug: "lovesign", names: { chs: "拉布赛因", en: "Lovesign", ja: "ラブサイン" } },
      desc: {
        chs: "以大量低费卡牌编织连击，借森林之力在一回合内爆发出惊人的伤害。",
        en: "Chain cheap cards into combos and unleash the forest's fury in a single explosive turn.",
        ja: "低コストカードを連ねてコンボを紡ぎ、森の力で一気に爆発的なダメージを叩き出す。",
      },
    },
    SWORD: {
      slug: "sword", color: "#f2c94c", glow: "rgba(242, 201, 76, 0.55)",
      names: { chs: "皇家护卫", en: "Swordcraft", ja: "ロイヤル" },
      leader: { slug: "marie-malisse", names: { chs: "玛丽·玛丽丝", en: "Marie Malisse", ja: "マリー・マリス" } },
      desc: {
        chs: "率领指挥官与士兵展开协同作战，以整齐的军势与疾驰突袭压制战场。",
        en: "Lead officers and troopers in coordinated assaults, overwhelming the board with disciplined ranks.",
        ja: "指揮官と兵士を率いて連携攻撃を仕掛け、統率の取れた軍勢で盤面を制圧する。",
      },
    },
    RUNE: {
      slug: "rune", color: "#7f9dff", glow: "rgba(127, 157, 255, 0.6)",
      names: { chs: "巫师", en: "Runecraft", ja: "ウィッチ" },
      leader: { slug: "kaori-yuihara", names: { chs: "结原香织", en: "Kaori Yuihara", ja: "結原カオリ" } },
      desc: {
        chs: "以法术增幅不断强化手中的咒文，召唤土之印与魔导之力扭转战局。",
        en: "Spellboost your arsenal, weave earth sigils and arcane might to turn the tide of battle.",
        ja: "スペルブーストで呪文を強化し、土の秘術と魔導の力で戦況を覆す。",
      },
    },
    DRAGON: {
      slug: "dragon", color: "#ff8f4d", glow: "rgba(255, 143, 77, 0.6)",
      names: { chs: "龙族", en: "Dragoncraft", ja: "ドラゴン" },
      leader: { slug: "galan", names: { chs: "加兰", en: "Galan", ja: "ガラン" } },
      desc: {
        chs: "提升 PP 上限进入觉醒状态，提前召唤强大的巨龙碾压对手。",
        en: "Ramp your PP into Overflow and call down colossal dragons ahead of schedule.",
        ja: "PP上限を伸ばして覚醒状態へ。強大なドラゴンをいち早く呼び出し相手を圧倒する。",
      },
    },
    ABYSS: {
      slug: "abyss", color: "#f06ab0", glow: "rgba(240, 106, 176, 0.6)",
      names: { chs: "梦魇", en: "Abysscraft", ja: "ナイトメア" },
      leader: { slug: "diawl", names: { chs: "迪亚乌尔", en: "Diawl", ja: "ディアウル" } },
      desc: {
        chs: "操纵墓场与亡者之力，以吸血与破坏不断蚕食对手的生命。",
        en: "Command the cemetery and the restless dead, draining life with every strike.",
        ja: "墓場と死者の力を操り、吸血と破壊で相手の体力を削り取っていく。",
      },
    },
    HAVEN: {
      slug: "haven", color: "#ffe7a3", glow: "rgba(255, 231, 163, 0.6)",
      names: { chs: "主教", en: "Havencraft", ja: "ビショップ" },
      leader: { slug: "esperanza", names: { chs: "埃斯佩兰莎", en: "Esperanza", ja: "エスペランサ" } },
      desc: {
        chs: "布下倒数护符与圣盾守护，以信仰之光在持久战中取得胜利。",
        en: "Deploy countdown amulets and holy wards, winning the long game by the light of faith.",
        ja: "カウントダウンアミュレットと守護で盤石の構え。信仰の光で持久戦を制する。",
      },
    },
    PORTAL: {
      slug: "portal", color: "#4fd8f2", glow: "rgba(79, 216, 242, 0.6)",
      names: { chs: "超越者", en: "Portalcraft", ja: "ネメシス" },
      leader: { slug: "dreizehn", names: { chs: "德莱泽恩", en: "Dreizehn", ja: "ドライツェーン" } },
      desc: {
        chs: "组装并融合创造物，以精密的机械运算构筑无可匹敌的战线。",
        en: "Assemble and fuse artifacts, building an unstoppable line with mechanical precision.",
        ja: "アーティファクトを組み上げ融合し、精密な機構で無敵の戦線を築き上げる。",
      },
    },
  };

  const SETS = [
    { id: 10010, no: 10, slug: "deicide-in-nacreheim", names: { chs: "涅格尔赫亚弑神事件", en: "Deicide in Nacreheim", ja: "ニーゲルヘリア神殺事件" } },
    { id: 10009, no: 9, slug: "revenants-of-azvaldt", names: { chs: "复苏的阿兹弗特", en: "Revenants of Azvaldt", ja: "アズヴォルト・レヴナント" } },
    { id: 10008, no: 8, slug: "chronicle-of-destiny", names: { chs: "命运编年史", en: "Chronicle of Destiny", ja: "クロニクル・オブ・デスティニー" } },
    { id: 10007, no: 7, slug: "anathemas-gambit", names: { chs: "弑神之安纳提玛", en: "Anathema's Gambit", ja: "神殺し・アナテマ" } },
    { id: 10006, no: 6, slug: "apocalypse-pact", names: { chs: "天启契约", en: "Apocalypse Pact", ja: "アポカリプス・パクト" } },
    { id: 10005, no: 5, slug: "blossoming-fate", names: { chs: "花醉游戏", en: "Blossoming Fate", ja: "花酔遊戯" } },
    { id: 10004, no: 4, slug: "skybound-dragons", names: { chs: "苍穹六龙", en: "Skybound Dragons", ja: "蒼空の六竜" } },
    { id: 10003, no: 3, slug: "heirs-of-the-omen", names: { chs: "灾杰的继承者", en: "Heirs of the Omen", ja: "絶傑の継承者" } },
    { id: 10002, no: 2, slug: "infinity-evolved", names: { chs: "无限进化", en: "Infinity Evolved", ja: "インフィニティ・エボルヴ" } },
    { id: 10001, no: 1, slug: "legends-rise", names: { chs: "传说揭幕", en: "Legends Rise", ja: "伝説の幕開け" } },
  ];
  const SET_BY_ID = new Map(SETS.map((s) => [s.id, s]));

  function meta(code) {
    return CRAFTS[String(code || "").toUpperCase()] || null;
  }
  function slug(code) {
    const m = meta(code);
    return m ? m.slug : "portal";
  }
  function pick(dict, lang) {
    return (dict && (dict[lang] || dict.chs)) || "";
  }

  window.SVOfficial = {
    BASE,
    CRAFT_ORDER,
    CRAFTS,
    SETS,
    meta,
    craftName: (code, lang) => pick(meta(code)?.names, lang),
    leaderName: (code, lang) => pick(meta(code)?.leader?.names, lang),
    craftDesc: (code, lang) => pick(meta(code)?.desc, lang),
    color: (code) => meta(code)?.color || "#4fd8f2",
    glow: (code) => meta(code)?.glow || "rgba(79, 216, 242, 0.55)",
    icon: (code) => `${BASE}/craft/icon/${slug(code)}.png`,
    bg: (code) => `${BASE}/craft/bg/${slug(code)}.webp`,
    bgSmall: (code) => `${BASE}/craft/bg-sm/${slug(code)}.webp`,
    selectOn: (code) => `${BASE}/craft/select-on/${slug(code)}.webp`,
    selectOff: (code) => `${BASE}/craft/select-off/${slug(code)}.webp`,
    face: (code) => `${BASE}/leader/face/${slug(code)}.webp`,
    bust: (code, alt = false) => `${BASE}/leader/bust/${slug(code)}${alt ? "-2" : ""}.webp`,
    full: (code) => `${BASE}/leader/full/${meta(code)?.leader?.slug || "dreizehn"}.webp`,
    setName: (setId, lang) => pick(SET_BY_ID.get(Number(setId))?.names, lang),
    setLogo: (setId) => {
      const s = SET_BY_ID.get(Number(setId));
      return s ? `${BASE}/set/${s.slug}.webp` : "";
    },
    brand: (name) => `${BASE}/brand/${name}.webp`,
    video: (name) => {
      const mobile = window.matchMedia && window.matchMedia("(max-width: 767px)").matches;
      return `${BASE}/video/${name}-${mobile ? "mobile" : "desktop"}.mp4`;
    },
    preload(urls) {
      for (const u of urls) {
        const img = new Image();
        img.decoding = "async";
        img.src = u;
      }
    },
  };
})();
