/**
 * Helper CLI for uploading 13,679+ Cloudflare Workers Static Assets & WASM via a temporary staging KV bridge.
 *
 * Subcommands:
 *   node scripts/upload_cf_assets.mjs stage --url <stageUrl> --key <deployKey>
 *   node scripts/upload_cf_assets.mjs upload --url <stageUrl> --key <deployKey> --account <accountId>
 */
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..");
const DIST_DIR = path.join(ROOT, "deploy", "cf_dist");
const MANIFEST_PATH = path.join(ROOT, "deploy", "cf_manifest.json");
const WORKER_PATH = path.join(ROOT, "cloudflare", "worker.js");
const WASM_PATH = path.join(ROOT, "vendor", "swb-core", "target", "wasm32-unknown-unknown", "wasm-release", "swb_core.wasm");

const MIME_BY_EXT = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".webp": "image/webp",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
  ".ttf": "font/ttf",
  ".mp4": "video/mp4",
  ".webm": "video/webm",
  ".txt": "text/plain; charset=utf-8",
};

function parseArgs(argv) {
  const cmd = argv[2];
  const opts = {};
  for (let i = 3; i < argv.length; i += 2) {
    if (argv[i]?.startsWith("--")) {
      opts[argv[i].slice(2)] = argv[i + 1];
    }
  }
  return { cmd, opts };
}

async function putStage(url, key, name, body, contentType = "application/octet-stream") {
  const res = await fetch(`${url.replace(/\/$/, "")}/put/${name}`, {
    method: "PUT",
    headers: {
      "X-Deploy-Key": key,
      "Content-Type": contentType,
    },
    body,
  });
  if (!res.ok) {
    throw new Error(`stage PUT /put/${name} failed ${res.status}: ${await res.text()}`);
  }
  return res.json();
}

async function getStage(url, key, name) {
  const target = `${url.replace(/\/$/, "")}/get/${name}`;
  for (let attempt = 1; attempt <= 12; attempt++) {
    const res = await fetch(target, {
      headers: { "X-Deploy-Key": key },
    });
    if (res.ok) return res.json();
    if (res.status === 404 && attempt < 12) {
      await new Promise((r) => setTimeout(r, 1500));
      continue;
    }
    throw new Error(`stage GET /get/${name} failed ${res.status}: ${await res.text()}`);
  }
  throw new Error(`stage GET /get/${name} timed out waiting for KV propagation`);
}

async function uploadBucketWithRetry(accountId, jwt, bucket, hashToFile) {
  const url = `https://api.cloudflare.com/client/v4/accounts/${accountId}/workers/assets/upload?base64=true`;
  for (let attempt = 1; attempt <= 6; attempt++) {
    const form = new FormData();
    for (const hash of bucket) {
      const info = hashToFile.get(hash);
      if (!info) throw new Error(`Missing local file for hash ${hash}`);
      const raw = fs.readFileSync(info.absPath);
      const b64 = raw.toString("base64");
      form.append(hash, new Blob([b64], { type: info.mime }), hash);
    }
    const res = await fetch(url, {
      method: "POST",
      headers: { Authorization: `Bearer ${jwt}` },
      body: form,
    });
    if (res.status === 429 || res.status >= 500) {
      const retrySec = Number(res.headers.get("Retry-After") || "2");
      const waitMs = Math.max(1000, (Number.isFinite(retrySec) ? retrySec : 2) * 1000) * attempt;
      console.warn(`[CF-UPLOAD] HTTP ${res.status} on bucket (${bucket.length} files), retrying in ${waitMs}ms...`);
      await new Promise((r) => setTimeout(r, waitMs));
      continue;
    }
    const text = await res.text();
    let parsed;
    try {
      parsed = JSON.parse(text);
    } catch {
      throw new Error(`Non-JSON response ${res.status}: ${text.slice(0, 300)}`);
    }
    if (!res.ok || !parsed.success) {
      throw new Error(`Asset upload HTTP ${res.status}: ${text.slice(0, 500)}`);
    }
    return parsed.result?.jwt || null;
  }
  throw new Error("Exhausted retries uploading asset bucket");
}

async function main() {
  const { cmd, opts } = parseArgs(process.argv);
  if (!opts.url || !opts.key) {
    throw new Error("Usage: node scripts/upload_cf_assets.mjs <stage|upload> --url <stageUrl> --key <deployKey>");
  }

  if (cmd === "stage") {
    const manifestBytes = fs.readFileSync(MANIFEST_PATH);
    const workerBytes = fs.readFileSync(WORKER_PATH);
    const wasmBytes = fs.readFileSync(WASM_PATH);
    await putStage(opts.url, opts.key, "manifest", manifestBytes, "application/json");
    await putStage(opts.url, opts.key, "worker", workerBytes, "application/javascript");
    await putStage(opts.url, opts.key, "wasm", wasmBytes, "application/wasm");
    console.log(
      `[CF-UPLOAD] Staged manifest (${(manifestBytes.length / 1024).toFixed(1)} KB), worker (${(workerBytes.length / 1024).toFixed(1)} KB), wasm (${(wasmBytes.length / 1024 / 1024).toFixed(2)} MB)`
    );
    return;
  }

  if (cmd === "upload") {
    if (!opts.account) throw new Error("--account <accountId> required");
    const session = await getStage(opts.url, opts.key, "session");
    const { jwt, buckets } = session;
    const manifest = JSON.parse(fs.readFileSync(MANIFEST_PATH, "utf-8"));
    const hashToFile = new Map();
    for (const [relWebPath, entry] of Object.entries(manifest)) {
      const absPath = path.join(DIST_DIR, relWebPath.replace(/^\//, ""));
      const ext = path.extname(absPath).toLowerCase();
      const mime = MIME_BY_EXT[ext] || "application/octet-stream";
      if (!hashToFile.has(entry.hash)) {
        hashToFile.set(entry.hash, { absPath, mime });
      }
    }

    const totalBuckets = Array.isArray(buckets) ? buckets.length : 0;
    console.log(`[CF-UPLOAD] Session received: buckets=${totalBuckets}, jwtPresent=${Boolean(jwt)}`);
    let completionJwt = jwt;
    if (totalBuckets > 0) {
      let idx = 0;
      const concurrency = 4;
      const workers = Array.from({ length: Math.min(concurrency, totalBuckets) }, async () => {
        while (true) {
          const myIdx = idx++;
          if (myIdx >= totalBuckets) break;
          const bucket = buckets[myIdx];
          const maybeJwt = await uploadBucketWithRetry(opts.account, jwt, bucket, hashToFile);
          if (maybeJwt) completionJwt = maybeJwt;
          if ((myIdx + 1) % 20 === 0 || myIdx + 1 === totalBuckets) {
            console.log(`[CF-UPLOAD] Uploaded bucket ${myIdx + 1}/${totalBuckets} (${bucket.length} hashes)`);
          }
        }
      });
      await Promise.all(workers);
    }
    if (!completionJwt) throw new Error("No completion JWT returned after asset uploads");
    await putStage(opts.url, opts.key, "completion_jwt", JSON.stringify({ jwt: completionJwt }), "application/json");
    console.log("[CF-UPLOAD] Uploaded completion_jwt to stage successfully");
    return;
  }

  throw new Error(`Unknown subcommand: ${cmd}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
