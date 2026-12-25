from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("02. rowid, AUTOINCREMENT, INT PK Trap & WITHOUT ROWID")

    with get_connection() as conn:
        for tbl in ("notes_plain", "items_rowid", "logs_autoinc", "int_pk_trap", "kv_store"):
            conn.execute(f"DROP TABLE IF EXISTS {tbl};")

        # 1. Ordinary tables have a hidden 64-bit integer `rowid`.
        conn.execute("CREATE TABLE notes_plain (body TEXT NOT NULL);")
        conn.executemany(
            "INSERT INTO notes_plain (body) VALUES (?);",
            [("First note",), ("Second note",)],
        )
        print("Hidden rowid on ordinary table:")
        for row in conn.execute("SELECT rowid, body FROM notes_plain;"):
            print(f"  rowid={row['rowid']} | body={row['body']!r}")

        # 2. `INTEGER PRIMARY KEY` aliases rowid; deleting the last row allows ID reuse.
        conn.execute("CREATE TABLE items_rowid (id INTEGER PRIMARY KEY, label TEXT NOT NULL);")
        conn.executemany(
            "INSERT INTO items_rowid (label) VALUES (?);",
            [("A",), ("B",), ("C",)],
        )
        conn.execute("DELETE FROM items_rowid WHERE id = 3;")
        cur = conn.execute("INSERT INTO items_rowid (label) VALUES ('D');")
        print(f"\nINTEGER PRIMARY KEY after deleting id=3 -> new row got id={cur.lastrowid} (reused!)")
        print(
            "  Current rows:",
            [
                (r["rowid"], r["id"], r["label"])
                for r in conn.execute("SELECT rowid AS rowid, id, label FROM items_rowid;")
            ],
        )

        # 3. `AUTOINCREMENT` prevents reuse and tracks max assigned ID in `sqlite_sequence`.
        conn.execute(
            "CREATE TABLE logs_autoinc (id INTEGER PRIMARY KEY AUTOINCREMENT, msg TEXT NOT NULL);"
        )
        conn.executemany(
            "INSERT INTO logs_autoinc (msg) VALUES (?);",
            [("Start",), ("Run",), ("Stop",)],
        )
        conn.execute("DELETE FROM logs_autoinc WHERE id = 3;")
        cur = conn.execute("INSERT INTO logs_autoinc (msg) VALUES ('Restart');")
        seq = conn.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'logs_autoinc';"
        ).fetchone()["seq"]
        print(
            f"\nAUTOINCREMENT after deleting id=3 -> new row got id={cur.lastrowid} "
            f"(not reused; sqlite_sequence.seq={seq})"
        )

        # 4. Trap: `INT PRIMARY KEY` (not exact `INTEGER`) is NOT a rowid alias
        #    and can even store NULL in ordinary tables unless NOT NULL is added.
        conn.execute("CREATE TABLE int_pk_trap (id INT PRIMARY KEY, label TEXT NOT NULL);")
        conn.execute("INSERT INTO int_pk_trap (id, label) VALUES (NULL, 'orphan_pk');")
        trap_row = conn.execute("SELECT rowid, id, label FROM int_pk_trap;").fetchone()
        print(
            f"\nINT PRIMARY KEY trap: rowid={trap_row['rowid']}, "
            f"id={trap_row['id']!r}, label={trap_row['label']!r}"
        )

        # 5. `WITHOUT ROWID` stores rows directly in the PK B-tree (great for text/composite PKs).
        conn.execute(
            "CREATE TABLE kv_store (key TEXT PRIMARY KEY, val TEXT NOT NULL) WITHOUT ROWID;"
        )
        conn.executemany(
            "INSERT INTO kv_store (key, val) VALUES (?, ?);",
            [("theme", "dark"), ("locale", "en_IN")],
        )
        print("\nWITHOUT ROWID checks:")
        try:
            conn.execute("SELECT rowid FROM kv_store;").fetchall()
        except sqlite3.OperationalError as exc:
            print(f"  No hidden rowid column: {exc}")

        try:
            # WITHOUT ROWID tables automatically enforce NOT NULL on primary key columns.
            conn.execute("INSERT INTO kv_store (key, val) VALUES (NULL, 'oops');")
        except sqlite3.IntegrityError as exc:
            print(f"  NULL PK rejected automatically: {exc}")

        try:
            conn.execute(
                "CREATE TABLE bad_wr (id INTEGER PRIMARY KEY AUTOINCREMENT) WITHOUT ROWID;"
            )
        except sqlite3.OperationalError as exc:
            print(f"  AUTOINCREMENT disallowed on WITHOUT ROWID: {exc}")


if __name__ == "__main__":
    run()