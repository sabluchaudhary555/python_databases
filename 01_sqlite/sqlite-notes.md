# SQLite with Python: Complete Notes

## Contents
1. Introduction
2. Setup and CLI
3. Python `sqlite3` Basics
4. Data Types
5. Tables and Constraints
6. Insert, Update, Delete
7. Querying Data
8. Joins
9. Subqueries, CTEs, Set Operations, Window Functions
10. Built-in Functions
11. Views, Indexes, Triggers
12. Transactions and Concurrency
13. Security and Error Handling
14. Advanced `sqlite3` Features
15. JSON and Full-Text Search
16. PRAGMAs and Maintenance
17. Project Structure and Best Practices
18. Interview Questions

---

## 1. Introduction

SQLite is a small, self-contained, relational database engine that runs inside your application.

- **Serverless:** there is no separate process; your program reads and writes the file directly.
- **Zero configuration:** no installation, users, or ports.
- **Single file:** the whole database (tables, indexes, triggers, views) is one cross-platform file.
- **Transactional:** fully ACID, even after a crash or power failure.
- **Public domain:** free for any use.

| Aspect | SQLite | MySQL / PostgreSQL |
|---|---|---|
| Architecture | Library inside the app | Client-server |
| Storage | One file | Server-managed directory |
| Writers | One at a time | Many concurrently |
| Users and roles | None (file permissions) | Built in |
| Typing | Flexible (strict is optional) | Strict |
| Best for | Mobile, desktop, tests, small sites | Multi-user, high write traffic |

**Use it for:** local app storage, prototypes, testing, embedded devices, read-heavy websites, data analysis.

**Avoid it for:** many simultaneous writers, access over a network file share, fine-grained user permissions.

**Limits:** the maximum database size is about 281 TB, and the default maximum string or BLOB size is 1 billion bytes.

---

## 2. Setup and CLI

Python ships with the `sqlite3` module, so nothing needs to be installed.

```python
import sqlite3

print(sqlite3.sqlite_version_info >= (3, 0, 0))

# Output:
# True
```

- `sqlite3.sqlite_version` is the version of the SQLite library, which decides which SQL features work.

| Feature | Minimum SQLite version |
|---|---|
| Window functions | 3.25 |
| UPSERT | 3.24 |
| Generated columns | 3.31 |
| `RETURNING`, `DROP COLUMN` | 3.35 |
| `STRICT` tables | 3.37 |
| `RIGHT` and `FULL OUTER JOIN` | 3.39 |

The `sqlite3` command-line shell is a separate download from sqlite.org. Start it with `sqlite3 app.db`.

| Dot command | Purpose |
|---|---|
| `.help` | List commands |
| `.open file.db` | Open a database |
| `.databases` | Show attached databases |
| `.tables` | List tables |
| `.schema users` | Show the CREATE statement |
| `.headers on` | Show column names |
| `.mode box` | Pretty output |
| `.mode csv` then `.import data.csv users` | Import CSV |
| `.output out.sql` then `.dump` | Export as SQL |
| `.read out.sql` | Run a SQL file |
| `.backup copy.db` | Back up the database |
| `.quit` | Exit |

---

## 3. Python `sqlite3` Basics

The module follows the DB-API 2.0 standard: open a **connection**, run SQL through a **cursor**, then **commit** and **close**.

```
conn = sqlite3.connect(database, timeout=5.0)
cur = conn.cursor()
cur.execute(sql, parameters)
conn.commit()
conn.close()
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
cur = conn.cursor()
cur.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
cur.execute("INSERT INTO users (name) VALUES (?)", ("Alice",))
conn.commit()
print(cur.lastrowid, cur.rowcount)
print(cur.execute("SELECT * FROM users").fetchall())
conn.close()

# Output:
# 1 1
# [(1, 'Alice')]
```

- `":memory:"` creates a temporary database in RAM that disappears on close.
- A file path creates the file if it does not exist, but not missing parent folders.
- `conn.execute()` is a shortcut that creates a cursor for you.
- `close()` does **not** commit; uncommitted changes are lost.

### Running statements

| Method | Use |
|---|---|
| `execute(sql, params)` | One statement |
| `executemany(sql, seq)` | Same DML for many rows |
| `executescript(script)` | Many statements, no parameters |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.executescript("""
    CREATE TABLE fruit (name TEXT);
    CREATE TABLE veg (name TEXT);
""")
cur = conn.executemany("INSERT INTO fruit VALUES (?)", [("apple",), ("mango",)])
print(cur.rowcount)

# Output:
# 2
```

- A single parameter still needs a tuple: `("apple",)`, not `("apple")`.
- `executescript()` commits any pending transaction first (in the default mode).

### Fetching rows

| Method | Returns |
|---|---|
| `fetchone()` | Next row or `None` |
| `fetchmany(n)` | List of up to `n` rows |
| `fetchall()` | All remaining rows |
| `for row in cursor` | Rows one at a time (memory friendly) |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
cur = conn.execute("VALUES (1), (2), (3), (4)")
print(cur.fetchone())
print(cur.fetchmany(2))
print(cur.fetchall())
print(cur.fetchone())

# Output:
# (1,)
# [(2,), (3,)]
# [(4,)]
# None
```

### Row factory

`sqlite3.Row` lets you read columns by name as well as by position.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
row = conn.execute("SELECT 7 AS id, 'Bob' AS name").fetchone()
print(row["name"], row[0])
print(dict(row))

