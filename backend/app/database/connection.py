"""SQLite connection and versioned migration management using stdlib only."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from backend.app.core.config import PROJECT_ROOT, settings


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    db_path = Path(path or settings.database_path)
    if str(db_path) != ":memory:":
        if not db_path.is_absolute():
            db_path = PROJECT_ROOT / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(db_path), timeout=30, isolation_level="DEFERRED", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


def migrate(connection: sqlite3.Connection) -> list[str]:
    """Apply numbered SQL files once; each migration runs in a transaction."""
    migration_dir = PROJECT_ROOT / "backend" / "migrations_sqlite"
    connection.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))" )
    applied = {row[0] for row in connection.execute("SELECT version FROM schema_migrations")}
    new = []
    for file in sorted(migration_dir.glob("[0-9]*.sql")):
        version = file.name
        if version in applied:
            continue
        script = file.read_text(encoding="utf-8")
        try:
            # executescript commits pending work, so start its transaction in-script.
            connection.executescript("BEGIN IMMEDIATE;\n" + script)
            connection.execute("INSERT INTO schema_migrations(version) VALUES (?)", (version,))
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        new.append(version)
    return new


def initialize_database(path: str | Path | None = None) -> list[str]:
    connection = connect(path)
    try:
        return migrate(connection)
    finally:
        connection.close()


@contextmanager
def database_connection(path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    connection = connect(path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI request dependency; each request owns one connection/transaction."""
    connection = connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
