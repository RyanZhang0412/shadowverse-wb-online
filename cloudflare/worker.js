/**
 * Shadowverse: Worlds Beyond Online — Full-Stack Cloudflare Worker
 *
 * Combines:
 *   - Workers Static Assets (`env.ASSETS`): frontend HTML/JS/CSS/fonts/videos + 13,503 3-lang WebP card assets
 *   - WebAssembly Rules & AI Engine (`swb_core.wasm`): all 982 official cards + PIMC/lethal AI
 *   - SQLite-backed Durable Objects (`GameRoomDO`): strongly-consistent per-room state, VS AI & 6-digit PIN PvP
 *   - Cloudflare D1 (`env.DB`): persistent custom decks (`saved_decks`) & 6-digit PIN lobbies (`pvp_lobbies`)
 */

import swbWasmModule from "./swb_core.wasm";
import { DurableObject } from "cloudflare:workers";

// ---------------------------------------------------------------------------
// Synchronous WASM engine startup (embedded 982-card bundle initialized once per isolate)
// ---------------------------------------------------------------------------
const wasmInstance = new WebAssembly.Instance(swbWasmModule, {});
const EX = wasmInstance.exports;
const ENC = new TextEncoder();
const DEC = new TextDecoder();

function readWasmOut() {
  const ptr = EX.swb_out_ptr() >>> 0;
  const len = EX.swb_out_len() >>> 0;
  if (!len) return "";
  const slice = new Uint8Array(EX.memory.buffer, ptr, len).slice();
  return DEC.decode(slice);
}

function withWasmStr(str, fn) {
  const bytes = ENC.encode(str);
  const ptr = bytes.length ? (EX.swb_alloc(bytes.length) >>> 0) : 0;
  try {
    if (bytes.length) {
      new Uint8Array(EX.memory.buffer, ptr, bytes.length).set(bytes);
    }
    return fn(ptr, bytes.length);
  } finally {
    if (ptr && bytes.length) EX.swb_free(ptr, bytes.length);
  }
}

if (EX.swb_init_embedded() !== 0) {
  throw new Error(`swb_init_embedded failed: ${readWasmOut()}`);
}

export class WasmMatchHandle {
  constructor(ptr) {
    this.ptr = ptr >>> 0;
    if (!this.ptr) throw new Error("Null WasmMatchHandle pointer");
  }

  static create(initPayload) {
    const jsonStr = JSON.stringify(initPayload);
    const ptr = withWasmStr(jsonStr, (p, len) => EX.swb_match_new(p, len) >>> 0);
    if (!ptr) {
      throw new Error(readWasmOut() || "Failed to initialize swb_core match");
    }
    return new WasmMatchHandle(ptr);
  }

  cloneMatch() {
    const ptr = EX.swb_match_clone(this.ptr) >>> 0;
    if (!ptr) throw new Error("Failed to clone match");
    return new WasmMatchHandle(ptr);
  }

  applyCommand(cmd) {
    const rc = withWasmStr(JSON.stringify(cmd), (p, len) => EX.swb_apply_command(this.ptr, p, len));
    if (rc !== 0) {
      throw new Error(readWasmOut() || "Illegal command");
    }
  }

  legalCommands() {
    const rc = EX.swb_legal_commands(this.ptr);
    if (rc !== 0) throw new Error(readWasmOut() || "legalCommands failed");
    return JSON.parse(readWasmOut());
  }

  exportState() {
    const rc = EX.swb_export_state(this.ptr);
    if (rc !== 0) throw new Error(readWasmOut() || "exportState failed");
    return JSON.parse(readWasmOut());
  }

  aiChoose(worlds = 1, beam = 8, reply = false) {
    const rc = EX.swb_ai_choose(this.ptr, worlds, beam, reply ? 1 : 0);
    if (rc !== 0) throw new Error(readWasmOut() || "aiChoose failed");
    return JSON.parse(readWasmOut());
  }

  free() {
    if (this.ptr) {
      EX.swb_match_free(this.ptr);
      this.ptr = 0;
    }
  }
}

// ---------------------------------------------------------------------------
// Constants & Shared Helpers
// ---------------------------------------------------------------------------
const SHORT_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
const VALID_FORMATS = new Set(["rotation", "unlimited", "basic"]);
const FORMAT_TO_INT = { rotation: 1, unlimited: 2, basic: 3 };
const INT_TO_FORMAT = { 1: "rotation", 2: "unlimited", 3: "basic" };
const PVP_LOBBY_TTL = 600;

const RT_CN_TO_KEY = {
  "守护": "WARD",
  "疾驰": "STORM",
  "突进": "RUSH",
  "必杀": "BANE",
  "毁灭": "BANE",
  "潜行": "AMBUSH",
  "吸血": "DRAIN",
  "虹吸": "DRAIN",
  "屏障": "BARRIER",
  "障壁": "BARRIER",
  "灵气": "AURA",
  "威慑": "INTIMIDATE",
};

const MODE_PREFIX_TO_KIND = {
  enhance: "ENHANCE",
  accelerate: "ACCELERATE",
  crystallize: "CRYSTALLIZE",
};

const MODE_TYPE_LABELS = {
  chs: { normal: "原牌打出", enhance: "爆能强化", accelerate: "激奏", crystallize: "结晶", costUnit: "费" },
  en: { normal: "Play", enhance: "Enhance", accelerate: "Accelerate", crystallize: "Crystallize", costUnit: "PP" },
  ja: { normal: "通常プレイ", enhance: "エンハンス", accelerate: "アクセラレート", crystallize: "結晶", costUnit: "コスト" },
};

const SEAT_PREFIXES = {
  chs: ["P1 先手 · ", "P2 后手 · "],
  en: ["P1 1st · ", "P2 2nd · "],
  ja: ["P1 先攻 · ", "P2 後攻 · "],
};

function normalizeLang(raw) {
  const s = String(raw || "chs").trim().toLowerCase();
  if (s === "en" || s === "eng" || s === "en-us") return "en";
  if (s === "ja" || s === "jp" || s === "jpn" || s === "ja-jp") return "ja";
  return "chs";
}

function sanitizeRoomId(raw) {
  const s = String(raw || "").trim();
  return /^[a-zA-Z0-9_-]{1,36}$/.test(s) ? s : "default";
}

function randomHex(byteLen) {
  const arr = new Uint8Array(byteLen);
  crypto.getRandomValues(arr);
  return Array.from(arr, (b) => b.toString(16).padStart(2, "0")).join("");
}

function jsonResponse(obj, status = 200, cacheControl = "no-store", extraHeaders = {}) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": cacheControl,
      ...extraHeaders,
    },
  });
}

let META_PROMISE = null;
async function loadCardMeta(env) {
  if (!META_PROMISE) {
    META_PROMISE = env.ASSETS.fetch(new Request("https://assets.local/_cf_data/card_meta.json"))
      .then((res) => {
        if (!res.ok) throw new Error(`Failed loading card_meta.json: ${res.status}`);
        return res.json();
      })
      .catch((err) => {
        META_PROMISE = null;
        throw err;
      });
  }
  return META_PROMISE;
}

function getCardName(meta, bid, lang = "chs") {
  const rec = meta.cards[String(bid)];
  if (!rec) return String(bid);
  return (rec.n && (rec.n[lang] || rec.n.chs)) || String(bid);
}

function aggregateCardIds(meta, idList, lang = "chs") {
  const grouped = new Map();
  for (const rawId of idList || []) {
    const bid = Number(rawId);
    const prev = grouped.get(bid);
    if (prev) {
      prev.count += 1;
      continue;
    }
    const rec = meta.cards[String(bid)];
    grouped.set(bid, {
      base_id: bid,
      name: getCardName(meta, bid, lang),
      card_type: (rec && rec.ct) || "FOLLOWER",
      count: 1,
    });
  }
  return Array.from(grouped.values());
}

function getCardSkill(meta, bid, lang = "chs") {
  const rec = meta.cards[String(bid)];
  if (!rec || !rec.sk) return "";
  return rec.sk[lang] ?? rec.sk.chs ?? "";
}

function getTribeNames(meta, tribes, lang = "chs") {
  const tbl = (meta.tribe_labels && (meta.tribe_labels[lang] || meta.tribe_labels.chs)) || {};
  const out = [];
  for (const tid of tribes || []) {
    const lbl = tbl[String(tid)];
    if (lbl) out.push(lbl);
  }
  return out;
}

function mapKeywords(meta, rawCn, opts = {}, lang = "chs") {
  const keys = [];
  const seen = new Set();
  for (const s of rawCn || []) {
    const code = RT_CN_TO_KEY[s];
    if (code === "BARRIER" && opts.barrierActive === false) continue;
    if (code === "AMBUSH" && opts.ambushActive === false) continue;
    if (code && !seen.has(code)) {
      seen.add(code);
      keys.push(code);
    }
  }
  if (opts.barrierActive === true && !seen.has("BARRIER")) {
    seen.add("BARRIER");
    keys.push("BARRIER");
  }
  if (opts.ambushActive === true && !seen.has("AMBUSH")) {
    seen.add("AMBUSH");
    keys.push("AMBUSH");
  }
  if (opts.lureOnly && !seen.has("LURE_ONLY")) {
    seen.add("LURE_ONLY");
    keys.push("LURE_ONLY");
  }
  if (opts.earthSigil && !seen.has("EARTH_SIGIL")) {
    seen.add("EARTH_SIGIL");
    keys.push("EARTH_SIGIL");
  }
  if (opts.evidence && !seen.has("EVIDENCE")) {
    seen.add("EVIDENCE");
    keys.push("EVIDENCE");
  }
  const kwMap = (meta.keyword_labels && (meta.keyword_labels[lang] || meta.keyword_labels.chs)) || {};
  return {
    keys,
    labels: keys.map((k) => kwMap[k] || k),
  };
}

function modeKind(modeId) {
  const low = String(modeId || "").toLowerCase();
  for (const [prefix, val] of Object.entries(MODE_PREFIX_TO_KIND)) {
    if (low.startsWith(prefix)) return val;
  }
  return "";
}

async function sha256Bytes(str) {
  const digest = await crypto.subtle.digest("SHA-256", ENC.encode(str));
  return new Uint8Array(digest);
}

async function makeShortCode(seedStr, usedSet = new Set()) {
  for (let nonce = 0; nonce < 1000; nonce++) {
    const bytes = await sha256Bytes(`${seedStr}:${nonce}`);
    let code = "";
    for (let i = 0; i < 4; i++) {
      code += SHORT_ALPHABET[bytes[i] % SHORT_ALPHABET.length];
    }
    if (!usedSet.has(code)) return code;
  }
  return SHORT_ALPHABET[0].repeat(4);
}

// ---------------------------------------------------------------------------
// Deck Validation, Enrichment, D1 Queries & BYD1 Compression
// ---------------------------------------------------------------------------
function normalizeCardList(meta, cards) {
  return [...cards]
    .map((x) => Number(x))
    .sort((a, b) => {
      const ca = meta.cards[String(a)];
      const cb = meta.cards[String(b)];
      const costA = ca ? ca.c : 99;
      const costB = cb ? cb.c : 99;
      if (costA !== costB) return costA - costB;
      const neutA = ca && ca.cr !== "NEUTRAL" ? 0 : 1;
      const neutB = cb && cb.cr !== "NEUTRAL" ? 0 : 1;
      if (neutA !== neutB) return neutA - neutB;
      return a - b;
    });
}

function pickDefaultCover(meta, cards) {
  let bestScore = null;
  let bestBid = cards.length ? cards[0] : null;
  for (const bid of cards) {
    const rec = meta.cards[String(bid)];
    if (!rec) continue;
    const sc = [rec.r, rec.c, rec.cr !== "NEUTRAL" ? 1 : 0, bid];
    if (
      !bestScore ||
      sc[0] > bestScore[0] ||
      (sc[0] === bestScore[0] && sc[1] > bestScore[1]) ||
      (sc[0] === bestScore[0] && sc[1] === bestScore[1] && sc[2] > bestScore[2]) ||
      (sc[0] === bestScore[0] && sc[1] === bestScore[1] && sc[2] === bestScore[2] && sc[3] > bestScore[3])
    ) {
      bestScore = sc;
      bestBid = bid;
    }
  }
  return bestBid;
}

