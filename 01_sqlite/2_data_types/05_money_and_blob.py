from __future__ import annotations

import json
import sqlite3

from database import get_connection, print_header


def format_inr(paise: int) -> str:
    """Format integer paise as exact INR text without floating-point rounding."""
    sign = "-" if paise < 0 else ""
    rupees, rem_paise = divmod(abs(paise), 100)
    # Using "INR" avoids encoding errors on non-UTF-8 Windows consoles (CP1252).
    # You can use "₹" if your terminal uses UTF-8 (`PYTHONUTF8=1`).
    return f"{sign}INR {rupees}.{rem_paise:02d}"


def run() -> None:
    print_header("05. Money (INTEGER Paise), BLOB & JSON-as-TEXT")

    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS wallet_tx;")
        conn.execute("DROP TABLE IF EXISTS files_demo;")
        conn.execute("DROP TABLE IF EXISTS settings_json;")

        # ------------------------------------------------------------------
        # PART A: Money — avoid REAL/float rounding bugs by storing smallest unit
        # In INR: 1 Rupee = 100 Paise (so INR 199.50 is stored as integer 19950).
        # ------------------------------------------------------------------
        float_check = conn.execute("SELECT 0.1 + 0.2, (0.1 + 0.2) = 0.3;").fetchone()
        print("Why NOT to store money as REAL:")
        print(f"  SQLite 0.1 + 0.2       = {float_check[0]!r}")
        print(f"  Is (0.1 + 0.2) == 0.3? -> {bool(float_check[1])}")

        conn.execute(
            """
            CREATE TABLE wallet_tx (
                id           INTEGER PRIMARY KEY,
                item         TEXT    NOT NULL,
                amount_paise INTEGER NOT NULL CHECK (amount_paise >= 0)
            ) STRICT;
            """
        )

        # Store 10 paise + 20 paise = 30 paise (exact integer math!) and a real purchase.
        conn.executemany(
            "INSERT INTO wallet_tx (item, amount_paise) VALUES (?, ?);",
            [
                ("Micro test A", 10),
                ("Micro test B", 20),
                ("Book purchase", 19950),  # INR 199.50
                ("Coffee", 7525),          # INR 75.25
            ],
        )

        total_paise = conn.execute("SELECT SUM(amount_paise) FROM wallet_tx;").fetchone()[0]
        micro_sum = conn.execute(
            "SELECT SUM(amount_paise) FROM wallet_tx WHERE item LIKE 'Micro%';"
        ).fetchone()[0]
        print("\nExact integer arithmetic with paise:")
        print(f"  10 + 20 paise == 30?   -> {micro_sum == 30} ({format_inr(micro_sum)})")
        print(f"  Total transactions     -> {total_paise} paise ({format_inr(total_paise)})")

        # ------------------------------------------------------------------
        # PART B: BLOB — raw binary bytes (bytes in Python)
        # Best practice: keep small binary payloads in DB; for large files
        # (videos/images/PDFs), save the file on disk and store its path as TEXT.
        # ------------------------------------------------------------------
        conn.execute(
            """
            CREATE TABLE files_demo (
                id        INTEGER PRIMARY KEY,
                filename  TEXT    NOT NULL,
                mime_type TEXT    NOT NULL,
                content   BLOB    NOT NULL
            ) STRICT;
            """
        )

        png_header = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        conn.execute(
            "INSERT INTO files_demo (filename, mime_type, content) VALUES (?, ?, ?);",
            ("sample_header.png", "image/png", png_header),
        )

        blob_row = conn.execute(
            """
            SELECT filename, content, typeof(content) AS t,
                   length(content) AS byte_len, hex(content) AS hex_view
            FROM files_demo;
            """
        ).fetchone()
        print("\nBLOB storage check:")
        print(f"  File           : {blob_row['filename']}")
        print(f"  SQL type       : {blob_row['t']} | Python type: {type(blob_row['content']).__name__}")
        print(f"  Length         : {blob_row['byte_len']} bytes")
        print(f"  Hex            : {blob_row['hex_view']}")
        print(f"  Round-trip OK? : {blob_row['content'] == png_header}")

        # ------------------------------------------------------------------
        # PART C: JSON stored as TEXT (preview — full JSON queries come in Part 8)
        # ------------------------------------------------------------------
        if sqlite3.sqlite_version_info >= (3, 38, 0):
            check_json = "CHECK (json_valid(payload))"
        else:
            check_json = ""

        conn.execute(
            f"""
            CREATE TABLE settings_json (
                id      INTEGER PRIMARY KEY,
                profile TEXT    NOT NULL,
                payload TEXT    NOT NULL {check_json}
            ) STRICT;
            """
        )

        prefs = {"theme": "dark", "language": "en_IN", "notifications": True}
        conn.execute(
            "INSERT INTO settings_json (profile, payload) VALUES (?, ?);",
            ("default", json.dumps(prefs)),
        )

        raw_json = conn.execute(
            "SELECT payload FROM settings_json WHERE profile = 'default';"
        ).fetchone()["payload"]
        print("\nJSON stored as TEXT:")
        print(f"  Stored text    : {raw_json}")
        print(f"  Loaded dict    : {json.loads(raw_json)}")

        if check_json:
            try:
                conn.execute(
                    "INSERT INTO settings_json (profile, payload) VALUES ('broken', '{bad json}');"
                )
            except sqlite3.IntegrityError as exc:
                print(f"  Rejected bad JSON via json_valid(): {exc}")


if __name__ == "__main__":
    run()