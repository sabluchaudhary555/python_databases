from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("03. STRICT Tables (SQLite 3.37+)")

    if sqlite3.sqlite_version_info < (3, 37, 0):
        print(f"STRICT tables require SQLite 3.37+, found {sqlite3.sqlite_version}.")
        return

    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS strict_products;")
        conn.execute("DROP TABLE IF EXISTS strict_int_pk_note;")

        # STRICT tables ONLY allow these 6 type names:
        #   INT, INTEGER, REAL, TEXT, BLOB, ANY
        # Note: Only exact `INTEGER PRIMARY KEY` is an alias for rowid.
        # `INT PRIMARY KEY` is NOT a rowid alias and won't auto-generate IDs!
        conn.execute(
            """
            CREATE TABLE strict_products (
                id      INTEGER PRIMARY KEY,  -- rowid alias (auto-assigned)
                stock   INT     NOT NULL,     -- strictly integer
                price   REAL    NOT NULL,     -- strictly real (accepts int -> converted to real)
                name    TEXT    NOT NULL,     -- strictly text
                raw_tag BLOB,                 -- strictly blob (or NULL)
                meta    ANY                   -- accepts ANY type without affinity conversion
            ) STRICT;
            """
        )

        # 1. Valid insert (int 100 in REAL column is converted to 100.0).
        conn.execute(
            "INSERT INTO strict_products (stock, price, name, raw_tag, meta) VALUES (?, ?, ?, ?, ?);",
            (10, 100, "Notebook", b"\xde\xad", "42"),
        )
        # Note: `meta ANY` preserves '42' as TEXT (no conversion to integer).
        row = conn.execute(
            """
            SELECT stock, typeof(stock) AS ts,
                   price, typeof(price) AS tp,
                   meta,  typeof(meta)  AS tm
            FROM strict_products;
            """
        ).fetchone()
        print("Valid STRICT insert:")
        print(
            f"  stock={row['stock']} ({row['ts']}), "
            f"price={row['price']} ({row['tp']}), "
            f"meta={row['meta']!r} ({row['tm']})"
        )

        # 2. Test type mismatches and borderline values directly against SQLite.
        print("\nType check experiments on STRICT columns:")
        experiments = [
            ("stock (INT) <- 'high'", "stock", "high"),
            ("stock (INT) <- 3.5", "stock", 3.5),
            ("stock (INT) <- 3.0", "stock", 3.0),
            ("stock (INT) <- '42'", "stock", "42"),
            ("price (REAL) <- 'abc'", "price", "abc"),
            ("name (TEXT) <- 123", "name", 123),
            ("raw_tag (BLOB) <- 'text'", "raw_tag", "text"),
        ]

        # Column names are hardcoded from our allow-list above, values use `?`.
        for desc, col, val in experiments:
            payload = {
                "stock": 1,
                "price": 1.0,
                "name": "Sample",
                "raw_tag": b"\x00",
                "meta": None,
            }
            payload[col] = val
            try:
                cur = conn.execute(
                    """
                    INSERT INTO strict_products (stock, price, name, raw_tag, meta)
                    VALUES (:stock, :price, :name, :raw_tag, :meta);
                    """,
                    payload,
                )
                saved = conn.execute(
                    f"SELECT {col}, typeof({col}) FROM strict_products WHERE id = ?;",
                    (cur.lastrowid,),
                ).fetchone()
                print(f"  ACCEPTED | {desc:<26} -> stored {saved[0]!r} ({saved[1]})")
            except sqlite3.IntegrityError as exc:
                print(f"  REJECTED | {desc:<26} -> {exc}")

        # 3. `ANY` column accepts every storage class without converting them.
        print("\nANY column stores original types untouched:")
        for val in [None, 7, 2.5, "42", b"bin"]:
            cur = conn.execute(
                "INSERT INTO strict_products (stock, price, name, meta) VALUES (1, 1.0, 'AnyTest', ?);",
                (val,),
            )
            saved = conn.execute(
                "SELECT meta, typeof(meta) FROM strict_products WHERE id = ?;",
                (cur.lastrowid,),
            ).fetchone()
            print(f"  input={val!r:<8} -> stored={saved[0]!r:<8} ({saved[1]})")

        # 4. Non-STRICT type names (like VARCHAR) are rejected at CREATE TABLE time.
        print("\nDisallowed type name check:")
        try:
            conn.execute("CREATE TABLE bad_strict (city VARCHAR(50)) STRICT;")
        except sqlite3.OperationalError as exc:
            print(f"  REJECTED VARCHAR(50) in STRICT table: {exc}")


if __name__ == "__main__":
    run()