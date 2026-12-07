/**
 * Local Node V8 verification of `swb_core.wasm` + `BYD1-...` deflate parity.
 * Measures WASM startup CPU time, command dispatch, AWAITING_CHOICE, FUSE, and per-step AI latency.
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const ROOT = path.resolve(import.meta.dirname, "..");
const WASM_PATH = path.join(ROOT, "vendor", "swb-core", "target", "wasm32-unknown-unknown", "wasm-release", "swb_core.wasm");
const FIXTURES_PATH = path.join(ROOT, "vendor", "swb-core", "data", "decks", "fixtures.json");

const wasmBytes = fs.readFileSync(WASM_PATH);
console.log(`[WASM-TEST] swb_core.wasm raw=${(wasmBytes.length / 1024 / 1024).toFixed(2)} MB`);

const tMod0 = performance.now();
const mod = new WebAssembly.Module(wasmBytes);
const inst = new WebAssembly.Instance(mod, {});
const EX = inst.exports;
const tMod1 = performance.now();

const ENC = new TextEncoder();
const DEC = new TextDecoder();

function readOut() {
  const ptr = EX.swb_out_ptr() >>> 0;
  const len = EX.swb_out_len() >>> 0;
  if (!len) return "";
  return DEC.decode(new Uint8Array(EX.memory.buffer, ptr, len).slice());
}

function withStr(str, fn) {
  const bytes = ENC.encode(str);
  const ptr = bytes.length ? (EX.swb_alloc(bytes.length) >>> 0) : 0;
  try {
    if (bytes.length) new Uint8Array(EX.memory.buffer, ptr, bytes.length).set(bytes);
    return fn(ptr, bytes.length);
  } finally {
    if (ptr && bytes.length) EX.swb_free(ptr, bytes.length);
  }
}

const tInit0 = performance.now();
const initRc = EX.swb_init_embedded();
const tInit1 = performance.now();
if (initRc !== 0) throw new Error(`swb_init_embedded failed: ${readOut()}`);
console.log(
  `[WASM-TEST] Compile+Instantiate=${(tMod1 - tMod0).toFixed(1)} ms, swb_init_embedded=${(tInit1 - tInit0).toFixed(1)} ms (${readOut()})`
);

// Test full match lifecycle + AI latency distribution
const fixtures = JSON.parse(fs.readFileSync(FIXTURES_PATH, "utf-8"));
const d0 = fixtures.find((f) => String(f.name || "").includes("myuu") || f.class_id === 7) || fixtures[0];
const d1 = fixtures.find((f) => f.class_id === 2) || fixtures[1];

const mPtr = withStr(
  JSON.stringify({
    deck0: d0.card_ids,
    class0: d0.class_id,
    deck1: d1.card_ids,
    class1: d1.class_id,
    seed: 42,
    starting_player: 0,
    commands: [],
  }),
  (p, l) => EX.swb_match_new(p, l) >>> 0
);
if (!mPtr) throw new Error(`swb_match_new failed: ${readOut()}`);

const aiTimes = [];
let seenChoice = false;
let seenFuse = false;
let step = 0;

while (step < 120) {
  if (EX.swb_export_state(mPtr) !== 0) throw new Error(readOut());
  const st = JSON.parse(readOut());
  if (st.phase === "GAME_OVER") break;
  if (st.phase === "AWAITING_CHOICE") seenChoice = true;

  // Test FUSE macro when an artifact in Portal hand is fusible
  if (!seenFuse && st.phase === "MAIN") {
    const ap = st.players[st.turn_player];
    const host = ap.hand.find((h) => h.can_fuse && h.fuse_candidates?.length);
    if (host) {
      const mat = ap.hand[host.fuse_candidates[0]];
      const cmds = [
        { cmd: "BeginFusion", player_index: st.turn_player, fusion_entity_id: host.instance_id },
        { cmd: "Choose", player_index: st.turn_player, option_id: `hand:${mat.instance_id}` },
        { cmd: "Choose", player_index: st.turn_player, option_id: "fusion:confirm" },
      ];
      for (const c of cmds) {
        const rc = withStr(JSON.stringify(c), (p, l) => EX.swb_apply_command(mPtr, p, l));
        if (rc !== 0) throw new Error(`FUSE cmd failed: ${readOut()}`);
      }
      seenFuse = true;
      step += 1;
      continue;
    }
  }

  if (EX.swb_legal_commands(mPtr) !== 0) throw new Error(readOut());
  const legal = JSON.parse(readOut());
  const worlds = 1;
  const beam = st.phase === "MULLIGAN" || st.phase === "AWAITING_CHOICE" || legal.length <= 1 ? 4 : legal.length > 12 ? 5 : 8;

  const ta0 = performance.now();
  if (EX.swb_ai_choose(mPtr, worlds, beam, 0) !== 0) throw new Error(readOut());
  const ta1 = performance.now();
  aiTimes.push(ta1 - ta0);

  const aiOut = JSON.parse(readOut());
  const rc = withStr(JSON.stringify(aiOut.command), (p, l) => EX.swb_apply_command(mPtr, p, l));
  if (rc !== 0) throw new Error(`AI command failed: ${readOut()}`);
  step += 1;
}

if (EX.swb_export_state(mPtr) !== 0) throw new Error(readOut());
const finalSt = JSON.parse(readOut());
EX.swb_match_free(mPtr);

const maxAi = Math.max(...aiTimes);
const avgAi = aiTimes.reduce((a, b) => a + b, 0) / aiTimes.length;
console.log(
  `[WASM-TEST] Game finished: phase=${finalSt.phase}, winner=${finalSt.winner}, steps=${step}, seenChoice=${seenChoice}, seenFuse=${seenFuse}, avgAI=${avgAi.toFixed(2)} ms, maxAI=${maxAi.toFixed(2)} ms`
);

// Test BYD1-... decode compatibility with migrated deck usr_8baa0c7a66
const code = "BYD1-eNpVzbsNgDAMBNBdXLuwz-GTrBKlAjECDWJ3EEnAdH463fmgnZIyLZTAtD33SilnFYGqClvhGwPMHIKiY_SYagcN-DpzHUCD60T_JwIe9oM5hDdR6WvlvACEWS21";
let b64 = code.slice(5).replace(/-/g, "+").replace(/_/g, "/");
while (b64.length % 4) b64 += "=";
const rawBytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
const ds = new DecompressionStream("deflate");
const writer = ds.writable.getWriter();
writer.write(rawBytes);
writer.close();
const decodedObj = JSON.parse(await new Response(ds.readable).text());
const cardCount = decodedObj.d.reduce((s, x) => s + x[1], 0);
if (decodedObj.c !== 2 || decodedObj.f !== 1 || cardCount !== 40) {
  throw new Error(`BYD1 decode mismatch: ${JSON.stringify(decodedObj)}`);
}
console.log(`[WASM-TEST] BYD1 deflate decode OK: craft=${decodedObj.c}, format=${decodedObj.f}, cards=${cardCount}`);
