# Shadowverse: Worlds Beyond Online (`shadowverse-wb-online`)

Web-based **Shadowverse: Worlds Beyond** simulator featuring an official-style landing page, 3-language card gallery (`简体中文` / `English` / `日本語`), 1:1 official-layout Deck Builder, **Local VS AI** (`swb-core` PIMC + exact lethal search), Local Dual-Control Tabletop, and 6-Digit PIN Online PvP Battle — live at **`https://shadowverse-wb-online.com/`**.

## Features

- **Full 982-Card Engine (`swb-core` Rust MIT + PyO3 / WebAssembly)**:
  - Covers all 11 official sets (**Basic through Set 10**, 887 deck-legal cards + 95 tokens) with multi-step `AWAITING_CHOICE` targeting/mode/graveyard prompts and full keyword/mechanic fidelity.
  - Built-in **VS AI** powered by information-set PIMC beam search and exact lethal solving (`TeacherCfg` + `find_lethal`).
- **Home & Navigation (`/`)**: Official-style hero landing page with unified language selector (`chs` / `en` / `ja`) synced across all pages.
- **Card Gallery (`/cards` & `/deck/cardslist`)**: Filterable card browser with 3-language metadata, alternate art styles, and token/evolved art inspection.
- **Deck Builder (`/deck` & `/deck/build`)**: Official-style deck editor with Rotation/Unlimited/Basic filtering, cost curve, 4-char & `BYD1-...` deck code import/export, and persistent storage (D1 on Cloudflare, JSON locally).
- **Battle Tabletop (`/battle`)**:
  - **VS AI (`人机对战`)**: Play P1 or P2 with automated AI mulligan, tactical search, and battle log/VFX transitions.
  - **Online 6-Digit PIN PvP**: Enter the same 6-digit PIN on two devices to matchmake instantly with hidden opponent hands, masked private choices, seat tokens, and instant PIN release after match end/exit.
  - **Local Dual Control**: Offline hot-seat tabletop where both players can be controlled directly with Undo.
- **Dual Deployment Backends**:
  - **Cloudflare Workers + Static Assets + Durable Objects (SQLite) + D1 + `swb_core.wasm`** (see `cloudflare/worker.js`, `cloudflare/schema.sql`, `scripts/build_cloudflare_site.py`).
  - **Python 3.11+ HTTP/WSGI (`byd_sim.server`, `byd_sim.wsgi`, `passenger_wsgi.py`) + `Dockerfile`** with PyO3 `swb_core` extension and pure-Python `BydEngine` fallback.

## Quick Start (Local)

Requires Python 3.11+. To compile the native Rust extension locally:

```bash
cd vendor/swb-core
cargo build --release --features python
# Copy swb_core.dll -> ../../byd_sim/swb_core.pyd (Windows) or libswb_core.so -> ../../byd_sim/swb_core.so (Linux)
```

Start the local server:

```bash
python -m byd_sim.server --host 127.0.0.1 --port 8765
```

Then open `http://127.0.0.1:8765/` in your browser.

### Environment Variables (Python / Docker)

| Variable | Description |
| --- | --- |
| `HOST` / `PORT` | Bind host & port (default `127.0.0.1:8765`; `0.0.0.0:8080` in Docker) |
| `CLOUD_MODE` | Set to `1` for production/cloud mode |
| `BYD_STATE_DB` | Path to SQLite WAL state database for cross-worker PvP/AI room persistence |
| `CARD_ASSETS_DIR` | Local directory of static WebP/PNG card art served at `/card_assets` |
| `CARD_IMG_BASE_URL` | Base URL for card images (e.g., `/card_assets` or CDN URL) |
| `CARD_IMG_EXT` | Card image extension (`webp` or `png`) |

## Cloudflare Full-Stack Build (WASM + Static Assets)

1. Build the Rust WASM engine (embeds `vendor/swb-core/data/bundle.json`):
   ```bash
   cd vendor/swb-core
   cargo build --target wasm32-unknown-unknown --profile wasm-release --features wasm
   ```
2. Assemble `deploy/cf_dist/` (frontend web + WebP card assets + precompiled `_cf_data/*.json`):
   ```bash
   python scripts/build_cloudflare_site.py
   ```
3. Schema for Cloudflare D1 (`saved_decks` + `pvp_lobbies`): [`cloudflare/schema.sql`](./cloudflare/schema.sql). Worker runtime (WASM + Durable Object `GameRoomDO` + D1): [`cloudflare/worker.js`](./cloudflare/worker.js).

## Running Tests

```bash
python -m unittest discover -s tests -v
cd vendor/swb-core && cargo test --release
```
