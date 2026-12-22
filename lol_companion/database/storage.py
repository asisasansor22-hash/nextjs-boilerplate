"""SQLite: ayarlar, maç kayıtları ve maç içi örnekler. Yalnızca arayüz iş parçacığından kullanılır."""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at REAL NOT NULL,
    player TEXT NOT NULL,
    champion TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT '',
    mode TEXT NOT NULL DEFAULT '',
    duration REAL NOT NULL DEFAULT 0,
    kills INTEGER NOT NULL DEFAULT 0,
    deaths INTEGER NOT NULL DEFAULT 0,
    assists INTEGER NOT NULL DEFAULT 0,
    cs INTEGER NOT NULL DEFAULT 0,
    result TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS samples (
    match_id INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    game_time REAL NOT NULL,
    cs INTEGER NOT NULL,
    gold REAL NOT NULL,
    level INTEGER NOT NULL,
    PRIMARY KEY (match_id, game_time)
);
CREATE TABLE IF NOT EXISTS training (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    played_at REAL NOT NULL,
    level TEXT NOT NULL,
    accuracy REAL NOT NULL,
    reaction REAL
);
"""

# Aynı maça yeniden bağlanıldığını anlamak için başlangıç zamanı toleransı (sn).
RESUME_TOLERANCE = 120


class Storage:
    def __init__(self, path: Path | str):
        self._db = sqlite3.connect(str(path))
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(SCHEMA)
        self._db.commit()

    def close(self) -> None:
        self._db.close()

    # --- ayarlar -------------------------------------------------------
    def get_setting(self, key: str, default: Any = None) -> Any:
        row = self._db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return default
        try:
            return json.loads(row["value"])
        except ValueError:
            return default

    def set_setting(self, key: str, value: Any) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, json.dumps(value)),
            )

    # --- maçlar --------------------------------------------------------
    def open_match(
        self, player: str, champion: str, role: str, mode: str, game_time: float,
        now: float | None = None,
    ) -> int:
        """Süren maçın kaydını bulur (uygulama yeniden başlatıldıysa) ya da yenisini açar."""
        started = (time.time() if now is None else now) - game_time
        row = self._db.execute(
            "SELECT id FROM matches WHERE player = ? AND champion = ? AND result = '' "
            "AND ABS(started_at - ?) < ? AND duration <= ? ORDER BY id DESC LIMIT 1",
            (player, champion, started, RESUME_TOLERANCE, game_time + 5),
        ).fetchone()
        if row:
            return row["id"]
        with self._db:
            cur = self._db.execute(
                "INSERT INTO matches (started_at, player, champion, role, mode) VALUES (?,?,?,?,?)",
                (started, player, champion, role, mode),
            )
        return int(cur.lastrowid)

    def record(
        self, match_id: int, game_time: float, cs: int, gold: float, level: int,
        kills: int, deaths: int, assists: int, result: str = "",
    ) -> None:
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO samples VALUES (?,?,?,?,?)",
                (match_id, round(game_time, 1), cs, gold, level),
            )
            self._db.execute(
                "UPDATE matches SET duration=?, kills=?, deaths=?, assists=?, cs=?, "
                "result = CASE WHEN ? <> '' THEN ? ELSE result END WHERE id=?",
                (game_time, kills, deaths, assists, cs, result, result, match_id),
            )

    def samples(self, match_id: int) -> list[tuple[float, int]]:
        rows = self._db.execute(
            "SELECT game_time, cs FROM samples WHERE match_id=? ORDER BY game_time", (match_id,)
        )
        return [(r["game_time"], r["cs"]) for r in rows]

    def add_training(self, level: str, accuracy: float, reaction: float | None) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO training (played_at, level, accuracy, reaction) VALUES (?,?,?,?)",
                (time.time(), level, accuracy, reaction),
            )

    def best_training(self, level: str) -> float | None:
        return self._db.execute(
            "SELECT MAX(accuracy) FROM training WHERE level=?", (level,)).fetchone()[0]

    def recent_matches(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self._db.execute(
            "SELECT * FROM matches WHERE duration >= 60 ORDER BY started_at DESC LIMIT ?", (limit,)
        )
        return [dict(r) for r in rows]