# Output:
# Bob 7
# {'id': 7, 'name': 'Bob'}
```

---

## 4. Data Types

Every value has one of five **storage classes**. The type belongs to the value, not only to the column.

| Storage class | Holds | Python type |
|---|---|---|
| `NULL` | Missing value | `None` |
| `INTEGER` | Signed integer up to 8 bytes | `int` |
| `REAL` | 8-byte float | `float` |
| `TEXT` | String (UTF-8 or UTF-16) | `str` |
| `BLOB` | Raw bytes | `bytes` |

### Type affinity

A column's declared type gives it a preferred type, chosen by these rules in order.

| Declared type contains | Affinity |
|---|---|
| `INT` | INTEGER |
| `CHAR`, `CLOB`, `TEXT` | TEXT |
| `BLOB`, or no type | BLOB |
| `REAL`, `FLOA`, `DOUB` | REAL |
| Anything else | NUMERIC |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t (n INTEGER, s TEXT)")
conn.execute("INSERT INTO t VALUES ('42', 99)")
conn.execute("INSERT INTO t VALUES ('abc', 1.5)")
for row in conn.execute("SELECT n, typeof(n), s, typeof(s) FROM t"):
    print(row)

# Output:
# (42, 'integer', '99', 'text')
# ('abc', 'text', '1.5', 'text')
```

- `VARCHAR(50)` does **not** enforce a length; use `CHECK (length(name) <= 50)`.

### STRICT tables

`STRICT` rejects values of the wrong type. Allowed types: `INT`, `INTEGER`, `REAL`, `TEXT`, `BLOB`, `ANY`.

```
CREATE TABLE name (...) STRICT;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE score (points INTEGER) STRICT")
try:
    conn.execute("INSERT INTO score VALUES ('high')")
except sqlite3.IntegrityError as e:
    print(e)

# Output:
# cannot store TEXT value in INTEGER column score.points
```

### Booleans, dates, and money
- **Boolean:** no separate type; `TRUE` and `FALSE` are `1` and `0`.
- **Date and time:** store as ISO-8601 `TEXT` (`2026-01-31 14:30:00`), Unix time `INTEGER`, or Julian day `REAL`.
- **Money:** store the smallest unit as `INTEGER` to avoid float rounding errors.

---

## 5. Tables and Constraints

```
CREATE TABLE [IF NOT EXISTS] table_name (
    column type [constraints],
    [table_constraints]
);
```

