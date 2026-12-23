from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

# Keep the database file inside 3_data_types/ regardless of working directory.
DB_PATH = Path(__file__).resolve().parent / "data_types.db"


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Open a configured SQLite connection, commit/rollback safely, and close it."""
    conn = sqlite3.connect(db_path, timeout=5.0)
    # Allow accessing columns by name (row["col"]) as well as index (row[0]).
    conn.row_factory = sqlite3.Row
    # Foreign keys are OFF by default in SQLite; enable them on every connection.
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        # `with conn:` commits on success and rolls back on exception (does NOT close).
        with conn:
            yield conn
    finally:
        # Explicitly close the connection to release file locks.
        conn.close()


def print_header(title: str) -> None:
    """Print a clean section separator in terminal output."""
    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)