function validateDeck(meta, craftStr, battleFormat, cards, requireComplete40 = false) {
  const errors = [];
  const playable = new Set(meta.playable_crafts || []);
  if (!playable.has(craftStr)) {
    errors.push(`不支持的主职业：${craftStr}`);
  }
  if (!VALID_FORMATS.has(battleFormat)) {
    errors.push(`不支持的对战形式：${battleFormat}`);
  }
  const counts = new Map();
  for (const x of cards) {
    const bid = Number(x);
    counts.set(bid, (counts.get(bid) || 0) + 1);
  }
  const groupCounts = new Map();
  const groupMeta = new Map();
  const craftLblChs = (meta.craft_labels && meta.craft_labels.chs) || {};

  for (const [bid, qty] of counts.entries()) {
    const rec = meta.cards[String(bid)];
    if (!rec) {
      errors.push(`未知卡牌 ID：${bid}`);
      continue;
    }
    const cname = getCardName(meta, bid, "chs");
    if (!rec.dl) {
      errors.push(`『${cname}』不可编入牌组（衍生卡或非构筑卡）`);
      continue;
    }
    if (rec.cr !== craftStr && rec.cr !== "NEUTRAL") {
      errors.push(`『${cname}』属于${craftLblChs[rec.cr] || rec.cr}，不可编入${craftLblChs[craftStr] || craftStr}牌组`);
    }
    if (battleFormat === "rotation" && !rec.rot) {
      errors.push(`『${cname}』不属于指定系列`);
    } else if (battleFormat === "basic" && rec.set !== 10000) {
      errors.push(`『${cname}』不属于基础系列`);
    }
    const gid = rec.rg || bid;
    groupCounts.set(gid, (groupCounts.get(gid) || 0) + qty);
    groupMeta.set(gid, [cname, Math.max(1, rec.max || 3)]);
  }

  for (const [gid, totalQty] of groupCounts.entries()) {
    const [gname, maxCopies] = groupMeta.get(gid);
    if (totalQty > maxCopies) {
      errors.push(`『${gname}』超过同名上限（${totalQty}/${maxCopies}）`);
    }
  }
  if (requireComplete40 && cards.length !== 40) {
    errors.push(`对战牌组必须恰好 40 张（当前 ${cards.length} 张）`);
  }
  return errors;
}

const OFFICIAL_QR_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_";
const OFFICIAL_QR_CHAR_MAP = Object.fromEntries([...OFFICIAL_QR_ALPHABET].map((c, i) => [c, i]));
const OFFICIAL_QR_HASH_RE = /(?:^|[^A-Za-z0-9\-_.])([1-9]\.[1-7](?:\.[0-9A-Za-z\-_]{4}){1,40})(?=$|[^A-Za-z0-9\-_.])/;
const OFFICIAL_URL_LANG = { chs: "chs", en: "en", ja: "ja", cht: "cht" };

function encodeOfficialQrHash(meta, craftStr, battleFormat, cards) {
  const fmtId = FORMAT_TO_INT[battleFormat] || 1;
  const craftId = (meta.craft_names_by_id || []).indexOf(craftStr);
  if (craftId < 1 || craftId > 7) throw new Error(`无效职业：${craftStr}`);
  const tokens = [];
  for (const rawBid of cards || []) {
    const n = Number(rawBid);
    if (!Number.isFinite(n) || n < 0 || n >= 64 ** 4) {
      throw new Error(`卡牌 ID 超出 4 位官方 64 进制范围：${rawBid}`);
    }
    tokens.push(
      OFFICIAL_QR_ALPHABET[(n >>> 18) & 63] +
        OFFICIAL_QR_ALPHABET[(n >>> 12) & 63] +
        OFFICIAL_QR_ALPHABET[(n >>> 6) & 63] +
        OFFICIAL_QR_ALPHABET[n & 63]
    );
  }
  return tokens.length ? `${fmtId}.${craftId}.${tokens.join(".")}` : `${fmtId}.${craftId}`;
}

function encodeOfficialShareUrl(meta, craftStr, battleFormat, cards, lang = "chs") {
  const seg = OFFICIAL_URL_LANG[lang] || "chs";
  const h = encodeOfficialQrHash(meta, craftStr, battleFormat, cards);
  return `https://shadowverse-wb.com/${seg}/deck/detail/?hash=${h}`;
}

