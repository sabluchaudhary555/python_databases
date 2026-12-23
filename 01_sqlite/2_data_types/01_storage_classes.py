from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header(f"01. Storage Classes (SQLite {sqlite3.sqlite_version})")

    with get_connection() as conn:
        # Drop and recreate so this script stays safely re-runnable.
        conn.execute("DROP TABLE IF EXISTS storage_demo;")

        # Every value stored in SQLite has one of 5 storage classes:
        #   NULL    <-> Python None
        #   INTEGER <-> Python int   (signed, up to 8 bytes)
        #   REAL    <-> Python float (8-byte IEEE 754 float)
        #   TEXT    <-> Python str   (UTF-8 or UTF-16)
        #   BLOB    <-> Python bytes (raw binary data)
        # Notice `dynamic_val` has no declared type, so it accepts any storage class.
        conn.execute(
            """
            CREATE TABLE storage_demo (
                id          INTEGER PRIMARY KEY,
                label       TEXT NOT NULL,
                dynamic_val
            );
            """
        )

        samples = [
            ("Missing value", None),
            ("Whole number", 42),
            ("Decimal number", 3.14159),
            ("String text", "Hello SQLite"),
            ("Raw bytes", b"\x01\x02\xab"),
        ]

        # All five different Python types go into the SAME column (`dynamic_val`).
        conn.executemany(
            "INSERT INTO storage_demo (label, dynamic_val) VALUES (?, ?);",
            samples,
        )

        print("Dynamic typing in a single column:")
        rows = conn.execute(
            "SELECT label, dynamic_val, typeof(dynamic_val) AS sql_type FROM storage_demo;"
        ).fetchall()
        for row in rows:
            py_type = type(row["dynamic_val"]).__name__
            print(
                f"  {row['label']:<15} | value={row['dynamic_val']!r:<18} "
                f"| sql_type={row['sql_type']:<7} | py_type={py_type}"
            )

        # SQLite INTEGER is signed 64-bit: range -(2^63) to (2^63 - 1).
        print("\n64-bit signed INTEGER boundary check:")
        max_int64 = (2**63) - 1
        min_int64 = -(2**63)
        conn.execute(
            "INSERT INTO storage_demo (label, dynamic_val) VALUES (?, ?), (?, ?);",
            ("Max int64", max_int64, "Min int64", min_int64),
        )
        print(f"  Stored max int64 OK: {max_int64}")
        print(f"  Stored min int64 OK: {min_int64}")

        # Values outside signed 64-bit range raise OverflowError in Python's sqlite3.
        too_big = 2**63
        try:
            conn.execute(
                "INSERT INTO storage_demo (label, dynamic_val) VALUES (?, ?);",
                ("Overflow", too_big),
            )
        except OverflowError as exc:
            print(f"  Rejected 2^63 ({too_big}): {exc}")


if __name__ == "__main__":
    run()