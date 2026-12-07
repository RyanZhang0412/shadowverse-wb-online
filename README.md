# Shadowverse: Worlds Beyond Online (`shadowverse-wb-online`)

Web-based **Shadowverse: Worlds Beyond** simulator featuring an official-style landing page, 3-language card gallery (`简体中文` / `English` / `日本語`), 1:1 official-layout Deck Builder, Local Dual-Control Tabletop, and 6-Digit PIN Online PvP Battle.

## Features

- **Home & Navigation (`/`)**: Official-style hero landing page with unified language selector (`chs` / `en` / `ja`) synced across all pages.
- **Card Gallery (`/cards`)**: Filterable card browser with multi-language metadata, alternate art styles, and token/evolved art inspection.
- **Deck Builder (`/deck`)**: Official-style deck editor with Rotation/Unlimited/Basic filtering, cost curve, deck code import/export, and local persistence.
- **Battle Tabletop (`/battle`)**:
  - **Online 6-Digit PIN PvP**: Enter the same 6-digit PIN on two devices to matchmake instantly with hidden opponent hands, seat tokens, and instant PIN release after match end/exit.
  - **Local Dual Control**: Offline hot-seat tabletop where both players can be controlled directly (plus reserved VS AI slot).
  - **Battle VFX & Event Sync**: Card play reveal & slam-to-board animation, spell/accelerate bolts, attack lunge & slash, evolve / super-evolve cut-in & blowback projectiles, engage, and fusion — synchronized across online PvP via structured backend events.
- **Zero-Dependency Python Backend**: Standard-library HTTP server (`byd_sim.server`), PEP-3333 WSGI adapter (`byd_sim.wsgi` + `passenger_wsgi.py`) with multi-worker safe SQLite WAL persistence (`byd_sim.state_store`), and Cloud Run `Dockerfile`.

## Quick Start (Local)

Requires Python 3.11+.

```bash
python -m byd_sim.server --host 127.0.0.1 --port 8765
```

Then open `http://127.0.0.1:8765/` in your browser.

### Environment Variables

| Variable | Description |
| --- | --- |
| `HOST` / `PORT` | Bind host & port (default `127.0.0.1:8765`; `0.0.0.0:8080` in Docker) |
| `CLOUD_MODE` | Set to `1` for production/cloud mode |
| `BYD_STATE_DB` | Path to SQLite WAL state database for cross-worker PvP persistence |
| `CARD_ASSETS_DIR` | Local directory of static WebP/PNG card art served at `/card_assets` |
| `CARD_IMG_BASE_URL` | Base URL for card images (e.g., `/card_assets` or CDN URL) |
| `CARD_IMG_EXT` | Card image extension (`webp` or `png`) |

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Official Site Assets

Web-optimised official artwork (class backgrounds, leader art, class emblems, card-pack logos, key-visual video) lives in `byd_sim/web/official/` and is served at `/official`. It is generated from the raw official-site dump in `site_assets/sim/` (not committed):

```bash
python scripts/build_official_assets.py            # images + re-encoded videos (requires Pillow + ffmpeg)
python scripts/build_official_assets.py --no-video # images only
```

## Deployment

- **cPanel / Phusion Passenger**: Point Setup Python App at `passenger_wsgi.py` (`application`), and place WebP card assets under `public_html/card_assets/` (see `scripts/export_r2_assets.py`).
- **Cloud Run / Docker**: See [`DEPLOY_CLOUD_RUN.md`](./DEPLOY_CLOUD_RUN.md) and [`Dockerfile`](./Dockerfile).
