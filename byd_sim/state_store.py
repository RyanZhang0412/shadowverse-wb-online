"""Multi-process-safe SQLite WAL state store for PvP 6-digit PIN lobbies & active rooms.

Allows CloudLinux Phusion Passenger (Namecheap Stellar) or multi-worker WSGI servers
to share 6-digit PIN matchmaking and live game turns cleanly across worker processes
with zero external dependencies.
"""
from __future__ import annotations

import json
import pickle
import random
import sqlite3
import time
import zlib
from pathlib import Path
from typing import Any, Optional

from byd_sim.core import BydEngine
from byd_sim.data import CardRepository


def serialize_engine_snapshot(
    engine: Any,
    history: list[Any],
    *,
    ai_seat: Optional[int] = None,
    ai_level: str = "master",
) -> bytes:
    """Compactly serialize a BydEngine or SwbMatchEngine + recent Undo history without CardRepository."""
    if getattr(engine, "BACKEND", "python") == "swb_core":
        payload = {
            "backend": "swb_core",
            "ai_seat": ai_seat,
            "ai_level": ai_level,
            "engine": engine.to_snapshot_dict(),
            "history": [h.to_snapshot_dict() for h in history[-30:]],
        }
    else:
        payload = {
            "backend": "python",
            "ai_seat": ai_seat,
            "ai_level": ai_level,
            "state": engine.state,
            "rng": engine.rng.getstate(),
            "last_enhance_tier": getattr(engine, "last_enhance_tier", 0),
            "last_action": getattr(engine, "last_action", None),
            "history": [
                (h.state, h.rng.getstate(), getattr(h, "last_enhance_tier", 0), getattr(h, "last_action", None))
                for h in history[-30:]
            ],
        }
    return zlib.compress(pickle.dumps(payload, protocol=pickle.HIGHEST_PROTOCOL), level=3)


def deserialize_room_snapshot(blob: bytes, repo: CardRepository) -> tuple[Any, list[Any], Optional[int], str]:
    payload = pickle.loads(zlib.decompress(blob))
    ai_seat = payload.get("ai_seat")
    ai_level = str(payload.get("ai_level") or "master")
    if payload.get("backend") == "swb_core":
        from byd_sim.swb_adapter import SwbMatchEngine

        engine = SwbMatchEngine.from_snapshot_dict(payload["engine"], repo)
        history = [SwbMatchEngine.from_snapshot_dict(h, repo) for h in (payload.get("history") or [])]
        return engine, history, ai_seat, ai_level

    def _rebuild(st: Any, rng_state: Any, tier: int, last_act: Any = None) -> BydEngine:
        eng = BydEngine.__new__(BydEngine)
        eng.repo = repo
        eng.state = st
        eng.rng = random.Random()
        eng.rng.setstate(rng_state)
        eng.last_enhance_tier = int(tier)
        eng.last_action = last_act
        return eng

    engine = _rebuild(payload["state"], payload["rng"], payload["last_enhance_tier"], payload.get("last_action"))
    history = [
        _rebuild(row[0], row[1], row[2], row[3] if len(row) > 3 else None)
        for row in (payload.get("history") or [])
    ]
    return engine, history, ai_seat, ai_level


def deserialize_engine_snapshot(blob: bytes, repo: CardRepository) -> tuple[Any, list[Any]]:
    engine, history, _, _ = deserialize_room_snapshot(blob, repo)
    return engine, history


