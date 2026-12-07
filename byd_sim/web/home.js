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
      navBattle: "开始对战",
      newsKicker: "NEWS · 卡包",
      newsLine: (no, name) => `第 ${no} 弹「${name}」全卡牌已收录，可立即组牌对战！`,
      navCrafts: "职业",
      navSets: "卡包",
      kvTagline: "在浏览器中体验超凡世界的卡牌对决",
      secCrafts: "职业介绍",
      leaderLbl: "LEADER · 主战者",
      ciBuild: "使用该职业组牌",
      ciCards: "浏览职业卡牌",
      secSets: "卡包一览",
      sfLatest: "最新卡包",
      sfView: "查看收录卡牌",
      sfDesc: (no) => `第 ${no} 弹卡包。点击下方任意卡包，即可在卡牌图鉴中浏览该弹全部收录卡牌、进化形态与异画。`,
      setNo: (no) => `第 ${no} 弹`,
      secModes: "对战模式",
      mcLocalSub: "一台设备 · 双方明牌 · 自由撤回",
      mcAiSub: "单人挑战 AI 对手（开发中）",
      footerNote: "本站为非官方粉丝制作的模拟器，与 Cygames 无关。游戏图像与素材版权归 ©Cygames, Inc. 所有。",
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
      btnGenPin: "随机生成",
      btnGoBuildDeck: "去配牌组",
      btnPvpJoin: "创建 / 加入联机对局",
      waitPinLbl: "联机房间 6 位 PIN 码",
      waitStatus: "正在等待对手输入相同 6 位 PIN 加入对局……",
      btnCopyPin: "复制 PIN 码",
      btnCancelWait: "取消等待",
      tagReady: "可立即游玩",
      tagSoon: "即将推出",
      local2pTitle: "本地双人自由操控",
      local2pDesc: "无需联网，单设备可同时操控先手（P1）与后手（P2）双方，支持双明牌练牌、单步撤回与任意自建卡组测试。",
      lblP1Deck: "P1 先手牌组（下方）",
      lblP2Deck: "P2 后手牌组（上方）",
      btnStartLocal2p: "开始本地双人对战",
      localAiTitle: "本地人机对战（VS AI）",
      localAiDesc: "单人离线挑战智能 AI 对手（当前 AI 对战模块尚未实装，已预留入口按钮）。",
      btnStartAiSoon: "人机对战（敬请期待）",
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
      navBattle: "Battle",
      newsKicker: "NEWS · CARD PACK",
      newsLine: (no, name) => `Set ${no} "${name}" is fully available — build a deck and battle now!`,
      navCrafts: "Classes",
      navSets: "Card Packs",
      kvTagline: "Experience the card battles of Worlds Beyond right in your browser",
      secCrafts: "Classes",
      leaderLbl: "LEADER",
      ciBuild: "Build with this class",
      ciCards: "Browse class cards",
      secSets: "Card Packs",
      sfLatest: "Latest Pack",
      sfView: "View cards in this pack",
      sfDesc: (no) => `Card pack #${no}. Select any pack below to browse every card, evolution and alternate art in the card gallery.`,
      setNo: (no) => `SET ${no}`,
      secModes: "Battle Modes",
      mcLocalSub: "One device · open hands · free undo",
      mcAiSub: "Solo battle vs AI (in development)",
      footerNote: "This is an unofficial fan-made simulator not affiliated with Cygames. Game images and assets ©Cygames, Inc.",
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
      btnGenPin: "Random PIN",
      btnGoBuildDeck: "Deck Builder",
      btnPvpJoin: "Create / Join PIN Match",
      waitPinLbl: "6-DIGIT MATCH PIN",
      waitStatus: "Waiting for opponent to enter the same 6-digit PIN…",
      btnCopyPin: "Copy PIN",
      btnCancelWait: "Cancel",
      tagReady: "READY TO PLAY",
      tagSoon: "COMING SOON",
      local2pTitle: "Local Dual Control (Hotseat)",
      local2pDesc: "Play offline controlling both P1 and P2 on one device with open hands, undo, and any custom deck.",
      lblP1Deck: "P1 Going 1st Deck (Bottom)",
      lblP2Deck: "P2 Going 2nd Deck (Top)",
      btnStartLocal2p: "Start Local Battle",
      localAiTitle: "Local VS AI",
      localAiDesc: "Challenge an offline AI opponent (AI module coming soon — entry button reserved).",
      btnStartAiSoon: "VS AI (Coming Soon)",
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
      navBattle: "バトル",
      newsKicker: "NEWS · カードパック",
      newsLine: (no, name) => `第${no}弾「${name}」全カード収録！今すぐデッキを組んでバトル！`,
      navCrafts: "クラス",
      navSets: "カードパック",
      kvTagline: "ブラウザで体験する、ワールズビヨンドのカードバトル",
      secCrafts: "クラス紹介",
      leaderLbl: "LEADER · リーダー",
      ciBuild: "このクラスでデッキを作る",
      ciCards: "クラスのカードを見る",
      secSets: "カードパック一覧",
      sfLatest: "最新パック",
      sfView: "収録カードを見る",
      sfDesc: (no) => `第${no}弾カードパック。下のパックを選ぶと、カード図鑑で収録カード・進化後・異画を閲覧できます。`,
      setNo: (no) => `第${no}弾`,
      secModes: "バトルモード",
      mcLocalSub: "1台で対戦 · 手札公開 · 自由に戻す",
      mcAiSub: "AIとのソロバトル（開発中）",
      footerNote: "本サイトは非公式のファンメイドシミュレーターであり、Cygamesとは関係ありません。ゲーム画像・素材の著作権は©Cygames, Inc.に帰属します。",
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
      btnGenPin: "ランダム生成",
      btnGoBuildDeck: "デッキ編成へ",
      btnPvpJoin: "6桁PINでルーム作成 / 参加",
      waitPinLbl: "対戦ルーム 6桁PIN",
      waitStatus: "対戦相手が同じ6桁PINを入力するのを待っています……",
      btnCopyPin: "PINをコピー",
      btnCancelWait: "待機をキャンセル",
      tagReady: "プレイ可能",
      tagSoon: "開発中",
      local2pTitle: "ローカル両者操作（一人回し）",
      local2pDesc: "オフラインで先攻・後攻の両方を自由に操作できます。両手札公開・1手戻し対応。",
      lblP1Deck: "P1 先攻デッキ（下側）",
      lblP2Deck: "P2 後攻デッキ（上側）",
      btnStartLocal2p: "ローカル対戦を開始",
      localAiTitle: "ローカル AI対戦",
      localAiDesc: "オフラインでAIと対戦するモードです（現在開発中・ボタンのみ配置）。",
      btnStartAiSoon: "AI対戦（近日公開）",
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
    updateDeckFaces();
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

    $("btn-local-ai").onclick = () => showToast(t("toastAiSoon"));

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !$("modal-play").classList.contains("hidden")) {
        closePlayModal();
      }
    });
  }

  // =====================================================================
  // OFFICIAL ASSET-DRIVEN HOME PAGE
  // =====================================================================
  const OF = window.SVOfficial;
  let activeCraft = "PORTAL";
  let newsIdx = 0;
  let newsTimer = null;

  function deckById(id) {
    return allDecks.find((d) => d.id === id) || null;
  }

  function paintDeckFace(faceId, deckId) {
    const el = $(faceId);
    if (!el) return;
    const d = deckById(deckId);
    const craft = d ? d.craft : null;
    if (!craft || !OF.meta(craft)) {
      el.style.backgroundImage = "";
      el.innerHTML = "";
      return;
    }
    el.style.backgroundImage = `url('${OF.face(craft)}')`;
    el.style.setProperty("--craft-glow", OF.glow(craft));
    el.innerHTML = `<img class="df-icon" src="${OF.icon(craft)}" alt="" />`;
    el.title = OF.craftName(craft, currentLang);
  }

  function updateDeckFaces() {
    paintDeckFace("pvp-deck-face", $("pvp-deck-select")?.value);
    paintDeckFace("local-deck0-face", $("local-deck0")?.value);
    paintDeckFace("local-deck1-face", $("local-deck1")?.value);
    const pvpDeck = deckById($("pvp-deck-select")?.value);
    const bgCraft = pvpDeck?.craft && OF.meta(pvpDeck.craft) ? pvpDeck.craft : activeCraft;
    const bg = $("pd-bg");
    if (bg) bg.style.backgroundImage = `url('${OF.bgSmall(bgCraft)}')`;
  }

  // Floating luminous motes over the key visual
  function startMotes() {
    const canvas = $("kv-motes");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let w = 0, h = 0;
    const resize = () => {
      w = canvas.width = canvas.offsetWidth;
      h = canvas.height = canvas.offsetHeight;
    };
    resize();
    window.addEventListener("resize", resize);
    const motes = Array.from({ length: 46 }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: 0.8 + Math.random() * 2.2,
      vx: (Math.random() - 0.5) * 0.2,
      vy: -0.18 - Math.random() * 0.4,
      a: 0.2 + Math.random() * 0.55,
      tw: Math.random() * Math.PI * 2,
      cyan: Math.random() > 0.35,
    }));
    let visible = true;
    new IntersectionObserver((ents) => { visible = ents[0].isIntersecting; }).observe(canvas);
    function frame() {
      if (visible) {
        ctx.clearRect(0, 0, w, h);
        for (const m of motes) {
          m.x += m.vx;
          m.y += m.vy;
          m.tw += 0.04;
          if (m.y < -12) { m.y = h + 12; m.x = Math.random() * w; }
          if (m.x < -12) m.x = w + 12;
          if (m.x > w + 12) m.x = -12;
          const alpha = m.a * (0.6 + 0.4 * Math.sin(m.tw));
          ctx.beginPath();
          ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2);
          ctx.fillStyle = m.cyan ? `rgba(110, 232, 255, ${alpha})` : `rgba(246, 220, 160, ${alpha})`;
          ctx.shadowBlur = 12;
          ctx.shadowColor = m.cyan ? "#00cdff" : "#e7cd9c";
          ctx.fill();
        }
      }
      requestAnimationFrame(frame);
    }
    frame();
  }

  // ---------- Class / Leader showcase ----------
  function buildCraftTabs() {
    const box = $("crafts-tabs");
    const bgBox = $("crafts-bg");
    if (!box || !bgBox) return;
    box.innerHTML = "";
    bgBox.innerHTML = "";
    for (const code of OF.CRAFT_ORDER) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "craft-tab";
      btn.dataset.craft = code;
      btn.title = OF.craftName(code, currentLang);
      btn.innerHTML = `<img class="tab-off" src="${OF.selectOff(code)}" alt="" /><img class="tab-on" src="${OF.selectOn(code)}" alt="" />`;
      btn.onclick = () => selectCraft(code, true);
      box.appendChild(btn);

      const layer = document.createElement("div");
      layer.className = "cbg";
      layer.dataset.craft = code;
      layer.dataset.src = OF.bg(code);
      bgBox.appendChild(layer);
    }
  }

  function selectCraft(code, animate) {
    activeCraft = code;
    const root = document.documentElement;
    root.style.setProperty("--craft", OF.color(code));
    root.style.setProperty("--craft-glow", OF.glow(code));

    document.querySelectorAll(".craft-tab").forEach((b) => b.classList.toggle("active", b.dataset.craft === code));
    document.querySelectorAll(".crafts-bg .cbg").forEach((l) => {
      const on = l.dataset.craft === code;
      if (on && !l.style.backgroundImage) l.style.backgroundImage = `url('${l.dataset.src}')`;
      l.classList.toggle("on", on);
    });

    $("ci-icon").src = OF.icon(code);
    $("ci-craft").textContent = OF.craftName(code, currentLang);
    $("ci-leader").textContent = OF.leaderName(code, currentLang);
    $("ci-leader-en").textContent = OF.leaderName(code, "en").toUpperCase();
    $("ci-desc").textContent = OF.craftDesc(code, currentLang);
    $("ci-build").href = `/deck?craft=${code}`;
    $("ci-cards").href = `/cards?craft=${code}`;

    const full = $("ci-full");
    const nextSrc = OF.full(code);
    if (full.getAttribute("src") !== nextSrc) full.src = nextSrc;
    if (animate) {
      const info = $("crafts-info");
      info.classList.remove("swap");
      full.classList.remove("swap");
      void info.offsetWidth;
      info.classList.add("swap");
      full.classList.add("swap");
    }
    if (!$("modal-play").classList.contains("hidden")) updateDeckFaces();
  }

  // ---------- Card packs ----------
  function buildSets() {
    const grid = $("sets-grid");
    if (!grid) return;
    grid.innerHTML = "";
    for (const s of OF.SETS) {
      const a = document.createElement("a");
      a.className = "set-tile reveal";
      a.href = `/cards?set=${s.id}`;
      a.dataset.setId = String(s.id);
      a.innerHTML = `
        <span class="st-no">${escapeAttr(t("setNo", s.no))}</span>
        <img src="${OF.setLogo(s.id)}" alt="" loading="lazy" />
        <span class="st-name">${escapeAttr(OF.setName(s.id, currentLang))}</span>`;
      a.addEventListener("mouseenter", () => featureSet(s));
      grid.appendChild(a);
    }
    featureSet(OF.SETS[0]);
  }

  function featureSet(s) {
    $("sf-img").src = OF.setLogo(s.id);
    $("sf-name").textContent = OF.setName(s.id, currentLang);
    $("sf-desc").textContent = t("sfDesc", s.no);
    $("sf-link").href = `/cards?set=${s.id}`;
    document.querySelectorAll(".set-tile").forEach((el) => el.classList.toggle("active", el.dataset.setId === String(s.id)));
  }

  function escapeAttr(s) {
    return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  // ---------- Rotating news ticker on the KV ----------
  function renderNews() {
    const s = OF.SETS[newsIdx % 3];
    const img = $("kv-news-img");
    const line = $("kv-news-line");
    img.style.opacity = "0";
    line.style.opacity = "0";
    setTimeout(() => {
      img.src = OF.setLogo(s.id);
      line.textContent = t("newsLine", s.no, OF.setName(s.id, currentLang));
      $("kv-news").href = `/cards?set=${s.id}`;
      img.style.opacity = "1";
      line.style.opacity = "1";
    }, 260);
  }

  function startNews() {
    renderNews();
    clearInterval(newsTimer);
    newsTimer = setInterval(() => { newsIdx++; renderNews(); }, 5200);
  }

  // ---------- Header + scroll reveal ----------
  function wireScroll() {
    const gh = $("gh");
    const onScroll = () => gh.classList.toggle("solid", window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();

    const io = new IntersectionObserver((ents) => {
      for (const e of ents) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }, { threshold: 0.12 });
    document.querySelectorAll(".sec-head, .sets-feature, .mode-card, .set-tile").forEach((el) => {
      el.classList.add("reveal");
      io.observe(el);
    });

    const navLinks = [...document.querySelectorAll(".gh-link[href^='#']")];
    const secObs = new IntersectionObserver((ents) => {
      for (const e of ents) {
        if (!e.isIntersecting) continue;
        navLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${e.target.id}`));
      }
    }, { threshold: 0.45 });
    ["top", "crafts", "sets"].forEach((id) => $(id) && secObs.observe($(id)));
  }

  // ---------- Videos ----------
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

  function startKeyVisual() {
    const video = $("kv-video");
    if (!video) return;
    if (!video.getAttribute("src")) {
      video.addEventListener("playing", () => video.classList.add("playing"), { once: true });
      video.src = OF.video("kv");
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
      setTimeout(() => box.classList.add("hidden"), 750);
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
    video.src = OF.video("intro");
    video.addEventListener("ended", finish, { once: true });
    video.addEventListener("error", finish, { once: true });
    $("intro-skip").onclick = finish;
    setTimeout(finish, 6000);
    playMuted(video);
  }

  function wireHomeExtras() {
    document.querySelectorAll("[data-open-tab]").forEach((el) => {
      el.addEventListener("click", () => openPlayModal(el.dataset.openTab));
    });
    $("btn-mode-ai-card").addEventListener("click", () => showToast(t("toastAiSoon")));
    for (const id of ["pvp-deck-select", "local-deck0", "local-deck1"]) {
      $(id).addEventListener("change", updateDeckFaces);
    }
    $("home-lang-select").addEventListener("change", () => {
      buildCraftTabs();
      selectCraft(activeCraft, false);
      buildSets();
      renderNews();
      document.querySelectorAll(".set-tile").forEach((el) => el.classList.add("in"));
    });
  }

  applyI18n();
  wireEvents();
  wireHomeExtras();
  buildCraftTabs();
  selectCraft("PORTAL", false);
  buildSets();
  wireScroll();
  startNews();
  startMotes();
  startIntro();
  loadDecks().catch(() => {});
  OF.preload(OF.CRAFT_ORDER.map((c) => OF.full(c)));

  // Auto-open battle modal if navigated via /?play=1
  const sp = new URLSearchParams(window.location.search);
  if (sp.get("play") === "1") {
    openPlayModal(sp.get("tab") === "local" ? "local" : "pvp");
  }
})();
