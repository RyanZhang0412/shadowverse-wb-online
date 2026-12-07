(() => {
  const LS_LANG_KEY = "byd_sim_lang";
  const LANG_IMG_FOLDER = { chs: "chs", en: "eng", ja: "jpn" };
  const CRAFT_LIST = ["ALL", "NEUTRAL", "FOREST", "SWORD", "RUNE", "DRAGON", "ABYSS", "HAVEN", "PORTAL"];
  const CRAFT_NAMES = {
    chs: { ALL: "全部职业", NEUTRAL: "中立", FOREST: "精灵", SWORD: "皇家护卫", RUNE: "巫师", DRAGON: "龙族", ABYSS: "梦魇", HAVEN: "主教", PORTAL: "超越者" },
    en:  { ALL: "All Classes", NEUTRAL: "Neutral", FOREST: "Forestcraft", SWORD: "Swordcraft", RUNE: "Runecraft", DRAGON: "Dragoncraft", ABYSS: "Abysscraft", HAVEN: "Havencraft", PORTAL: "Portalcraft" },
    ja:  { ALL: "全クラス", NEUTRAL: "ニュートラル", FOREST: "エルフ", SWORD: "ロイヤル", RUNE: "ウィッチ", DRAGON: "ドラゴン", ABYSS: "ナイトメア", HAVEN: "ビショップ", PORTAL: "ネメシス" },
  };
  const I18N = {
    chs: {
      htmlLang: "zh-CN", pageTitle: "Shadowverse: Worlds Beyond — 卡牌一览",
      navHome: "首页", navCards: "卡牌", navDeck: "牌组编辑器", navBattle: "⚔ 开始对战",
      fmtUnlimited: "无限制（全部）", fmtRotation: "指定系列", fmtBasic: "基础系列",
      setAll: "全部卡包（11 弹）", typeAll: "全部种类", typeFollower: "随从", typeSpell: "法术", typeAmulet: "护符",
      rarAll: "全部稀有度", rar1: "铜卡", rar2: "银卡", rar3: "金卡", rar4: "虹卡",
      searchPh: "请输入关键词", btnReset: "全部重置", countPrefix: "共", countSuffix: "张",
      galleryTip: "点击任意卡牌查看高清卡图、进化形态、异画风格与关联衍生卡",
      heroCards: "卡牌一览",
      btnPrevCard: "‹ 上一张", btnNextCard: "下一张 ›", dtRelated: "关联卡牌",
      metaTrait: "类型：", metaCraft: "职业：", metaSet: "卡包：", metaRarity: "稀有度：", metaCv: "声优：",
      setToken: "衍生", evoBefore: "↻ 进化前", evoBtn: "↻ 进化", noEffect: "（无特殊效果）", noRelated: "无关联衍生卡",
      styleDefault: (tot) => `默认风格 (1/${tot})`, styleAlt: (i, tot) => `卡牌风格 ${i} (${i + 1}/${tot})`,
      specCost: (c) => `（费用 ${c}）`, relatedCount: (n) => `${n} 张`,
    },
    en: {
      htmlLang: "en", pageTitle: "Shadowverse: Worlds Beyond — Card Gallery",
      navHome: "Home", navCards: "Cards", navDeck: "Deck Builder", navBattle: "⚔ Battle",
      fmtUnlimited: "Unlimited (All)", fmtRotation: "Rotation", fmtBasic: "Basic",
      setAll: "All Sets (11)", typeAll: "All Types", typeFollower: "Follower", typeSpell: "Spell", typeAmulet: "Amulet",
      rarAll: "All Rarities", rar1: "Bronze", rar2: "Silver", rar3: "Gold", rar4: "Legendary",
      searchPh: "Search keyword", btnReset: "Reset All", countPrefix: "Showing ", countSuffix: " cards",
      galleryTip: "Click any card for HD art, Evolved form, Card Styles, and Related Cards",
      heroCards: "Card List",
      btnPrevCard: "‹ Prev", btnNextCard: "Next ›", dtRelated: "Related Cards",
      metaTrait: "Trait: ", metaCraft: "Class: ", metaSet: "Set: ", metaRarity: "Rarity: ", metaCv: "VA: ",
      setToken: "Token", evoBefore: "↻ Base", evoBtn: "↻ Evolved", noEffect: "(No special effect)", noRelated: "No related cards",
      styleDefault: (tot) => `Default Style (1/${tot})`, styleAlt: (i, tot) => `Style ${i} (${i + 1}/${tot})`,
      specCost: (c) => ` (Cost ${c})`, relatedCount: (n) => `${n}`,
    },
    ja: {
      htmlLang: "ja", pageTitle: "Shadowverse: Worlds Beyond — カード一覧",
      navHome: "ホーム", navCards: "カード", navDeck: "デッキ編成", navBattle: "⚔ バトル開始",
      fmtUnlimited: "アンリミテッド（全弾）", fmtRotation: "ローテーション", fmtBasic: "ベーシック",
      setAll: "全パック（11弾）", typeAll: "すべての種類", typeFollower: "フォロワー", typeSpell: "スペル", typeAmulet: "アミュレット",
      rarAll: "すべて", rar1: "ブロンズ", rar2: "シルバー", rar3: "ゴールド", rar4: "レジェンド",
      searchPh: "キーワードを入力", btnReset: "リセット", countPrefix: "全", countSuffix: "枚",
      galleryTip: "カードをクリックすると詳細・進化後・カードスタイル・関連カードを確認できます",
      heroCards: "カード一覧",
      btnPrevCard: "‹ 前へ", btnNextCard: "次へ ›", dtRelated: "関連カード",
      metaTrait: "タイプ：", metaCraft: "クラス：", metaSet: "パック：", metaRarity: "レアリティ：", metaCv: "CV：",
      setToken: "トークン", evoBefore: "↻ 進化前", evoBtn: "↻ 進化後", noEffect: "（能力なし）", noRelated: "関連カードなし",
      styleDefault: (tot) => `通常スタイル (1/${tot})`, styleAlt: (i, tot) => `スタイル ${i} (${i + 1}/${tot})`,
      specCost: (c) => `（コスト ${c}）`, relatedCount: (n) => `${n} 枚`,
    },
  };

  function normalizeLang(v) {
    const s = String(v || "").toLowerCase();
    if (s === "en" || s === "eng") return "en";
    if (s === "ja" || s === "jp" || s === "jpn") return "ja";
    return "chs";
  }

  let currentLang = normalizeLang(
    new URLSearchParams(window.location.search).get("lang") || localStorage.getItem(LS_LANG_KEY) || "chs"
  );
  let runtimeCfg = { card_img_base_url: "", card_img_ext: "webp", img_map: {} };
  let catalog = null;
  let cardById = new Map();
  let tokenById = new Map();
  let filtered = [];
  let selectedCraft = "ALL";
  let selectedCosts = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  let detailCtx = { cardId: null, isToken: false, showEvo: false, styleIdx: -1 };

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function t(key, ...args) {
    const d = I18N[currentLang] || I18N.chs;
    const v = d[key] ?? I18N.chs[key] ?? key;
    return typeof v === "function" ? v(...args) : v;
  }

  function applyI18n() {
    document.documentElement.lang = t("htmlLang");
    document.title = t("pageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    $("cg-lang-select").value = currentLang;
  }

  function cardImgUrl(baseId, variant = "card", styleIdx = -1) {
    const base = runtimeCfg.card_img_base_url;
    if (base) {
      const ext = runtimeCfg.card_img_ext || "webp";
      const prefix = currentLang === "chs" ? base : `${base}/${LANG_IMG_FOLDER[currentLang] || "chs"}`;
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
    const q = [`lang=${encodeURIComponent(currentLang)}`];
    if (variant && variant !== "card") q.push(`variant=${encodeURIComponent(variant)}`);
    if (styleIdx >= 0) q.push(`style=${styleIdx}`);
    return `/api/card_img/${baseId}?${q.join("&")}`;
  }

  function buildControls() {
    const setSel = $("cg-set");
    const prevSet = setSel.value;
    setSel.innerHTML = `<option value="">${esc(t("setAll"))}</option>` +
      catalog.card_sets.map((s) => `<option value="${s.id}">${esc(s.name)}</option>`).join("");
    if (prevSet) setSel.value = prevSet;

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
    const names = CRAFT_NAMES[currentLang] || CRAFT_NAMES.chs;
    for (const code of CRAFT_LIST) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "craft-chip" + (selectedCraft === code ? " active" : "");
      const OF = window.SVOfficial;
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

  // Official hero band: craft background + leader art + card-pack logo strip
  function renderHero() {
    const OF = window.SVOfficial;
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
    const names = CRAFT_NAMES[currentLang] || CRAFT_NAMES.chs;
    $("cg-hero-en").textContent = craft ? OF.craftName(craft, "en").toUpperCase() : (setId ? "CARD PACK" : "CARD LIST");
    $("cg-hero-title").textContent = setId
      ? (OF.setName(setId, currentLang) || t("heroCards"))
      : (craft ? names[craft] : t("heroCards"));
    $("cg-hero").style.setProperty("--hc", craft ? OF.color(craft) : "#00cdff");

    const strip = $("cg-set-strip");
    if (!strip.dataset.built || strip.dataset.lang !== currentLang) {
      strip.innerHTML = "";
      for (const s of OF.SETS) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "ch-set-btn";
        b.dataset.setId = String(s.id);
        b.title = OF.setName(s.id, currentLang);
        b.innerHTML = `<img src="${OF.setLogo(s.id)}" alt="" loading="lazy" />`;
        b.onclick = () => {
          const cur = $("cg-set").value;
          $("cg-set").value = cur === String(s.id) ? "" : String(s.id);
          if ($("cg-set").value && $("cg-format").value === "basic") $("cg-format").value = "unlimited";
          renderGrid();
          renderHero();
        };
        strip.appendChild(b);
      }
      strip.dataset.built = "1";
      strip.dataset.lang = currentLang;
    }
    strip.querySelectorAll(".ch-set-btn").forEach((b) => b.classList.toggle("active", setId !== null && b.dataset.setId === String(setId)));
  }

  function renderGrid() {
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

  function openDetail(bid, isToken = false, styleIdx = -1) {
    const cd = isToken ? (tokenById.get(bid) || cardById.get(bid)) : (cardById.get(bid) || tokenById.get(bid));
    if (!cd) return;
    detailCtx = { cardId: bid, isToken: Boolean(cd.is_token), showEvo: false, styleIdx };
    renderDetail();
    $("modal-detail").classList.remove("hidden");
  }

  function renderDetail() {
    const cd = detailCtx.isToken ? (tokenById.get(detailCtx.cardId) || cardById.get(detailCtx.cardId)) : (cardById.get(detailCtx.cardId) || tokenById.get(detailCtx.cardId));
    if (!cd) return;
    const styles = cd.style_cards || [];
    const st = detailCtx.styleIdx >= 0 ? styles[detailCtx.styleIdx] : null;
    $("dt-name").textContent = (st && st.name) || cd.name;
    const tribesTxt = (cd.tribe_names && cd.tribe_names.length) ? cd.tribe_names.join("·") : "-";
    const parts = [
      `${t("metaTrait")}${tribesTxt}`,
      `${t("metaCraft")}${cd.craft_cn}`,
      `${t("metaSet")}${cd.card_set_name || t("setToken")}`,
      `${t("metaRarity")}${cd.rarity_cn}`,
      `${t("metaCv")}${(st && st.cv) || cd.cv || "-"}`,
    ];
    $("dt-meta").innerHTML = parts.map((p) => `<span>${esc(p)}</span>`).join("<span>|</span>");
    $("dt-img").src = cardImgUrl(cd.base_id, (detailCtx.showEvo && cd.has_evo) ? "evo" : "card", detailCtx.styleIdx);

    const evoBtn = $("btn-dt-evo");
    if (cd.has_evo) {
      evoBtn.classList.remove("hidden");
      evoBtn.classList.toggle("active", detailCtx.showEvo);
      evoBtn.textContent = detailCtx.showEvo ? t("evoBefore") : t("evoBtn");
    } else {
      evoBtn.classList.add("hidden");
    }

    const stBar = $("dt-style-bar");
    if (styles.length > 0) {
      stBar.classList.remove("hidden");
      $("dt-style-label").textContent = detailCtx.styleIdx < 0 ? t("styleDefault", styles.length + 1) : t("styleAlt", detailCtx.styleIdx + 1, styles.length + 1);
    } else {
      stBar.classList.add("hidden");
    }

    $("dt-skill").innerHTML = highlightKw((detailCtx.showEvo && cd.evo_skill_text) ? cd.evo_skill_text : cd.skill_text);
    const specBox = $("dt-specific-boxes");
    specBox.innerHTML = "";
    for (const se of cd.specific_effects || []) {
      const box = document.createElement("div");
      box.className = "spec-subbox";
      box.innerHTML = `<div class="spec-subbox-head">${esc(se.type_label)}${se.cost > 0 ? esc(t("specCost", se.cost)) : ""}</div><div class="spec-subbox-body">${highlightKw(se.skill_text)}</div>`;
      specBox.appendChild(box);
    }
    const flav = detailCtx.showEvo ? ((st && st.evo_flavour_text) || cd.evo_flavour_text || cd.flavour_text) : ((st && st.flavour_text) || cd.flavour_text);
    $("dt-flavour").textContent = flav || "";
    $("dt-flavour").classList.toggle("hidden", !flav);

    const idx = filtered.findIndex((x) => x.base_id === cd.base_id);
    $("btn-dt-prev").disabled = idx <= 0;
    $("btn-dt-next").disabled = idx < 0 || idx >= filtered.length - 1;

    const relIds = cd.related_ids || [];
    $("dt-related-count").textContent = t("relatedCount", relIds.length);
    const rail = $("dt-related-list");
    rail.innerHTML = "";
    if (!relIds.length) {
      rail.innerHTML = `<div style="font-size:11px;color:#6e7c96;text-align:center;padding:18px 4px;">${esc(t("noRelated"))}</div>`;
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

  async function loadData(lang) {
    currentLang = normalizeLang(lang);
    try { localStorage.setItem(LS_LANG_KEY, currentLang); } catch {}
    const [cfg, cat] = await Promise.all([
      fetch(`/api/config?lang=${currentLang}`).then((r) => r.json()).catch(() => ({})),
      fetch(`/api/cards?lang=${currentLang}`).then((r) => r.json()),
    ]);
    runtimeCfg = { ...runtimeCfg, ...cfg };
    catalog = cat;
    cardById = new Map(cat.cards.map((c) => [c.base_id, c]));
    tokenById = new Map(Object.values(cat.tokens || {}).map((x) => [x.base_id, x]));
    applyI18n();
    if (!initialParamsApplied) {
      initialParamsApplied = true;
      const sp = new URLSearchParams(window.location.search);
      const qCraft = String(sp.get("craft") || "").toUpperCase();
      if (CRAFT_LIST.includes(qCraft)) selectedCraft = qCraft;
      buildControls();
      const qSet = sp.get("set");
      if (qSet && cat.card_sets.some((s) => String(s.id) === qSet)) $("cg-set").value = qSet;
    }
    buildControls();
    renderGrid();
    if (!$("modal-detail").classList.contains("hidden")) renderDetail();
  }

  $("cg-lang-select").onchange = (e) => loadData(e.target.value);
  $("cg-format").onchange = renderGrid;
  $("cg-set").onchange = () => { renderGrid(); renderHero(); };
  $("cg-type").onchange = renderGrid;
  $("cg-rarity").onchange = renderGrid;
  $("cg-keyword").oninput = renderGrid;
  $("cg-reset").onclick = () => {
    selectedCraft = "ALL";
    selectedCosts = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    $("cg-format").value = "unlimited";
    $("cg-set").value = "";
    $("cg-type").value = "";
    $("cg-rarity").value = "";
    $("cg-keyword").value = "";
    buildControls();
    renderGrid();
  };
  let initialParamsApplied = false;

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

  loadData(currentLang);
})();
