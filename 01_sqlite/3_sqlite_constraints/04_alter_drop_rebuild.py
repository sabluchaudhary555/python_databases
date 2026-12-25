from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def get_columns(conn: sqlite3.Connection, table_name: str) -> list[str]:
    """Return column names from PRAGMA table_info."""
    return [row["name"] for row in conn.execute(f"PRAGMA table_info({table_name});")]


def run() -> None:
    print_header("04. ALTER TABLE, DROP TABLE & Safe Rebuild Pattern")

    # Use manual_tx=True (isolation_level=None) so PRAGMA foreign_keys = OFF
    # can run outside any active transaction before the rebuild BEGIN block.
    with get_connection(foreign_keys=False, manual_tx=True) as conn:
        for tbl in ("item_logs", "items_new", "items_v1", "legacy_items", "scratch_table"):
            conn.execute(f"DROP TABLE IF EXISTS {tbl};")

        conn.executescript(
            """
            CREATE TABLE legacy_items (
                id        INTEGER PRIMARY KEY,
                title     TEXT,
                temp_note TEXT,
                old_code  TEXT UNIQUE,
                old_price TEXT DEFAULT '0'
            );
            INSERT INTO legacy_items (id, title, temp_note, old_code, old_price) VALUES
                (1, 'Notebook', 'draft', 'NB-1', '12000'),
                (2, 'Pen',      'check', 'PN-1', '1500');

            -- Child table referencing the table we will rename & later rebuild.
            CREATE TABLE item_logs (
                id      INTEGER PRIMARY KEY,
                item_id INTEGER NOT NULL REFERENCES legacy_items(id),
                note    TEXT    NOT NULL
            );
            INSERT INTO item_logs (item_id, note) VALUES
                (1, 'initial stock'),
                (2, 'verified');

            CREATE TABLE scratch_table (x INTEGER);
            """
        )

        # 1. DROP TABLE IF EXISTS
        conn.execute("DROP TABLE IF EXISTS scratch_table;")
        conn.execute("DROP TABLE IF EXISTS does_not_exist;")
        print("DROP TABLE IF EXISTS completed cleanly.")

        # 2. ALTER TABLE: RENAME TABLE, RENAME COLUMN, ADD COLUMN
        conn.execute("ALTER TABLE legacy_items RENAME TO items_v1;")
        conn.execute("ALTER TABLE items_v1 RENAME COLUMN title TO label;")
        conn.execute("ALTER TABLE items_v1 ADD COLUMN qty INTEGER NOT NULL DEFAULT 0;")
        print("Columns after RENAME/ADD:", get_columns(conn, "items_v1"))

        # Check ALTER TABLE ADD COLUMN restrictions.
        print("\nALTER TABLE restrictions:")
        for desc, sql in [
            ("NOT NULL without default", "ALTER TABLE items_v1 ADD COLUMN sku TEXT NOT NULL;"),
            ("UNIQUE column", "ALTER TABLE items_v1 ADD COLUMN barcode TEXT UNIQUE;"),
            ("PRIMARY KEY column", "ALTER TABLE items_v1 ADD COLUMN pk2 INTEGER PRIMARY KEY;"),
        ]:
            try:
                conn.execute(sql)
            except sqlite3.OperationalError as exc:
                print(f"  REJECTED | {desc:<26} -> {exc}")

        # 3. DROP COLUMN (requires SQLite 3.35+)
        if sqlite3.sqlite_version_info >= (3, 35, 0):
            conn.execute("ALTER TABLE items_v1 DROP COLUMN temp_note;")
            print("\nColumns after DROP COLUMN temp_note:", get_columns(conn, "items_v1"))

            try:
                conn.execute("ALTER TABLE items_v1 DROP COLUMN old_code;")
            except sqlite3.OperationalError as exc:
                print(f"  Cannot drop UNIQUE column 'old_code': {exc}")
        else:
            print(f"\nSkipping DROP COLUMN (needs SQLite 3.35+, found {sqlite3.sqlite_version}).")

        # 4. Full safe table rebuild pattern (required when changing column types
        #    or adding NOT NULL / CHECK / UNIQUE constraints to existing columns).
        print("\nRunning atomic table rebuild (old_price TEXT -> price_paise INTEGER):")
        strict_clause = "STRICT" if sqlite3.sqlite_version_info >= (3, 37, 0) else ""

        # Foreign keys are already OFF (and outside a transaction).
        conn.execute("BEGIN;")
        try:
            conn.execute(
                f"""
                CREATE TABLE items_new (
                    id          INTEGER PRIMARY KEY,
                    label       TEXT    NOT NULL,
                    qty         INTEGER NOT NULL DEFAULT 0 CHECK (qty >= 0),
                    price_paise INTEGER NOT NULL DEFAULT 0 CHECK (price_paise >= 0)
                ) {strict_clause};
                """
            )
            conn.execute(
                """
                INSERT INTO items_new (id, label, qty, price_paise)
                SELECT id, COALESCE(label, 'Unnamed'), qty, CAST(old_price AS INTEGER)
                FROM items_v1;
                """
            )
            conn.execute("DROP TABLE items_v1;")
            conn.execute("ALTER TABLE items_new RENAME TO items_v1;")

            broken_fks = conn.execute("PRAGMA foreign_key_check;").fetchall()
            if broken_fks:
                raise RuntimeError(f"Foreign key check failed: {[dict(r) for r in broken_fks]}")

            conn.execute("COMMIT;")
            print("  Rebuild committed; foreign_key_check passed with 0 errors.")
        except Exception:
            conn.execute("ROLLBACK;")
            raise
        finally:
            conn.execute("PRAGMA foreign_keys = ON;")

        print("  Final items_v1 schema:", [dict(r) for r in conn.execute("PRAGMA table_info(items_v1);")])
        print(
            "  Joined child logs    :",
            [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT l.id, i.label, i.price_paise, l.note
                    FROM item_logs l
                    JOIN items_v1 i ON i.id = l.item_id
                    ORDER BY l.id;
                    """
                )
            ],
        )

        # Confirm foreign key enforcement is active again after rebuild.
        try:
            conn.execute("INSERT INTO item_logs (item_id, note) VALUES (999, 'orphan');")
        except sqlite3.IntegrityError as exc:
            print(f"  FK enforcement active again: {exc}")


if __name__ == "__main__":
    run()