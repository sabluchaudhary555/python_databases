from __future__ import annotations

from datetime import datetime, timezone
import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("04. Booleans & Date/Time Storage Formats")

    with get_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS user_flags;")
        conn.execute("DROP TABLE IF EXISTS events;")

        # ------------------------------------------------------------------
        # PART A: Booleans (no separate BOOL storage class in SQLite)
        # Use INTEGER with CHECK (col IN (0, 1)). SQL literals TRUE/FALSE
        # are aliases for 1 and 0 in modern SQLite.
        # ------------------------------------------------------------------
        conn.execute(
            """
            CREATE TABLE user_flags (
                id        INTEGER PRIMARY KEY,
                username  TEXT    NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                is_admin  INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1))
            ) STRICT;
            """
        )

        # Python bools map to 1 (True) and 0 (False) automatically.
        conn.execute(
            "INSERT INTO user_flags (username, is_active, is_admin) VALUES (?, ?, ?);",
            ("alice", True, False),
        )
        # SQL TRUE / FALSE keywords also store integer 1 / 0.
        conn.execute(
            "INSERT INTO user_flags (username, is_active, is_admin) VALUES ('bob', TRUE, TRUE);"
        )

        print("Booleans stored as INTEGER (0/1):")
        for row in conn.execute(
            "SELECT username, is_active, typeof(is_active) AS t_active, is_admin FROM user_flags;"
        ):
            print(
                f"  {row['username']:<6} | raw={row['is_active']} ({row['t_active']}) "
                f"| py_bool={bool(row['is_active'])} | admin={bool(row['is_admin'])}"
            )

        # CHECK constraint prevents invalid boolean values such as 2.
        try:
            conn.execute(
                "INSERT INTO user_flags (username, is_active) VALUES ('charlie', 2);"
            )
        except sqlite3.IntegrityError as exc:
            print(f"  Rejected is_active=2: {exc}")

        # ------------------------------------------------------------------
        # PART B: Date & Time (3 standard SQLite storage formats)
        #   1. ISO-8601 TEXT : 'YYYY-MM-DD HH:MM:SS' (human-readable, sortable in UTC)
        #   2. Unix INTEGER  : seconds since 1970-01-01 00:00:00 UTC (compact, fast math)
        #   3. Julian REAL   : days since noon Nov 24, 4714 BC (easy day-difference math)
        #
        # Note: Python 3.12+ deprecated the default sqlite3 datetime adapters/converters,
        # so converting to/from ISO strings or Unix ints explicitly is safer.
        # ------------------------------------------------------------------
        conn.execute(
            """
            CREATE TABLE events (
                id           INTEGER PRIMARY KEY,
                title        TEXT    NOT NULL,
                event_iso    TEXT    NOT NULL,
                event_unix   INTEGER NOT NULL,
                event_julian REAL    NOT NULL
            ) STRICT;
            """
        )

        # Always store timestamps in UTC; convert to local time only when displaying.
        now_utc = datetime(2026, 12, 23, 4, 0, 0, tzinfo=timezone.utc)  # 09:30 IST
        iso_str = now_utc.strftime("%Y-%m-%d %H:%M:%S")
        unix_ts = int(now_utc.timestamp())

        conn.execute(
            """
            INSERT INTO events (title, event_iso, event_unix, event_julian)
            VALUES (?, ?, ?, julianday(?));
            """,
            ("SQLite Study Session", iso_str, unix_ts, iso_str),
        )

        print("\nSame timestamp stored in all 3 SQLite formats:")
        ev = conn.execute(
            """
            SELECT
                title,
                event_iso,
                event_unix,
                event_julian,
                strftime('%d/%m/%Y %H:%M', event_iso)           AS formatted_utc,
                datetime(event_unix, 'unixepoch', 'localtime')  AS local_time,
                julianday('2026-12-31 04:00:00') - event_julian AS days_left_in_year
            FROM events;
            """
        ).fetchone()
        print(f"  Title             : {ev['title']}")
        print(f"  ISO-8601 TEXT     : {ev['event_iso']}")
        print(f"  Unix INTEGER      : {ev['event_unix']}")
        print(f"  Julian REAL       : {ev['event_julian']}")
        print(f"  Formatted (UTC)   : {ev['formatted_utc']}")
        print(f"  Converted (Local) : {ev['local_time']}")
        print(f"  Days until Dec 31 : {ev['days_left_in_year']:.1f} days")

        # Parse ISO-8601 back into a timezone-aware Python datetime object.
        parsed_dt = datetime.strptime(ev["event_iso"], "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone.utc
        )
        print(f"  Parsed Python dt  : {parsed_dt!r}")


if __name__ == "__main__":
    run()