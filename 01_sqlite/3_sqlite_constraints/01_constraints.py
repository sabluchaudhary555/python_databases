from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("01. Core Column & Table Constraints")

    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS enrollments;")
        conn.execute("DROP TABLE IF EXISTS accounts;")

        # Demonstrate column-level constraints plus a named table-level CHECK.
        conn.execute(
            """
            CREATE TABLE accounts (
                id           INTEGER PRIMARY KEY,
                email        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
                nickname     TEXT    UNIQUE,
                age          INTEGER CHECK (age >= 18),
                plan         TEXT    NOT NULL DEFAULT 'free'
                                     CHECK (plan IN ('free', 'pro', 'team')),
                discount_pct INTEGER NOT NULL DEFAULT 0
                                     CHECK (discount_pct BETWEEN 0 AND 50),
                created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
                -- Table-level named constraint spanning multiple columns.
                CONSTRAINT chk_pro_min_age
                    CHECK (plan != 'pro' OR age IS NULL OR age >= 21)
            );
            """
        )

        # 1. Valid insert using DEFAULT values for plan, discount_pct, created_at.
        conn.execute(
            "INSERT INTO accounts (email, nickname, age) VALUES (?, ?, ?);",
            ("a@example.com", None, 20),
        )
        # 2. UNIQUE allows multiple NULLs; CHECK allows NULL (rejects only FALSE).
        conn.execute(
            "INSERT INTO accounts (email, nickname, age) VALUES (?, ?, ?);",
            ("b@example.com", None, None),
        )
        # 3. Valid 'pro' account meeting the named table-level CHECK (age >= 21).
        conn.execute(
            "INSERT INTO accounts (email, nickname, age, plan) VALUES (?, ?, ?, ?);",
            ("pro@example.com", "pro_user", 25, "pro"),
        )

        print("Inserted valid accounts (defaults + multiple NULLs):")
        for row in conn.execute(
            "SELECT id, email, nickname, age, plan, discount_pct, created_at FROM accounts;"
        ):
            print(f"  {dict(row)}")

        # 4. Trigger every constraint violation and inspect SQLite's error messages.
        print("\nConstraint violation checks:")
        bad_rows = [
            ("Duplicate email (NOCASE)", ("A@EXAMPLE.COM", "ace", 25, "free")),
            ("Duplicate nickname", ("x@example.com", "pro_user", 25, "free")),
            ("NULL in NOT NULL email", (None, "noname", 25, "free")),
            ("Age below 18", ("kid@example.com", "kid", 15, "free")),
            ("Pro plan under 21", ("y@example.com", "youngpro", 20, "pro")),
            ("Invalid plan value", ("z@example.com", "vipuser", 30, "vip")),
        ]
        for label, values in bad_rows:
            try:
                conn.execute(
                    "INSERT INTO accounts (email, nickname, age, plan) VALUES (?, ?, ?, ?);",
                    values,
                )
            except sqlite3.IntegrityError as exc:
                print(f"  REJECTED | {label:<26} -> {exc}")

        # 5. COLLATE NOCASE folds ASCII letters only (A-Z <-> a-z), not non-ASCII letters.
        conn.execute("INSERT INTO accounts (email, age) VALUES (?, ?);", ("café@example.com", 22))
        conn.execute("INSERT INTO accounts (email, age) VALUES (?, ?);", ("CAFÉ@example.com", 22))
        non_ascii_count = conn.execute(
            "SELECT COUNT(*) FROM accounts WHERE email IN ('café@example.com', 'CAFÉ@example.com');"
        ).fetchone()[0]
        print(f"\nCOLLATE NOCASE ASCII-only check: stored {non_ascii_count} rows for café/CAFÉ.")

        # 6. Composite PRIMARY KEY and composite UNIQUE as table constraints.
        conn.execute(
            """
            CREATE TABLE enrollments (
                student_id INTEGER NOT NULL,
                course_id  INTEGER NOT NULL,
                seat_code  TEXT    NOT NULL,
                PRIMARY KEY (student_id, course_id),
                UNIQUE (course_id, seat_code)
            );
            """
        )
        conn.execute("INSERT INTO enrollments VALUES (1, 101, 'A1');")
        # Same student in a different course with same seat label is valid.
        conn.execute("INSERT INTO enrollments VALUES (1, 102, 'A1');")

        print("\nComposite PRIMARY KEY / UNIQUE checks:")
        for desc, vals in [
            ("Duplicate (student_id, course_id)", (1, 101, "A2")),
            ("Duplicate (course_id, seat_code)", (2, 101, "A1")),
        ]:
            try:
                conn.execute("INSERT INTO enrollments VALUES (?, ?, ?);", vals)
            except sqlite3.IntegrityError as exc:
                print(f"  REJECTED | {desc:<34} -> {exc}")


if __name__ == "__main__":
    run()