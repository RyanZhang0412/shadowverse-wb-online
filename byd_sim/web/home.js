(() => {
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
      pageTitle: "Shadowverse: Worlds Beyond — 主界面",
      navHome: "首页",
      navCards: "卡牌",
      navDeck: "牌组编辑器",
      navBattle: "⚔ 开始对战",
      portalCardsTitle: "卡牌",
      portalCardsSub: "全 11 弹 · 982 张官方卡图图鉴",
      portalDeckTitle: "牌组编辑器",
      portalDeckSub: "自由构筑 · 本地存档 · 牌组代码",
      portalPlayTitle: "开始对战",
      portalPlaySub: "6 位 PIN 线上联机 · 本地双人 · 人机",
      modeModalTitle: "选择对战模式",
      badgeOnline: "ONLINE",
      badgeOffline: "OFFLINE",
      tabOnlineTitle: "线上真人对战",
      tabOnlineSub: "双方输入同一 6 位 PIN 面对面联机",
      tabLocalTitle: "本地对战",
      tabLocalSub: "无需联网 · 双人操控 / 人机对战",
      pvpDesc: "与好友约定同一个 6 位数字 PIN 码：第 1 位玩家创建联机房间，第 2 位玩家输入相同 PIN 即刻开战！双方互藏手牌、各自操控己方回合。",
      lblYourDeck: "选择你的出战牌组（40 张）",
      lblPinCode: "6 位面对面联机 PIN 码",
      btnGenPin: "🎲 随机生成",
      btnGoBuildDeck: "❖ 去配牌组",
      btnPvpJoin: "⚔ 创建 / 加入联机对局",
      waitPinLbl: "联机房间 6 位 PIN 码",
      waitStatus: "正在等待对手输入相同 6 位 PIN 加入对局……",
      btnCopyPin: "📋 复制 PIN 码",
      btnCancelWait: "取消等待",
      tagReady: "可立即游玩",
      tagSoon: "即将推出",
      local2pTitle: "本地双人自由操控",
      local2pDesc: "无需联网，单设备可同时操控先手（P1）与后手（P2）双方，支持双明牌练牌、单步撤回与任意自建卡组测试。",
      lblP1Deck: "P1 先手牌组（下方）",
      lblP2Deck: "P2 后手牌组（上方）",
      btnStartLocal2p: "⚔ 开始本地双人对战",
      localAiTitle: "本地人机对战（VS AI）",
      localAiDesc: "单人离线挑战智能 AI 对手（当前 AI 对战模块尚未实装，已预留入口按钮）。",
      btnStartAiSoon: "🤖 人机对战（敬请期待）",
      tagPreset: "[预设] ",
      tagMine: "[我的] ",
      errPin6: "请输入 6 位数字 PIN 码（例如 482915）",
      toastPinCopied: (p) => `已复制 6 位联机 PIN：${p}`,
      toastMatched: "配对成功！正在进入对战桌……",
      toastAiSoon: "本地人机对战（AI）功能开发中，敬请期待！",
      toastCanceled: "已取消联机等待",
    },
    en: {
      htmlLang: "en",
      pageTitle: "Shadowverse: Worlds Beyond — Home",
      navHome: "Home",
      navCards: "Cards",
      navDeck: "Deck Builder",
      navBattle: "⚔ Battle",
      portalCardsTitle: "Cards",
      portalCardsSub: "All 11 Sets · 982 Official Cards",
      portalDeckTitle: "Deck Builder",
      portalDeckSub: "Build · Save Locally · Deck Codes",
      portalPlayTitle: "Start Battle",
      portalPlaySub: "6-Digit PIN PvP · Local 2P · VS AI",
      modeModalTitle: "Select Battle Mode",
      badgeOnline: "ONLINE",
      badgeOffline: "OFFLINE",
      tabOnlineTitle: "Online PvP",
      tabOnlineSub: "Match live using the same 6-digit PIN",
      tabLocalTitle: "Local Battle",
      tabLocalSub: "No internet · Dual Control / VS AI",
      pvpDesc: "Share the same 6-digit numeric PIN with a friend: Player 1 creates the lobby, Player 2 enters the same PIN to start immediately with hidden opponent hands.",
      lblYourDeck: "Select Your 40-Card Deck",
      lblPinCode: "6-Digit Face-to-Face PIN",
      btnGenPin: "🎲 Random PIN",
      btnGoBuildDeck: "❖ Deck Builder",
      btnPvpJoin: "⚔ Create / Join PIN Match",
      waitPinLbl: "6-DIGIT MATCH PIN",
      waitStatus: "Waiting for opponent to enter the same 6-digit PIN…",
      btnCopyPin: "📋 Copy PIN",
      btnCancelWait: "Cancel",
      tagReady: "READY TO PLAY",
      tagSoon: "COMING SOON",
      local2pTitle: "Local Dual Control (Hotseat)",
      local2pDesc: "Play offline controlling both P1 and P2 on one device with open hands, undo, and any custom deck.",
      lblP1Deck: "P1 Going 1st Deck (Bottom)",
      lblP2Deck: "P2 Going 2nd Deck (Top)",
      btnStartLocal2p: "⚔ Start Local Battle",
      localAiTitle: "Local VS AI",
      localAiDesc: "Challenge an offline AI opponent (AI module coming soon — entry button reserved).",
      btnStartAiSoon: "🤖 VS AI (Coming Soon)",
      tagPreset: "[Preset] ",
      tagMine: "[Mine] ",
      errPin6: "Please enter a 6-digit numeric PIN (e.g. 482915)",
      toastPinCopied: (p) => `Copied 6-digit PIN: ${p}`,
      toastMatched: "Opponent joined! Launching battle…",
      toastAiSoon: "Local VS AI mode is under development — coming soon!",
      toastCanceled: "Canceled matchmaking",
    },
    ja: {
      htmlLang: "ja",
      pageTitle: "Shadowverse: Worlds Beyond — ホーム",
      navHome: "ホーム",
      navCards: "カード",
      navDeck: "デッキ編成",
      navBattle: "⚔ バトル開始",
      portalCardsTitle: "カード",
      portalCardsSub: "全11弾・982枚の公式カード図鑑",
      portalDeckTitle: "デッキ編成",
      portalDeckSub: "自由構築・ローカル保存・コード共有",
      portalPlayTitle: "バトル開始",
      portalPlaySub: "6桁PINオンライン対戦・ローカル・AI",
      modeModalTitle: "バトルモード選択",
      badgeOnline: "ONLINE",
      badgeOffline: "OFFLINE",
      tabOnlineTitle: "オンライン対人戦",
      tabOnlineSub: "同じ6桁PINを入力してリアルタイム対戦",
      tabLocalTitle: "ローカル対戦",
      tabLocalSub: "オフライン・両者操作 / AI対戦",
      pvpDesc: "対戦相手と同じ6桁の数字PINを入力してください。1人目が待機ルームを作成し、2人目が同じPINを入れると即座に対戦開始（相手の手札は非公開）。",
      lblYourDeck: "使用デッキを選択（40枚）",
      lblPinCode: "6桁 対戦PINコード",
      btnGenPin: "🎲 ランダム生成",
      btnGoBuildDeck: "❖ デッキ編成へ",
      btnPvpJoin: "⚔ 6桁PINでルーム作成 / 参加",
      waitPinLbl: "対戦ルーム 6桁PIN",
      waitStatus: "対戦相手が同じ6桁PINを入力するのを待っています……",
      btnCopyPin: "📋 PINをコピー",
      btnCancelWait: "待機をキャンセル",
      tagReady: "プレイ可能",
      tagSoon: "開発中",
      local2pTitle: "ローカル両者操作（一人回し）",
      local2pDesc: "オフラインで先攻・後攻の両方を自由に操作できます。両手札公開・1手戻し対応。",
      lblP1Deck: "P1 先攻デッキ（下側）",
      lblP2Deck: "P2 後攻デッキ（上側）",
      btnStartLocal2p: "⚔ ローカル対戦を開始",
      localAiTitle: "ローカル AI対戦",
      localAiDesc: "オフラインでAIと対戦するモードです（現在開発中・ボタンのみ配置）。",
      btnStartAiSoon: "🤖 AI対戦（近日公開）",
      tagPreset: "[公式] ",
      tagMine: "[マイ] ",
      errPin6: "6桁の数字PINを入力してください（例：482915）",
      toastPinCopied: (p) => `6桁PINをコピーしました：${p}`,
      toastMatched: "マッチング成立！バトルへ移動します……",
      toastAiSoon: "AI対戦モードは現在開発中です。お楽しみに！",
      toastCanceled: "待機をキャンセルしました",
    },
  };

  const $ = (id) => document.getElementById(id);
  let allDecks = [];
  let waitTimer = null;
  let activeWaitPin = null;
  let activeWaitToken = null;
  let toastTimer = null;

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
    if ($("home-lang-select")) $("home-lang-select").value = currentLang;
  }

  function showToast(msg, isError = false) {
    const el = $("home-toast");
    el.textContent = msg;
    el.classList.toggle("error", Boolean(isError));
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

  function withLang(url) {
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}lang=${encodeURIComponent(currentLang)}`;
  }

  async function apiGet(url) {
    const r = await fetch(url);
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || "Request failed");
    return data;
  }

  async function apiPost(url, body = {}) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || "Operation failed");
    return data;
  }

  async function loadDecks() {
    const res = await apiGet(withLang("/api/decks"));
    const srvDecks = res.decks || [];
    const presets = srvDecks.filter((d) => d.is_preset);
    const byId = new Map();
    for (const d of srvDecks.filter((x) => !x.is_preset)) byId.set(d.id, d);
    for (const d of loadLocalUserDecks()) {
      const prev = byId.get(d.id);
      if (!prev || (d.updated_at || 0) >= (prev.updated_at || 0)) byId.set(d.id, d);
    }
    allDecks = [...byId.values(), ...presets].filter((d) => d.battle_ready !== false && (!d.cards || d.cards.length === 40));

    const optsHtml = allDecks.map((d) => {
      const tag = d.is_preset ? t("tagPreset") : t("tagMine");
      const suffix = d.craft_cn ? ` (${d.craft_cn})` : "";
      return `<option value="${d.id.replace(/"/g, "&quot;")}">${(tag + d.name + suffix).replace(/</g, "&lt;")}</option>`;
    }).join("");

    for (const sid of ["pvp-deck-select", "local-deck0", "local-deck1"]) {
      const sel = $(sid);
      if (!sel) continue;
      const prev = sel.value;
      sel.innerHTML = optsHtml;
      if (prev && allDecks.some((d) => d.id === prev)) sel.value = prev;
    }
    if (allDecks.length >= 2 && $("local-deck1").value === $("local-deck0").value) {
      $("local-deck1").value = allDecks[1].id;
    }
  }

  function deckInlinePayload(deckId) {
    const obj = allDecks.find((d) => d.id === deckId);
    if (obj && !obj.is_preset) {
      return { id: obj.id, name: obj.name, craft: obj.craft, format: obj.format, cards: obj.cards };
    }
    return null;
  }

  function openPlayModal(defaultTab = "pvp") {
    loadDecks().catch(() => {});
    switchModeTab(defaultTab);
    $("modal-play").classList.remove("hidden");
  }

  function closePlayModal() {
    cancelPvpWait(false);
    $("modal-play").classList.add("hidden");
  }

  function switchModeTab(tab) {
    document.querySelectorAll(".mode-tab").forEach((b) => {
      b.classList.toggle("active", b.dataset.modeTab === tab);
    });
    $("panel-pvp").classList.toggle("hidden", tab !== "pvp");
    $("panel-local").classList.toggle("hidden", tab !== "local");
  }

  function getOrCreatePlayerToken() {
    let tok = sessionStorage.getItem("byd_pvp_token");
    if (!tok) {
      tok = "p_" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
      sessionStorage.setItem("byd_pvp_token", tok);
    }
    return tok;
  }

  function enterPvpBattle(roomId, seat, token) {
    clearInterval(waitTimer);
    waitTimer = null;
    sessionStorage.setItem(`byd_room_token_${roomId}`, token);
    sessionStorage.setItem(`byd_room_seat_${roomId}`, String(seat));
    showToast(t("toastMatched"));
    setTimeout(() => {
      window.location.href = `/battle?room=${encodeURIComponent(roomId)}&mode=pvp&seat=${seat}`;
    }, 350);
  }

  async function cancelPvpWait(notifyToast = true) {
    if (waitTimer) { clearInterval(waitTimer); waitTimer = null; }
    if (activeWaitPin && activeWaitToken) {
      try {
        await apiPost("/api/pvp/cancel", { pin: activeWaitPin, token: activeWaitToken });
      } catch {}
    }
    activeWaitPin = null;
    activeWaitToken = null;
    $("pvp-waiting-area").classList.add("hidden");
    $("pvp-form-area").classList.remove("hidden");
    if (notifyToast) showToast(t("toastCanceled"));
  }

  // Subtle floating luminous motes on Figure 1 Hero
  function startHeroParticles() {
    const canvas = $("hero-particles");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let w = 0, h = 0;
    const resize = () => {
      w = canvas.width = window.innerWidth;
      h = canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener("resize", resize);

    const motes = Array.from({ length: 42 }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: 1.0 + Math.random() * 2.4,
      vx: (Math.random() - 0.5) * 0.25,
      vy: -0.22 - Math.random() * 0.45,
      a: 0.25 + Math.random() * 0.55,
      cyan: Math.random() > 0.35,
    }));

    function frame() {
      ctx.clearRect(0, 0, w, h);
      for (const m of motes) {
        m.x += m.vx;
        m.y += m.vy;
        if (m.y < -12) { m.y = h + 12; m.x = Math.random() * w; }
        if (m.x < -12) m.x = w + 12;
        if (m.x > w + 12) m.x = -12;
        ctx.beginPath();
        ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2);
        ctx.fillStyle = m.cyan ? `rgba(90, 232, 255, ${m.a})` : `rgba(244, 214, 148, ${m.a})`;
        ctx.shadowBlur = 10;
        ctx.shadowColor = m.cyan ? "#00cdff" : "#e7cd9c";
        ctx.fill();
      }
      requestAnimationFrame(frame);
    }
    frame();
  }

  function wireEvents() {
    $("btn-nav-play").onclick = () => openPlayModal("pvp");
    $("btn-hero-play").onclick = () => openPlayModal("pvp");
    $("btn-play-close").onclick = closePlayModal;
    $("modal-play").onclick = (e) => { if (e.target === $("modal-play")) closePlayModal(); };

    document.querySelectorAll(".mode-tab").forEach((btn) => {
      btn.onclick = () => {
        if (activeWaitPin) cancelPvpWait(false);
        switchModeTab(btn.dataset.modeTab);
      };
    });

    $("home-lang-select").onchange = async (e) => {
      currentLang = normalizeLang(e.target.value);
      try { localStorage.setItem(LS_LANG_KEY, currentLang); } catch {}
      applyI18n();
      await loadDecks().catch(() => {});
    };

    // PIN input: numeric only
    $("pvp-pin-input").oninput = (e) => {
      e.target.value = e.target.value.replace(/\D/g, "").slice(0, 6);
    };
    $("btn-gen-pin").onclick = () => {
      const pin = String(Math.floor(100000 + Math.random() * 900000));
      $("pvp-pin-input").value = pin;
      $("pvp-pin-input").focus();
    };

    // Online 6-digit PIN join / create
    $("btn-pvp-join").onclick = async () => {
      const pin = $("pvp-pin-input").value.trim();
      if (!/^\d{6}$/.test(pin)) {
        showToast(t("errPin6"), true);
        $("pvp-pin-input").focus();
        return;
      }
      const deckId = $("pvp-deck-select").value;
      const token = getOrCreatePlayerToken();
      try {
        const res = await apiPost(withLang("/api/pvp/join"), {
          pin,
          token,
          deck_id: deckId,
          deck: deckInlinePayload(deckId),
        });
        if (res.status === "MATCHED" && res.room_id) {
          enterPvpBattle(res.room_id, res.seat, res.token || token);
          return;
        }
        // Waiting as seat 0
        activeWaitPin = pin;
        activeWaitToken = res.token || token;
        $("wait-pin-display").textContent = pin.split("").join(" ");
        $("pvp-form-area").classList.add("hidden");
        $("pvp-waiting-area").classList.remove("hidden");

        clearInterval(waitTimer);
        waitTimer = setInterval(async () => {
          try {
            const st = await apiGet(`/api/pvp/status?pin=${encodeURIComponent(pin)}&token=${encodeURIComponent(activeWaitToken)}`);
            if (st.status === "MATCHED" && st.room_id) {
              enterPvpBattle(st.room_id, st.seat, activeWaitToken);
            } else if (st.status === "EXPIRED") {
              cancelPvpWait(true);
            }
          } catch {}
        }, 900);
      } catch (err) {
        showToast(err.message, true);
      }
    };

    $("btn-copy-pin").onclick = async () => {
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
    };
    $("btn-cancel-wait").onclick = () => cancelPvpWait(true);

    // Local 2P Dual Control Start
    $("btn-local-start").onclick = async () => {
      const d0Id = $("local-deck0").value;
      const d1Id = $("local-deck1").value;
      const payload = {
        deck0_id: d0Id,
        deck1_id: d1Id,
        deck0: deckInlinePayload(d0Id),
        deck1: deckInlinePayload(d1Id),
      };
      try {
        const res = await apiPost(withLang("/api/rooms"), payload);
        window.location.href = `/battle?room=${encodeURIComponent(res.room_id)}&mode=local`;
      } catch (err) {
        showToast(err.message, true);
      }
    };

    // Local VS AI (reserved button)
    $("btn-local-ai").onclick = () => showToast(t("toastAiSoon"));

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !$("modal-play").classList.contains("hidden")) {
        closePlayModal();
      }
    });
  }

  applyI18n();
  wireEvents();
  startHeroParticles();
  loadDecks().catch(() => {});

  // Auto-open battle modal if navigated via /?play=1
  const sp = new URLSearchParams(window.location.search);
  if (sp.get("play") === "1") {
    openPlayModal(sp.get("tab") === "local" ? "local" : "pvp");
  }
})();