class SqliteStateStore:
    """Thread-safe & process-safe SQLite WAL store for lobbies and game rooms."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=15000")
        return conn

    def _init_schema(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pvp_lobbies (
                    pin TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    host_token TEXT NOT NULL,
                    host_deck_id TEXT NOT NULL,
                    host_deck_inline TEXT,
                    room_id TEXT,
                    guest_token TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rooms (
                    room_id TEXT PRIMARY KEY,
                    updated_at REAL NOT NULL,
                    step_count INTEGER NOT NULL,
                    pvp_mode INTEGER NOT NULL,
                    pvp_tokens TEXT NOT NULL,
                    deck0_id TEXT NOT NULL,
                    deck1_id TEXT NOT NULL,
                    snapshot BLOB NOT NULL
                )
                """
            )
        finally:
            conn.close()

    # ---------------- PvP Lobbies ----------------

    def purge_lobbies(self, ttl_seconds: float) -> None:
        cutoff = time.time() - ttl_seconds
        conn = self._connect()
        try:
            conn.execute("DELETE FROM pvp_lobbies WHERE created_at < ?", (cutoff,))
        finally:
            conn.close()

    def get_lobby(self, pin: str) -> Optional[dict[str, Any]]:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM pvp_lobbies WHERE pin = ?", (pin,)).fetchone()
            if row is None:
                return None
            return {
                "pin": row["pin"],
                "status": row["status"],
                "created_at": float(row["created_at"]),
                "host_token": row["host_token"],
                "host_deck_id": row["host_deck_id"],
                "host_deck_inline": json.loads(row["host_deck_inline"]) if row["host_deck_inline"] else None,
                "room_id": row["room_id"],
                "guest_token": row["guest_token"],
            }
        finally:
            conn.close()

    def upsert_lobby(self, lob: dict[str, Any]) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO pvp_lobbies (pin, status, created_at, host_token, host_deck_id, host_deck_inline, room_id, guest_token)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(pin) DO UPDATE SET
                    status=excluded.status,
                    created_at=excluded.created_at,
                    host_token=excluded.host_token,
                    host_deck_id=excluded.host_deck_id,
                    host_deck_inline=excluded.host_deck_inline,
                    room_id=excluded.room_id,
                    guest_token=excluded.guest_token
                """,
                (
                    lob["pin"],
                    lob["status"],
                    float(lob["created_at"]),
                    lob["host_token"],
                    lob["host_deck_id"],
                    json.dumps(lob["host_deck_inline"], ensure_ascii=False) if lob.get("host_deck_inline") else None,
                    lob.get("room_id"),
                    lob.get("guest_token"),
                ),
            )
        finally:
            conn.close()

    def delete_lobby(self, pin: str) -> None:
        conn = self._connect()
        try:
            conn.execute("DELETE FROM pvp_lobbies WHERE pin = ?", (pin,))
        finally:
            conn.close()

    def delete_lobby_by_room(self, room_id: str) -> None:
        conn = self._connect()
        try:
            conn.execute("DELETE FROM pvp_lobbies WHERE room_id = ?", (room_id,))
        finally:
            conn.close()

    # ---------------- Game Rooms ----------------

    def save_room(
        self,
        *,
        room_id: str,
        pvp_mode: bool,
        pvp_tokens: dict[int, str],
        deck0_id: str,
        deck1_id: str,
        engine: Any,
        history: list[Any],
        ai_seat: Optional[int] = None,
        ai_level: str = "master",
    ) -> None:
        blob = serialize_engine_snapshot(engine, history, ai_seat=ai_seat, ai_level=ai_level)
        now = time.time()
        tokens_json = json.dumps({str(k): v for k, v in pvp_tokens.items()})
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO rooms (room_id, updated_at, step_count, pvp_mode, pvp_tokens, deck0_id, deck1_id, snapshot)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(room_id) DO UPDATE SET
                    updated_at=excluded.updated_at,
                    step_count=excluded.step_count,
                    pvp_mode=excluded.pvp_mode,
                    pvp_tokens=excluded.pvp_tokens,
                    deck0_id=excluded.deck0_id,
                    deck1_id=excluded.deck1_id,
                    snapshot=excluded.snapshot
                """,
                (
                    room_id,
                    now,
                    int(engine.state.step_count),
                    1 if pvp_mode else 0,
                    tokens_json,
                    deck0_id,
                    deck1_id,
                    sqlite3.Binary(blob),
                ),
            )
        finally:
            conn.close()

    def load_room(self, room_id: str, repo: CardRepository) -> Optional[dict[str, Any]]:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM rooms WHERE room_id = ?", (room_id,)).fetchone()
            if row is None:
                return None
            engine, history, ai_seat, ai_level = deserialize_room_snapshot(bytes(row["snapshot"]), repo)
            raw_toks = json.loads(row["pvp_tokens"]) if row["pvp_tokens"] else {}
            pvp_tokens = {int(k): str(v) for k, v in raw_toks.items()}
            return {
                "room_id": row["room_id"],
                "updated_at": float(row["updated_at"]),
                "step_count": int(row["step_count"]),
                "pvp_mode": bool(row["pvp_mode"]),
                "pvp_tokens": pvp_tokens,
                "deck0_id": row["deck0_id"],
                "deck1_id": row["deck1_id"],
                "engine": engine,
                "history": history,
                "ai_seat": ai_seat,
                "ai_level": ai_level,
            }
        finally:
            conn.close()

    def purge_old_rooms(self, ttl_seconds: float) -> None:
        cutoff = time.time() - ttl_seconds
        conn = self._connect()
        try:
            conn.execute("DELETE FROM rooms WHERE room_id != 'default' AND updated_at < ?", (cutoff,))
        finally:
            conn.close()

    def room_count(self) -> int:
        conn = self._connect()
        try:
            row = conn.execute("SELECT COUNT(*) AS n FROM rooms").fetchone()
            return int(row["n"]) if row else 0
        finally:
            conn.close()
