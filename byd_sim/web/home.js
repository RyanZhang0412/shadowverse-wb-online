(() => {
  "use strict";

  const OF = window.SVOfficial;
  const HDR = window.SVHeader;

  const I18N = {
    chs: {
      pageTitle: "Shadowverse: Worlds Beyond（影之诗：超凡世界）模拟器",
      navCards: "卡牌",
      btnBattleNow: "开始对战",
      btnDeckPortal: "牌组编辑器",
      subCardList: "卡牌一览",
      secSetsCat: "卡牌",
      secSets: "卡包一览",
      sfLatest: "最新卡包",
      sfView: "查看该弹卡牌",
      sfAllCards: "卡牌一览（全卡检索）",
      sfDesc: (no) => `第 ${no} 弹卡包已完整收录。点击任意卡包查看该弹收录卡牌，或前往「牌组编辑器 → 卡牌一览」按职业与费用自由检索。`,
      setNo: (no) => `第 ${no} 弹`,
      secModes: "对战模式",
      tabOnlineTitle: "线上真人对战",
      tabOnlineSub: "双方输入同一 6 位 PIN 面对面联机",
      local2pTitle: "本地双人自由操控",
      mcLocalSub: "一台设备 · 双方明牌 · 自由撤回",
      tagSoon: "即将推出",
      localAiTitle: "本地人机对战（VS AI）",
      mcAiSub: "单人挑战 AI 对手（开发中）",
      toastAiSoon: "本地人机对战（AI）功能开发中，敬请期待！",
      footerNote: "本站为非官方粉丝制作的模拟器，与 Cygames 无关。游戏图像与素材版权归 ©Cygames, Inc. 所有。",
    },
    en: {
      pageTitle: "Shadowverse: Worlds Beyond — Simulator",
      navCards: "Cards",
      btnBattleNow: "Battle",
      btnDeckPortal: "Deck Portal",
      subCardList: "Card Library",
      secSetsCat: "CARDS",
      secSets: "Card Packs",
      sfLatest: "Latest Pack",
      sfView: "View Pack Cards",
      sfAllCards: "Card Library (All Cards)",
      sfDesc: (no) => `Card Pack #${no} is available. Click any pack to inspect its cards, or open Deck Portal → Card Library for full multi-filter search.`,
      setNo: (no) => `SET ${no}`,
      secModes: "Battle Modes",
      tabOnlineTitle: "Online PvP",
      tabOnlineSub: "Enter the same 6-digit PIN to battle live",
      local2pTitle: "Local Dual Control (2P)",
      mcLocalSub: "One device · open hands · single-step undo",
      tagSoon: "COMING SOON",
      localAiTitle: "Local VS AI",
      mcAiSub: "Solo battle vs AI (in development)",
      toastAiSoon: "VS AI mode is coming soon!",
      footerNote: "Unofficial fan-made simulator, not affiliated with Cygames. Game images and assets ©Cygames, Inc.",
    },
    ja: {
      pageTitle: "Shadowverse: Worlds Beyond — シミュレーター",
      navCards: "カード",
      btnBattleNow: "バトル",
      btnDeckPortal: "Deck Portal",
      subCardList: "カード一覧",
      secSetsCat: "カード",
      secSets: "カードパック",
      sfLatest: "最新パック",
      sfView: "収録カードを見る",
      sfAllCards: "カード一覧（全カード検索）",
      sfDesc: (no) => `第${no}弾カードパック収録済み。パックを選んで収録カードを確認するか、「Deck Portal → カード一覧」から詳細検索できます。`,
      setNo: (no) => `第${no}弾`,
      secModes: "バトルモード",
      tabOnlineTitle: "オンライン対戦",
      tabOnlineSub: "同じ6桁PINを入力してリアルタイム対戦",
      local2pTitle: "ローカル双方向操作（2P）",
      mcLocalSub: "1台で対戦 · 手札公開 · 1手戻し対応",
      tagSoon: "近日公開",
      localAiTitle: "ローカルAI対戦（VS AI）",
      mcAiSub: "AIとのソロバトル（開発中）",
      toastAiSoon: "AI対戦モードは現在開発中です。お楽しみに！",
      footerNote: "本サイトは非公式のファンメイドシミュレーターであり、Cygamesとは関係ありません。ゲーム画像・素材の著作権は©Cygames, Inc.に帰属します。",
    },
  };

  const $ = (id) => document.getElementById(id);
  const lang = () => (HDR ? HDR.getLang() : "chs");
  const t = (key, ...args) => {
    const d = I18N[lang()] || I18N.chs;
    const v = d[key] ?? I18N.chs[key] ?? key;
    return typeof v === "function" ? v(...args) : v;
  };
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function applyI18n() {
    document.title = t("pageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
  }

  function buildSets() {
    const grid = $("sets-grid");
    if (!grid || !OF) return;
    grid.innerHTML = "";
    for (const s of OF.SETS) {
      const a = document.createElement("a");
      a.className = "set-tile";
      a.href = `/cards?pack=${s.id}`;
      a.dataset.setId = String(s.id);
      a.innerHTML = `
        <span class="st-no">${esc(t("setNo", s.no))}</span>
        <img src="${OF.setLogo(s.id)}" alt="" loading="lazy" />
        <span class="st-name">${esc(OF.setName(s.id, lang()))}</span>
      `;
      a.addEventListener("mouseenter", () => featureSet(s));
      grid.appendChild(a);
    }
    featureSet(OF.SETS[0]);
  }

  function featureSet(s) {
    if (!$("sf-img")) return;
    $("sf-img").src = OF.setLogo(s.id);
    $("sf-name").textContent = OF.setName(s.id, lang());
    $("sf-desc").textContent = t("sfDesc", s.no);
    $("sf-link").href = `/cards?pack=${s.id}`;
    document.querySelectorAll(".set-tile").forEach((el) => el.classList.toggle("active", el.dataset.setId === String(s.id)));
  }

  function playMuted(video) {
    if (!video) return Promise.resolve();
    return video.play().catch(() => {
      const resume = () => {
        video.play().catch(() => {});
        document.removeEventListener("pointerdown", resume);
      };
      document.addEventListener("pointerdown", resume);
    });
  }

  function kvVideoUrl(baseName) {
    // Use wide desktop video (1920x1500) on all desktop/tablet viewports >= 768px
    const isMobile = window.matchMedia && window.matchMedia("(max-width: 767.98px)").matches;
    return `/official/video/${baseName}-${isMobile ? "mobile" : "desktop"}.mp4`;
  }

  function startKeyVisual() {
    const video = $("kv-video");
    if (!video) return;
    const targetSrc = kvVideoUrl("kv");
    if (video.getAttribute("src") !== targetSrc) {
      video.addEventListener("playing", () => video.classList.add("playing"), { once: true });
      video.src = targetSrc;
    }
    playMuted(video);
  }

  function startIntro() {
    const box = $("intro");
    const video = $("intro-video");
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      try { sessionStorage.setItem("bydIntroPlayed", "1"); } catch {}
      box.classList.add("fade");
      setTimeout(() => box.classList.add("hidden"), 650);
      startKeyVisual();
    };
    let played = false;
    try { played = sessionStorage.getItem("bydIntroPlayed") === "1"; } catch {}
    const sp = new URLSearchParams(window.location.search);
    if (played || !video || sp.get("play") === "1") {
      box.classList.add("hidden");
      startKeyVisual();
      return;
    }
    video.src = kvVideoUrl("intro");
    video.addEventListener("ended", finish, { once: true });
    video.addEventListener("error", finish, { once: true });
    $("intro-skip").onclick = finish;
    setTimeout(finish, 5500);
    playMuted(video);
  }

  $("btn-hero-play")?.addEventListener("click", () => HDR?.openBattleModal("pvp"));
  document.querySelectorAll("[data-open-tab]").forEach((btn) => {
    btn.addEventListener("click", () => HDR?.openBattleModal(btn.dataset.openTab));
  });
  $("btn-mode-ai-card")?.addEventListener("click", () => HDR?.showToast(t("toastAiSoon")));

  window.addEventListener("sv:langchange", () => {
    applyI18n();
    buildSets();
  });

  applyI18n();
  buildSets();
  startIntro();
})();
