/* =====================================================================
   Shared Official Global Header, Image-2 Deck Dropdown & Battle Modal
   ===================================================================== */
(function () {
  "use strict";

  const LS_LANG_KEY = "byd_sim_lang";
  const LS_DECKS_KEY = "byd_sim_my_decks_v1";

  function normalizeLang(v) {
    const s = String(v || "").toLowerCase();
    if (s === "en" || s === "eng") return "en";
    if (s === "ja" || s === "jp" || s === "jpn") return "ja";
    return "chs";
  }

  const HTML_LANG = { chs: "zh-CN", en: "en", ja: "ja" };
  const LANG_LABELS = { chs: "简体中文", en: "English", ja: "日本語" };

  const DICT = {
    chs: {
      navHome: "首页",
      navCards: "卡牌",
      navDeckPortal: "牌组编辑器",
      subDeckPortal: "牌组编辑器",
      subCardList: "卡牌一览",
      subBuildDeck: "制作牌组",
      subSearchDeck: "搜索牌组",
      navBattle: "开始对战",
      modalTitle: "选择对战模式",
      tabOnlineTitle: "线上真人对战",
      tabOnlineSub: "双方输入同一 6 位 PIN 面对面联机",
      tabLocalTitle: "本地双人对战",
      tabLocalSub: "同一设备 · 自由双人测试",
      tabAiTitle: "本地人机对战",
      tabAiSub: "PIMC 博弈搜索 · 精确斩杀 AI",
      pvpDesc: "与好友约定同一个 6 位数字 PIN 码：第 1 位玩家创建联机房间，第 2 位玩家输入相同 PIN 即刻开战！双方互藏手牌、各自操控己方回合。",
      lblYourDeck: "选择你的出战牌组（40 张）",
      lblPinCode: "6 位面对面联机 PIN 码",
      btnGenPin: "随机生成",
      btnGoBuildDeck: "去配牌组",
      btnPvpJoin: "创建 / 加入联机对局",
      waitPinLbl: "联机房间 6 位 PIN 码",
      waitStatus: "正在等待对手输入相同 6 位 PIN 加入对局……",
      btnCopyPin: "复制 PIN 码",
      btnCancelWait: "取消等待",
      tagReady: "可立即游玩",
      tagSoon: "VS AI",
      local2pTitle: "本地双人自由操控",
      local2pDesc: "无需联网，单设备可同时操控先手（P1）与后手（P2）双方，支持双明牌练牌、单步撤回与任意自建卡组测试。",
      lblP1Deck: "P1 先手牌组（下方）",
      lblP2Deck: "P2 后手牌组（上方）",
      btnStartLocal2p: "开始本地双人对战",
      localAiTitle: "本地人机对战（VS AI）",
      localAiDesc: "搭载 swb-core 完整 982 卡规则与不完全信息蒙特卡洛（PIMC）树搜索 AI，支持本回合精确斩杀求解与全 7 职业构筑对局。",
      lblAiHumanDeck: "我方出战牌组（下方）",
      lblAiOppDeck: "AI 对手牌组（上方）",
      lblAiOrder: "先后手顺序",
      orderP1: "我方先手（P1）",
      orderP2: "我方后手（P2 · 额外 PP）",
      orderRand: "随机先后手",
      btnStartAi: "开始人机对战",
      btnStartAiSoon: "开始人机对战",
      tagPreset: "[预设] ",
      tagMine: "[我的] ",
      errPin6: "请输入 6 位数字 PIN 码（例如 482915）",
      toastPinCopied: (p) => `已复制 6 位联机 PIN：${p}`,
      toastMatched: "配对成功！正在进入对战桌……",
      toastAiSoon: "本地人机对战（AI）功能开发中，敬请期待！",
      toastCanceled: "已取消联机等待",
    },
    en: {
      navHome: "Home",
      navCards: "Cards",
      navDeckPortal: "Deck Portal",
      subDeckPortal: "Deck Portal",
      subCardList: "Card Library",
      subBuildDeck: "Deck Builder",
      subSearchDeck: "Deck Search",
      navBattle: "Battle",
      modalTitle: "Select Battle Mode",
      tabOnlineTitle: "Online PvP",
      tabOnlineSub: "Enter the same 6-digit PIN to battle live",
      tabLocalTitle: "Local 2P",
      tabLocalSub: "Offline · Dual Control Sandbox",
      tabAiTitle: "VS AI",
      tabAiSub: "PIMC Search · Exact Lethal AI",
      pvpDesc: "Share a 6-digit PIN with a friend: Player 1 creates the room and Player 2 joins with the same PIN. Hands are hidden from your opponent.",
      lblYourDeck: "Your Battle Deck (40 Cards)",
      lblPinCode: "6-Digit Match PIN",
      btnGenPin: "Random PIN",
      btnGoBuildDeck: "Deck Builder",
      btnPvpJoin: "Create / Join Online Match",
      waitPinLbl: "Room 6-Digit PIN",
      waitStatus: "Waiting for opponent to enter the same 6-digit PIN...",
      btnCopyPin: "Copy PIN",
      btnCancelWait: "Cancel",
      tagReady: "READY",
      tagSoon: "VS AI",
      local2pTitle: "Local Dual Control (2P)",
      local2pDesc: "Play offline on one device controlling both P1 and P2 — great for deck testing, open-hand practice, and single-step undo.",
      lblP1Deck: "P1 Deck (1st · Bottom)",
      lblP2Deck: "P2 Deck (2nd · Top)",
      btnStartLocal2p: "Start Local 2P Battle",
      localAiTitle: "Local VS AI",
      localAiDesc: "Powered by the full 982-card swb-core Rust engine and PIMC search Teacher with exact lethal solver.",
      lblAiHumanDeck: "Your Deck (Bottom)",
      lblAiOppDeck: "AI Opponent Deck (Top)",
      lblAiOrder: "Turn Order",
      orderP1: "Go First (P1)",
      orderP2: "Go Second (P2 · Bonus PP)",
      orderRand: "Random Order",
      btnStartAi: "Start VS AI Battle",
      btnStartAiSoon: "Start VS AI Battle",
      tagPreset: "[Preset] ",
      tagMine: "[My Deck] ",
      errPin6: "Please enter a 6-digit numeric PIN (e.g. 482915)",
      toastPinCopied: (p) => `Copied 6-digit PIN: ${p}`,
      toastMatched: "Match found! Entering battlefield...",
      toastAiSoon: "VS AI mode is coming soon!",
      toastCanceled: "Canceled matchmaking",
    },
    ja: {
      navHome: "ホーム",
      navCards: "カード",
      navDeckPortal: "Deck Portal",
      subDeckPortal: "Deck Portal",
      subCardList: "カード一覧",
      subBuildDeck: "デッキ作成",
      subSearchDeck: "デッキ検索",
      navBattle: "バトル",
      modalTitle: "バトルモード選択",
      tabOnlineTitle: "オンライン対戦",
      tabOnlineSub: "同じ6桁PINを入力してリアルタイム対戦",
      tabLocalTitle: "ローカル2P",
      tabLocalSub: "オフライン · 両陣営操作",
      tabAiTitle: "ローカルAI対戦",
      tabAiSub: "PIMC探索 · リーサル完全解析",
      pvpDesc: "フレンドと同じ6桁の数字PINを入力してマッチング！相手の手札は非公開で、それぞれのターンを操作します。",
      lblYourDeck: "使用デッキ（40枚）",
      lblPinCode: "6桁ルームPINコード",
      btnGenPin: "ランダム生成",
      btnGoBuildDeck: "デッキ作成へ",
      btnPvpJoin: "ルーム作成 / 参加",
      waitPinLbl: "6桁ルームPINコード",
      waitStatus: "対戦相手が同じ6桁PINを入力するのを待っています……",
      btnCopyPin: "PINをコピー",
      btnCancelWait: "キャンセル",
      tagReady: "プレイ可能",
      tagSoon: "VS AI",
      local2pTitle: "ローカル双方向操作（2P）",
      local2pDesc: "通信不要で1台の端末から先攻（P1）・後攻（P2）の両方を操作できます。公開手札での練習や1手戻しに対応。",
      lblP1Deck: "P1 先攻デッキ（下側）",
      lblP2Deck: "P2 後攻デッキ（上側）",
      btnStartLocal2p: "ローカル対戦を開始",
      localAiTitle: "ローカルAI対戦（VS AI）",
      localAiDesc: "swb-core全982カードルールと不完全情報PIMC探索AI・リーサル完全解析を搭載したソロ対戦モードです。",
      lblAiHumanDeck: "あなたのデッキ（下側）",
      lblAiOppDeck: "AI相手のデッキ（上側）",
      lblAiOrder: "先攻 / 後攻",
      orderP1: "あなたが先攻（P1）",
      orderP2: "あなたが後攻（P2 · EP+1）",
      orderRand: "ランダム",
      btnStartAi: "AI対戦を開始",
      btnStartAiSoon: "AI対戦を開始",
      tagPreset: "[プリセット] ",
      tagMine: "[マイ] ",
      errPin6: "6桁の数字PINを入力してください（例：482915）",
      toastPinCopied: (p) => `6桁PINをコピーしました：${p}`,
      toastMatched: "マッチング成立！バトルへ移動します……",
      toastAiSoon: "AI対戦モードは現在開発中です。お楽しみに！",
      toastCanceled: "待機をキャンセルしました",
    },
  };

  let currentLang = normalizeLang(
    new URLSearchParams(window.location.search).get("lang") || localStorage.getItem(LS_LANG_KEY) || "chs"
  );
  document.documentElement.lang = HTML_LANG[currentLang] || "zh-CN";

  function t(key, ...args) {
    const dict = DICT[currentLang] || DICT.chs;
    const val = dict[key] ?? DICT.chs[key] ?? key;
    return typeof val === "function" ? val(...args) : val;
  }

  function esc(s) {
    return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function detectActiveRoute() {
    const p = window.location.pathname.replace(/\/+$/, "") || "/";
    const sp = new URLSearchParams(window.location.search);
    if (p === "" || p === "/") return { top: "home", sub: "" };
    if (p === "/deck/cardslist" || p === "/cardslist" || (p === "/cards" && sp.get("view") === "list")) {
      return { top: "deck", sub: "cardslist" };
    }
    if (p === "/cards") return { top: "cards", sub: "" };
    if (p === "/deck/build" || (p === "/deck" && (sp.get("view") === "setup" || sp.get("view") === "editor" || sp.has("craft") || sp.has("edit")))) {
      return { top: "deck", sub: "build" };
    }
    if (p === "/deck/search" || (p === "/deck" && sp.get("view") === "search")) {
      return { top: "deck", sub: "search" };
    }
    if (p.startsWith("/deck")) return { top: "deck", sub: "portal" };
    return { top: "", sub: "" };
  }

  function ensureHeaderHost() {
    let hdr = document.getElementById("sv-gnav");
    if (!hdr) {
      hdr = document.createElement("header");
      hdr.id = "sv-gnav";
      document.body.prepend(hdr);
    }
    const route = detectActiveRoute();
    const isHome = route.top === "home";
    hdr.className = "sv-gnav" + (isHome ? "" : " sv-gnav--sub");
    document.body.classList.toggle("has-sv-subpage", !isHome);
    return hdr;
  }

  function renderHeader() {
    const hdr = ensureHeaderHost();
    const route = detectActiveRoute();
    hdr.innerHTML = `
      <a href="/" class="sv-gnav__logo" aria-label="Shadowverse: Worlds Beyond">
        <img src="/official/brand/header-logo.webp" alt="Shadowverse: Worlds Beyond" />
      </a>
      <nav class="sv-gnav__nav">
        <ul class="sv-gnav__list">
          <li class="sv-gnav__item">
            <a href="/" class="sv-gnav__link ${route.top === "home" ? "is-active" : ""}">
              <span class="sv-gnav__text">${esc(t("navHome"))}</span>
            </a>
          </li>
          <li class="sv-gnav__item">
            <a href="/cards" class="sv-gnav__link ${route.top === "cards" ? "is-active" : ""}">
              <span class="sv-gnav__text">${esc(t("navCards"))}</span>
            </a>
          </li>
          <li class="sv-gnav__item" id="sv-gnav-deck-item">
            <a href="/deck" class="sv-gnav__link ${route.top === "deck" ? "is-active" : ""}" id="sv-gnav-deck-trigger">
              <span class="sv-gnav__text">${esc(t("navDeckPortal"))}</span>
              <img class="sv-gnav__caret" src="/official/ui/arrow_under.svg" alt="" />
            </a>
            <div class="sv-gnav__dropdown" role="menu">
              <ul class="sv-gnav__sublist">
                <li><a href="/deck" data-deck-route="portal" class="sv-gnav__sublink ${route.sub === "portal" ? "is-active" : ""}">${esc(t("subDeckPortal"))}</a></li>
                <li><a href="/deck/cardslist" class="sv-gnav__sublink ${route.sub === "cardslist" ? "is-active" : ""}">${esc(t("subCardList"))}</a></li>
                <li><a href="/deck/build" data-deck-route="build" class="sv-gnav__sublink ${route.sub === "build" ? "is-active" : ""}">${esc(t("subBuildDeck"))}</a></li>
                <li><a href="/deck/search" data-deck-route="search" class="sv-gnav__sublink ${route.sub === "search" ? "is-active" : ""}">${esc(t("subSearchDeck"))}</a></li>
              </ul>
            </div>
          </li>
          <li class="sv-gnav__item">
            <button type="button" id="sv-gnav-battle-btn" class="sv-gnav__link sv-gnav__link--battle">
              <span class="sv-gnav__text">${esc(t("navBattle"))}</span>
            </button>
          </li>
        </ul>
      </nav>
      <div class="sv-gnav__right">
        <span class="sv-gnav__sep" aria-hidden="true"></span>
        <label class="sv-gnav__lang" title="Language / 语言 / 言語">
          <img class="sv-gnav__globe" src="/official/ui/lang_globe.svg" alt="" />
          <span class="sv-gnav__lang-label">${esc(LANG_LABELS[currentLang] || LANG_LABELS.chs)}</span>
          <img class="sv-gnav__caret" src="/official/ui/arrow_under.svg" alt="" />
          <select id="sv-gnav-lang-select" aria-label="Language">
            <option value="chs" ${currentLang === "chs" ? "selected" : ""}>简体中文</option>
            <option value="en" ${currentLang === "en" ? "selected" : ""}>English</option>
            <option value="ja" ${currentLang === "ja" ? "selected" : ""}>日本語</option>
          </select>
        </label>
      </div>
    `;

    const deckItem = document.getElementById("sv-gnav-deck-item");
    const trigger = document.getElementById("sv-gnav-deck-trigger");
    let hoverTimer = null;
    deckItem.addEventListener("mouseenter", () => {
      clearTimeout(hoverTimer);
      deckItem.classList.add("is-open");
    });
    deckItem.addEventListener("mouseleave", () => {
      hoverTimer = setTimeout(() => deckItem.classList.remove("is-open"), 130);
    });
    trigger.addEventListener("click", (e) => {
      if (window.matchMedia("(hover: none)").matches) {
        if (!deckItem.classList.contains("is-open")) {
          e.preventDefault();
          deckItem.classList.add("is-open");
        }
      } else if (typeof api.onDeckRoute === "function" && window.location.pathname.startsWith("/deck") && !window.location.pathname.startsWith("/deck/cardslist")) {
        e.preventDefault();
        deckItem.classList.remove("is-open");
        api.onDeckRoute("portal");
      }
    });

    hdr.querySelectorAll("[data-deck-route]").forEach((a) => {
      a.addEventListener("click", (e) => {
        const target = a.dataset.deckRoute;
        const onDeckApp = window.location.pathname.startsWith("/deck") && !window.location.pathname.startsWith("/deck/cardslist");
        if (onDeckApp && typeof api.onDeckRoute === "function") {
          e.preventDefault();
          deckItem.classList.remove("is-open");
          api.onDeckRoute(target);
        }
      });
    });

    document.getElementById("sv-gnav-battle-btn").addEventListener("click", () => openBattleModal("pvp"));

    document.getElementById("sv-gnav-lang-select").addEventListener("change", (e) => {
      setLang(e.target.value);
    });
  }

  // ==================== SHARED BATTLE MODE MODAL ====================
  let modalMounted = false;
  let allDecks = [];
  let waitTimer = null;
  let activeWaitPin = null;
  let activeWaitToken = null;
  let toastTimer = null;
  let preferredDeckId = null;

  function showToast(msg, isErr = false) {
    let el = document.getElementById("sv-gnav-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "sv-gnav-toast";
      el.className = "sv-gnav-toast hidden";
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.toggle("is-err", Boolean(isErr));
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 3000);
  }

  function loadLocalUserDecks() {
    try {
      const raw = localStorage.getItem(LS_DECKS_KEY);
      if (!raw) return [];
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.filter((d) => d && d.id && !d.is_preset) : [];
    } catch { return []; }
  }

  async function apiGet(url) {
    const r = await fetch(url);
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || "Request failed");
    return d;
  }

  async function apiPost(url, body = {}) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || "Operation failed");
    return d;
  }

  function withLang(url) {
    return `${url}${url.includes("?") ? "&" : "?"}lang=${encodeURIComponent(currentLang)}`;
  }

  function ensureModal() {
    let wrap = document.getElementById("sv-bmodal-backdrop");
    if (!wrap) {
      wrap = document.createElement("div");
      wrap.id = "sv-bmodal-backdrop";
      wrap.className = "sv-bmodal-backdrop hidden";
      document.body.appendChild(wrap);
    }
    renderModalHtml(wrap);
    modalMounted = true;
    return wrap;
  }

  function renderModalHtml(wrap) {
    wrap.innerHTML = `
      <div class="sv-bmodal" role="dialog" aria-modal="true">
        <div class="sv-bmodal__bg" id="svbm-bg"></div>
        <button type="button" class="sv-bmodal__close" id="svbm-close" title="Close">✕</button>
        <div class="sv-bmodal__head">
          <div class="sv-bmodal__eyebrow">BATTLE ARENA</div>
          <h2>${esc(t("modalTitle"))}</h2>
        </div>

        <div class="sv-bmodal__tabs">
          <button type="button" class="sv-bmodal__tab active" data-bm-tab="pvp">
            <span class="sv-bmodal__badge sv-bmodal__badge--on">ONLINE</span>
            <strong>${esc(t("tabOnlineTitle"))}</strong>
            <small>${esc(t("tabOnlineSub"))}</small>
          </button>
          <button type="button" class="sv-bmodal__tab" data-bm-tab="ai">
            <span class="sv-bmodal__badge sv-bmodal__badge--on">VS AI</span>
            <strong>${esc(t("tabAiTitle"))}</strong>
            <small>${esc(t("tabAiSub"))}</small>
          </button>
          <button type="button" class="sv-bmodal__tab" data-bm-tab="local">
            <span class="sv-bmodal__badge sv-bmodal__badge--off">OFFLINE</span>
            <strong>${esc(t("tabLocalTitle"))}</strong>
            <small>${esc(t("tabLocalSub"))}</small>
          </button>
        </div>

        <div id="svbm-panel-pvp" class="sv-bmodal__panel">
          <div id="svbm-pvp-form">
            <p class="sv-bmodal__desc">${esc(t("pvpDesc"))}</p>
            <div class="sv-bmodal__pick">
              <div class="sv-bmodal__face" id="svbm-pvp-face"></div>
              <div class="sv-bmodal__field">
                <label for="svbm-pvp-deck">${esc(t("lblYourDeck"))}</label>
                <select id="svbm-pvp-deck" class="sv-bmodal__select"></select>
              </div>
            </div>
            <div class="sv-bmodal__field">
              <label for="svbm-pin">${esc(t("lblPinCode"))}</label>
              <div class="sv-bmodal__pin-row">
                <input id="svbm-pin" class="sv-bmodal__pin" type="text" inputmode="numeric" maxlength="6" placeholder="000000" autocomplete="off" />
                <button type="button" id="svbm-gen-pin" class="sv-bmodal__btn">${esc(t("btnGenPin"))}</button>
              </div>
            </div>
            <div class="sv-bmodal__actions">
              <a href="/deck/build" class="sv-bmodal__btn">${esc(t("btnGoBuildDeck"))}</a>
              <button type="button" id="svbm-pvp-join" class="sv-bmodal__btn sv-bmodal__btn--primary sv-bmodal__btn--lg">${esc(t("btnPvpJoin"))}</button>
            </div>
          </div>

          <div id="svbm-pvp-wait" class="sv-bmodal__wait hidden">
            <div class="sv-bmodal__ring"><img src="/official/brand/kv-logo.webp" alt="" /></div>
            <div style="font-size:12px;color:#e7cd9c;letter-spacing:2px;">${esc(t("waitPinLbl"))}</div>
            <div id="svbm-wait-digits" class="sv-bmodal__digits">0 0 0 0 0 0</div>
            <p class="sv-bmodal__desc" style="text-align:center;">${esc(t("waitStatus"))}</p>
            <div class="sv-bmodal__actions">
              <button type="button" id="svbm-copy-pin" class="sv-bmodal__btn sv-bmodal__btn--primary">${esc(t("btnCopyPin"))}</button>
              <button type="button" id="svbm-cancel-wait" class="sv-bmodal__btn sv-bmodal__btn--crimson">${esc(t("btnCancelWait"))}</button>
            </div>
          </div>
        </div>

        <div id="svbm-panel-ai" class="sv-bmodal__panel hidden">
          <div class="sv-bmodal__subcard" style="margin-bottom:0;">
            <span class="sv-bmodal__tag sv-bmodal__tag--ready">AI READY</span>
            <h3>${esc(t("localAiTitle"))}</h3>
            <p class="sv-bmodal__desc" style="margin-top:6px;">${esc(t("localAiDesc"))}</p>
            <div class="sv-bmodal__vs">
              <div class="sv-bmodal__col">
                <div class="sv-bmodal__face" id="svbm-ai-d0-face"></div>
                <div class="sv-bmodal__field">
                  <label for="svbm-ai-d0">${esc(t("lblAiHumanDeck"))}</label>
                  <select id="svbm-ai-d0" class="sv-bmodal__select"></select>
                </div>
              </div>
              <div class="sv-bmodal__vsmark">VS</div>
              <div class="sv-bmodal__col">
                <div class="sv-bmodal__face" id="svbm-ai-d1-face"></div>
                <div class="sv-bmodal__field">
                  <label for="svbm-ai-d1">${esc(t("lblAiOppDeck"))}</label>
                  <select id="svbm-ai-d1" class="sv-bmodal__select"></select>
                </div>
              </div>
            </div>
            <div class="sv-bmodal__field" style="max-width:260px;">
              <label for="svbm-ai-order">${esc(t("lblAiOrder"))}</label>
              <select id="svbm-ai-order" class="sv-bmodal__select">
                <option value="p1">${esc(t("orderP1"))}</option>
                <option value="p2">${esc(t("orderP2"))}</option>
                <option value="rand">${esc(t("orderRand"))}</option>
              </select>
            </div>
            <div class="sv-bmodal__actions">
              <a href="/deck/build" class="sv-bmodal__btn">${esc(t("btnGoBuildDeck"))}</a>
              <button type="button" id="svbm-ai-start" class="sv-bmodal__btn sv-bmodal__btn--primary sv-bmodal__btn--lg">${esc(t("btnStartAi"))}</button>
            </div>
          </div>
        </div>

        <div id="svbm-panel-local" class="sv-bmodal__panel hidden">
          <div class="sv-bmodal__subcard" style="margin-bottom:0;">
            <span class="sv-bmodal__tag sv-bmodal__tag--ready">${esc(t("tagReady"))}</span>
            <h3>${esc(t("local2pTitle"))}</h3>
            <p class="sv-bmodal__desc" style="margin-top:6px;">${esc(t("local2pDesc"))}</p>
            <div class="sv-bmodal__vs">
              <div class="sv-bmodal__col">
                <div class="sv-bmodal__face" id="svbm-d0-face"></div>
                <div class="sv-bmodal__field">
                  <label for="svbm-d0">${esc(t("lblP1Deck"))}</label>
                  <select id="svbm-d0" class="sv-bmodal__select"></select>
                </div>
              </div>
              <div class="sv-bmodal__vsmark">VS</div>
              <div class="sv-bmodal__col">
                <div class="sv-bmodal__face" id="svbm-d1-face"></div>
                <div class="sv-bmodal__field">
                  <label for="svbm-d1">${esc(t("lblP2Deck"))}</label>
                  <select id="svbm-d1" class="sv-bmodal__select"></select>
                </div>
              </div>
            </div>
            <div class="sv-bmodal__actions">
              <button type="button" id="svbm-local-start" class="sv-bmodal__btn sv-bmodal__btn--primary sv-bmodal__btn--lg">${esc(t("btnStartLocal2p"))}</button>
            </div>
          </div>
        </div>
      </div>
    `;

    wrap.addEventListener("click", (e) => { if (e.target === wrap) closeBattleModal(); });
    document.getElementById("svbm-close").onclick = closeBattleModal;
    wrap.querySelectorAll("[data-bm-tab]").forEach((btn) => {
      btn.onclick = () => {
        if (activeWaitPin) cancelPvpWait(false);
        switchTab(btn.dataset.bmTab);
      };
    });

    const pinEl = document.getElementById("svbm-pin");
    pinEl.oninput = (e) => { e.target.value = e.target.value.replace(/\D/g, "").slice(0, 6); };
    document.getElementById("svbm-gen-pin").onclick = () => {
      pinEl.value = String(Math.floor(100000 + Math.random() * 900000));
      pinEl.focus();
    };

    for (const id of ["svbm-pvp-deck", "svbm-d0", "svbm-d1", "svbm-ai-d0", "svbm-ai-d1"]) {
      const sel = document.getElementById(id);
      if (sel) sel.onchange = paintFaces;
    }

    document.getElementById("svbm-pvp-join").onclick = joinPvp;
    document.getElementById("svbm-copy-pin").onclick = copyPin;
    document.getElementById("svbm-cancel-wait").onclick = () => cancelPvpWait(true);
    document.getElementById("svbm-local-start").onclick = startLocal2p;
    document.getElementById("svbm-ai-start").onclick = startAiBattle;
  }

  function switchTab(tab) {
    const wrap = document.getElementById("sv-bmodal-backdrop");
    if (!wrap) return;
    const tName = tab === "local" ? "local" : tab === "ai" ? "ai" : "pvp";
    wrap.querySelectorAll("[data-bm-tab]").forEach((b) => b.classList.toggle("active", b.dataset.bmTab === tName));
    document.getElementById("svbm-panel-pvp").classList.toggle("hidden", tName !== "pvp");
    document.getElementById("svbm-panel-ai")?.classList.toggle("hidden", tName !== "ai");
    document.getElementById("svbm-panel-local").classList.toggle("hidden", tName !== "local");
  }

  function paintOneFace(faceId, deckId) {
    const el = document.getElementById(faceId);
    const OF = window.SVOfficial;
    if (!el || !OF) return;
    const d = allDecks.find((x) => x.id === deckId);
    const craft = d?.craft;
    if (!craft || !OF.meta(craft)) {
      el.style.backgroundImage = "";
      el.innerHTML = "";
      return;
    }
    el.style.backgroundImage = `url('${OF.face(craft)}')`;
    el.innerHTML = `<img src="${OF.icon(craft)}" alt="" />`;
  }

  function paintFaces() {
    paintOneFace("svbm-pvp-face", document.getElementById("svbm-pvp-deck")?.value);
    paintOneFace("svbm-d0-face", document.getElementById("svbm-d0")?.value);
    paintOneFace("svbm-d1-face", document.getElementById("svbm-d1")?.value);
    paintOneFace("svbm-ai-d0-face", document.getElementById("svbm-ai-d0")?.value);
    paintOneFace("svbm-ai-d1-face", document.getElementById("svbm-ai-d1")?.value);
    const OF = window.SVOfficial;
    const bg = document.getElementById("svbm-bg");
    if (OF && bg) {
      const d = allDecks.find((x) => x.id === document.getElementById("svbm-pvp-deck")?.value);
      bg.style.backgroundImage = `url('${OF.bgSmall(d?.craft || "PORTAL")}')`;
    }
  }

  async function loadDecks() {
    const res = await apiGet(withLang("/api/decks"));
    const srv = res.decks || [];
    const presets = srv.filter((d) => d.is_preset);
    const byId = new Map();
    for (const d of srv.filter((x) => !x.is_preset)) byId.set(d.id, d);
    for (const d of loadLocalUserDecks()) {
      const prev = byId.get(d.id);
      if (!prev || (d.updated_at || 0) >= (prev.updated_at || 0)) byId.set(d.id, d);
    }
    allDecks = [...byId.values(), ...presets].filter((d) => d.battle_ready !== false && (!d.cards || d.cards.length === 40));

    const html = allDecks.map((d) => {
      const tag = d.is_preset ? t("tagPreset") : t("tagMine");
      const suf = d.craft_cn ? ` (${d.craft_cn})` : "";
      return `<option value="${esc(d.id)}">${esc(tag + d.name + suf)}</option>`;
    }).join("");

    for (const sid of ["svbm-pvp-deck", "svbm-d0", "svbm-d1", "svbm-ai-d0", "svbm-ai-d1"]) {
      const sel = document.getElementById(sid);
      if (!sel) continue;
      const prev = preferredDeckId || sel.value;
      sel.innerHTML = html;
      if (prev && allDecks.some((d) => d.id === prev)) sel.value = prev;
    }
    if (allDecks.length >= 2) {
      for (const [aId, bId] of [["svbm-d0", "svbm-d1"], ["svbm-ai-d0", "svbm-ai-d1"]]) {
        const s0 = document.getElementById(aId);
        const s1 = document.getElementById(bId);
        if (s0 && s1 && s0.value === s1.value) {
          const alt = allDecks.find((d) => d.id !== s0.value);
          if (alt) s1.value = alt.id;
        }
      }
    }
    preferredDeckId = null;
    paintFaces();
  }

  function deckInline(deckId) {
    const obj = allDecks.find((d) => d.id === deckId);
    if (obj && !obj.is_preset) {
      return { id: obj.id, name: obj.name, craft: obj.craft, format: obj.format, cards: obj.cards };
    }
    return null;
  }

  function localCosmeticsForCraft(craft) {
    try {
      const raw = localStorage.getItem("byd_sim_cosmetics_v1");
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      const cr = String(craft || "PORTAL").toUpperCase();
      const lid = parsed?.leaders && typeof parsed.leaders[cr] === "string" ? parsed.leaders[cr] : "";
      const sid = parsed?.sleeve && parsed.sleeve !== "auto" ? String(parsed.sleeve) : "";
      const eid = parsed?.emblem ? String(parsed.emblem) : "";
      if (!lid && !sid && !eid) return null;
      return { leader_id: lid, sleeve_id: sid, emblem_id: eid };
    } catch {
      return null;
    }
  }

  function getPlayerToken() {
    let tok = sessionStorage.getItem("byd_pvp_token");
    if (!tok) {
      tok = "p_" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
      sessionStorage.setItem("byd_pvp_token", tok);
    }
    return tok;
  }

  function enterPvp(roomId, seat, token) {
    clearInterval(waitTimer);
    waitTimer = null;
    sessionStorage.setItem(`byd_room_token_${roomId}`, token);
    sessionStorage.setItem(`byd_room_seat_${roomId}`, String(seat));
    showToast(t("toastMatched"));
    setTimeout(() => {
      window.location.href = `/battle?room=${encodeURIComponent(roomId)}&mode=pvp&seat=${seat}`;
    }, 320);
  }

  async function cancelPvpWait(notify = true) {
    if (waitTimer) { clearInterval(waitTimer); waitTimer = null; }
    if (activeWaitPin && activeWaitToken) {
      try { await apiPost("/api/pvp/cancel", { pin: activeWaitPin, token: activeWaitToken }); } catch {}
    }
    activeWaitPin = null;
    activeWaitToken = null;
    document.getElementById("svbm-pvp-wait")?.classList.add("hidden");
    document.getElementById("svbm-pvp-form")?.classList.remove("hidden");
    if (notify) showToast(t("toastCanceled"));
  }

  async function joinPvp() {
    const pinEl = document.getElementById("svbm-pin");
    const pin = pinEl.value.trim();
    if (!/^\d{6}$/.test(pin)) {
      showToast(t("errPin6"), true);
      pinEl.focus();
      return;
    }
    const deckId = document.getElementById("svbm-pvp-deck").value;
    const deckObj = allDecks.find((d) => d.id === deckId);
    const token = getPlayerToken();
    try {
      const cos = localCosmeticsForCraft(deckObj?.craft || "PORTAL");
      const res = await apiPost(withLang("/api/pvp/join"), {
        pin,
        token,
        deck_id: deckId,
        deck: deckInline(deckId),
        ...(cos ? { cosmetics: cos } : {}),
      });
      if (res.status === "MATCHED" && res.room_id) {
        enterPvp(res.room_id, res.seat, res.token || token);
        return;
      }
      activeWaitPin = pin;
      activeWaitToken = res.token || token;
      document.getElementById("svbm-wait-digits").textContent = pin.split("").join(" ");
      document.getElementById("svbm-pvp-form").classList.add("hidden");
      document.getElementById("svbm-pvp-wait").classList.remove("hidden");
      clearInterval(waitTimer);
      waitTimer = setInterval(async () => {
        try {
          const st = await apiGet(`/api/pvp/status?pin=${encodeURIComponent(pin)}&token=${encodeURIComponent(activeWaitToken)}`);
          if (st.status === "MATCHED" && st.room_id) enterPvp(st.room_id, st.seat, activeWaitToken);
          else if (st.status === "EXPIRED") cancelPvpWait(true);
        } catch {}
      }, 900);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function copyPin() {
    if (!activeWaitPin) return;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(activeWaitPin);
      } else {
        const ta = document.createElement("textarea");
        ta.value = activeWaitPin;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        ta.remove();
      }
      showToast(t("toastPinCopied", activeWaitPin));
    } catch {
      showToast(activeWaitPin);
    }
  }

  async function startLocal2p() {
    const d0 = document.getElementById("svbm-d0").value;
    const d1 = document.getElementById("svbm-d1").value;
    const d0Obj = allDecks.find((d) => d.id === d0);
    const cos0 = localCosmeticsForCraft(d0Obj?.craft || "PORTAL");
    try {
      const res = await apiPost(withLang("/api/rooms"), {
        deck0_id: d0,
        deck1_id: d1,
        deck0: deckInline(d0),
        deck1: deckInline(d1),
        ...(cos0 ? { cosmetics0: cos0 } : {}),
      });
      window.location.href = `/battle?room=${encodeURIComponent(res.room_id)}&mode=local`;
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function startAiBattle() {
    const myDeck = document.getElementById("svbm-ai-d0").value;
    const oppDeck = document.getElementById("svbm-ai-d1").value;
    const myDeckObj = allDecks.find((d) => d.id === myDeck);
    const cos = localCosmeticsForCraft(myDeckObj?.craft || "PORTAL");
    const order = document.getElementById("svbm-ai-order")?.value || "p1";
    const humanSeat = order === "p2" ? 1 : (order === "rand" ? (Math.random() < 0.5 ? 0 : 1) : 0);
    const aiSeat = 1 - humanSeat;
    const d0 = humanSeat === 0 ? myDeck : oppDeck;
    const d1 = humanSeat === 0 ? oppDeck : myDeck;
    try {
      const body = {
        deck0_id: d0,
        deck1_id: d1,
        deck0: deckInline(d0),
        deck1: deckInline(d1),
        ai_seat: aiSeat,
        ai_level: "master",
      };
      if (cos) {
        if (humanSeat === 0) body.cosmetics0 = cos;
        else body.cosmetics1 = cos;
      }
      const res = await apiPost(withLang("/api/rooms"), body);
      window.location.href = `/battle?room=${encodeURIComponent(res.room_id)}&mode=ai&seat=${humanSeat}`;
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function openBattleModal(defaultTab = "pvp", deckId = null) {
    preferredDeckId = deckId || null;
    const wrap = ensureModal();
    switchTab(defaultTab === "local" ? "local" : (defaultTab === "ai" ? "ai" : "pvp"));
    wrap.classList.remove("hidden");
    loadDecks().catch(() => {});
  }

  function closeBattleModal() {
    cancelPvpWait(false);
    document.getElementById("sv-bmodal-backdrop")?.classList.add("hidden");
  }

  function setLang(nextLang) {
    currentLang = normalizeLang(nextLang);
    try { localStorage.setItem(LS_LANG_KEY, currentLang); } catch {}
    document.documentElement.lang = HTML_LANG[currentLang] || "zh-CN";
    renderHeader();
    if (modalMounted) {
      const wrap = document.getElementById("sv-bmodal-backdrop");
      const wasHidden = wrap?.classList.contains("hidden");
      renderModalHtml(wrap);
      if (!wasHidden) loadDecks().catch(() => {});
    }
    window.dispatchEvent(new CustomEvent("sv:langchange", { detail: { lang: currentLang } }));
  }

  // Scroll solid state on home page
  window.addEventListener("scroll", () => {
    const hdr = document.getElementById("sv-gnav");
    if (hdr && !hdr.classList.contains("sv-gnav--sub")) {
      hdr.classList.toggle("sv-gnav--scrolled", window.scrollY > 36);
    }
  }, { passive: true });

  document.addEventListener("click", (e) => {
    const deckItem = document.getElementById("sv-gnav-deck-item");
    if (deckItem && !deckItem.contains(e.target)) deckItem.classList.remove("is-open");
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.getElementById("sv-gnav-deck-item")?.classList.remove("is-open");
      if (!document.getElementById("sv-bmodal-backdrop")?.classList.contains("hidden")) {
        closeBattleModal();
      }
    }
  });

  const api = {
    getLang: () => currentLang,
    setLang,
    refreshActive: renderHeader,
    openBattleModal,
    closeBattleModal,
    showToast,
    onDeckRoute: null,
  };
  window.SVHeader = api;

  renderHeader();

  // Auto-open battle modal if navigated via ?play=1
  const sp = new URLSearchParams(window.location.search);
  if (sp.get("play") === "1") {
    const tParam = sp.get("tab");
    openBattleModal(tParam === "local" ? "local" : (tParam === "ai" ? "ai" : "pvp"));
  }
})();
