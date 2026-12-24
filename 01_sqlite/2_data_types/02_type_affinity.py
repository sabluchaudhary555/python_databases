from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("02. Type Affinity Rules & VARCHAR Quirk")

    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS affinity_demo;")
        conn.execute("DROP TABLE IF EXISTS varchar_checked;")

        # SQLite determines a column's affinity by checking its declared type
        # against these 5 rules IN ORDER (first match wins):
        #   1. Contains "INT"                       -> INTEGER affinity
        #   2. Contains "CHAR", "CLOB", or "TEXT"   -> TEXT affinity
        #   3. Contains "BLOB" or no declared type  -> BLOB (NONE) affinity
        #   4. Contains "REAL", "FLOA", or "DOUB"   -> REAL affinity
        #   5. Anything else                        -> NUMERIC affinity
        conn.execute(
            """
            CREATE TABLE affinity_demo (
                input_label TEXT,
                c_int       BIGINT,            -- Rule 1: contains INT -> INTEGER
                c_text      VARCHAR(5),        -- Rule 2: contains CHAR -> TEXT (5 NOT enforced!)
                c_blob      BLOB,              -- Rule 3: BLOB -> NONE (no conversion)
                c_untyped,                     -- Rule 3: no type -> NONE (no conversion)
                c_real      DOUBLE PRECISION,  -- Rule 4: contains DOUB -> REAL
                c_num       DECIMAL(10, 2),    -- Rule 5: fallback -> NUMERIC
                c_point     POINT,             -- Rule 1 trap: "POINT" contains "INT" -> INTEGER!
                c_bool      BOOLEAN,           -- Rule 5: fallback -> NUMERIC
                c_date      DATE               -- Rule 5: fallback -> NUMERIC
            );
            """
        )

        test_values = [
            ("string '42'", "42"),
            ("string '42.0'", "42.0"),
            ("string '42.75'", "42.75"),
            ("string 'abc'", "abc"),
            ("int 99", 99),
            ("float 1.5", 1.5),
            ("float 5.0", 5.0),
            ("bytes b'hi'", b"hi"),
        ]

        for label, value in test_values:
            conn.execute(
                """
                INSERT INTO affinity_demo VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (label, value, value, value, value, value, value, value, value, value),
            )

        rows = conn.execute(
            """
            SELECT
                input_label,
                typeof(c_int)     AS t_int,
                typeof(c_text)    AS t_text,
                typeof(c_blob)    AS t_blob,
                typeof(c_untyped) AS t_untyped,
                typeof(c_real)    AS t_real,
                typeof(c_num)     AS t_num,
                typeof(c_point)   AS t_point,
                typeof(c_bool)    AS t_bool,
                typeof(c_date)    AS t_date
            FROM affinity_demo;
            """
        ).fetchall()

        print(
            f"{'Input':<16} {'INT':<8} {'TEXT':<8} {'BLOB':<8} {'NONE':<8} "
            f"{'REAL':<8} {'NUM':<8} {'POINT':<8} {'BOOL':<8} {'DATE':<8}"
        )
        print("-" * 92)
        for r in rows:
            print(
                f"{r['input_label']:<16} {r['t_int']:<8} {r['t_text']:<8} {r['t_blob']:<8} "
                f"{r['t_untyped']:<8} {r['t_real']:<8} {r['t_num']:<8} "
                f"{r['t_point']:<8} {r['t_bool']:<8} {r['t_date']:<8}"
            )

        # Notice how VARCHAR(5) accepts a string much longer than 5 characters!
        long_text = "TooLongForFiveChars"
        conn.execute("INSERT INTO affinity_demo (input_label, c_text) VALUES ('long', ?);", (long_text,))
        stored = conn.execute(
            "SELECT c_text, length(c_text) AS len FROM affinity_demo WHERE input_label = 'long';"
        ).fetchone()
        print(f"\nVARCHAR(5) did NOT limit length: stored '{stored['c_text']}' (len={stored['len']})")

        # Proper way to enforce max string length in SQLite: use CHECK (length(...) <= N).
        conn.execute(
            """
            CREATE TABLE varchar_checked (
                short_code TEXT NOT NULL CHECK (length(short_code) <= 5)
            );
            """
        )
        conn.execute("INSERT INTO varchar_checked (short_code) VALUES ('IN001');")
        print("CHECK constraint accepted 'IN001'.")
        try:
            conn.execute("INSERT INTO varchar_checked (short_code) VALUES ('INDIA123');")
        except sqlite3.IntegrityError as exc:
            print(f"CHECK constraint rejected 'INDIA123': {exc}")


if __name__ == "__main__":
    run()