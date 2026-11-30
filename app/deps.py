"""FastAPI dependencies shared by routers."""

from __future__ import annotations

from collections.abc import Generator

import sqlite3

from app.database import get_connection


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Open one SQLite connection per request and always close it."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
