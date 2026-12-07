(() => {
  "use strict";

  const CRAFT_LIST = ["ALL", "NEUTRAL", "FOREST", "SWORD", "RUNE", "DRAGON", "ABYSS", "HAVEN", "PORTAL"];
  const CRAFT_NAMES = {
    chs: { ALL: "全部职业", NEUTRAL: "中立", FOREST: "精灵", SWORD: "皇家护卫", RUNE: "巫师", DRAGON: "龙族", ABYSS: "梦魇", HAVEN: "主教", PORTAL: "超越者" },
    en:  { ALL: "All Classes", NEUTRAL: "Neutral", FOREST: "Forestcraft", SWORD: "Swordcraft", RUNE: "Runecraft", DRAGON: "Dragoncraft", ABYSS: "Abysscraft", HAVEN: "Havencraft", PORTAL: "Portalcraft" },
    ja:  { ALL: "全クラス", NEUTRAL: "ニュートラル", FOREST: "エルフ", SWORD: "ロイヤル", RUNE: "ウィッチ", DRAGON: "ドラゴン", ABYSS: "ナイトメア", HAVEN: "ビショップ", PORTAL: "ネメシス" },
  };
  const LANG_IMG_FOLDER = { chs: "chs", en: "eng", ja: "jpn" };

  const I18N = {
    chs: {
      titlePacks: "卡包 | 卡牌 | Shadowverse: Worlds Beyond",
      titleLibrary: "卡牌一览 | 牌组编辑器 | Shadowverse: Worlds Beyond",
      packsCat: "卡牌",
      packsTitle: "卡包",
      latestTag: "最新卡包",
      setNo: (no) => `第 ${no} 弹`,
      basicSetTitle: "基础卡牌",
      basicSetSub: "BASIC CARDS",
      packViewBtn: "查看收录卡牌",
      openLibraryBtn: "前往「卡牌一览」全卡检索",
      btnBackPacks: "‹ 返回卡包一览",
      heroLibraryCat: "牌组编辑器",
      heroLibraryTitle: "卡牌一览",
      fmtUnlimited: "无限制（全部）",
      fmtRotation: "指定系列",
      fmtBasic: "基础系列",
      setAll: "全部卡包（11 弹）",
      typeAll: "全部种类",
      typeFollower: "随从",
      typeSpell: "法术",
      typeAmulet: "护符",
      rarAll: "全部稀有度",
      rar1: "铜卡", rar2: "银卡", rar3: "金卡", rar4: "虹卡",
      searchPh: "请输入关键词",
      btnReset: "全部重置",
      countPrefix: "共 ",
      countSuffix: " 张",
      galleryTip: "点击任意卡牌查看高清卡图、进化形态、异画风格与关联衍生卡",
      btnPrevCard: "‹ 上一张",
      btnNextCard: "下一张 ›",
      dtRelated: "关联卡牌",
      dtNoRelated: "无关联衍生卡",
      noEffect: "（无能力记述）",
      btnToEvo: "↻ 进化后",
      btnToBase: "↻ 进化前",
      defaultStyle: "默认风格",
      styleN: (i, n) => `异画风格 ${i}/${n}`,
      typeMap: { FOLLOWER: "随从", SPELL: "法术", AMULET: "护符", AMULET_COUNTDOWN: "倒数护符" },
      rarMap: { 1: "铜卡", 2: "银卡", 3: "金卡", 4: "虹卡" },
    },
    en: {
      titlePacks: "Card Packs | Cards | Shadowverse: Worlds Beyond",
      titleLibrary: "Card Library | Deck Portal | Shadowverse: Worlds Beyond",
      packsCat: "CARDS",
      packsTitle: "Card Packs",
      latestTag: "LATEST PACK",
      setNo: (no) => `SET ${no}`,
      basicSetTitle: "Basic Cards",
      basicSetSub: "BASIC",
      packViewBtn: "View Pack Cards",
      openLibraryBtn: "Open Full Card Library",
      btnBackPacks: "‹ Back to Card Packs",
      heroLibraryCat: "DECK PORTAL",
      heroLibraryTitle: "Card Library",
      fmtUnlimited: "Unlimited (All)",
      fmtRotation: "Rotation",
      fmtBasic: "Basic",
      setAll: "All Card Sets (11)",
      typeAll: "All Types",
      typeFollower: "Follower",
      typeSpell: "Spell",
      typeAmulet: "Amulet",
      rarAll: "All Rarities",
      rar1: "Bronze", rar2: "Silver", rar3: "Gold", rar4: "Legendary",
      searchPh: "Enter keyword...",
      btnReset: "Reset All",
      countPrefix: "",
      countSuffix: " Cards",
      galleryTip: "Click any card for HD art, Evolved form, Card Styles, and Related Cards",
      btnPrevCard: "‹ Prev",
      btnNextCard: "Next ›",
      dtRelated: "Related Cards",
      dtNoRelated: "No related tokens",
      noEffect: "(No skill text)",
      btnToEvo: "↻ Evolved",
      btnToBase: "↻ Unevolved",
      defaultStyle: "Default Art",
      styleN: (i, n) => `Card Style ${i}/${n}`,
      typeMap: { FOLLOWER: "Follower", SPELL: "Spell", AMULET: "Amulet", AMULET_COUNTDOWN: "Countdown Amulet" },
      rarMap: { 1: "Bronze", 2: "Silver", 3: "Gold", 4: "Legendary" },
    },
    ja: {
      titlePacks: "カードパック | カード | Shadowverse: Worlds Beyond",
      titleLibrary: "カード一覧 | Deck Portal | Shadowverse: Worlds Beyond",
      packsCat: "カード",
      packsTitle: "カードパック",
      latestTag: "最新パック",
      setNo: (no) => `第${no}弾`,
      basicSetTitle: "ベーシックカード",
      basicSetSub: "BASIC",
      packViewBtn: "収録カードを見る",
      openLibraryBtn: "「カード一覧」で全カード検索",
      btnBackPacks: "‹ カードパック一覧へ戻る",
      heroLibraryCat: "DECK PORTAL",
      heroLibraryTitle: "カード一覧",
      fmtUnlimited: "アンリミテッド（全て）",
      fmtRotation: "ローテーション",
      fmtBasic: "ベーシック",
      setAll: "全カードパック（11弾）",
      typeAll: "全タイプ",
      typeFollower: "フォロワー",
      typeSpell: "スペル",
      typeAmulet: "アミュレット",
      rarAll: "全レアリティ",
      rar1: "ブロンズ", rar2: "シルバー", rar3: "ゴールド", rar4: "レジェンド",
      searchPh: "キーワードを入力",
      btnReset: "すべてリセット",
      countPrefix: "全 ",
      countSuffix: " 枚",
      galleryTip: "カードをクリックすると詳細・進化後・カードスタイル・関連カードを確認できます",
      btnPrevCard: "‹ 前へ",
      btnNextCard: "次へ ›",
      dtRelated: "関連カード",
      dtNoRelated: "関連カードなし",
      noEffect: "（能力記述なし）",
      btnToEvo: "↻ 進化後",
      btnToBase: "↻ 進化前",
      defaultStyle: "通常イラスト",
      styleN: (i, n) => `スタイル ${i}/${n}`,
      typeMap: { FOLLOWER: "フォロワー", SPELL: "スペル", AMULET: "アミュレット", AMULET_COUNTDOWN: "カウントダウンアミュレット" },
      rarMap: { 1: "ブロンズ", 2: "シルバー", 3: "ゴールド", 4: "レジェンド" },
    },
  };

  const $ = (id) => document.getElementById(id);
  const OF = window.SVOfficial;
  const HDR = window.SVHeader;

  let runtimeCfg = { card_img_base_url: "", card_img_ext: "webp" };
  let catalog = null;
  let cardById = new Map();
  let tokenById = new Map();
  let selectedCraft = "ALL";
  let selectedCosts = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  let filtered = [];
  let detailCtx = { cardId: null, isToken: false, showEvo: false, styleIdx: -1 };

  // Determine whether we are on /deck/cardslist (Card Library) or /cards (Card Packs)
  function isCardLibraryRoute() {
    const p = window.location.pathname.replace(/\/+$/, "");
    const sp = new URLSearchParams(window.location.search);
    return p === "/deck/cardslist" || p === "/cardslist" || sp.get("view") === "list";
  }

  function activePackParam() {
    const sp = new URLSearchParams(window.location.search);
    return sp.get("pack") || (!isCardLibraryRoute() ? sp.get("set") : null);
  }

  function curLang() {
    return HDR ? HDR.getLang() : "chs";
  }

  function t(k, ...args) {
    const d = I18N[curLang()] || I18N.chs;
    const v = d[k] ?? I18N.chs[k] ?? k;
    return typeof v === "function" ? v(...args) : v;
  }

  function esc(s) {
    return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function applyI18n() {
    document.title = isCardLibraryRoute() ? t("titleLibrary") : t("titlePacks");
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  }

  function cardImgUrl(baseId, variant = "card", styleIdx = -1) {
    const base = runtimeCfg.card_img_base_url;
    const lg = curLang();
    if (base) {
      const ext = runtimeCfg.card_img_ext || "webp";
      const prefix = lg === "chs" ? base : `${base}/${LANG_IMG_FOLDER[lg] || "chs"}`;
      const cd = cardById.get(Number(baseId)) || tokenById.get(Number(baseId));
      if (cd) {
        if (styleIdx >= 0 && cd.style_cards && cd.style_cards[styleIdx]) {
          const st = cd.style_cards[styleIdx];
          const h = (variant === "evo") ? (st.evo_hash || st.hash) : st.hash;
          if (h) return `${prefix}/card/${h}.${ext}`;
        }
        const hashes = cd.img_hashes || {};
        if (variant === "evo" && hashes.evo) return `${prefix}/card/${hashes.evo}.${ext}`;
        if (hashes.card) return `${prefix}/card/${hashes.card}.${ext}`;
      }
    }
    const q = [`lang=${encodeURIComponent(lg)}`];
    if (variant && variant !== "card") q.push(`variant=${encodeURIComponent(variant)}`);
    if (styleIdx >= 0) q.push(`style=${styleIdx}`);
    return `/api/card_img/${baseId}?${q.join("&")}`;
  }

  // ==================== VIEW A: OFFICIAL CARD PACKS (/cards) ====================
  function renderPacksOverview() {
    if (!OF) return;
    const latest = OF.SETS[0];
    const rest = OF.SETS.slice(1);
    const countBySet = new Map();
    if (catalog) {
      for (const c of catalog.cards) {
        countBySet.set(c.card_set_id, (countBySet.get(c.card_set_id) || 0) + 1);
      }
    }

    $("packs-latest").innerHTML = `
      <a href="/cards?pack=${latest.id}" class="pack-hero-card" data-pack-link="${latest.id}">
        <div class="phc-bg" style="background-image:url('${OF.bg("PORTAL")}')"></div>
        <div class="phc-logo"><img src="${OF.setLogo(latest.id)}" alt="" /></div>
        <div class="phc-info">
          <span class="phc-badge">${esc(t("latestTag"))} · ${esc(t("setNo", latest.no))}</span>
          <h2>${esc(OF.setName(latest.id, curLang()))}</h2>
          <p>${esc(t("countPrefix"))}${countBySet.get(latest.id) || ""}${esc(t("countSuffix"))}</p>
          <span class="phc-cta">${esc(t("packViewBtn"))} ›</span>
        </div>
      </a>
    `;

    const grid = $("packs-grid");
    grid.innerHTML = "";
    for (const s of rest) {
      const a = document.createElement("a");
      a.href = `/cards?pack=${s.id}`;
      a.className = "pack-grid-card";
      a.dataset.packLink = String(s.id);
      const cnt = countBySet.get(s.id);
      a.innerHTML = `
        <span class="pgc-no">${esc(t("setNo", s.no))}</span>
        <div class="pgc-logo"><img src="${OF.setLogo(s.id)}" alt="" loading="lazy" /></div>
        <strong class="pgc-name">${esc(OF.setName(s.id, curLang()))}</strong>
        ${cnt ? `<small class="pgc-cnt">${esc(t("countPrefix"))}${cnt}${esc(t("countSuffix"))}</small>` : ""}
      `;
      grid.appendChild(a);
    }

    // Also include Basic Cards pack card + shortcut to full Card Library
    const basicCard = document.createElement("a");
    basicCard.href = "/cards?pack=10000";
    basicCard.className = "pack-grid-card pack-grid-basic";
    basicCard.dataset.packLink = "10000";
    const bCnt = countBySet.get(10000);
    basicCard.innerHTML = `
      <span class="pgc-no">${esc(t("basicSetSub"))}</span>
      <div class="pgc-logo"><img src="/official/brand/wordmark.webp" alt="" loading="lazy" /></div>
      <strong class="pgc-name">${esc(t("basicSetTitle"))}</strong>
      ${bCnt ? `<small class="pgc-cnt">${esc(t("countPrefix"))}${bCnt}${esc(t("countSuffix"))}</small>` : ""}
    `;
    grid.appendChild(basicCard);

    document.querySelectorAll("[data-pack-link]").forEach((el) => {
      el.addEventListener("click", (e) => {
        e.preventDefault();
        openPackCards(Number(el.dataset.packLink));
      });
    });
  }

  function openPackCards(setId) {
    const url = `/cards?pack=${setId}`;
    window.history.pushState({}, "", url);
    HDR?.refreshActive();
    syncRouteMode();
  }

  // ==================== VIEW B: CARD LIBRARY / PACK CARDS ====================
  function buildControls() {
    if (!catalog) return;
    const setSel = $("cg-set");
    const prevSet = setSel.value;
    setSel.innerHTML = `<option value="">${esc(t("setAll"))}</option>` +
      catalog.card_sets.map((s) => `<option value="${s.id}">${esc(s.name)}</option>`).join("");
    if (prevSet && catalog.card_sets.some((s) => String(s.id) === prevSet)) {
      setSel.value = prevSet;
    }

    const orbs = $("cg-cost-orbs");
    orbs.innerHTML = "";
    for (let c = 0; c <= 10; c++) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "cost-pill" + (selectedCosts.has(c) ? " active" : "");
      b.textContent = c === 10 ? "10+" : String(c);
      b.onclick = () => {
        if (selectedCosts.has(c)) selectedCosts.delete(c);
        else selectedCosts.add(c);
        b.classList.toggle("active", selectedCosts.has(c));
        renderGrid();
      };
      orbs.appendChild(b);
    }

    const bar = $("cg-craft-bar");
    bar.innerHTML = "";
    const names = CRAFT_NAMES[curLang()] || CRAFT_NAMES.chs;
    for (const code of CRAFT_LIST) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "craft-chip" + (selectedCraft === code ? " active" : "");
      const ico = OF && OF.meta(code) ? `<img class="cc-ico" src="${OF.icon(code)}" alt="" />` : "";
      chip.innerHTML = `${ico}<span>${esc(names[code])}</span>`;
      if (OF && OF.meta(code)) chip.style.setProperty("--cc", OF.color(code));
      chip.onclick = () => {
        selectedCraft = code;
        buildControls();
        renderGrid();
      };
      bar.appendChild(chip);
    }
    renderHero();
  }

  function renderHero() {
    if (!OF || !$("cg-hero")) return;
    const setId = $("cg-set").value ? Number($("cg-set").value) : null;
    const craft = OF.meta(selectedCraft) ? selectedCraft : null;
    const bgCraft = craft || "PORTAL";
    $("cg-hero-bg").style.backgroundImage = `url('${OF.bg(bgCraft)}')`;

    const bust = $("cg-hero-bust");
    if (craft) {
      bust.src = OF.bust(craft);
      bust.classList.remove("hidden");
    } else {
      bust.classList.add("hidden");
    }

    const setImg = $("cg-hero-set");
    const logo = setId ? OF.setLogo(setId) : "";
    if (logo) {
      setImg.src = logo;
      setImg.classList.remove("hidden");
    } else {
      setImg.classList.add("hidden");
    }

    const inPackSub = !isCardLibraryRoute() && Boolean(activePackParam());
    $("btn-back-packs").classList.toggle("hidden", !inPackSub);

    const names = CRAFT_NAMES[curLang()] || CRAFT_NAMES.chs;
    const setObj = catalog?.card_sets?.find((s) => s.id === setId);
    $("cg-hero-en").textContent = inPackSub ? t("packsCat") : (craft ? OF.craftName(craft, "en").toUpperCase() : t("heroLibraryCat"));
    $("cg-hero-title").textContent = setId
      ? (OF.setName(setId, curLang()) || setObj?.name || t("heroLibraryTitle"))
      : (craft ? names[craft] : t("heroLibraryTitle"));
    $("cg-hero").style.setProperty("--hc", craft ? OF.color(craft) : "#00cdff");

    const strip = $("cg-set-strip");
    if (!strip.dataset.built || strip.dataset.lang !== curLang()) {
      strip.innerHTML = "";
      for (const s of OF.SETS) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "ch-set-btn";
        b.dataset.setId = String(s.id);
        b.title = OF.setName(s.id, curLang());
        b.innerHTML = `<img src="${OF.setLogo(s.id)}" alt="" loading="lazy" />`;
        b.onclick = () => {
          const cur = $("cg-set").value;
          const next = cur === String(s.id) ? "" : String(s.id);
          $("cg-set").value = next;
          if (next && $("cg-format").value === "basic") $("cg-format").value = "unlimited";
          if (!isCardLibraryRoute()) {
            if (next) window.history.replaceState({}, "", `/cards?pack=${next}`);
            else {
              window.history.pushState({}, "", "/cards");
              syncRouteMode();
              return;
            }
          }
          renderGrid();
          renderHero();
        };
        strip.appendChild(b);
      }
      strip.dataset.built = "1";
      strip.dataset.lang = curLang();
    }
    strip.querySelectorAll(".ch-set-btn").forEach((b) => b.classList.toggle("active", setId !== null && b.dataset.setId === String(setId)));
  }

  function renderGrid() {
    if (!catalog) return;
    const fmt = $("cg-format").value;
    const setId = $("cg-set").value ? Number($("cg-set").value) : null;
    const typ = $("cg-type").value;
    const rar = $("cg-rarity").value ? Number($("cg-rarity").value) : null;
    const kw = $("cg-keyword").value.trim().toLowerCase();

    filtered = catalog.cards.filter((c) => {
      if (selectedCraft !== "ALL" && c.craft !== selectedCraft) return false;
      if (fmt === "rotation" && !c.is_include_rotation) return false;
      if (fmt === "basic" && c.card_set_id !== 10000) return false;
      if (setId !== null && c.card_set_id !== setId) return false;
      if (typ) {
        const nt = c.card_type === "AMULET_COUNTDOWN" ? "AMULET" : c.card_type;
        if (nt !== typ) return false;
      }
      if (rar !== null && c.rarity !== rar) return false;
      const cb = c.cost >= 10 ? 10 : c.cost;
      if (!selectedCosts.has(cb)) return false;
      if (kw) {
        const hay = `${c.name} ${c.en_name} ${c.skill_text} ${(c.tribe_names || []).join(" ")} ${c.cv} ${c.card_set_name}`.toLowerCase();
        if (!hay.includes(kw)) return false;
      }
      return true;
    });

    $("cg-count").textContent = String(filtered.length);
    const grid = $("cg-grid");
    grid.innerHTML = "";
    const frag = document.createDocumentFragment();
    for (const c of filtered) {
      const tile = document.createElement("div");
      tile.className = "card-tile";
      tile.innerHTML = `
        <div class="card-art-wrap" title="${esc(c.name)}">
          <img src="${cardImgUrl(c.base_id)}" loading="lazy" alt="${esc(c.name)}" />
        </div>
        <div class="cg-card-name">${esc(c.name)}</div>
      `;
      tile.onclick = () => openDetail(c.base_id, false);
      frag.appendChild(tile);
    }
    grid.appendChild(frag);
  }

  function highlightKw(text) {
    return esc(text || t("noEffect")).replace(/(【[^】]+】|『[^』]+』|「[^」]+」)/g, `<span class="kw-hl">$1</span>`);
  }

  function openDetail(cardId, isToken) {
    detailCtx = { cardId, isToken, showEvo: false, styleIdx: -1 };
    renderDetail();
    $("modal-detail").classList.remove("hidden");
  }

  function renderDetail() {
    const cd = detailCtx.isToken
      ? (tokenById.get(detailCtx.cardId) || cardById.get(detailCtx.cardId))
      : (cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId));
    if (!cd) return;

    $("dt-name").textContent = cd.name;
    $("dt-img").src = cardImgUrl(cd.base_id, detailCtx.showEvo ? "evo" : "card", detailCtx.styleIdx);

    const names = CRAFT_NAMES[curLang()] || CRAFT_NAMES.chs;
    const metaPills = [
      names[cd.craft] || cd.craft,
      t("typeMap")[cd.card_type] || cd.card_type,
      t("rarMap")[cd.rarity] || "",
      cd.card_set_name || "",
      ...(cd.tribe_names || []),
    ].filter(Boolean);
    $("dt-meta").innerHTML = metaPills.map((m) => `<span class="dt-pill">${esc(m)}</span>`).join("");

    const rawSkill = detailCtx.showEvo ? (cd.evo_skill_text || cd.skill_text) : cd.skill_text;
    $("dt-skill").innerHTML = highlightKw(rawSkill).replace(/\n/g, "<br/>");
    const rawFlavour = detailCtx.showEvo ? (cd.evo_flavour_text || cd.flavour_text) : cd.flavour_text;
    $("dt-flavour").textContent = rawFlavour || "";

    const specBox = $("dt-specific-boxes");
    specBox.innerHTML = "";
    for (const sp of cd.specific_effects || []) {
      const d = document.createElement("div");
      d.className = "dt-spec-card";
      d.innerHTML = `<strong>${esc(sp.name || "")}</strong><p>${esc(sp.description || "")}</p>`;
      specBox.appendChild(d);
    }

    const evoBtn = $("btn-dt-evo");
    const hasEvo = cd.card_type === "FOLLOWER" && Boolean(cd.img_hashes?.evo || cd.evo_skill_text);
    evoBtn.classList.toggle("hidden", !hasEvo);
    evoBtn.textContent = detailCtx.showEvo ? t("btnToBase") : t("btnToEvo");

    const styles = cd.style_cards || [];
    $("dt-style-bar").classList.toggle("hidden", !styles.length);
    if (styles.length) {
      $("dt-style-label").textContent = detailCtx.styleIdx < 0
        ? t("defaultStyle")
        : t("styleN", detailCtx.styleIdx + 1, styles.length);
    }

    const relIds = cd.related_card_ids || [];
    $("dt-related-count").textContent = String(relIds.length);
    const rail = $("dt-related-list");
    rail.innerHTML = "";
    if (!relIds.length) {
      rail.innerHTML = `<div class="rail-empty">${esc(t("dtNoRelated"))}</div>`;
    } else {
      for (const rid of relIds) {
        const rc = tokenById.get(rid) || cardById.get(rid);
        if (!rc) continue;
        const item = document.createElement("div");
        item.className = "rail-card";
        item.innerHTML = `<img src="${cardImgUrl(rid)}" alt="" /><span>${esc(rc.name)}</span>`;
        item.onclick = () => openDetail(rid, Boolean(rc.is_token));
        rail.appendChild(item);
      }
    }
  }

  function syncRouteMode() {
    applyI18n();
    HDR?.refreshActive();
    const sp = new URLSearchParams(window.location.search);
    const libMode = isCardLibraryRoute();
    const packId = activePackParam();
    const qCraft = String(sp.get("craft") || "").toUpperCase();

    if (!libMode && !packId && !CRAFT_LIST.includes(qCraft)) {
      // Pure /cards -> Official Card Packs overview!
      $("packs-overview").classList.remove("hidden");
      $("library-view").classList.add("hidden");
      renderPacksOverview();
      return;
    }

    // Either /deck/cardslist (Card Library) OR /cards?pack=<id> (Pack cards view)
    $("packs-overview").classList.add("hidden");
    $("library-view").classList.remove("hidden");

    if (CRAFT_LIST.includes(qCraft)) selectedCraft = qCraft;
    buildControls();
    const setParam = packId || sp.get("set") || "";
    if (setParam && catalog?.card_sets?.some((s) => String(s.id) === String(setParam))) {
      $("cg-set").value = String(setParam);
      if ($("cg-set").value === "10000") $("cg-format").value = "basic";
      else $("cg-format").value = "unlimited";
    } else if (!libMode) {
      $("cg-set").value = "";
    }
    renderHero();
    renderGrid();
  }

  async function loadData() {
    const lg = curLang();
    const [cfg, cat] = await Promise.all([
      fetch(`/api/config?lang=${lg}`).then((r) => r.json()).catch(() => ({})),
      fetch(`/api/cards?lang=${lg}`).then((r) => r.json()),
    ]);
    runtimeCfg = { ...runtimeCfg, ...cfg };
    catalog = cat;
    cardById = new Map(cat.cards.map((c) => [c.base_id, c]));
    tokenById = new Map(Object.values(cat.tokens || {}).map((x) => [x.base_id, x]));
    syncRouteMode();
    if (!$("modal-detail").classList.contains("hidden")) renderDetail();
  }

  $("btn-back-packs")?.addEventListener("click", () => {
    $("cg-set").value = "";
    selectedCraft = "ALL";
    window.history.pushState({}, "", "/cards");
    syncRouteMode();
  });

  window.addEventListener("popstate", () => syncRouteMode());
  window.addEventListener("sv:langchange", () => loadData());

  $("cg-format").onchange = renderGrid;
  $("cg-set").onchange = () => {
    if (!isCardLibraryRoute() && !$("cg-set").value) {
      window.history.pushState({}, "", "/cards");
      syncRouteMode();
      return;
    }
    renderGrid();
    renderHero();
  };
  $("cg-type").onchange = renderGrid;
  $("cg-rarity").onchange = renderGrid;
  $("cg-keyword").oninput = renderGrid;
  $("cg-reset").onclick = () => {
    selectedCraft = "ALL";
    selectedCosts = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    $("cg-format").value = "unlimited";
    if (isCardLibraryRoute()) $("cg-set").value = "";
    $("cg-type").value = "";
    $("cg-rarity").value = "";
    $("cg-keyword").value = "";
    buildControls();
    renderGrid();
  };

  $("btn-detail-close").onclick = () => $("modal-detail").classList.add("hidden");
  $("modal-detail").onclick = (e) => { if (e.target === $("modal-detail")) $("modal-detail").classList.add("hidden"); };
  $("btn-dt-evo").onclick = () => { detailCtx.showEvo = !detailCtx.showEvo; renderDetail(); };
  $("btn-dt-style-prev").onclick = () => {
    const cd = cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId);
    const total = (cd?.style_cards?.length || 0) + 1;
    detailCtx.styleIdx = (((detailCtx.styleIdx + 1) - 1 + total) % total) - 1;
    renderDetail();
  };
  $("btn-dt-style-next").onclick = () => {
    const cd = cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId);
    const total = (cd?.style_cards?.length || 0) + 1;
    detailCtx.styleIdx = (((detailCtx.styleIdx + 1) + 1) % total) - 1;
    renderDetail();
  };
  $("btn-dt-prev").onclick = () => {
    const idx = filtered.findIndex((x) => x.base_id === detailCtx.cardId);
    if (idx > 0) openDetail(filtered[idx - 1].base_id, false);
  };
  $("btn-dt-next").onclick = () => {
    const idx = filtered.findIndex((x) => x.base_id === detailCtx.cardId);
    if (idx >= 0 && idx < filtered.length - 1) openDetail(filtered[idx + 1].base_id, false);
  };
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("modal-detail").classList.add("hidden"); });

  loadData();
})();
