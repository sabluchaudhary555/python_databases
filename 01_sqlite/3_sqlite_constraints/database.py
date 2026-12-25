from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

# Keep the database file inside 3_sqlite_constraints/ regardless of working directory.
DB_PATH = Path(__file__).resolve().parent / "schema_constraints.db"


@contextmanager
def get_connection(
    db_path: Path = DB_PATH,
    *,
    foreign_keys: bool = True,
    manual_tx: bool = False,
) -> Iterator[sqlite3.Connection]:
    """Open a configured SQLite connection, handle commits/rollbacks, and close it."""
    if manual_tx:
        # isolation_level=None enables autocommit so PRAGMA foreign_keys = OFF
        # runs outside a transaction and explicit BEGIN/COMMIT works properly.
        # (Python 3.12+ also offers autocommit=True for this pattern.)
        conn = sqlite3.connect(db_path, timeout=5.0, isolation_level=None)
    else:
        conn = sqlite3.connect(db_path, timeout=5.0)

    # Access columns by name (row["col"]) as well as position (row[0]).
    conn.row_factory = sqlite3.Row
    # Foreign keys are OFF by default in SQLite; set them on every connection.
    conn.execute(f"PRAGMA foreign_keys = {'ON' if foreign_keys else 'OFF'};")

    try:
        if manual_tx:
            yield conn
        else:
            # `with conn:` commits on success and rolls back on exception (does NOT close).
            with conn:
                yield conn
    finally:
        # Explicitly close to release file locks.
        conn.close()


def print_header(title: str) -> None:
    """Print a clean section separator in terminal output."""
    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)