| Constraint | Meaning |
|---|---|
| `PRIMARY KEY` | Unique row identifier |
| `NOT NULL` | Value required |
| `UNIQUE` | No duplicates (multiple NULLs allowed) |
| `CHECK (expr)` | Condition must not be false |
| `DEFAULT value` | Used when the column is omitted |
| `REFERENCES t(col)` | Foreign key |
| `COLLATE NOCASE` | Case-insensitive comparison (ASCII only) |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("""
    CREATE TABLE account (
        id INTEGER PRIMARY KEY,
        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        age INTEGER CHECK (age >= 18),
        plan TEXT DEFAULT 'free',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")
conn.execute("INSERT INTO account (email, age) VALUES ('a@example.com', 20)")
print(conn.execute("SELECT id, plan FROM account").fetchone())
for values in [("A@EXAMPLE.COM", 30), ("b@example.com", 10)]:
    try:
        conn.execute("INSERT INTO account (email, age) VALUES (?, ?)", values)
    except sqlite3.IntegrityError as e:
        print(e)

# Output:
# (1, 'free')
# UNIQUE constraint failed: account.email
# CHECK constraint failed: age >= 18
```

### rowid, AUTOINCREMENT, WITHOUT ROWID
- Ordinary tables have a hidden 64-bit `rowid`.
- `INTEGER PRIMARY KEY` is an alias for `rowid` and is auto-assigned.
- Without `AUTOINCREMENT`, the id of a deleted last row can be reused.
- `AUTOINCREMENT` never reuses ids, costs extra work, and tracks values in `sqlite_sequence`.
- `WITHOUT ROWID` stores rows by the primary key; useful for composite or text keys with small rows.
- A primary key that is not `INTEGER PRIMARY KEY` can hold NULL in ordinary tables, so add `NOT NULL`.

### Foreign keys

Foreign keys are **off by default**. Enable them on every connection.

```
FOREIGN KEY (col) REFERENCES parent(col) ON DELETE action ON UPDATE action
```

| Action | Effect when the parent row changes |
|---|---|
| `NO ACTION` (default) | Error if children remain at the end of the statement |
| `RESTRICT` | Error immediately |
| `CASCADE` | Delete or update children |
| `SET NULL` | Set child key to NULL |
| `SET DEFAULT` | Set child key to its default |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("PRAGMA foreign_keys = ON")
conn.executescript("""
    CREATE TABLE author (id INTEGER PRIMARY KEY, name TEXT);
    CREATE TABLE book (
        id INTEGER PRIMARY KEY,
        author_id INTEGER NOT NULL REFERENCES author(id) ON DELETE CASCADE
    );
    INSERT INTO author VALUES (1, 'John');
    INSERT INTO book VALUES (10, 1), (11, 1);
""")
conn.execute("DELETE FROM author WHERE id = 1")
print(conn.execute("SELECT COUNT(*) FROM book").fetchone()[0])

# Output:
# 0
```

- A composite key is a table constraint: `PRIMARY KEY (student_id, course_id)`.
- Index foreign key columns; SQLite does not do it automatically.

### ALTER and DROP

```
ALTER TABLE t RENAME TO new_name;
ALTER TABLE t RENAME COLUMN old TO new;
ALTER TABLE t ADD COLUMN col type;
ALTER TABLE t DROP COLUMN col;
DROP TABLE [IF EXISTS] t;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE item (id INTEGER PRIMARY KEY, title TEXT)")
conn.execute("ALTER TABLE item RENAME COLUMN title TO label")
conn.execute("ALTER TABLE item ADD COLUMN qty INTEGER NOT NULL DEFAULT 0")
print([r[1] for r in conn.execute("PRAGMA table_info(item)")])

# Output:
# ['id', 'label', 'qty']
```

- An added `NOT NULL` column needs a non-NULL default.
- An added column cannot be `PRIMARY KEY` or `UNIQUE`.
- `DROP COLUMN` fails if the column is a key, unique, or used by an index or constraint.
- For other changes (such as a column type), rebuild: turn foreign keys off, begin, create the new table, copy data, drop the old one, rename the new one, run `PRAGMA foreign_key_check`, commit, turn foreign keys on.

### Temporary and generated

```
CREATE TEMP TABLE t (...);
column type GENERATED ALWAYS AS (expr) [VIRTUAL | STORED]
CREATE TABLE new_t AS SELECT ...;
```

- A temp table is visible only to its connection and is dropped on close.
- `VIRTUAL` is computed on read; `STORED` is computed on write and uses space.
- `CREATE TABLE ... AS SELECT` copies data but not keys or constraints.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("""
    CREATE TABLE line (
        price INTEGER, qty INTEGER,
        total INTEGER GENERATED ALWAYS AS (price * qty) STORED
    )
""")
conn.execute("INSERT INTO line (price, qty) VALUES (25, 4)")
print(conn.execute("SELECT total FROM line").fetchone())

# Output:
# (100,)
```

---

## 6. Insert, Update, Delete

```
INSERT INTO t (c1, c2) VALUES (v1, v2), (v3, v4);
INSERT INTO t (c1) SELECT ...;
INSERT INTO t DEFAULT VALUES;
UPDATE t SET c1 = v1 WHERE condition;
DELETE FROM t WHERE condition;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE stock (sku TEXT PRIMARY KEY, qty INTEGER)")
conn.execute("INSERT INTO stock VALUES ('pen', 5), ('pad', 2), ('ink', 0)")
print(conn.execute("UPDATE stock SET qty = qty + 10 WHERE qty < 3").rowcount)
print(conn.execute("DELETE FROM stock WHERE sku = 'pen'").rowcount)
print(conn.execute("SELECT * FROM stock ORDER BY sku").fetchall())

# Output:
# 2
# 1
# [('ink', 10), ('pad', 12)]
```

- `UPDATE` or `DELETE` without `WHERE` affects every row.
- SQLite has no `TRUNCATE`; use `DELETE FROM t`.

### Conflict clauses

```
INSERT OR {ABORT | ROLLBACK | FAIL | IGNORE | REPLACE} INTO t ...;
```

| Clause | On constraint violation |
|---|---|
| `ABORT` (default) | Undo this statement only |
| `ROLLBACK` | Undo the whole transaction |
| `FAIL` | Stop, keep earlier changes of the statement |
| `IGNORE` | Skip the bad row |
| `REPLACE` | Delete the old row, insert the new one |

### UPSERT

```
INSERT INTO t (...) VALUES (...)
ON CONFLICT (col) DO UPDATE SET col = excluded.col;
ON CONFLICT (col) DO NOTHING;
```

- `excluded` refers to the row you tried to insert.
- Prefer UPSERT to `REPLACE`, which deletes the old row and can trigger cascades.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE hits (page TEXT PRIMARY KEY, n INTEGER)")
sql = """INSERT INTO hits VALUES (?, 1)
         ON CONFLICT (page) DO UPDATE SET n = n + 1"""
conn.executemany(sql, [("home",), ("about",), ("home",)])
print(conn.execute("SELECT * FROM hits ORDER BY page").fetchall())

# Output:
# [('about', 1), ('home', 2)]
```

### RETURNING

```
INSERT | UPDATE | DELETE ... RETURNING column_list;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE job (id INTEGER PRIMARY KEY, state TEXT)")
rows = conn.execute(
    "INSERT INTO job (state) VALUES ('new'), ('new') RETURNING id"
).fetchall()
print(sorted(rows))

# Output:
# [(1,), (2,)]
```

---

## 7. Querying Data

```
SELECT [DISTINCT] columns
FROM table
WHERE condition
GROUP BY columns
HAVING group_condition
ORDER BY columns [ASC | DESC] [NULLS FIRST | NULLS LAST]
LIMIT n OFFSET m;
```

**Logical order:** FROM, WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, LIMIT.

| Operator | Meaning |
|---|---|
| `=  !=  <>  <  >  <=  >=` | Comparison |
| `AND  OR  NOT` | Logic |
| `BETWEEN a AND b` | Inclusive range |
| `IN (...)` | Matches any in a list |
| `LIKE` | `%` any characters, `_` one; ASCII case-insensitive |
| `GLOB` | `*` and `?`; case-sensitive |
| `IS NULL`, `IS NOT NULL` | NULL tests |
| `\|\|` | String concatenation |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE p (name TEXT, price INTEGER)")
conn.execute("""INSERT INTO p VALUES
    ('Pen', 10), ('Pencil', 5), ('Bag', 700), ('Box', NULL)""")

def names(sql):
    print([r[0] for r in conn.execute(sql)])

names("SELECT name FROM p WHERE price BETWEEN 5 AND 10 ORDER BY price")
names("SELECT name FROM p WHERE name LIKE 'pe%' ORDER BY name")
names("SELECT name FROM p WHERE name GLOB 'pe*'")
names("SELECT name FROM p WHERE price IS NULL")
names("SELECT name FROM p ORDER BY price DESC NULLS LAST LIMIT 2 OFFSET 1")

# Output:
# ['Pencil', 'Pen']
# ['Pen', 'Pencil']
# []
# ['Box']
# ['Pen', 'Pencil']
```

### NULL rules
- Any comparison with NULL gives NULL, so `x = NULL` never matches.
- NULLs sort first in ascending order by default.
- `NOT IN` with a NULL in the list returns no rows.
- `COALESCE(a, b)` returns the first non-NULL value.

### Aggregates and grouping

| Function | Result |
|---|---|
| `COUNT(*)` | All rows |
| `COUNT(col)` | Non-NULL values |
| `SUM(col)` | Sum, NULL if no values |
| `TOTAL(col)` | Float sum, 0.0 if no values |
| `AVG(col)`, `MIN(col)`, `MAX(col)` | Average, smallest, largest |
| `GROUP_CONCAT(col, sep)` | Joined string |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE sale (city TEXT, amt INTEGER)")
conn.execute("""INSERT INTO sale VALUES
    ('Pune', 100), ('Pune', 300), ('Delhi', 50), ('Delhi', NULL)""")
for row in conn.execute("""
    SELECT city, COUNT(*), COUNT(amt), SUM(amt), AVG(amt)
    FROM sale GROUP BY city HAVING SUM(amt) > 0 ORDER BY city
"""):
    print(row)

# Output:
# ('Delhi', 2, 1, 50, 50.0)
# ('Pune', 2, 2, 400, 200.0)
```

- `WHERE` filters rows before grouping; `HAVING` filters groups after.

---

## 8. Joins

```
SELECT ... FROM a [INNER | LEFT | RIGHT | FULL | CROSS] JOIN b ON a.col = b.col;
```

| Join | Returns |
|---|---|
| `INNER` | Matching rows only |
| `LEFT` | All left rows, NULL where no match |
| `RIGHT` | All right rows |
| `FULL OUTER` | All rows from both |
| `CROSS` | Every combination |
| Self join | A table joined to itself using aliases |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.executescript("""
    CREATE TABLE emp (id INTEGER PRIMARY KEY, name TEXT, dept_id INT, boss_id INT);
    CREATE TABLE dept (id INTEGER PRIMARY KEY, title TEXT);
    INSERT INTO dept VALUES (1, 'IT'), (2, 'HR');
    INSERT INTO emp VALUES (1, 'Alice', 1, NULL), (2, 'Bob', NULL, 1);
""")

def show(sql):
    print(conn.execute(sql).fetchall())

show("SELECT name, title FROM emp JOIN dept ON dept.id = emp.dept_id")
show("""SELECT name, title FROM emp LEFT JOIN dept ON dept.id = emp.dept_id
        ORDER BY emp.id""")
show("SELECT COUNT(*) FROM emp CROSS JOIN dept")
show("SELECT e.name, b.name FROM emp e JOIN emp b ON e.boss_id = b.id")

# Output:
# [('Alice', 'IT')]
# [('Alice', 'IT'), ('Bob', None)]
# [(4,)]
# [('Bob', 'Alice')]
```

- `USING (col)` is shorthand when both tables share the column name.
- `NATURAL JOIN` matches all same-named columns; avoid it because schema changes alter results.
- A `WHERE` condition on the right table turns a `LEFT JOIN` into an inner join; put it in `ON`.

---

## 9. Subqueries, CTEs, Set Operations, Window Functions

### Subqueries

```
WHERE col > (SELECT ...)        -- scalar
WHERE col IN (SELECT ...)       -- list
WHERE EXISTS (SELECT 1 ...)     -- existence
FROM (SELECT ...) AS t          -- derived table
```

- A **correlated** subquery refers to the outer row.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE m (who TEXT, team TEXT, pts INT)")
conn.execute("INSERT INTO m VALUES ('a','x',5), ('b','x',9), ('c','y',4)")
print(conn.execute("""
    SELECT who FROM m AS o
    WHERE pts = (SELECT MAX(pts) FROM m WHERE team = o.team)
    ORDER BY who
""").fetchall())

# Output:
# [('b',), ('c',)]
```

### CTEs

```
WITH name AS (SELECT ...) SELECT ... FROM name;
WITH RECURSIVE name(col) AS (
    base_query UNION ALL recursive_query
) SELECT ... FROM name;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
print(conn.execute("""
    WITH RECURSIVE n(x) AS (
        SELECT 1 UNION ALL SELECT x * 2 FROM n WHERE x < 16
    )
    SELECT GROUP_CONCAT(x, ',') FROM n
""").fetchone()[0])

# Output:
# 1,2,4,8,16
```

### Set operations

| Operator | Result |
|---|---|
| `UNION` | Both, duplicates removed |
| `UNION ALL` | Both, duplicates kept (faster) |
| `INTERSECT` | Common rows |
| `EXCEPT` | In first but not second |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
for op in ["UNION", "UNION ALL", "INTERSECT", "EXCEPT"]:
    sql = f"""SELECT column1 FROM (VALUES (1), (2)) {op}
              SELECT column1 FROM (VALUES (2), (3))"""
    print(op, sorted(r[0] for r in conn.execute(sql)))

# Output:
# UNION [1, 2, 3]
# UNION ALL [1, 2, 2, 3]
# INTERSECT [2]
# EXCEPT [1]
```

### Window functions

A window function calculates across related rows without collapsing them.

```
function() OVER (PARTITION BY col ORDER BY col [frame])
```

| Function | Purpose |
|---|---|
| `ROW_NUMBER()` | Sequential number |
| `RANK()` | Ties share a rank, gaps follow |
| `DENSE_RANK()` | Ties share a rank, no gaps |
| `NTILE(n)` | Split into n buckets |
| `LAG()`, `LEAD()` | Previous or next row |
| `FIRST_VALUE()`, `LAST_VALUE()` | Edge of the frame |
| `SUM() OVER` | Running total |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE r (who TEXT, pts INT)")
conn.execute("INSERT INTO r VALUES ('a',90), ('b',80), ('c',90), ('d',70)")
for row in conn.execute("""
    SELECT who,
           RANK() OVER (ORDER BY pts DESC),
           DENSE_RANK() OVER (ORDER BY pts DESC),
           SUM(pts) OVER (ORDER BY who),
           LAG(pts) OVER (ORDER BY who)
    FROM r ORDER BY who
"""):
    print(row)

# Output:
# ('a', 1, 1, 90, None)
# ('b', 3, 2, 170, 90)
# ('c', 1, 1, 260, 80)
# ('d', 4, 3, 330, 90)
```

### CASE

```
CASE WHEN condition THEN result [...] ELSE other END
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
print(conn.execute("""
    SELECT CASE WHEN 72 >= 60 THEN 'pass' ELSE 'fail' END
""").fetchone()[0])

# Output:
# pass
```

---

## 10. Built-in Functions

| Group | Functions |
|---|---|
| Text | `length`, `upper`, `lower`, `trim`, `ltrim`, `rtrim`, `substr`, `replace`, `instr`, `printf` / `format` |
| Number | `abs`, `round`, `random`, `max(a,b)`, `min(a,b)` |
| Null | `coalesce`, `ifnull`, `nullif`, `iif` |
| Type | `typeof`, `CAST(x AS type)`, `hex`, `quote` |
| Date | `date`, `time`, `datetime`, `julianday`, `unixepoch` (3.38+), `strftime` |
| Info | `last_insert_rowid`, `changes`, `total_changes`, `sqlite_version` |

```python
import sqlite3

conn = sqlite3.connect(":memory:")

def one(sql):
    print(conn.execute(sql).fetchone())

one("SELECT upper('db'), substr('python', 1, 3), instr('python', 'th')")
one("SELECT round(3.14159, 2), nullif(5, 5), CAST('12' AS INTEGER) + 1")
one("SELECT 7 / 2, 7 / 2.0, 7 % 2, 1 / 0")
one("SELECT date('2026-01-31', '+1 day'), strftime('%d/%m/%Y', '2026-03-05')")
one("SELECT julianday('2026-03-01') - julianday('2026-02-01')")

# Output:
# ('DB', 'pyt', 3)
# (3.14, None, 13)
# (3, 3.5, 1, None)
# ('2026-02-01', '05/03/2026')
# (28.0,)
```

- Integer division truncates, and division by zero returns NULL.
- `'now'` and `CURRENT_TIMESTAMP` are in UTC; add the `'localtime'` modifier for local time.
- Common `strftime` codes: `%Y %m %d %H %M %S %j %w`.

---

## 11. Views, Indexes, Triggers

### Views

A view is a saved `SELECT`; it stores no data.

```
CREATE [TEMP] VIEW [IF NOT EXISTS] name AS SELECT ...;
DROP VIEW name;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE u (name TEXT, active INT)")
conn.execute("INSERT INTO u VALUES ('Alice', 1), ('Bob', 0)")
conn.execute("CREATE VIEW live AS SELECT name FROM u WHERE active = 1")
print(conn.execute("SELECT * FROM live").fetchall())

# Output:
# [('Alice',)]
```

- Views are read-only; use an `INSTEAD OF` trigger to make one writable.

### Indexes

An index is a B-tree that speeds up searching and sorting at the cost of slower writes and extra space.

```
CREATE [UNIQUE] INDEX name ON table (col1, col2) [WHERE condition];
DROP INDEX name;
```

| Type | Example |
|---|---|
| Single column | `ON t(email)` |
| Composite | `ON t(city, age)` |
| Unique | `CREATE UNIQUE INDEX ...` |
| Partial | `ON t(id) WHERE active = 1` |
| Expression | `ON t(lower(email))` |

- A composite index on `(a, b)` helps filters on `a`, or `a` and `b`, but usually not `b` alone.
- A **covering index** contains every column the query needs, so the table is not read.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE log (id INTEGER PRIMARY KEY, level TEXT, msg TEXT)")

def plan():
    q = "EXPLAIN QUERY PLAN SELECT * FROM log WHERE level = 'error'"
    print(conn.execute(q).fetchone()[3].split()[0])

plan()
conn.execute("CREATE INDEX idx_log_level ON log(level)")
plan()

# Output:
# SCAN
# SEARCH
```

- `SCAN` reads all rows; `SEARCH` uses a key or index.

### Triggers

A trigger runs SQL automatically when data changes.

```
CREATE TRIGGER name {BEFORE | AFTER | INSTEAD OF} {INSERT | UPDATE | DELETE}
ON table [FOR EACH ROW] [WHEN condition]
BEGIN
    statements;
END;
```

| Event | `OLD` | `NEW` |
|---|---|---|
| INSERT | No | Yes |
| UPDATE | Yes | Yes |
| DELETE | Yes | No |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.executescript("""
    CREATE TABLE wallet (id INTEGER PRIMARY KEY, bal INT);
    CREATE TABLE audit (note TEXT);
    CREATE TRIGGER t_audit AFTER UPDATE OF bal ON wallet
    BEGIN
        INSERT INTO audit VALUES (OLD.bal || ' -> ' || NEW.bal);
    END;
    CREATE TRIGGER t_guard BEFORE UPDATE OF bal ON wallet WHEN NEW.bal < 0
    BEGIN
        SELECT RAISE(ABORT, 'insufficient funds');
    END;
    INSERT INTO wallet VALUES (1, 100);
""")
conn.execute("UPDATE wallet SET bal = 60")
try:
    conn.execute("UPDATE wallet SET bal = -5")
except sqlite3.IntegrityError as e:
    print(e)
print(conn.execute("SELECT note FROM audit").fetchall())

# Output:
# insufficient funds
# [('100 -> 60',)]
```

- SQLite supports only row-level triggers.

---

## 12. Transactions and Concurrency

A transaction groups statements so they all succeed or all fail.

| Property | Meaning |
|---|---|
| Atomicity | All or nothing |
| Consistency | Constraints stay valid |
| Isolation | Others do not see uncommitted work |
| Durability | Committed data survives crashes |

```
BEGIN [DEFERRED | IMMEDIATE | EXCLUSIVE];
COMMIT;
ROLLBACK;
SAVEPOINT name;
ROLLBACK TO name;
RELEASE name;
```

| Mode | Lock behaviour |
|---|---|
| `DEFERRED` (default) | Locks only on first read or write |
| `IMMEDIATE` | Takes the write lock at once |
| `EXCLUSIVE` | Like IMMEDIATE; also blocks readers outside WAL mode |

### Python transaction control
- **Default:** `isolation_level=""` opens a transaction before `INSERT`, `UPDATE`, `DELETE`, `REPLACE`; you must commit.
- **`isolation_level=None`:** autocommit; you write `BEGIN` yourself.
- **Python 3.12+:** `autocommit=False` or `True` is the recommended setting.
- **`with conn:`** commits on success and rolls back on error, but does **not** close.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE bank (id INT, bal INT CHECK (bal >= 0))")
conn.execute("INSERT INTO bank VALUES (1, 100), (2, 50)")
conn.commit()
try:
    with conn:
        conn.execute("UPDATE bank SET bal = bal + 500 WHERE id = 2")
        conn.execute("UPDATE bank SET bal = bal - 500 WHERE id = 1")
except sqlite3.IntegrityError:
    print("rolled back")
print(conn.execute("SELECT bal FROM bank ORDER BY id").fetchall())

# Output:
# rolled back
# [(100,), (50,)]
```

### Savepoints

```python
import sqlite3

conn = sqlite3.connect(":memory:", isolation_level=None)
conn.execute("CREATE TABLE s (v INT)")
conn.execute("BEGIN")
conn.execute("INSERT INTO s VALUES (1)")
conn.execute("SAVEPOINT sp")
conn.execute("INSERT INTO s VALUES (2)")
conn.execute("ROLLBACK TO sp")
conn.execute("COMMIT")
print(conn.execute("SELECT v FROM s").fetchall())

# Output:
# [(1,)]
```

### Locking and WAL

| Aspect | Rollback journal (default) | WAL |
|---|---|---|
| Readers during a write | Blocked at commit | Not blocked |
| Writers | One | One |
| Extra files | `-journal` | `-wal`, `-shm` |
| Network file system | Unreliable | Not supported |

```
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;
```

- `database is locked` means another connection holds a lock: keep transactions short, set a timeout, use `BEGIN IMMEDIATE` for read-then-write, and enable WAL.
- By default a connection may be used only by the thread that created it; give each thread its own.

---

## 13. Security and Error Handling

### Parameterized queries

Never build SQL with f-strings or `+` using user input.

```
execute("... WHERE a = ? AND b = ?", (x, y))
execute("... WHERE a = :a", {"a": x})
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE u (name TEXT, pw TEXT)")
conn.execute("INSERT INTO u VALUES ('user', 'secret')")
evil = "' OR '1'='1"
unsafe = f"SELECT COUNT(*) FROM u WHERE pw = '{evil}'"
print(conn.execute(unsafe).fetchone()[0])
safe = "SELECT COUNT(*) FROM u WHERE pw = :pw"
print(conn.execute(safe, {"pw": evil}).fetchone()[0])

# Output:
# 1
# 0
```

- Placeholders work for **values** only, not table or column names; check names against an allow-list.
- For `IN`, build placeholders: `",".join("?" * len(ids))`.
- Escape wildcards in user search text: `LIKE ? ESCAPE '\'`.
- Store password hashes (for example `hashlib.scrypt` with a salt), never plain text.
- Standard SQLite does not encrypt files; use SQLCipher or SEE if needed.

### Exceptions

| Exception | Typical cause |
|---|---|
| `sqlite3.Error` | Base class |
| `IntegrityError` | Constraint violation |
| `OperationalError` | Locked database, missing table, syntax error |
| `ProgrammingError` | Wrong parameter count, closed connection |
| `DatabaseError` | Corrupt or non-database file |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
for sql, args in [("SELECT * FROM ghost", ()), ("SELECT ?", ())]:
    try:
        conn.execute(sql, args)
    except sqlite3.OperationalError as e:
        print("Operational:", e)
    except sqlite3.ProgrammingError:
        print("Programming: wrong bindings")

# Output:
# Operational: no such table: ghost
# Programming: wrong bindings
```

---

## 14. Advanced `sqlite3` Features

### Custom functions, aggregates, collations

```
conn.create_function(name, nargs, func, deterministic=False)
conn.create_aggregate(name, nargs, cls)      # cls has step() and finalize()
conn.create_collation(name, func)            # func returns -1, 0, 1
```

```python
import sqlite3

class Product:
    def __init__(self):
        self.result = 1

    def step(self, value):
        self.result *= value

    def finalize(self):
        return self.result

def by_length(a, b):
    return (len(a) > len(b)) - (len(a) < len(b))

conn = sqlite3.connect(":memory:")
conn.create_function("double", 1, lambda x: x * 2, deterministic=True)
conn.create_aggregate("product", 1, Product)
conn.create_collation("by_length", by_length)
print(conn.execute("SELECT double(21)").fetchone()[0])
print(conn.execute("SELECT product(column1) FROM (VALUES (2),(3),(4))").fetchone()[0])
print(conn.execute("""SELECT column1 FROM (VALUES ('ccc'),('a'),('bb'))
                      ORDER BY column1 COLLATE by_length""").fetchall())

# Output:
# 42
# 24
# [('a',), ('bb',), ('ccc',)]
```

### Adapters and converters

An **adapter** turns a Python object into a SQLite value; a **converter** does the reverse. The built-in date adapters are deprecated since Python 3.12, so register your own.

```
sqlite3.register_adapter(type, func)
sqlite3.register_converter("typename", func)
sqlite3.connect(db, detect_types=sqlite3.PARSE_DECLTYPES)
```

```python
import sqlite3
from datetime import date

sqlite3.register_adapter(date, date.isoformat)
sqlite3.register_converter("isodate", lambda b: date.fromisoformat(b.decode()))

conn = sqlite3.connect(":memory:", detect_types=sqlite3.PARSE_DECLTYPES)
conn.execute("CREATE TABLE ev (d isodate)")
conn.execute("INSERT INTO ev VALUES (?)", (date(2026, 1, 15),))
print(repr(conn.execute("SELECT d FROM ev").fetchone()[0]))

# Output:
# datetime.date(2026, 1, 15)
```

### Files (BLOB)

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE doc (data BLOB)")
conn.execute("INSERT INTO doc VALUES (?)", (b"\x89PNG",))
print(conn.execute("SELECT data, length(data) FROM doc").fetchone())

# Output:
# (b'\x89PNG', 4)
```

- Store large files on disk and keep only their paths in the database.

### Backup, dump, and ATTACH

```
source.backup(target)
for line in conn.iterdump(): ...
ATTACH DATABASE 'other.db' AS other;
DETACH DATABASE other;
```

```python
import sqlite3

src = sqlite3.connect(":memory:")
src.execute("CREATE TABLE k (v INT)")
src.execute("INSERT INTO k VALUES (5)")
src.commit()
dst = sqlite3.connect(":memory:")
src.backup(dst)
print(dst.execute("SELECT v FROM k").fetchone())
print(any("INSERT INTO" in line for line in src.iterdump()))
src.execute("ATTACH DATABASE ':memory:' AS extra")
src.execute("CREATE TABLE extra.copy AS SELECT * FROM main.k")
print(src.execute("SELECT COUNT(*) FROM extra.copy").fetchone())

# Output:
# (5,)
# True
# (1,)
```

- Do not copy a database file while it is being written; use `backup()` or `VACUUM INTO 'copy.db'`.
- `conn.set_trace_callback(print)` logs every SQL statement, which helps debugging.

---

## 15. JSON and Full-Text Search

### JSON

JSON is stored as text. The functions are built in from SQLite 3.38.

| Function | Purpose |
|---|---|
| `json(x)` | Validate and minify |
| `json_extract(j, '$.a')` | Read a value |
| `->` and `->>` | JSON result and SQL value (3.38+) |
| `json_set`, `json_insert`, `json_replace`, `json_remove` | Modify |
| `json_object`, `json_array` | Build |
| `json_each`, `json_tree` | Expand into rows |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
doc = '{"name": "Alice", "tags": ["py", "db"]}'
print(conn.execute("SELECT json_extract(?, '$.tags[1]')", (doc,)).fetchone()[0])
print(conn.execute("SELECT json_set(?, '$.name', 'Bob')", (doc,)).fetchone()[0])
print(conn.execute("SELECT value FROM json_each(?, '$.tags')", (doc,)).fetchall())

# Output:
# db
# {"name":"Bob","tags":["py","db"]}
# [('py',), ('db',)]
```

### FTS5 full-text search

FTS5 is an extension included in most builds.

```
CREATE VIRTUAL TABLE name USING fts5(col1, col2);
SELECT * FROM name WHERE name MATCH 'query' ORDER BY rank;
```

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE VIRTUAL TABLE note USING fts5(body)")
conn.executemany("INSERT INTO note VALUES (?)",
                 [("learning sqlite joins",), ("cooking rice",)])
print(conn.execute("SELECT body FROM note WHERE note MATCH 'sqlite'").fetchall())

# Output:
# [('learning sqlite joins',)]
```

- Query syntax supports `AND`, `OR`, `NOT`, `"phrases"`, and `prefix*`.

---

## 16. PRAGMAs and Maintenance

A `PRAGMA` reads or changes engine settings.

| PRAGMA | Purpose |
|---|---|
| `foreign_keys = ON` | Enforce foreign keys |
| `journal_mode = WAL` | Better concurrency (persists in the file) |
| `synchronous = NORMAL` | Faster with WAL; a power cut may lose the last commits |
| `busy_timeout = 5000` | Wait for locks (ms) |
| `cache_size = -20000` | About 20 MB page cache |
| `table_info(t)`, `table_xinfo(t)` | Column details |
| `index_list(t)`, `foreign_key_list(t)` | Index and key details |
| `integrity_check` | Detect corruption |
| `foreign_key_check` | Find broken references |
| `user_version` | Your own schema version number |
| `optimize` | Refresh planner statistics when useful |

```python
import sqlite3

conn = sqlite3.connect(":memory:")
print(conn.execute("PRAGMA integrity_check").fetchone()[0])
conn.execute("PRAGMA user_version = 3")
print(conn.execute("PRAGMA user_version").fetchone()[0])
conn.execute("CREATE TABLE z (a INT)")
print(conn.execute("SELECT type, name FROM sqlite_master").fetchall())

# Output:
# ok
# 3
# [('table', 'z')]
```

- `sqlite_master` (also `sqlite_schema`, 3.33+) lists all schema objects.

| Command | Purpose |
|---|---|
| `VACUUM` | Rebuild the file and reclaim free space |
| `ANALYZE` | Collect statistics for the query planner |
| `REINDEX` | Rebuild indexes |

- `VACUUM` cannot run inside a transaction and needs temporary free disk space.

### Performance tips
- Insert many rows in one transaction with `executemany()`.
- Index columns used in `WHERE`, `JOIN`, and `ORDER BY`.
- Select only the columns you need.
- Iterate over the cursor for large results.
- For deep pagination use `WHERE id > ? ORDER BY id LIMIT ?` instead of a large `OFFSET`.
- Check queries with `EXPLAIN QUERY PLAN`.

---

## 17. Project Structure and Best Practices

```
01_sqlite/
├── .env          # SQLITE_DB_PATH=app.db
├── config.py     # load settings
├── connection.py # context manager
├── schema.sql    # tables and indexes
├── crud.py       # queries only
└── main.py       # entry point
```

`repository.py` pattern, shown here as one runnable file:

```python
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS task (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
);
"""

@contextmanager
def get_connection(path):
    conn = sqlite3.connect(path, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def create_task(conn, title):
    return conn.execute("INSERT INTO task (title) VALUES (?)", (title,)).lastrowid

def get_task(conn, task_id):
    row = conn.execute("SELECT * FROM task WHERE id = ?", (task_id,)).fetchone()
    return dict(row) if row else None

def complete_task(conn, task_id):
    cur = conn.execute("UPDATE task SET done = 1 WHERE id = ?", (task_id,))
    return cur.rowcount == 1

def delete_task(conn, task_id):
    return conn.execute("DELETE FROM task WHERE id = ?", (task_id,)).rowcount == 1

with get_connection(":memory:") as conn:
    conn.executescript(SCHEMA)
    tid = create_task(conn, "Learn SQLite")
    print(complete_task(conn, tid))
    print(get_task(conn, tid))
    print(delete_task(conn, tid), get_task(conn, tid))

# Output:
# True
# {'id': 1, 'title': 'Learn SQLite', 'done': 1}
# True None
```

**Best practices**
- Always use parameterized queries.
- Enable foreign keys on every connection.
- Close connections and keep transactions short.
- Keep the database path in `.env`; add `.env` and `*.db` to `.gitignore`.
- Track schema changes with `PRAGMA user_version` or a migration tool.
- Test with `":memory:"`.

---

## 18. Interview Questions

| Question | Answer |
|---|---|
| Why is SQLite called serverless? | The engine runs inside the application process |
| How many writers at once? | One per database file |
| `WHERE` vs `HAVING`? | Rows before grouping vs groups after |
| `UNION` vs `UNION ALL`? | Removes duplicates vs keeps them |
| `DELETE` vs `DROP`? | Removes rows vs removes the table |
| `REPLACE` vs UPSERT? | Deletes and reinserts vs updates in place |
| What is type affinity? | A column's preferred storage type |
| What is WAL? | Changes go to a log first, so readers are not blocked |
| Why can an index slow writes? | It must be updated with each change |
| How to stop SQL injection? | Bind values with placeholders |
| Does `with conn` close it? | No, it only commits or rolls back |
| Are foreign keys enforced by default? | No |