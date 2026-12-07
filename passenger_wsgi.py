"""Phusion Passenger WSGI entrypoint for Namecheap Stellar cPanel (Setup Python App).

Configured automatically for:
  - Multi-worker safe SQLite WAL state (`runtime_state/byd_state.sqlite3`)
  - Fast static WebP card artwork served from `/card_assets` (`public_html/card_assets`
    with built-in WSGI fallback)
  - All 3 languages (chs / en / ja), 6-digit PIN Online PvP, Deck Builder & Battle Tabletop
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

# Production defaults for Namecheap Stellar cPanel
os.environ.setdefault("CLOUD_MODE", "1")
os.environ.setdefault("BYD_STATE_DB", str(APP_ROOT / "runtime_state" / "byd_state.sqlite3"))

# Detect static WebP card assets either in sibling public_html/card_assets or APP_ROOT/card_assets
_PUBLIC_ASSETS = APP_ROOT.parent / "public_html" / "card_assets"
_LOCAL_ASSETS = APP_ROOT / "card_assets"
_ASSETS_DIR = _PUBLIC_ASSETS if _PUBLIC_ASSETS.is_dir() else (_LOCAL_ASSETS if _LOCAL_ASSETS.is_dir() else None)

if _ASSETS_DIR is not None:
    os.environ.setdefault("CARD_ASSETS_DIR", str(_ASSETS_DIR))
    os.environ.setdefault("CARD_IMG_BASE_URL", "/card_assets")
    os.environ.setdefault("CARD_IMG_EXT", "webp")

from byd_sim.server import ServerRuntime  # noqa: E402
from byd_sim.wsgi import create_wsgi_app  # noqa: E402

_runtime = ServerRuntime(
    state_db_path=Path(os.environ["BYD_STATE_DB"]),
    cloud_mode=True,
)
application = create_wsgi_app(_runtime, card_assets_dir=_ASSETS_DIR)