function extractOfficialQrHash(raw) {
  const cleaned = String(raw || "").trim();
  if (!cleaned) return null;
  if (cleaned.includes("hash=")) {
    try {
      const u = new URL(cleaned.includes("://") ? cleaned : `https://shadowverse-wb.com/?${cleaned}`);
      for (const qsStr of [u.search, (u.hash || "").replace(/^#/, "")]) {
        if (!qsStr) continue;
        const p = new URLSearchParams(qsStr);
        const hv = (p.get("hash") || "").trim();
        if (/^[1-9]\.[1-7](?:\.[0-9A-Za-z\-_]{4}){1,40}$/.test(hv)) return hv;
      }
    } catch {}
  }
  const m = OFFICIAL_QR_HASH_RE.exec(cleaned);
  return m ? m[1] : null;
}

function decodeOfficialQrHash(meta, raw) {
  const h = extractOfficialQrHash(raw);
  if (!h) throw new Error("无法识别官方卡组分享链接或二维码 hash");
  const segs = h.split(".");
  if (segs.length < 3) throw new Error("官方卡组 hash 缺少卡牌段");
  const fmtId = Number(segs[0]);
  const clsId = Number(segs[1]);
  const craftStr = (meta.craft_names_by_id || [])[clsId];
  if (!craftStr || !(meta.playable_crafts || []).includes(craftStr)) {
    throw new Error(`官方卡组包含无效职业编号：${clsId}`);
  }
  let battleFormat = INT_TO_FORMAT[fmtId] || (fmtId === 1 ? "rotation" : "unlimited");

  const cards = [];
  for (let i = 2; i < segs.length; i++) {
    const tok = segs[i];
    if (tok.length !== 4) throw new Error(`官方卡组卡牌编码长度异常：${tok}`);
    let val = 0;
    for (let j = 0; j < 4; j++) {
      const d = OFFICIAL_QR_CHAR_MAP[tok[j]];
      if (d === undefined) throw new Error(`官方卡组卡牌编码含非法字符：${tok}`);
      val = val * 64 + d;
    }
    cards.push(val);
  }

  for (const bid of cards) {
    const rec = meta.cards[String(bid)];
    if (!rec) throw new Error(`官方二维码含未知新弹卡牌 ID：${bid}（rule_not_covered:${bid}）`);
    if (rec.sc === false) {
      const nm = getCardName(meta, bid, "chs");
      throw new Error(`引擎尚未精确覆盖卡牌『${nm}』(${bid})（rule_not_exact:${bid}）`);
    }
  }

  const norm = normalizeCardList(meta, cards);
  let errs = validateDeck(meta, craftStr, battleFormat, norm, false);
  if (errs.length && battleFormat === "rotation") {
    const errsUnlim = validateDeck(meta, craftStr, "unlimited", norm, false);
    if (!errsUnlim.length) {
      battleFormat = "unlimited";
      errs = [];
    }
  }
  if (errs.length) throw new Error(errs.slice(0, 3).join("；"));
  return {
    source: "official_qr",
    craft: craftStr,
    format: battleFormat,
    cards: norm,
    trainable: norm.length === 40,
    official_hash: h,
  };
}

async function encodeDeckCode(meta, craftStr, battleFormat, cards) {
  const counts = new Map();
  for (const x of cards) {
    const bid = Number(x);
    counts.set(bid, (counts.get(bid) || 0) + 1);
  }
  const ordered = [...counts.entries()].sort((a, b) => a[0] - b[0]);
  const craftId = (meta.craft_names_by_id || []).indexOf(craftStr);
  const payloadObj = {
    v: 1,
    c: craftId,
    f: FORMAT_TO_INT[battleFormat] || 2,
    d: ordered,
  };
  const raw = ENC.encode(JSON.stringify(payloadObj));
  const cs = new CompressionStream("deflate");
  const writer = cs.writable.getWriter();
  writer.write(raw);
  writer.close();
  const compBuf = new Uint8Array(await new Response(cs.readable).arrayBuffer());
  let bin = "";
  for (let i = 0; i < compBuf.length; i++) bin += String.fromCharCode(compBuf[i]);
  const b64 = btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  return `BYD1-${b64}`;
}

async function decodePortableDeckCode(meta, code) {
  const cleaned = String(code || "").trim();
  if (!cleaned.toUpperCase().startsWith("BYD1-")) {
    throw new Error("牌组代码格式无效（需为 4 位本地代码或 BYD1-... 便携代码）");
  }
  let b64 = cleaned.slice(5).trim().replace(/-/g, "+").replace(/_/g, "/");
  while (b64.length % 4) b64 += "=";
  let obj;
  try {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const ds = new DecompressionStream("deflate");
    const writer = ds.writable.getWriter();
    writer.write(bytes);
    writer.close();
    const text = await new Response(ds.readable).text();
    obj = JSON.parse(text);
  } catch (err) {
    throw new Error(`无法解析牌组代码：${err.message || err}`);
  }
  if (!obj || obj.v !== 1) throw new Error("不支持的牌组代码版本");
  const craftStr = (meta.craft_names_by_id || [])[Number(obj.c)];
  if (!craftStr || !(meta.playable_crafts || []).includes(craftStr)) {
    throw new Error("牌组代码包含无效职业");
  }
  const battleFormat = INT_TO_FORMAT[Number(obj.f || 2)] || "unlimited";
  const cards = [];
  for (const item of obj.d || []) {
    if (!Array.isArray(item) || item.length !== 2) throw new Error("牌组代码卡牌项损坏");
    const [bid, qty] = [Number(item[0]), Number(item[1])];
    if (qty <= 0 || qty > 3) throw new Error(`卡牌 ${bid} 张数异常：${qty}`);
    if (!meta.cards[String(bid)]) throw new Error(`牌组代码包含未知卡牌：${bid}`);
    for (let i = 0; i < qty; i++) cards.push(bid);
  }
  const norm = normalizeCardList(meta, cards);
  const errs = validateDeck(meta, craftStr, battleFormat, norm, false);
  if (errs.length) throw new Error(errs.slice(0, 3).join("；"));
  return { craft: craftStr, format: battleFormat, cards: norm };
}

async function enrichDeckRecord(meta, rec, isPreset, lang = "chs") {
  const craft = String(rec.craft || "PORTAL").toUpperCase();
  const cards = normalizeCardList(meta, rec.cards || []);
  const fmt = rec.format || "unlimited";
  let cover = rec.cover_card_id != null ? Number(rec.cover_card_id) : null;
  if (cover == null || !cards.includes(cover)) {
    cover = pickDefaultCover(meta, cards);
  }
  const counts = {};
  const typeCounts = { FOLLOWER: 0, SPELL: 0, AMULET: 0 };
  const costCurve = [0, 0, 0, 0, 0, 0, 0, 0];
  for (const bid of cards) {
    counts[String(bid)] = (counts[String(bid)] || 0) + 1;
    const cm = meta.cards[String(bid)];
    if (!cm) continue;
    if (cm.ct === "FOLLOWER") typeCounts.FOLLOWER += 1;
    else if (cm.ct === "SPELL") typeCounts.SPELL += 1;
    else typeCounts.AMULET += 1;
    const bkt = cm.c <= 1 ? 0 : cm.c >= 8 ? 7 : cm.c - 1;
    costCurve[bkt] += 1;
  }
  const errs40 = validateDeck(meta, craft, fmt, cards, true);
  const craftMap = (meta.craft_labels && (meta.craft_labels[lang] || meta.craft_labels.chs)) || {};
  const fmtMap = (meta.format_labels && (meta.format_labels[lang] || meta.format_labels.chs)) || {};
  const name = isPreset && rec.names ? (rec.names[lang] || rec.names.chs || rec.name) : rec.name;
  const craftId = (meta.craft_names_by_id || []).indexOf(craft);
  const deckCode = await encodeDeckCode(meta, craft, fmt, cards);
  return {
    id: rec.id,
    name,
    craft,
    craft_id: craftId,
    craft_cn: craftMap[craft] || craft,
    format: fmt,
    format_cn: fmtMap[fmt] || fmt,
    cards,
    counts,
    count: cards.length,
    cover_card_id: cover,
    is_draft: cards.length !== 40,
    battle_ready: errs40.length === 0,
    validation_errors: errs40,
    is_preset: Boolean(isPreset),
    short_code: rec.short_code || (await makeShortCode(`${isPreset ? "preset" : "usr"}:${rec.id}`)),
    deck_code: deckCode,
    official_hash: cards.length ? encodeOfficialQrHash(meta, craft, fmt, cards) : "",
    official_url: cards.length ? encodeOfficialShareUrl(meta, craft, fmt, cards, lang) : "",
    cost_curve: costCurve,
    type_counts: typeCounts,
    created_at: rec.created_at || 0,
    updated_at: rec.updated_at || 0,
  };
}

async function listAllDecks(env, meta, lang = "chs") {
  const { results } = await env.DB.prepare(
    "SELECT id, name, craft, format, cards_json, cover_card_id, short_code, created_at, updated_at FROM saved_decks ORDER BY updated_at DESC"
  ).all();
  const userDecks = [];
  for (const row of results || []) {
    userDecks.push(
      await enrichDeckRecord(
        meta,
        {
          id: row.id,
          name: row.name,
          craft: row.craft,
          format: row.format,
          cards: JSON.parse(row.cards_json),
          cover_card_id: row.cover_card_id,
          short_code: row.short_code,
          created_at: row.created_at,
          updated_at: row.updated_at,
        },
        false,
        lang
      )
    );
  }
  const presets = [];
  for (const p of meta.presets || []) {
    presets.push(await enrichDeckRecord(meta, p, true, lang));
  }
  return [...userDecks, ...presets];
}

async function getDeckById(env, meta, deckId, lang = "chs") {
  const preset = (meta.presets || []).find((p) => p.id === deckId);
  if (preset) return enrichDeckRecord(meta, preset, true, lang);
  const row = await env.DB.prepare(
    "SELECT id, name, craft, format, cards_json, cover_card_id, short_code, created_at, updated_at FROM saved_decks WHERE id = ?"
  )
    .bind(deckId)
    .first();
  if (!row) return null;
  return enrichDeckRecord(
    meta,
    {
      id: row.id,
      name: row.name,
      craft: row.craft,
      format: row.format,
      cards: JSON.parse(row.cards_json),
      cover_card_id: row.cover_card_id,
      short_code: row.short_code,
      created_at: row.created_at,
      updated_at: row.updated_at,
    },
    false,
    lang
  );
}

function resolveInlineDeck(meta, inline) {
  const rawName = String(inline.name || "自建牌组").trim().slice(0, 24) || "自建牌组";
  const craft = String(inline.craft || "PORTAL").toUpperCase();
  const fmt = String(inline.format || "unlimited");
  const cards = normalizeCardList(meta, inline.cards || []);
  const errs = validateDeck(meta, craft, fmt, cards, true);
  if (errs.length) {
    throw new Error(`『${rawName}』不可对战：${errs.slice(0, 2).join("；")}`);
  }
  return {
    id: String(inline.id || `inline_${randomHex(4)}`),
    name: rawName,
    craft,
    format: fmt,
    cards,
    is_preset: false,
    battle_ready: true,
  };
}

async function resolveBattleDeck(env, meta, deckId, fallbackId, inline = null, lang = "chs") {
  if (inline && Array.isArray(inline.cards) && inline.cards.length > 0) {
    return resolveInlineDeck(meta, inline);
  }
  let d = deckId ? await getDeckById(env, meta, deckId, lang) : null;
  if (!d) d = await getDeckById(env, meta, fallbackId, lang);
  if (!d) throw new Error(`未找到卡组：${deckId}`);
  if (!d.battle_ready) {
    const errs = d.validation_errors?.length ? d.validation_errors : [`牌组『${d.name}』未满 40 张，无法用于对战`];
    throw new Error(`『${d.name}』不可对战：${errs.slice(0, 2).join("；")}`);
  }
  return d;
}

// ---------------------------------------------------------------------------
// State Formatting & Localization (Mirrors byd_sim/swb_adapter.py + server.py)
// ---------------------------------------------------------------------------
function buildCrestItem(meta, cr, craftStr, lang) {
  const srcBid = Number(cr.base_id);
  const srcRec = meta.cards[String(srcBid)];
  let crestBid = srcBid;
  let desc = srcRec ? getCardSkill(meta, srcBid, lang) : "";
  let name = String(cr.emblem_id || srcBid);
  if (srcRec) {
    for (const se of srcRec.se || []) {
      if (se.t === 1) {
        crestBid = Number(se.id);
        break;
      }
    }
    const crestRec = meta.cards[String(crestBid)];
    if (crestRec) {
      name = getCardName(meta, crestBid, lang);
      const csk = getCardSkill(meta, crestBid, lang);
      if (csk) desc = csk;
    } else {
      name = `纹章：${getCardName(meta, srcBid, lang)}`;
    }
  }
  return {
    instance_id: Number(cr.instance_id),
    base_id: crestBid,
    art_base_id: srcBid,
    name,
    countdown: cr.countdown ?? null,
    description: desc,
    craft: craftStr,
  };
}

function buildFaithItem(meta, ft, craftStr, lang) {
  const srcBid = Number(ft.base_id);
  const srcRec = meta.cards[String(srcBid)];
  let faithBid = srcBid;
  let desc = srcRec ? getCardSkill(meta, srcBid, lang) : "";
  let name = String(ft.faith_id || srcBid);
  if (srcRec) {
    for (const se of srcRec.se || []) {
      if (se.t === 4) {
        faithBid = Number(se.id);
        break;
      }
    }
    const faithRec = meta.cards[String(faithBid)];
    if (faithRec) {
      name = getCardName(meta, faithBid, lang);
      const fsk = getCardSkill(meta, faithBid, lang);
      if (fsk) desc = fsk;
    } else {
      name = `信仰：${getCardName(meta, srcBid, lang)}`;
    }
  }
  return {
    instance_id: Number(ft.instance_id),
    base_id: faithBid,
    art_base_id: srcBid,
    name,
    faith_value: Number(ft.faith_value || 0),
    description: desc,
    craft: craftStr,
  };
}

function convertHandCard(meta, hc, pid, slotModes, fallbackCraft, lang) {
  const bid = Number(hc.base_id);
  const rec = meta.cards[String(bid)];
  const craft = rec ? rec.cr : fallbackCraft;
  const ctype = rec ? rec.ct : "FOLLOWER";
  const tribes = rec ? rec.tr : [];
  const tribeNames = getTribeNames(meta, tribes, lang);
  const { keys, labels: keysCn } = mapKeywords(meta, hc.keywords_cn, {}, lang);
  const allModes = hc.all_modes || [];
  const enhCosts = allModes.filter((m) => m[1] === "enhance").map((m) => Number(m[2]));
  const enhanceCost = enhCosts.length ? Math.min(...enhCosts) : null;
  const selEnh = hc.selected_enhance;
  const enhanceActive = selEnh != null;

  let altPlayMode = null;
  let effectiveCost = Number(hc.cost);
  let yellowActive = Boolean(enhanceActive);
  if (enhanceActive) {
    effectiveCost = Number(selEnh[1]);
  } else if (slotModes.length === 1) {
    const [, mtype, mcost] = slotModes[0];
    if (mtype === "accelerate") {
      altPlayMode = "ACCELERATE";
      effectiveCost = Number(mcost);
      yellowActive = true;
    } else if (mtype === "crystallize") {
      altPlayMode = "CRYSTALLIZE";
      effectiveCost = Number(mcost);
      yellowActive = true;
    }
  }

  const modeLbls = [];
  const mt = MODE_TYPE_LABELS[lang] || MODE_TYPE_LABELS.chs;
  if (slotModes.length > 1) {
    for (const [mid, mtype, mcost] of slotModes) {
      if (mid === "normal") {
        modeLbls.push(`${mt.normal} (${Number(hc.cost)}${mt.costUnit})`);
      } else {
        modeLbls.push(`${mt[mtype] || mid} (${Number(mcost)}${mt.costUnit})`);
      }
    }
  }

  return {
    instance_id: Number(hc.instance_id),
    base_id: bid,
    owner: pid,
    name: getCardName(meta, bid, lang),
    card_type: ctype,
    craft,
    cost: Number(hc.cost),
    base_cost: Number(hc.base_cost),
    effective_cost: effectiveCost,
    atk: Number(hc.atk || 0),
    life: Number(hc.life || 0),
    max_life: Number(hc.life || 0),
    tribes,
    tribe_names: tribeNames,
    keywords: keys,
    keywords_cn: keysCn,
    countdown: rec ? rec.ch : 0,
    stack_count: 0,
    evolved: false,
    super_evolved: false,
    fused_this_turn: Boolean(hc.fused_this_turn),
    fused_ids: hc.fused_material_ids || [],
    spellboost_count: Number(hc.spellboost || 0),
    sba_gauge: Number(hc.sba_gauge || 0),
    enhance_cost: enhanceCost,
    enhance_active: enhanceActive,
    alt_play_mode: altPlayMode,
    yellow_active: yellowActive,
    modes: modeLbls,
    play_target: "none",
    evolve_target: "none",
    super_evolve_target: "none",
    scripted: true,
    skill_text: getCardSkill(meta, bid, lang),
    image_url: (rec && rec.iu) || "",
  };
}

function convertBoardCard(meta, bc, pid, fallbackCraft, lang) {
  const bid = Number(bc.base_id);
  const rec = meta.cards[String(bid)];
  const craft = rec ? rec.cr : fallbackCraft;
  const tribes = rec ? rec.tr : [];
  const tribeNames = getTribeNames(meta, tribes, lang);
  const es = Number(bc.earth_sigil_count || 0);
  const clue = Number(bc.clue_count || 0);
  const { keys, labels: keysCn } = mapKeywords(
    meta,
    bc.keywords_cn,
    {
      lureOnly: Boolean(bc.lure_only),
      earthSigil: es > 0,
      evidence: clue > 0,
      barrierActive: Boolean(bc.barrier),
      ambushActive: Boolean(bc.ambush),
    },
    lang
  );
  const ctype = String(bc.card_type || (rec ? rec.ct : "FOLLOWER"));
  return {
    instance_id: Number(bc.instance_id),
    base_id: bid,
    owner: pid,
    name: getCardName(meta, bid, lang),
    card_type: ctype,
    craft,
    cost: Number(bc.cost ?? (rec ? rec.c : 0)),
    base_cost: Number(bc.cost ?? (rec ? rec.c : 0)),
    atk: Number(bc.atk || 0),
    life: Number(bc.life || 0),
    max_life: Number(bc.max_life || 0),
    tribes,
    tribe_names: tribeNames,
    keywords: keys,
    keywords_cn: keysCn,
    countdown: Number(bc.countdown || 0),
    stack_count: es > 0 ? es : clue,
    evolved: Boolean(bc.evolved),
    super_evolved: Boolean(bc.super_evolved),
    can_attack_leader: Boolean(bc.can_attack_leader),
    evolve_target: "none",
    super_evolve_target: "none",
    engage_cost: Number(bc.engage_cost || 0),
    engage_target: "none",
    has_engage: Boolean(bc.has_engage),
    scripted: true,
    skill_text: getCardSkill(meta, bid, lang),
    image_url: (rec && rec.iu) || "",
  };
}

function formatDeckSeatName(meta, pid, deckId, fallbackName, lang) {
  const prefix = (SEAT_PREFIXES[lang] || SEAT_PREFIXES.chs)[pid === 0 ? 0 : 1];
  const preset = (meta.presets || []).find((p) => p.id === deckId);
  const baseName = preset ? (preset.names[lang] || preset.names.chs || preset.name) : (fallbackName || deckId);
  return `${prefix}${baseName}`;
}

function buildStatePayload(meta, roomDoc, raw, legalCmds, viewerSeat, lang) {
  const normLang = normalizeLang(lang);
  const forfeitedWinner = roomDoc.forfeited_winner ?? null;
  let phaseStr = String(raw.phase);
  if (forfeitedWinner != null) phaseStr = "GAME_OVER";

  const playModesBySlot = new Map();
  const handLookup = new Map();
  for (const p of raw.players) {
    const pid = Number(p.player_id);
    p.hand.forEach((hc, hi) => handLookup.set(`${pid}:${hi}`, hc));
  }
  for (const cmd of forfeitedWinner != null ? [] : legalCmds) {
    if (cmd.cmd !== "PlayCard") continue;
    const pid = Number(cmd.player_index);
    const hi = Number(cmd.hand_index);
    const mid = String(cmd.mode_id);
    const hc = handLookup.get(`${pid}:${hi}`);
    let mtype = "normal";
    let mcost = hc ? Number(hc.cost) : 0;
    if (mid !== "normal" && hc) {
      for (const m of hc.all_modes || []) {
        if (m[0] === mid) {
          mtype = String(m[1]);
          mcost = Number(m[2]);
          break;
        }
      }
    }
    const key = `${pid}:${hi}`;
    if (!playModesBySlot.has(key)) playModesBySlot.set(key, []);
    playModesBySlot.get(key).push([mid, mtype, mcost]);
  }

  const legalActions = [];
  if (forfeitedWinner == null) {
    if (phaseStr === "MULLIGAN") {
      legalActions.push({ action_type: "MULLIGAN", player: Number(raw.decision_player), indices: [] });
    } else if (phaseStr === "AWAITING_CHOICE" && raw.pending_choice) {
      const pc = raw.pending_choice;
      const dp = Number(pc.player_index ?? raw.decision_player);
      for (const opt of pc.options || []) {
        legalActions.push({ action_type: "CHOOSE", player: dp, option_id: String(opt.option_id) });
      }
    } else if (phaseStr === "MAIN") {
      for (const cmd of legalCmds) {
        const pid = Number(cmd.player_index);
        if (cmd.cmd === "PlayCard") {
          const hi = Number(cmd.hand_index);
          const mid = String(cmd.mode_id);
          const slotModes = playModesBySlot.get(`${pid}:${hi}`) || [];
          const modeIdx = slotModes.findIndex((m) => m[0] === mid);
          legalActions.push({
            action_type: "PLAY_CARD",
            player: pid,
            hand_index: hi,
            target_id: null,
            target_id_2: null,
            hand_target_index: null,
            mode_index: slotModes.length > 1 && modeIdx >= 0 ? modeIdx : null,
            mode_id: mid,
          });
        } else if (cmd.cmd === "Attack") {
          legalActions.push({
            action_type: "ATTACK",
            player: pid,
            source_id: Number(cmd.attacker_id),
            target_id: cmd.target_id == null ? -1 : Number(cmd.target_id),
          });
        } else if (cmd.cmd === "Evolve") {
          legalActions.push({
            action_type: "EVOLVE",
            player: pid,
            source_id: Number(cmd.unit_id),
            target_id: null,
            target_id_2: null,
            hand_target_index: null,
          });
        } else if (cmd.cmd === "SuperEvolve") {
          legalActions.push({
            action_type: "SUPER_EVOLVE",
            player: pid,
            source_id: Number(cmd.unit_id),
            target_id: null,
            target_id_2: null,
            hand_target_index: null,
          });
        } else if (cmd.cmd === "ActivateAmulet") {
          legalActions.push({
            action_type: "ENGAGE",
            player: pid,
            source_id: Number(cmd.amulet_id),
            target_id: null,
            target_id_2: null,
            hand_target_index: null,
          });
        } else if (cmd.cmd === "UseExtraPP") {
          legalActions.push({ action_type: "USE_BONUS_PP", player: pid });
        } else if (cmd.cmd === "EndTurn") {
          legalActions.push({ action_type: "END_TURN", player: pid });
        }
      }
    }
  }

  let fusibleOptions = [];
  const activePid = Number(raw.turn_player);
  const playersOut = [];
  const mullDone = raw.mulligan_completed || [false, false];

  for (const p of raw.players) {
    const pid = Number(p.player_id);
    const craftStr = (meta.craft_names_by_id || [])[Number(p.class_id)] || "PORTAL";
    const handOut = p.hand.map((hc, hi) => {
      const slotModes = playModesBySlot.get(`${pid}:${hi}`) || [];
      if (phaseStr === "MAIN" && pid === activePid && hc.can_fuse && hc.fuse_candidates?.length) {
        const bid = Number(hc.base_id);
        const maxM = hc.fuse_max_materials;
        fusibleOptions.push({
          host_index: hi,
          host_instance_id: Number(hc.instance_id),
          host_base_id: bid,
          host_name: getCardName(meta, bid, normLang),
          valid_material_indices: hc.fuse_candidates.map((x) => Number(x)),
          multi_select: maxM == null || Number(maxM) > 1,
        });
      }
      return convertHandCard(meta, hc, pid, slotModes, craftStr, normLang);
    });

    const boardOut = p.board.map((bc) => convertBoardCard(meta, bc, pid, craftStr, normLang));
    const crestsOut = p.emblems?.length
      ? p.emblems
      : (p.crests || []).map((cr) => buildCrestItem(meta, cr, craftStr, normLang));
    const faithsOut = (p.faiths || []).map((ft) => buildFaithItem(meta, ft, craftStr, normLang));
    const deckId = pid === 0 ? roomDoc.deck0_id : roomDoc.deck1_id;
    const rawDeckName = pid === 0 ? roomDoc.deck0_name : roomDoc.deck1_name;

    const playedIds = Array.isArray(p.played_card_ids) ? p.played_card_ids : [];
    const enteredIds = Array.isArray(p.entered_follower_ids) ? p.entered_follower_ids : [];
    const graveIds = Array.isArray(p.graveyard_ids) ? p.graveyard_ids : [];
    const matchStats = {
      evolve_count: Number(p.evolve_count),
      played_count: playedIds.length,
      entered_follower_count: enteredIds.length,
      graveyard_count: graveIds.length,
      follower_attacks_this_turn: Number(p.follower_attacks_this_turn || 0),
      followers_destroyed_this_turn: Number(p.followers_destroyed_this_turn || 0),
      played_cards: aggregateCardIds(meta, playedIds, normLang),
      entered_followers: aggregateCardIds(meta, enteredIds, normLang),
      graveyard: aggregateCardIds(meta, graveIds, normLang),
    };

    playersOut.push({
      player_id: pid,
      name: formatDeckSeatName(meta, pid, deckId, rawDeckName, normLang),
      craft: craftStr,
      life: Number(p.health),
      max_life: Number(p.max_health),
      pp: Number(p.pp),
      max_pp: Number(p.max_pp),
      ep: Number(p.ep),
      sep: Number(p.sep),
      turn_count: Number(p.turn_count),
      evolved_this_turn: Boolean(p.evolved_this_turn),
      super_evolved_this_turn: Boolean(p.super_evolved_this_turn),
      evolve_unlocked: Boolean(p.evolve_unlocked),
      super_evolve_unlocked: Boolean(p.super_evolve_unlocked),
      can_evolve_now: Boolean(p.can_evolve_now),
      can_super_evolve_now: Boolean(p.can_super_evolve_now),
      can_use_bonus_pp: Boolean(p.can_use_bonus_pp),
      can_cancel_bonus_pp: Boolean(p.can_cancel_bonus_pp),
      extra_pp_available: Boolean(p.extra_pp_available),
      bonus_pp_pending: Boolean(p.bonus_pp_pending),
      bonus_pp_early_available: Boolean(p.bonus_pp_early_available),
      bonus_pp_late_available: Boolean(p.bonus_pp_late_available),
      leader_barrier: Boolean(p.leader_barrier),
      has_victory_card: String(p.empty_deck_outcome) === "victory",
      combo_count: Number(p.combo_count),
      rally_count: Number(p.rally_count),
      evolve_count: Number(p.evolve_count),
      is_overflow: Boolean(p.is_overflow),
      earth_sigils: Number(p.earth_sigils),
      evidence_count: Number(p.evidence_count),
      mulligan_done: Boolean(mullDone[pid]),
      deck_count: Number(p.deck_count),
      cemetery_count: Number(p.cemetery_count),
      hand: handOut,
      board: boardOut,
      crests: crestsOut,
      faiths: faithsOut,
      match_stats: matchStats,
      cosmetics: (roomDoc.cosmetics && roomDoc.cosmetics[String(pid)]) || {},
    });
  }

  let pendingChoice = null;
  if (raw.pending_choice && typeof raw.pending_choice === "object") {
    pendingChoice = {
      ...raw.pending_choice,
      options: (raw.pending_choice.options || []).map((o) => {
        const o2 = { ...o };
        if (o2.base_id != null) {
          o2.card_name = getCardName(meta, Number(o2.base_id), normLang);
          o2.skill_text = getCardSkill(meta, Number(o2.base_id), normLang);
          if (normLang !== "chs" && o2.entity_id != null) {
            o2.label = o2.card_name;
          }
        }
        return o2;
      }),
    };
  }

  const pvpMode = Boolean(roomDoc.pvp_mode);
  let filteredLegal = legalActions;
  if (pvpMode) {
    for (const p of playersOut) {
      if (viewerSeat == null || p.player_id !== viewerSeat) {
        p.hand = p.hand.map((c, idx) => ({ hidden: true, instance_id: c.instance_id ?? idx }));
      }
    }
    if (viewerSeat === 0 || viewerSeat === 1) {
      filteredLegal = legalActions.filter((a) => Number(a.player) === viewerSeat);
      if (activePid !== viewerSeat) fusibleOptions = [];
    } else {
      filteredLegal = [];
      fusibleOptions = [];
    }
    if (pendingChoice) {
      const pcActor = Number(pendingChoice.player_index ?? -1);
      if (viewerSeat == null || pcActor !== viewerSeat) {
        pendingChoice = { ...pendingChoice, options: [], selected_options: [], masked: true };
      }
    }
  }

  let winner = forfeitedWinner != null ? forfeitedWinner : (raw.winner ?? null);
  let winReason = roomDoc.forfeited_reason || "";
  if (!winReason && phaseStr === "GAME_OVER") {
    winReason = winner === 0 || winner === 1 ? `${playersOut[winner].name} 赢得了对战！` : "双方平局";
  }

  const eventsOut = (roomDoc.events || []).slice(-20).map((ev) => {
    if (ev.base_id != null && normLang !== "chs") {
      return { ...ev, card_name: getCardName(meta, Number(ev.base_id), normLang) };
    }
    return ev;
  });

  return {
    engine_backend: "swb_core",
    phase: phaseStr,
    active_player: activePid,
    decision_player: Number(raw.decision_player),
    mulligan_player: phaseStr === "MULLIGAN" ? Number(raw.decision_player) : 0,
    winner,
    win_reason: winReason,
    step_count: Number(roomDoc.step_count || 0),
    can_undo: !pvpMode && (roomDoc.undo_stack?.length || 0) > 0,
    can_cancel_choice: Boolean(
      roomDoc.choice_rollback &&
        phaseStr === "AWAITING_CHOICE" &&
        (!pvpMode || viewerSeat === roomDoc.choice_rollback.actor)
    ),
    deck0_id: roomDoc.deck0_id,
    deck1_id: roomDoc.deck1_id,
    room_id: roomDoc.room_id,
    pvp_mode: pvpMode,
    viewer_seat: viewerSeat,
    ai_seat: roomDoc.ai_seat ?? null,
    ai_level: roomDoc.ai_level || "fast",
    players: playersOut,
    legal_actions: filteredLegal,
    fusible_options: fusibleOptions,
    pending_choice: pendingChoice,
    events: eventsOut,
    log: (roomDoc.log || []).slice(-80),
  };
}

// ---------------------------------------------------------------------------
// Durable Object: Per-Room State, Action Dispatch, WASM AI, FUSE & Undo
// ---------------------------------------------------------------------------
function sanitizeCosmetics(raw) {
  const out = {};
  if (!raw || typeof raw !== "object") return out;
  for (const k of ["leader_id", "sleeve_id", "emblem_id"]) {
    const v = String(raw[k] || "").trim();
    if (v && /^[a-zA-Z0-9_-]{1,24}$/.test(v)) out[k] = v;
  }
  return out;
}

export class GameRoomDO extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this._handle = null;
    this._room = null;
    this._initDone = ctx.blockConcurrencyWhile(async () => {
      this.ctx.storage.sql.exec(`
        CREATE TABLE IF NOT EXISTS room_kv (
          k TEXT PRIMARY KEY,
          v TEXT NOT NULL
        );
      `);
      const row = this.ctx.storage.sql
        .exec("SELECT v FROM room_kv WHERE k = 'doc'")
        .toArray();
      if (row.length > 0) {
        this._room = JSON.parse(row[0].v);
      }
    });
  }

  _saveRoomDoc() {
    if (!this._room) return;
    if (this._room.events.length > 240) {
      const cut = this._room.events.length - 120;
      this._room.events = this._room.events.slice(cut);
      for (const cp of this._room.undo_stack) {
        cp.evLen = Math.max(0, cp.evLen - cut);
      }
    }
    if (this._room.log.length > 320) {
      const cut = this._room.log.length - 160;
      this._room.log = this._room.log.slice(cut);
      for (const cp of this._room.undo_stack) {
        cp.logLen = Math.max(0, cp.logLen - cut);
      }
    }
    this.ctx.storage.sql.exec(
      "INSERT OR REPLACE INTO room_kv (k, v) VALUES ('doc', ?)",
      JSON.stringify(this._room)
    );
  }

  async _ensureInitialized(roomId) {
    await this._initDone;
    const meta = await loadCardMeta(this.env);
    if (!this._room) {
      await this._resetRoom(meta, {
        room_id: roomId,
        deck0_id: "portal_puppet_artifact",
        deck1_id: "sword_midrange",
        pvp_mode: false,
        pvp_tokens: {},
        ai_seat: null,
        ai_level: "fast",
      });
    }
    if (!this._handle) {
      this._handle = WasmMatchHandle.create({
        deck0: this._room.deck0,
        class0: this._room.craft0_id,
        deck1: this._room.deck1,
        class1: this._room.craft1_id,
        seed: this._room.seed,
        starting_player: 0,
        commands: this._room.command_log,
      });
    }
    return meta;
  }

  async _resetRoom(meta, opts) {
    const d0 = opts.deck0_obj || (await resolveBattleDeck(this.env, meta, opts.deck0_id, "portal_puppet_artifact", opts.deck0_inline, "chs"));
    const d1 = opts.deck1_obj || (await resolveBattleDeck(this.env, meta, opts.deck1_id, "sword_midrange", opts.deck1_inline, "chs"));
    const c0id = (meta.craft_names_by_id || []).indexOf(d0.craft);
    const c1id = (meta.craft_names_by_id || []).indexOf(d1.craft);
    const seed = opts.seed != null ? Number(opts.seed) : ((Math.floor(Math.random() * 0x7fffffff) + 1) >>> 0);

    if (this._handle) {
      this._handle.free();
      this._handle = null;
    }
    this._handle = WasmMatchHandle.create({
      deck0: d0.cards,
      class0: c0id,
      deck1: d1.cards,
      class1: c1id,
      seed,
      starting_player: 0,
      commands: [],
    });

    const prevPvp = this._room?.pvp_mode || false;
    const prevTokens = this._room?.pvp_tokens || {};
    const prevAiSeat = this._room?.ai_seat ?? null;
    const prevAiLevel = this._room?.ai_level || "fast";

    const pvpMode = opts.pvp_mode !== undefined ? Boolean(opts.pvp_mode) : prevPvp;
    const pvpTokens = opts.pvp_tokens !== undefined ? opts.pvp_tokens : prevTokens;
    let aiSeat = opts.ai_seat === undefined ? prevAiSeat : opts.ai_seat;
    if (pvpMode || (aiSeat !== 0 && aiSeat !== 1)) aiSeat = null;
    const prevCos = this._room?.cosmetics || { 0: {}, 1: {} };
    const cos0 = opts.cosmetics0 !== undefined ? sanitizeCosmetics(opts.cosmetics0) : (prevCos["0"] || prevCos[0] || {});
    const cos1 = opts.cosmetics1 !== undefined ? sanitizeCosmetics(opts.cosmetics1) : (prevCos["1"] || prevCos[1] || {});

    this._room = {
      room_id: opts.room_id,
      pvp_mode: pvpMode,
      pvp_tokens: pvpTokens,
      ai_seat: aiSeat,
      ai_level: opts.ai_level || prevAiLevel,
      cosmetics: { 0: cos0, 1: cos1 },
      deck0_id: d0.id,
      deck1_id: d1.id,
      deck0_name: (d0.is_preset && meta.presets.find((x) => x.id === d0.id)?.names?.chs) || d0.name,
      deck1_name: (d1.is_preset && meta.presets.find((x) => x.id === d1.id)?.names?.chs) || d1.name,
      deck0: d0.cards,
      deck1: d1.cards,
      craft0_id: c0id,
      craft1_id: c1id,
      seed,
      command_log: [],
      undo_stack: [],
      choice_rollback: null,
      pending_attack: null,
      events: [],
      next_event_id: 1,
      log: [
        {
          kind: "START",
          text: `对局开始：P1 先手 · ${d0.name} vs P2 后手 · ${d1.name}`,
        },
      ],
      step_count: 0,
      forfeited_winner: null,
      forfeited_reason: "",
    };
    this._saveRoomDoc();
  }

  _seatForToken(tok) {
    if (!this._room?.pvp_mode || !tok) return null;
    for (const [seatKey, expected] of Object.entries(this._room.pvp_tokens || {})) {
      if (expected && expected === tok) return Number(seatKey);
    }
    return null;
  }

  _emitEvent(ev) {
    this._room.events.push({ id: this._room.next_event_id++, ...ev });
  }

  _appendLog(kind, text) {
    this._room.log.push({ kind, text });
  }

  _seatLabel(pid) {
    return pid === 0 ? `P1 先手 · ${this._room.deck0_name}` : `P2 后手 · ${this._room.deck1_name}`;
  }

  _pushUndoCheckpoint(decisionPlayer) {
    if (this._room.pvp_mode) return;
    this._room.undo_stack.push({
      dp: decisionPlayer,
      cmdLen: this._room.command_log.length,
      stepCount: this._room.step_count,
      evLen: this._room.events.length,
      logLen: this._room.log.length,
    });
    if (this._room.undo_stack.length > 90) {
      this._room.undo_stack.shift();
    }
  }

  _emitResolvedAttack(meta, pid, aid, tid, uBefore, tBefore, oppLifeBefore, oppBarrierBefore, rawAfter) {
    const pAfter = rawAfter.players[pid];
    const oppAfter = rawAfter.players[1 - pid];
    const uAfter = pAfter.board.find((u) => Number(u.instance_id) === aid) || null;
    const tAfter = tid !== -1 ? (oppAfter.board.find((u) => Number(u.instance_id) === tid) || null) : null;

    const srcBid = uBefore ? Number(uBefore.base_id) : (uAfter ? Number(uAfter.base_id) : 0);
    const srcName = srcBid ? getCardName(meta, srcBid, "chs") : "随从";
    const tgtBid = tBefore ? Number(tBefore.base_id) : (tAfter ? Number(tAfter.base_id) : null);

    let barrierBroken = false;
    if (tid === -1) {
      barrierBroken = Boolean(oppBarrierBefore && !oppAfter.leader_barrier);
    } else {
      barrierBroken = Boolean(
        tBefore &&
        tBefore.barrier &&
        tAfter &&
        !tAfter.barrier &&
        Number(tAfter.life || 0) === Number(tBefore.life || 0)
      );
    }

    this._emitEvent({
      type: "ATTACK",
      player: pid,
      source_id: aid,
      target_id: tid,
      source_base_id: srcBid,
      source_name: srcName,
      source_atk: uBefore ? Number(uBefore.atk || 0) : 0,
      source_life_before: uBefore ? Number(uBefore.life || 0) : 0,
      source_life_after: uAfter ? Number(uAfter.life || 0) : 0,
      source_evolved: Boolean(uBefore && uBefore.evolved),
      source_super_evolved: Boolean(uBefore && uBefore.super_evolved),
      source_destroyed: Boolean(uBefore && !uAfter),
      target_base_id: tgtBid,
      target_atk: tBefore ? Number(tBefore.atk || 0) : 0,
      target_life_before: tBefore ? Number(tBefore.life || 0) : oppLifeBefore,
      target_life_after: tAfter ? Number(tAfter.life || 0) : (tid !== -1 ? 0 : Number(oppAfter.health || 0)),
      target_destroyed: Boolean(tid !== -1 && tBefore && !tAfter),
      target_barrier_broken: barrierBroken,
      leader_damage: Math.max(0, oppLifeBefore - Number(oppAfter.health || 0)),
    });
  }

  _executeCommand(meta, cmd) {
    const rawBefore = this._handle.exportState();
    const kind = String(cmd.cmd);
    const pid = Number(cmd.player_index);
    const wasMain = rawBefore.phase === "MAIN";
    const preDecks = [Number(rawBefore.players[0].deck_count), Number(rawBefore.players[1].deck_count)];
    const preSnap = {
      actor: pid,
      cmdLen: this._room.command_log.length,
      evLen: this._room.events.length,
      logLen: this._room.log.length,
    };
    const pBefore = rawBefore.players[pid];
    const beforeBoardIds = new Set(pBefore.board.map((u) => Number(u.instance_id)));
    let playedCardMeta = null;
    if (kind === "PlayCard") {
      const hi = Number(cmd.hand_index);
      if (hi >= 0 && hi < pBefore.hand.length) playedCardMeta = pBefore.hand[hi];
    }

    this._handle.applyCommand(cmd);
    this._room.command_log.push(cmd);
    this._room.step_count += 1;

    const rawAfter = this._handle.exportState();
    const postDecks = [Number(rawAfter.players[0].deck_count), Number(rawAfter.players[1].deck_count)];
    if (
      wasMain &&
      rawAfter.phase === "AWAITING_CHOICE" &&
      preDecks[0] === postDecks[0] &&
      preDecks[1] === postDecks[1] &&
      ["Evolve", "SuperEvolve", "PlayCard", "ActivateAmulet", "BeginFusion"].includes(kind)
    ) {
      this._room.choice_rollback = preSnap;
    } else if (rawAfter.phase !== "AWAITING_CHOICE" || preDecks[0] !== postDecks[0] || preDecks[1] !== postDecks[1]) {
      this._room.choice_rollback = null;
    }
    const pAfter = rawAfter.players[pid];

    if (kind === "Choose") {
      const pc = rawBefore.pending_choice || {};
      const oid = String(cmd.option_id);
      if (rawBefore.phase === "MULLIGAN" && oid.startsWith("mulligan:")) {
        let mask = Number(oid.split(":")[1] || 0);
        let cnt = 0;
        while (mask > 0) {
          cnt += mask & 1;
          mask >>>= 1;
        }
        this._appendLog("MULLIGAN", `${this._seatLabel(pid)} 更换了 ${cnt} 张起手牌`);
      } else {
        const hit = (pc.options || []).find((o) => o.option_id === oid);
        const lbl = hit?.label || oid;
        this._appendLog("CHOICE", `${this._seatLabel(pid)} 选择：${lbl}`);
        if (hit && String(pc.choice_kind || "").toLowerCase() !== "fusion") {
          const eid = hit.entity_id;
          const lpi = hit.leader_player_index;
          const boardIdsBefore = new Set();
          for (const pl of rawBefore.players || []) {
            for (const u of pl.board || []) boardIdsBefore.add(Number(u.instance_id));
          }
          const isBoardTgt = eid != null && boardIdsBefore.has(Number(eid));
          const isLeaderTgt = lpi === 0 || lpi === 1;
          if (isBoardTgt || isLeaderTgt) {
            const contHead = String(pc.continuation_id || "").split(":")[0];
            const srcBid = /^\d+$/.test(contHead) ? Number(contHead) : 0;
            const matches = srcBid > 0 ? pBefore.board.filter((u) => Number(u.base_id) === srcBid) : [];
            const srcU = matches.length ? matches[matches.length - 1] : null;
            this._emitEvent({
              type: "EFFECT_TARGET",
              player: pid,
              source_id: srcU ? Number(srcU.instance_id) : null,
              source_base_id: srcBid,
              target_id: isBoardTgt ? Number(eid) : -1,
              target_leader: isLeaderTgt ? Number(lpi) : null,
            });
          }
        }
      }
      if (this._room.pending_attack && String(rawAfter.phase || "") !== "AWAITING_CHOICE") {
        const pa = this._room.pending_attack;
        this._room.pending_attack = null;
        this._emitResolvedAttack(
          meta,
          pa.pid,
          pa.aid,
          pa.tid,
          pa.u_before,
          pa.t_before,
          pa.opp_life_before,
          pa.opp_barrier_before,
          rawAfter
        );
      }
    } else if (kind === "PlayCard" && playedCardMeta) {
      const mid = String(cmd.mode_id || "normal");
      const pmode = modeKind(mid);
      const bid = Number(playedCardMeta.base_id);
      const rec = meta.cards[String(bid)];
      const cname = getCardName(meta, bid, "chs");
      const ctype = pmode === "ACCELERATE" ? "SPELL" : pmode === "CRYSTALLIZE" ? "AMULET" : (rec?.ct || "FOLLOWER");
      const newUnits = pAfter.board.filter((u) => !beforeBoardIds.has(Number(u.instance_id)));
      let enteredIid = null;
      if (newUnits.length) {
        const matchUnit = newUnits.find((u) => Number(u.base_id) === bid);
        enteredIid = Number((matchUnit || newUnits[0]).instance_id);
      }
      this._emitEvent({
        type: "PLAY_CARD",
        player: pid,
        base_id: bid,
        card_name: cname,
        card_type: ctype,
        play_mode: pmode,
        instance_id: enteredIid,
        target_id: null,
      });
      this._appendLog("PLAY", `${this._seatLabel(pid)} 打出了『${cname}』${pmode ? `（${pmode}）` : ""}`);
    } else if (kind === "Attack") {
      const aid = Number(cmd.attacker_id);
      const tid = cmd.target_id == null ? -1 : Number(cmd.target_id);
      const uInfo = pBefore.board.find((u) => Number(u.instance_id) === aid) || null;
      const uName = uInfo ? getCardName(meta, uInfo.base_id, "chs") : "随从";
      const oppBefore = rawBefore.players[1 - pid];
      const tInfo = tid !== -1 ? (oppBefore.board.find((u) => Number(u.instance_id) === tid) || null) : null;
      const oppLifeBefore = Number(oppBefore.health || 0);
      const oppBarrierBefore = Boolean(oppBefore.leader_barrier);
      if (tid === -1) {
        this._appendLog("ATTACK", `${this._seatLabel(pid)} 的『${uName}』攻击敌方主战者`);
      } else {
        const tName = tInfo ? getCardName(meta, tInfo.base_id, "chs") : "随从";
        this._appendLog("ATTACK", `『${uName}』攻击了『${tName}』`);
      }
      if (String(rawAfter.phase || "") === "AWAITING_CHOICE") {
        this._room.pending_attack = {
          pid,
          aid,
          tid,
          u_before: uInfo,
          t_before: tInfo,
          opp_life_before: oppLifeBefore,
          opp_barrier_before: oppBarrierBefore,
        };
      } else {
        this._room.pending_attack = null;
        this._emitResolvedAttack(meta, pid, aid, tid, uInfo, tInfo, oppLifeBefore, oppBarrierBefore, rawAfter);
      }
    } else if (kind === "Evolve" || kind === "SuperEvolve") {
      const uid = Number(cmd.unit_id);
      const isSevo = kind === "SuperEvolve";
      const uInfo =
        pAfter.board.find((u) => Number(u.instance_id) === uid) ||
        pBefore.board.find((u) => Number(u.instance_id) === uid);
      const bid = uInfo ? Number(uInfo.base_id) : 0;
      const uName = bid ? getCardName(meta, bid, "chs") : "随从";
      this._emitEvent({
        type: isSevo ? "SUPER_EVOLVE" : "EVOLVE",
        player: pid,
        source_id: uid,
        base_id: bid,
        card_name: uName,
        target_id: null,
      });
      this._appendLog("EVOLVE", `${this._seatLabel(pid)} ${isSevo ? "超进化" : "进化"}了『${uName}』`);
    } else if (kind === "ActivateAmulet") {
      const aid = Number(cmd.amulet_id);
      const aInfo = pBefore.board.find((u) => Number(u.instance_id) === aid);
      const bid = aInfo ? Number(aInfo.base_id) : 0;
      const aName = bid ? getCardName(meta, bid, "chs") : "护符";
      this._emitEvent({ type: "ENGAGE", player: pid, source_id: aid, base_id: bid, card_name: aName });
      this._appendLog("ENGAGE", `${this._seatLabel(pid)} 启动了『${aName}』`);
    } else if (kind === "UseExtraPP") {
      this._appendLog("BONUS_PP", `${this._seatLabel(pid)} 使用了额外能量点 (+1 PP)`);
    } else if (kind === "CancelExtraPP") {
      this._appendLog("BONUS_PP", `${this._seatLabel(pid)} 取消了额外能量点`);
    } else if (kind === "EndTurn") {
      const nxt = Number(rawAfter.turn_player ?? (1 - pid));
      const nxtTurn = Number(rawAfter.players[nxt].turn_count);
      if (rawAfter.phase !== "GAME_OVER") {
        this._appendLog("TURN", `── ${this._seatLabel(nxt)} 第 ${nxtTurn} 回合 ──`);
      }
    }
  }

  _applyFuseMacro(meta, action) {
    const raw = this._handle.exportState();
    const pid = Number(action.player);
    if (raw.phase !== "MAIN" || Number(raw.turn_player) !== pid) {
      throw new Error("当前不是可以融合的主阶段");
    }
    const hand = raw.players[pid].hand;
    const hi = action.hand_index;
    if (hi == null || hi < 0 || hi >= hand.length) throw new Error("无效的融合主体手牌索引");
    const matIndices = [...new Set((action.indices || []).map((x) => Number(x)))].sort((a, b) => a - b);
    if (!matIndices.length || matIndices.includes(hi)) throw new Error("无效的融合素材");
    if (matIndices.some((i) => i < 0 || i >= hand.length)) throw new Error("融合素材索引越界");

    const host = hand[hi];
    const hostBid = Number(host.base_id);
    const hostName = getCardName(meta, hostBid, "chs");
    const matNames = matIndices.map((i) => getCardName(meta, Number(hand[i].base_id), "chs"));

    const cmdsSeq = [
      { cmd: "BeginFusion", player_index: pid, fusion_entity_id: Number(host.instance_id) },
      ...matIndices.map((i) => ({ cmd: "Choose", player_index: pid, option_id: `hand:${Number(hand[i].instance_id)}` })),
      { cmd: "Choose", player_index: pid, option_id: "fusion:confirm" },
    ];

    const backup = this._handle.cloneMatch();
    const prevCmdLen = this._room.command_log.length;
    try {
      for (const c of cmdsSeq) {
        this._handle.applyCommand(c);
        this._room.command_log.push(c);
      }
      backup.free();
    } catch (err) {
      this._handle.free();
      this._handle = backup;
      this._room.command_log.length = prevCmdLen;
      throw new Error(`融合失败：${err.message || err}`);
    }

    this._room.step_count += 1;
    this._emitEvent({ type: "FUSE", player: pid, base_id: hostBid, card_name: hostName });
    this._appendLog("FUSE", `${this._seatLabel(pid)} 将『${matNames.join("、")}』融合至『${hostName}』`);
  }

  async _statePayload(meta, lang, viewerSeat) {
    const raw = this._handle.exportState();
    const legal = this._room.forfeited_winner != null ? [] : this._handle.legalCommands();
    return buildStatePayload(meta, this._room, raw, legal, viewerSeat, lang);
  }

  async fetch(request) {
    try {
      const url = new URL(request.url);
      const path = url.pathname;
      const lang = normalizeLang(url.searchParams.get("lang") || "chs");
      const roomId = sanitizeRoomId(url.searchParams.get("room") || url.searchParams.get("room_id") || "default");
      const body = request.method === "POST" ? await request.json().catch(() => ({})) : {};
      const bodyLang = normalizeLang(url.searchParams.get("lang") || body.lang || "chs");

      const meta = await this._ensureInitialized(body.room_id ? sanitizeRoomId(body.room_id) : roomId);
      const tok = url.searchParams.get("token") || body.token || request.headers.get("X-Player-Token") || "";

      if (request.method === "GET" && path === "/api/state") {
        const vseat = this._room.pvp_mode ? this._seatForToken(tok) : null;
        return jsonResponse(await this._statePayload(meta, lang, vseat));
      }

      if (request.method === "POST" && (path === "/api/rooms" || path === "/api/new_game")) {
        const aiSeat = "ai_seat" in body ? body.ai_seat : undefined;
        await this._resetRoom(meta, {
          room_id: body.room_id ? sanitizeRoomId(body.room_id) : this._room.room_id,
          deck0_id: body.deck0_id || "portal_puppet_artifact",
          deck1_id: body.deck1_id || "sword_midrange",
          seed: body.seed != null ? Number(body.seed) : undefined,
          deck0_inline: body.deck0,
          deck1_inline: body.deck1,
          pvp_mode: body.pvp_mode,
          pvp_tokens: body.pvp_tokens,
          ai_seat: aiSeat,
          ai_level: body.ai_level,
          cosmetics0: body.cosmetics0 !== undefined ? body.cosmetics0 : body.cosmetics,
          cosmetics1: body.cosmetics1,
        });
        const vseat = this._room.pvp_mode ? this._seatForToken(tok) : null;
        const st = await this._statePayload(meta, bodyLang, vseat);
        return jsonResponse(path === "/api/rooms" ? { room_id: this._room.room_id, state: st } : st);
      }

      if (request.method === "POST" && path === "/api/cosmetics") {
        let vseat = null;
        let targetSeat = body.seat == null ? 0 : Number(body.seat);
        if (this._room.pvp_mode) {
          vseat = this._seatForToken(tok);
          if (vseat == null) return jsonResponse({ error: "无权修改该联机对局外观" }, 403);
          targetSeat = vseat;
        }
        if (targetSeat !== 0 && targetSeat !== 1) return jsonResponse({ error: "无效座位编号" }, 400);
        const cIn = body.cosmetics && typeof body.cosmetics === "object" ? body.cosmetics : body;
        if (!this._room.cosmetics) this._room.cosmetics = { 0: {}, 1: {} };
        this._room.cosmetics[String(targetSeat)] = sanitizeCosmetics(cIn);
        this._room.step_count += 1;
        this._saveRoomDoc();
        return jsonResponse(await this._statePayload(meta, bodyLang, vseat));
      }

      if (request.method === "POST" && path === "/do/forfeit") {
        const seat = this._seatForToken(tok);
        if (seat != null && this._room.forfeited_winner == null) {
          const winner = 1 - seat;
          this._room.forfeited_winner = winner;
          this._room.forfeited_reason = `P${seat + 1} 已退出对局`;
          this._room.step_count += 1;
          this._room.choice_rollback = null;
          this._room.pending_attack = null;
          this._appendLog("GAME_OVER", `P${seat + 1} 退出对局，P${winner + 1} 获胜！`);
          this._saveRoomDoc();
        }
        return jsonResponse({ ok: true });
      }

      if (request.method === "POST" && path === "/api/action") {
        let vseat = null;
        const rawCur = this._handle.exportState();
        const actor = Number(
          rawCur.phase === "AWAITING_CHOICE" && rawCur.pending_choice
            ? rawCur.pending_choice.player_index
            : rawCur.decision_player
        );
        if (this._room.pvp_mode) {
          vseat = this._seatForToken(tok);
          if (vseat == null) return jsonResponse({ error: "无权操作该联机对局" }, 403);
          if (Number(body.player) !== vseat) return jsonResponse({ error: "当前无法操控对手回合" }, 403);
          if (actor !== vseat) return jsonResponse({ error: "当前不是你的操作回合" }, 403);
        }
        if (this._room.forfeited_winner != null) {
          return jsonResponse({ error: "对局已结束" }, 400);
        }

        const at = String(body.action_type || "");
        const pid = Number(body.player);
        if (at === "CANCEL_CHOICE") {
          const rb = this._room.choice_rollback;
          if (!rb || rawCur.phase !== "AWAITING_CHOICE" || pid !== rb.actor) {
            throw new Error("当前选择不可取消");
          }
          this._room.command_log = this._room.command_log.slice(0, rb.cmdLen);
          this._room.events = this._room.events.slice(0, rb.evLen);
          this._room.log = this._room.log.slice(0, rb.logLen);
          while (
            this._room.undo_stack.length &&
            this._room.undo_stack[this._room.undo_stack.length - 1].cmdLen >= rb.cmdLen
          ) {
            this._room.undo_stack.pop();
          }
          this._room.step_count += 1;
          this._room.choice_rollback = null;
          this._room.pending_attack = null;
          const rebuilt = WasmMatchHandle.create({
            deck0: this._room.deck0,
            class0: this._room.craft0_id,
            deck1: this._room.deck1,
            class1: this._room.craft1_id,
            seed: this._room.seed,
            starting_player: 0,
            commands: this._room.command_log,
          });
          this._handle.free();
          this._handle = rebuilt;
          this._saveRoomDoc();
          return jsonResponse(await this._statePayload(meta, bodyLang, vseat));
        }

        this._pushUndoCheckpoint(actor);
        try {
          if (at === "MULLIGAN") {
            let mask = 0;
            for (const i of body.indices || []) mask |= 1 << Number(i);
            this._executeCommand(meta, { cmd: "Choose", player_index: pid, option_id: `mulligan:${mask}` });
          } else if (at === "CHOOSE") {
            const optIds = Array.isArray(body.option_ids) && body.option_ids.length
              ? body.option_ids.map((x) => String(x))
              : (body.option_id ? [String(body.option_id)] : []);
            if (!optIds.length) throw new Error("缺少 option_id");
            if (optIds.length === 1) {
              this._executeCommand(meta, { cmd: "Choose", player_index: pid, option_id: optIds[0] });
            } else {
              const backup = this._handle.cloneMatch();
              const prevCmdLen = this._room.command_log.length;
              const prevEvLen = this._room.events.length;
              const prevLogLen = this._room.log.length;
              const prevStep = this._room.step_count;
              const prevNextEv = this._room.next_event_id;
              const prevRb = this._room.choice_rollback;
              const prevPa = this._room.pending_attack;
              try {
                for (const oid of optIds) {
                  this._executeCommand(meta, { cmd: "Choose", player_index: pid, option_id: oid });
                }
                backup.free();
              } catch (err) {
                this._handle.free();
                this._handle = backup;
                this._room.command_log.length = prevCmdLen;
                this._room.events.length = prevEvLen;
                this._room.log.length = prevLogLen;
                this._room.step_count = prevStep;
                this._room.next_event_id = prevNextEv;
                this._room.choice_rollback = prevRb;
                this._room.pending_attack = prevPa;
                throw err;
              }
              if (prevRb && String(this._handle.exportState().phase || "") === "AWAITING_CHOICE") {
                this._room.choice_rollback = prevRb;
              }
            }
          } else if (at === "FUSE") {
            this._applyFuseMacro(meta, body);
          } else if (at === "PLAY_CARD") {
            if (body.hand_index == null) throw new Error("缺少 hand_index");
            let mid = body.mode_id;
            if (!mid) {
              const legalPlay = this._handle
                .legalCommands()
                .filter((c) => c.cmd === "PlayCard" && Number(c.player_index) === pid && Number(c.hand_index) === Number(body.hand_index));
              if (!legalPlay.length) throw new Error("该卡牌当前不可打出");
              const mIdx = body.mode_index != null && body.mode_index >= 0 && body.mode_index < legalPlay.length ? Number(body.mode_index) : 0;
              mid = String(legalPlay[mIdx].mode_id);
            }
            this._executeCommand(meta, { cmd: "PlayCard", player_index: pid, hand_index: Number(body.hand_index), mode_id: mid });
          } else if (at === "ATTACK") {
            if (body.source_id == null) throw new Error("缺少攻击随从 source_id");
            const tid = body.target_id == null || Number(body.target_id) < 0 ? null : Number(body.target_id);
            this._executeCommand(meta, { cmd: "Attack", player_index: pid, attacker_id: Number(body.source_id), target_id: tid });
          } else if (at === "EVOLVE") {
            if (body.source_id == null) throw new Error("缺少进化随从 source_id");
            this._executeCommand(meta, { cmd: "Evolve", player_index: pid, unit_id: Number(body.source_id) });
          } else if (at === "SUPER_EVOLVE") {
            if (body.source_id == null) throw new Error("缺少超进化随从 source_id");
            this._executeCommand(meta, { cmd: "SuperEvolve", player_index: pid, unit_id: Number(body.source_id) });
          } else if (at === "ENGAGE") {
            if (body.source_id == null) throw new Error("缺少启动护符 source_id");
            this._executeCommand(meta, { cmd: "ActivateAmulet", player_index: pid, amulet_id: Number(body.source_id) });
          } else if (at === "USE_BONUS_PP") {
            this._executeCommand(meta, { cmd: "UseExtraPP", player_index: pid });
          } else if (at === "CANCEL_BONUS_PP") {
            this._executeCommand(meta, { cmd: "CancelExtraPP", player_index: pid });
          } else if (at === "END_TURN") {
            this._executeCommand(meta, { cmd: "EndTurn", player_index: pid });
          } else {
            throw new Error(`不支持的动作类型：${at}`);
          }
        } catch (err) {
          if (!this._room.pvp_mode) this._room.undo_stack.pop();
          throw err;
        }
        this._saveRoomDoc();
        return jsonResponse(await this._statePayload(meta, bodyLang, vseat));
      }

      if (request.method === "POST" && path === "/api/ai_step") {
        if (this._room.pvp_mode) return jsonResponse({ error: "线上真人联机模式不支持 AI 操作" }, 403);
        if (this._room.forfeited_winner != null) return jsonResponse({ error: "对局已结束" }, 400);
        const rawCur = this._handle.exportState();
        if (rawCur.phase === "GAME_OVER") return jsonResponse({ error: "对局已结束" }, 400);

        const actor = Number(
          rawCur.phase === "AWAITING_CHOICE" && rawCur.pending_choice
            ? rawCur.pending_choice.player_index
            : rawCur.decision_player
        );
        const legalCount = this._handle.legalCommands().length;
        // Budgeted parameters for Cloudflare Workers Free Plan (< 10 ms CPU/invocation)
        const worlds = 1;
        const beam = rawCur.phase === "MULLIGAN" || rawCur.phase === "AWAITING_CHOICE" || legalCount <= 1 ? 4 : legalCount > 12 ? 5 : 8;

        this._pushUndoCheckpoint(actor);
        let res;
        try {
          res = this._handle.aiChoose(worlds, beam, false);
          this._executeCommand(meta, res.command);
        } catch (err) {
          this._room.undo_stack.pop();
          throw err;
        }
        this._saveRoomDoc();
        const st = await this._statePayload(meta, bodyLang, null);
        st.ai_info = {
          command: res.command,
          all_lethal: Boolean(res.all_lethal),
          lethal_worlds: Number(res.lethal_worlds || 0),
          worlds: Number(res.worlds || worlds),
          micros: Number(res.micros || 0),
        };
        return jsonResponse(st);
      }

      if (request.method === "POST" && path === "/api/undo") {
        if (this._room.pvp_mode) return jsonResponse({ error: "线上真人联机模式不支持撤回" }, 403);
        if (!this._room.undo_stack.length) return jsonResponse({ error: "没有可撤回的步骤" }, 400);

        let cp = this._room.undo_stack.pop();
        if (this._room.ai_seat === 0 || this._room.ai_seat === 1) {
          while (this._room.undo_stack.length > 0 && cp.dp === this._room.ai_seat) {
            cp = this._room.undo_stack.pop();
          }
        }
        this._room.command_log = this._room.command_log.slice(0, cp.cmdLen);
        this._room.step_count = cp.stepCount;
        this._room.events = this._room.events.slice(0, cp.evLen);
        this._room.log = this._room.log.slice(0, cp.logLen);
        this._room.forfeited_winner = null;
        this._room.forfeited_reason = "";
        this._room.choice_rollback = null;
        this._room.pending_attack = null;

        const rebuilt = WasmMatchHandle.create({
          deck0: this._room.deck0,
          class0: this._room.craft0_id,
          deck1: this._room.deck1,
          class1: this._room.craft1_id,
          seed: this._room.seed,
          starting_player: 0,
          commands: this._room.command_log,
        });
        this._handle.free();
        this._handle = rebuilt;
        this._saveRoomDoc();
        return jsonResponse(await this._statePayload(meta, bodyLang, null));
      }

      return jsonResponse({ error: "Not Found" }, 404);
    } catch (err) {
      return jsonResponse({ error: err.message || String(err) }, 400);
    }
  }
}

