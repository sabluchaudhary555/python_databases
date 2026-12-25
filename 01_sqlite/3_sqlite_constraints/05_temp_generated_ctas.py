from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("05. TEMP Tables, Generated Columns & CTAS")

    # ------------------------------------------------------------------
    # PART A: Temporary tables (visible only to their own connection)
    # ------------------------------------------------------------------
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TEMP TABLE session_cart (
                item TEXT    NOT NULL,
                qty  INTEGER NOT NULL CHECK (qty > 0)
            );
            """
        )
        conn.executemany(
            "INSERT INTO session_cart (item, qty) VALUES (?, ?);",
            [("Pen", 2), ("Notebook", 1)],
        )
        temp_tables = [
            r["name"] for r in conn.execute("SELECT name FROM sqlite_temp_master WHERE type='table';")
        ]
        print(f"TEMP tables visible in creating connection: {temp_tables}")
        print(
            "  Rows inside session_cart:",
            [dict(r) for r in conn.execute("SELECT * FROM session_cart;")],
        )

        # Verify another open connection cannot see `session_cart`.
        with get_connection() as other_conn:
            try:
                other_conn.execute("SELECT * FROM session_cart;").fetchall()
            except sqlite3.OperationalError as exc:
                print(f"  Hidden from second connection: {exc}")

    # Verify the temp table vanished once the first connection closed.
    with get_connection() as fresh_conn:
        try:
            fresh_conn.execute("SELECT * FROM session_cart;").fetchall()
        except sqlite3.OperationalError as exc:
            print(f"  Dropped automatically on close: {exc}")

    # ------------------------------------------------------------------
    # PART B: Generated columns (SQLite 3.31+)
    #   VIRTUAL (default): calculated on read, takes no disk space.
    #   STORED           : calculated on write, stored on disk.
    # ------------------------------------------------------------------
    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS order_lines_backup;")
        conn.execute("DROP TABLE IF EXISTS order_lines;")

        if sqlite3.sqlite_version_info < (3, 31, 0):
            print(f"\nGenerated columns require SQLite 3.31+, found {sqlite3.sqlite_version}.")
            return

        conn.execute(
            """
            CREATE TABLE order_lines (
                id          INTEGER PRIMARY KEY,
                item        TEXT    NOT NULL,
                price_paise INTEGER NOT NULL CHECK (price_paise >= 0),
                qty         INTEGER NOT NULL CHECK (qty > 0),
                subtotal    INTEGER GENERATED ALWAYS AS (price_paise * qty) VIRTUAL,
                gst_18      INTEGER GENERATED ALWAYS AS ((price_paise * qty * 18) / 100) STORED,
                grand_total INTEGER GENERATED ALWAYS AS (
                                price_paise * qty + (price_paise * qty * 18) / 100
                            ) VIRTUAL
            );
            """
        )

        conn.execute(
            "INSERT INTO order_lines (item, price_paise, qty) VALUES (?, ?, ?);",
            ("Notebook", 10000, 3),  # INR 100.00 * 3
        )
        line = dict(conn.execute("SELECT * FROM order_lines;").fetchone())
        print("\nGenerated columns (initial insert):")
        print(f"  {line}")

        # Direct inserts into generated columns are rejected.
        try:
            conn.execute(
                "INSERT INTO order_lines (item, price_paise, qty, subtotal) VALUES ('Pen', 1000, 1, 999);"
            )
        except sqlite3.OperationalError as exc:
            print(f"  Direct insert into VIRTUAL column blocked: {exc}")

        # Updating base columns automatically updates VIRTUAL and STORED outputs.
        conn.execute("UPDATE order_lines SET qty = 5 WHERE item = 'Notebook';")
        updated = dict(conn.execute("SELECT * FROM order_lines;").fetchone())
        print(f"  After UPDATE qty=5: {updated}")

        # Use table_xinfo (not table_info) to see generated columns (`hidden`: 2=VIRTUAL, 3=STORED).
        print("\nPRAGMA table_xinfo(order_lines) generated column flags:")
        for col in conn.execute("PRAGMA table_xinfo(order_lines);"):
            kind = {0: "regular", 2: "VIRTUAL", 3: "STORED"}.get(col["hidden"], str(col["hidden"]))
            print(f"  {col['name']:<12} | type={col['type']:<7} | kind={kind}")

        # ------------------------------------------------------------------
        # PART C: CREATE TABLE ... AS SELECT (CTAS)
        # Copies rows only — does NOT copy PK, NOT NULL, DEFAULT, CHECK, or indexes.
        # ------------------------------------------------------------------
        conn.execute(
            """
            CREATE TABLE order_lines_backup AS
            SELECT id, item, price_paise, qty, grand_total
            FROM order_lines;
            """
        )
        print("\nCTAS (order_lines_backup) schema check (notice notnull=0, pk=0):")
        for col in conn.execute("PRAGMA table_info(order_lines_backup);"):
            print(
                f"  {col['name']:<12} | type={col['type']:<7} | notnull={col['notnull']} | pk={col['pk']}"
            )

        # Prove constraints were not copied by inserting NULL into `item` and duplicate `id`.
        conn.execute(
            "INSERT INTO order_lines_backup (id, item, price_paise, qty, grand_total) VALUES (1, NULL, -10, 0, 0);"
        )
        ctas_count = conn.execute("SELECT COUNT(*) FROM order_lines_backup;").fetchone()[0]
        print(f"  Backup accepted duplicate id & NULL item (rows={ctas_count}).")


if __name__ == "__main__":
    run()