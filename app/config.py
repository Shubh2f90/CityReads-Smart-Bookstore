"""Application settings loaded from environment variables.

No secrets are hardcoded. For this MVP the only setting is the SQLite file path.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def get_database_path() -> Path:
    """Return the SQLite database path.

    Override in tests or local runs with DATABASE_PATH.
    Default: <project>/data/bookstore.db
    """
    raw = os.getenv("DATABASE_PATH")
    if raw:
        return Path(raw)
    return BASE_DIR / "data" / "bookstore.db"
