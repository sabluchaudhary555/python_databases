from __future__ import annotations

import sqlite3

from database import get_connection, print_header


def run() -> None:
    print_header("03. Foreign Keys, Actions, Composite FK & Indexing")

    # ------------------------------------------------------------------
    # PART A: Foreign keys are OFF by default in SQLite!
    # ------------------------------------------------------------------
    with get_connection(foreign_keys=False) as conn:
        fk_state = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        print(f"Default demo connection PRAGMA foreign_keys = {fk_state}")

        conn.execute("DROP TABLE IF EXISTS fk_off_child;")
        conn.execute("DROP TABLE IF EXISTS fk_off_parent;")
        conn.execute("CREATE TABLE fk_off_parent (id INTEGER PRIMARY KEY);")
        conn.execute(
            """
            CREATE TABLE fk_off_child (
                id        INTEGER PRIMARY KEY,
                parent_id INTEGER REFERENCES fk_off_parent(id)
            );
            """
        )
        # Orphan row succeeds silently when foreign_keys = OFF.
        conn.execute("INSERT INTO fk_off_child (parent_id) VALUES (999);")
        violations = conn.execute("PRAGMA foreign_key_check('fk_off_child');").fetchall()
        print(f"  Orphan inserted silently; foreign_key_check caught {len(violations)} violation(s).")

        # Clean up intentional orphan tables so database stays healthy.
        conn.execute("DROP TABLE fk_off_child;")
        conn.execute("DROP TABLE fk_off_parent;")

    # ------------------------------------------------------------------
    # PART B: Enable foreign keys and test all 5 actions
    # ------------------------------------------------------------------
    with get_connection(foreign_keys=True) as conn:
        fk_state = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        print(f"\nEnforced connection PRAGMA foreign_keys = {fk_state}")

        # Drop child tables before parent tables when foreign_keys = ON.
        for tbl in (
            "registrations",
            "course_slots",
            "books_no_action",
            "books_restrict",
            "books_cascade",
            "books_set_null",
            "books_set_default",
            "authors",
        ):
            conn.execute(f"DROP TABLE IF EXISTS {tbl};")

        conn.executescript(
            """
            CREATE TABLE authors (
                id   INTEGER PRIMARY KEY,
                name TEXT    NOT NULL
            );

            -- 1. NO ACTION (default): fails if child rows still exist at statement end.
            CREATE TABLE books_no_action (
                id        INTEGER PRIMARY KEY,
                title     TEXT    NOT NULL,
                author_id INTEGER NOT NULL REFERENCES authors(id) ON DELETE NO ACTION
            );

            -- 2. RESTRICT: fails immediately if parent row is deleted or key updated.
            CREATE TABLE books_restrict (
                id        INTEGER PRIMARY KEY,
                title     TEXT    NOT NULL,
                author_id INTEGER NOT NULL REFERENCES authors(id)
                                  ON DELETE RESTRICT
                                  ON UPDATE RESTRICT
            );

            -- 3. CASCADE: automatically propagates parent deletes and PK updates.
            CREATE TABLE books_cascade (
                id        INTEGER PRIMARY KEY,
                title     TEXT    NOT NULL,
                author_id INTEGER NOT NULL REFERENCES authors(id)
                                  ON DELETE CASCADE
                                  ON UPDATE CASCADE
            );
            -- SQLite does NOT auto-index foreign key columns; add an index manually.
            CREATE INDEX idx_books_cascade_author ON books_cascade(author_id);

            -- 4. SET NULL: clears child reference when parent is deleted.
            CREATE TABLE books_set_null (
                id        INTEGER PRIMARY KEY,
                title     TEXT    NOT NULL,
                author_id INTEGER REFERENCES authors(id) ON DELETE SET NULL
            );

            -- 5. SET DEFAULT: resets child FK to default (0 must exist in authors!).
            CREATE TABLE books_set_default (
                id        INTEGER PRIMARY KEY,
                title     TEXT    NOT NULL,
                author_id INTEGER NOT NULL DEFAULT 0 REFERENCES authors(id) ON DELETE SET DEFAULT
            );

            -- Seed dedicated authors so each action test is isolated.
            INSERT INTO authors (id, name) VALUES
                (0, 'Unknown Author'),
                (1, 'Author A (NO ACTION)'),
                (2, 'Author B (RESTRICT)'),
                (3, 'Author C (CASCADE)'),
                (4, 'Author D (SET NULL)'),
                (5, 'Author E (SET DEFAULT)');

            INSERT INTO books_no_action (title, author_id)   VALUES ('Book A', 1);
            INSERT INTO books_restrict (title, author_id)    VALUES ('Book B', 2);
            INSERT INTO books_cascade (title, author_id)     VALUES ('Book C1', 3), ('Book C2', 3);
            INSERT INTO books_set_null (title, author_id)    VALUES ('Book D', 4);
            INSERT INTO books_set_default (title, author_id) VALUES ('Book E', 5);
            """
        )

        # Test 1: NO ACTION
        try:
            conn.execute("DELETE FROM authors WHERE id = 1;")
        except sqlite3.IntegrityError as exc:
            print(f"  NO ACTION delete blocked  : {exc}")

        # Test 2: RESTRICT (both DELETE and UPDATE)
        for sql in ("DELETE FROM authors WHERE id = 2;", "UPDATE authors SET id = 20 WHERE id = 2;"):
            try:
                conn.execute(sql)
            except sqlite3.IntegrityError as exc:
                print(f"  RESTRICT blocked          : {sql} -> {exc}")

        # Test 3: CASCADE (UPDATE parent id 3 -> 30, then DELETE 30)
        conn.execute("UPDATE authors SET id = 30 WHERE id = 3;")
        updated_ids = [
            r["author_id"] for r in conn.execute("SELECT author_id FROM books_cascade;")
        ]
        conn.execute("DELETE FROM authors WHERE id = 30;")
        remaining = conn.execute("SELECT COUNT(*) FROM books_cascade;").fetchone()[0]
        print(f"  CASCADE update 3 -> 30    : child author_ids={updated_ids}")
        print(f"  CASCADE delete 30         : remaining child rows={remaining}")

        # Test 4: SET NULL
        conn.execute("DELETE FROM authors WHERE id = 4;")
        null_fk = conn.execute("SELECT author_id FROM books_set_null;").fetchone()["author_id"]
        print(f"  SET NULL delete 4         : child author_id={null_fk!r}")

        # Test 5: SET DEFAULT
        conn.execute("DELETE FROM authors WHERE id = 5;")
        default_fk = conn.execute("SELECT author_id FROM books_set_default;").fetchone()["author_id"]
        print(f"  SET DEFAULT delete 5      : child author_id={default_fk} (points to 'Unknown Author')")

        # 6. Composite Foreign Key referencing a composite Primary Key
        conn.executescript(
            """
            CREATE TABLE course_slots (
                dept TEXT NOT NULL,
                code TEXT NOT NULL,
                room TEXT NOT NULL,
                PRIMARY KEY (dept, code)
            );
            CREATE TABLE registrations (
                student TEXT NOT NULL,
                dept    TEXT NOT NULL,
                code    TEXT NOT NULL,
                FOREIGN KEY (dept, code) REFERENCES course_slots(dept, code)
                    ON DELETE CASCADE
            );
            CREATE INDEX idx_reg_slot ON registrations(dept, code);
            INSERT INTO course_slots VALUES ('CS', '101', 'B-12');
            INSERT INTO registrations VALUES ('Aarav', 'CS', '101');
            """
        )
        try:
            conn.execute("INSERT INTO registrations VALUES ('Riya', 'CS', '999');")
        except sqlite3.IntegrityError as exc:
            print(f"  Composite FK blocked      : {exc}")

        # Introspect FK definition and manual index.
        fk_info = [dict(r) for r in conn.execute("PRAGMA foreign_key_list('books_cascade');")]
        idx_info = [r["name"] for r in conn.execute("PRAGMA index_list('books_cascade');")]
        print(f"\nIntrospection on books_cascade:")
        print(f"  foreign_key_list : {fk_info}")
        print(f"  index_list       : {idx_info}")
        print(f"  foreign_key_check: {conn.execute('PRAGMA foreign_key_check;').fetchall()}")


if __name__ == "__main__":
    run()