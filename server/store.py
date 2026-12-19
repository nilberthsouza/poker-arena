"""Mãos jogadas, guardadas em SQLite."""

import json
import os
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path


def _default_path() -> Path:
    if getattr(sys, "frozen", False):
        # No executável, a pasta do programa é trocada a cada versão: os dados ficam fora dela.
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
        return base / "PokerArena" / "poker.db"
    return Path(__file__).resolve().parent.parent / "data" / "poker.db"


DEFAULT_PATH = _default_path()


class HandStore:
    def __init__(self, path: str | os.PathLike | None = None):
        self.path = Path(path or os.environ.get("POKER_DB") or DEFAULT_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS hands (
                    id INTEGER PRIMARY KEY,
                    session TEXT NOT NULL,
                    played_at TEXT NOT NULL,
                    players INTEGER NOT NULL,
                    level TEXT NOT NULL,
                    data TEXT NOT NULL)"""
            )
            db.execute("CREATE INDEX IF NOT EXISTS hands_session ON hands (session)")

    def _connect(self) -> sqlite3.Connection:
        # Uma conexão por operação: as mesas gravam de threads diferentes.
        return sqlite3.connect(self.path, timeout=10, isolation_level=None)

    def add(self, session: str, record: dict) -> None:
        played_at = datetime.now(UTC).isoformat(timespec="seconds")
        with closing(self._connect()) as db:
            db.execute(
                "INSERT INTO hands (session, played_at, players, level, data) VALUES (?,?,?,?,?)",
                (session, played_at, record["players"], record["level"], json.dumps(record)),
            )

    def hands(
        self, session: str | None = None, players: int | None = None, level: str | None = None
    ) -> list[dict]:
        """Registros em ordem de jogo, filtrados pelo que for informado."""
        filters = {"session": session, "players": players, "level": level}
        used = {name: value for name, value in filters.items() if value is not None}
        where = " AND ".join(f"{name} = ?" for name in used)
        query = f"SELECT data FROM hands {'WHERE ' + where if where else ''} ORDER BY id"
        with closing(self._connect()) as db:
            return [json.loads(row[0]) for row in db.execute(query, list(used.values()))]

    def sessions(self) -> list[dict]:
        query = """SELECT session, MIN(played_at), COUNT(*) FROM hands
                   GROUP BY session ORDER BY MIN(id) DESC"""
        with closing(self._connect()) as db:
            return [
                {"id": session, "startedAt": started, "hands": count}
                for session, started, count in db.execute(query)
            ]