// ---------------------------------------------------------------------------
// Main Worker Entrypoint
// ---------------------------------------------------------------------------
function resolveAssetPath(url) {
  const p = url.pathname;
  if (p === "/" || p === "") return url.searchParams.get("room") ? "/index.html" : "/home.html";
  if (p === "/battle" || p === "/battle/") return "/index.html";
  if (["/cards", "/cards/", "/deck/cardslist", "/deck/cardslist/", "/cardslist", "/cardslist/"].includes(p)) {
    return "/cards.html";
  }
  if (["/deck", "/deck/", "/deck/build", "/deck/build/", "/deck/search", "/deck/search/"].includes(p)) {
    return "/deck.html";
  }
  return null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    const method = request.method.toUpperCase();

    if (method === "GET" && path === "/healthz") {
      return jsonResponse({ ok: true, cloud_mode: true, runtime: "cloudflare-workers-wasm" });
    }

    // HTML Page Rewrites via Workers Static Assets
    if (method === "GET" || method === "HEAD") {
      const mapped = resolveAssetPath(url);
      if (mapped) {
        const assetUrl = new URL(mapped, url.origin);
        const res = await env.ASSETS.fetch(new Request(assetUrl, request));
        const hdrs = new Headers(res.headers);
        hdrs.set("Cache-Control", "no-store");
        return new Response(res.body, { status: res.status, headers: hdrs });
      }
    }

    // Non-API static asset pass-through (card_assets, official, assets, CSS/JS)
    if (!path.startsWith("/api/")) {
      return env.ASSETS.fetch(request);
    }

    try {
      const langParam = url.searchParams.get("lang");

      if (method === "GET" && path === "/api/config") {
        const lang = normalizeLang(langParam || "chs");
        return env.ASSETS.fetch(new Request(`https://assets.local/_cf_data/config_${lang}.json`));
      }

      if (method === "GET" && path === "/api/cards") {
        const lang = normalizeLang(langParam || "chs");
        const res = await env.ASSETS.fetch(new Request(`https://assets.local/_cf_data/cards_${lang}.json`));
        const hdrs = new Headers(res.headers);
        hdrs.set("Cache-Control", "public, max-age=300");
        return new Response(res.body, { status: res.status, headers: hdrs });
      }

      const meta = await loadCardMeta(env);

      if ((method === "GET" || method === "HEAD") && path.startsWith("/api/card_img/")) {
        const bidStr = path.split("/").pop();
        const bid = Number(bidStr);
        if (!Number.isInteger(bid)) return new Response("Bad Request", { status: 400 });
        const lang = normalizeLang(langParam || "chs");
        const variant = url.searchParams.get("variant") || "card";
        const styleRaw = url.searchParams.get("style");
        const rec = meta.cards[String(bid)];
        if (rec) {
          let folder = variant === "list" || variant === "evo_list" ? "list" : "card";
          let h = "";
          if (styleRaw != null && /^\d+$/.test(styleRaw) && rec.st && rec.st[Number(styleRaw)]) {
            const st = rec.st[Number(styleRaw)];
            h = variant === "evo" || variant === "evo_list" ? (st.eh || st.h || "") : (st.h || "");
            folder = "card";
          } else {
            const hm = (rec.ih && (rec.ih[lang] || rec.ih.chs)) || {};
            if (variant === "list") h = hm.list || hm.card || "";
            else if (variant === "evo") h = hm.evo || hm.card || "";
            else if (variant === "evo_list") h = hm.evo_list || hm.list || hm.evo || hm.card || "";
            else h = hm.card || "";
          }
          if (h) {
            const prefix = lang === "chs" ? "/card_assets" : `/card_assets/${meta.img_folder[lang] || "chs"}`;
            return Response.redirect(`${url.origin}${prefix}/${folder}/${h}.webp`, 302);
          }
        }
        return new Response("Not Found", { status: 404 });
      }

      if ((method === "GET" || method === "HEAD") && path.startsWith("/api/official_img/")) {
        const parts = path.slice("/api/official_img/".length).split("/");
        if (parts.length === 2 && (parts[0] === "card" || parts[0] === "list") && parts[1].endsWith(".png")) {
          const h = parts[1].slice(0, -4);
          if (/^[0-9a-f]{16,64}$/.test(h)) {
            return Response.redirect(`${url.origin}/card_assets/${parts[0]}/${h}.webp`, 302);
          }
        }
        return new Response("Not Found", { status: 404 });
      }

      // Deck API (D1)
      if (method === "GET" && path === "/api/decks") {
        const lang = normalizeLang(langParam || "chs");
        return jsonResponse({ decks: await listAllDecks(env, meta, lang) });
      }

      if (method === "GET" && path.startsWith("/api/decks/")) {
        const lang = normalizeLang(langParam || "chs");
        const deckId = decodeURIComponent(path.slice("/api/decks/".length)).replace(/\/+$/, "");
        const d = await getDeckById(env, meta, deckId, lang);
        if (!d) return jsonResponse({ error: "未找到牌组" }, 404);
        return jsonResponse({ deck: d });
      }

      if (method === "DELETE" && path.startsWith("/api/decks/")) {
        const deckId = decodeURIComponent(path.slice("/api/decks/".length)).replace(/\/+$/, "");
        if ((meta.presets || []).some((p) => p.id === deckId)) {
          return jsonResponse({ error: "内置预设牌组不可删除" }, 400);
        }
        const delRes = await env.DB.prepare("DELETE FROM saved_decks WHERE id = ?").bind(deckId).run();
        if (!delRes.meta?.changes) return jsonResponse({ error: "未找到指定牌组" }, 400);
        return jsonResponse({ ok: true, decks: await listAllDecks(env, meta, "chs") });
      }

      // Parse JSON body for POST endpoints
      const body = method === "POST" ? await request.json().catch(() => ({})) : {};
      const lang = normalizeLang(langParam || body.lang || "chs");

      if (method === "POST" && path === "/api/auth/login") {
        return jsonResponse({ ok: true });
      }

      if (method === "POST" && path === "/api/decks") {
        const cleanName = String(body.name || "").trim().slice(0, 24) || "未命名牌组";
        const craft = String(body.craft || "PORTAL").toUpperCase();
        const fmt = String(body.format || "rotation");
        const normCards = normalizeCardList(meta, body.cards || []);
        const errs = validateDeck(meta, craft, fmt, normCards, false);
        if (errs.length) throw new Error(errs.slice(0, 3).join("；"));
        const deckId = body.id ? String(body.id) : null;
        if (deckId && (meta.presets || []).some((p) => p.id === deckId)) {
          throw new Error("内置预设牌组不可覆盖，请复制后保存为新牌组");
        }
        const now = Date.now() / 1000;
        let finalId = deckId;
        let existing = finalId
          ? await env.DB.prepare("SELECT id, short_code, created_at FROM saved_decks WHERE id = ?").bind(finalId).first()
          : null;
        if (!existing) {
          finalId = `usr_${randomHex(5)}`;
        }
        const shortCode = existing?.short_code || (await makeShortCode(finalId));
        const createdAt = existing?.created_at || now;
        const cover =
          body.cover_card_id != null && normCards.includes(Number(body.cover_card_id))
            ? Number(body.cover_card_id)
            : pickDefaultCover(meta, normCards);
        await env.DB.prepare(
          "INSERT OR REPLACE INTO saved_decks (id, name, craft, format, cards_json, cover_card_id, short_code, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
          .bind(finalId, cleanName, craft, fmt, JSON.stringify(normCards), cover, shortCode, createdAt, now)
          .run();
        const saved = await getDeckById(env, meta, finalId, lang);
        const decks = await listAllDecks(env, meta, lang);
        return jsonResponse({ deck: saved, decks });
      }

      if (method === "POST" && path === "/api/decks/delete") {
        const deckId = String(body.id || "");
        if ((meta.presets || []).some((p) => p.id === deckId)) throw new Error("内置预设牌组不可删除");
        const delRes = await env.DB.prepare("DELETE FROM saved_decks WHERE id = ?").bind(deckId).run();
        if (!delRes.meta?.changes) throw new Error("未找到指定牌组");
        return jsonResponse({ ok: true, decks: await listAllDecks(env, meta, lang) });
      }

      if (method === "POST" && path === "/api/decks/duplicate") {
        const src = await getDeckById(env, meta, String(body.source_id || ""), "chs");
        if (!src) throw new Error("未找到要复制的牌组");
        const newName = String(body.name || `${src.name} 副本`).trim().slice(0, 24);
        const finalId = `usr_${randomHex(5)}`;
        const shortCode = await makeShortCode(finalId);
        const now = Date.now() / 1000;
        await env.DB.prepare(
          "INSERT INTO saved_decks (id, name, craft, format, cards_json, cover_card_id, short_code, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
          .bind(finalId, newName, src.craft, src.format, JSON.stringify(src.cards), src.cover_card_id, shortCode, now, now)
          .run();
        const dup = await getDeckById(env, meta, finalId, lang);
        const decks = await listAllDecks(env, meta, lang);
        return jsonResponse({ deck: dup, decks });
      }

      if (method === "POST" && path === "/api/decks/encode") {
        const craft = String(body.craft || "PORTAL").toUpperCase();
        const fmt = String(body.format || "rotation");
        const cards = (body.cards || []).map((x) => Number(x));
        return jsonResponse({
          deck_code: await encodeDeckCode(meta, craft, fmt, cards),
          official_hash: cards.length ? encodeOfficialQrHash(meta, craft, fmt, cards) : "",
          official_url: cards.length ? encodeOfficialShareUrl(meta, craft, fmt, cards, lang) : "",
        });
      }

      if (method === "POST" && path === "/api/decks/decode") {
        const cleaned = String(body.code || "").trim();
        if (!cleaned) throw new Error("请输入牌组代码");
        const upper = cleaned.toUpperCase();
        if (upper.length === 4) {
          const allDecks = await listAllDecks(env, meta, "chs");
          const hit = allDecks.find((d) => String(d.short_code || "").toUpperCase() === upper);
          if (!hit) throw new Error(`未找到本地 4 位牌组代码『${upper}』`);
          return jsonResponse({
            decoded: {
              source: "local_code",
              name: hit.name,
              craft: hit.craft,
              format: hit.format,
              cards: hit.cards,
              cover_card_id: hit.cover_card_id,
              short_code: hit.short_code,
            },
          });
        }
        const craftMap = (meta.craft_labels && meta.craft_labels.chs) || {};
        if (extractOfficialQrHash(cleaned)) {
          const decQr = decodeOfficialQrHash(meta, cleaned);
          return jsonResponse({
            decoded: {
              source: "official_qr",
              name: `导入牌组 (${craftMap[decQr.craft] || decQr.craft})`,
              craft: decQr.craft,
              format: decQr.format,
              cards: decQr.cards,
              cover_card_id: pickDefaultCover(meta, decQr.cards),
              trainable: decQr.trainable,
              official_hash: decQr.official_hash,
              official_url: encodeOfficialShareUrl(meta, decQr.craft, decQr.format, decQr.cards, lang),
            },
          });
        }
        const dec = await decodePortableDeckCode(meta, cleaned);
        return jsonResponse({
          decoded: {
            source: "portable_code",
            name: `导入牌组 (${craftMap[dec.craft] || dec.craft})`,
            craft: dec.craft,
            format: dec.format,
            cards: dec.cards,
            cover_card_id: pickDefaultCover(meta, dec.cards),
          },
        });
      }

      // Online 6-Digit PIN PvP Lobbies (D1 + GameRoomDO)
      if (method === "POST" && path === "/api/pvp/join") {
        const pin = String(body.pin || "").trim();
        if (!/^\d{6}$/.test(pin)) throw new Error("请输入 6 位数字 PIN 码");
        const tok = String(body.token || "").trim() || `p_${randomHex(6)}`;
        const deckId = String(body.deck_id || "portal_puppet_artifact");
        const deckResolved = await resolveBattleDeck(env, meta, deckId, "portal_puppet_artifact", body.deck || null, "chs");

        const now = Date.now() / 1000;
        await env.DB.prepare("DELETE FROM pvp_lobbies WHERE (? - created_at) > ?").bind(now, PVP_LOBBY_TTL).run();

        const lob = await env.DB.prepare(
          "SELECT pin, status, created_at, host_token, host_deck_id, host_deck_inline, host_cosmetics, room_id, guest_token FROM pvp_lobbies WHERE pin = ?"
        )
          .bind(pin)
          .first();

        if (lob && lob.status === "MATCHED") {
          if (lob.host_token === tok) return jsonResponse({ status: "MATCHED", pin, room_id: lob.room_id, seat: 0, token: tok });
          if (lob.guest_token && lob.guest_token === tok) return jsonResponse({ status: "MATCHED", pin, room_id: lob.room_id, seat: 1, token: tok });
          throw new Error("该 6 位 PIN 已被其他对局占用，请换一个 6 位数字 PIN");
        }

        if (!lob || lob.host_token === tok) {
          const inlineToStore = body.deck?.cards ? JSON.stringify(deckResolved) : null;
          const hostCos = body.cosmetics && typeof body.cosmetics === "object" ? JSON.stringify(sanitizeCosmetics(body.cosmetics)) : null;
          await env.DB.prepare(
            "INSERT OR REPLACE INTO pvp_lobbies (pin, status, created_at, host_token, host_deck_id, host_deck_inline, host_cosmetics, room_id, guest_token) VALUES (?, 'WAITING', ?, ?, ?, ?, ?, NULL, NULL)"
          )
            .bind(pin, now, tok, deckId, inlineToStore, hostCos)
            .run();
          return jsonResponse({ status: "WAITING", pin, seat: 0, token: tok });
        }

        const rid = `pvp_${randomHex(4)}`;
        const stub = env.ROOMS.getByName(rid);
        const hostInline = lob.host_deck_inline ? JSON.parse(lob.host_deck_inline) : null;
        const hostCos = lob.host_cosmetics ? JSON.parse(lob.host_cosmetics) : {};
        await stub.fetch(
          new Request(`https://do.internal/api/new_game?room=${encodeURIComponent(rid)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              room_id: rid,
              deck0_id: lob.host_deck_id,
              deck1_id: deckId,
              deck0: hostInline,
              deck1: body.deck || null,
              cosmetics0: hostCos,
              cosmetics1: body.cosmetics || {},
              pvp_mode: true,
              pvp_tokens: { 0: lob.host_token, 1: tok },
            }),
          })
        );
        await env.DB.prepare(
          "UPDATE pvp_lobbies SET status = 'MATCHED', room_id = ?, guest_token = ?, created_at = ? WHERE pin = ?"
        )
          .bind(rid, tok, now, pin)
          .run();
        return jsonResponse({ status: "MATCHED", pin, room_id: rid, seat: 1, token: tok });
      }

      if (method === "GET" && path === "/api/pvp/status") {
        const pin = String(url.searchParams.get("pin") || "").trim();
        const tok = String(url.searchParams.get("token") || request.headers.get("X-Player-Token") || "").trim();
        const now = Date.now() / 1000;
        await env.DB.prepare("DELETE FROM pvp_lobbies WHERE (? - created_at) > ?").bind(now, PVP_LOBBY_TTL).run();
        const lob = await env.DB.prepare("SELECT status, host_token, guest_token, room_id FROM pvp_lobbies WHERE pin = ?")
          .bind(pin)
          .first();
        if (!lob) return jsonResponse({ status: "EXPIRED" });
        if (lob.status === "MATCHED") {
          const seat = tok && lob.host_token === tok ? 0 : tok && lob.guest_token === tok ? 1 : null;
          return jsonResponse({ status: "MATCHED", room_id: lob.room_id, seat });
        }
        return jsonResponse({ status: "WAITING", pin });
      }

      if (method === "POST" && path === "/api/pvp/cancel") {
        const pin = String(body.pin || "").trim();
        const tok = String(body.token || "").trim();
        await env.DB.prepare("DELETE FROM pvp_lobbies WHERE pin = ? AND status = 'WAITING' AND host_token = ?")
          .bind(pin, tok)
          .run();
        return jsonResponse({ ok: true });
      }

      if (method === "POST" && path === "/api/pvp/leave") {
        const rid = sanitizeRoomId(body.room_id || "");
        const tok = String(body.token || "");
        const stub = env.ROOMS.getByName(rid);
        await stub.fetch(
          new Request(`https://do.internal/do/forfeit?room=${encodeURIComponent(rid)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ token: tok }),
          })
        );
        await env.DB.prepare("DELETE FROM pvp_lobbies WHERE room_id = ?").bind(rid).run();
        return jsonResponse({ ok: true });
      }

      // Room Endpoints -> GameRoomDO
      if (path === "/api/rooms" && method === "POST") {
        const rid = `r_${randomHex(4)}`;
        const stub = env.ROOMS.getByName(rid);
        return stub.fetch(
          new Request(`https://do.internal/api/rooms?lang=${lang}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ...body, room_id: rid }),
          })
        );
      }

      if (
        (path === "/api/state" && method === "GET") ||
        (["/api/action", "/api/ai_step", "/api/new_game", "/api/undo", "/api/cosmetics"].includes(path) && method === "POST")
      ) {
        const rid = sanitizeRoomId(
          url.searchParams.get("room") || request.headers.get("X-Room-ID") || body.room_id || "default"
        );
        const stub = env.ROOMS.getByName(rid);
        const fwdUrl = new URL(url.pathname + url.search, "https://do.internal");
        const init = {
          method,
          headers: request.headers,
          body: method === "POST" ? JSON.stringify(body) : undefined,
        };
        return stub.fetch(new Request(fwdUrl, init));
      }

      return jsonResponse({ error: "Not Found" }, 404);
    } catch (err) {
      return jsonResponse({ error: err.message || String(err) }, 400);
    }
  },
};
