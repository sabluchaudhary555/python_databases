# Introduction to SQLite

## 1. What is SQLite?
SQLite is a relational SQL database engine that runs inside your application as a library.

| Term | Meaning |
|---|---|
| Lightweight | Library is about 1 MB or less |
| Serverless | No separate server process |
| Self-contained | Needs very little from the system |
| Zero-configuration | No setup needed |
| In-process | Runs within your program |
| ACID-compliant | Transactions are reliable |

- Widely embedded in web browsers and other apps.
- Creating a database just means creating a file.
- **Dynamic (weak) typing:** a column can hold a value of another type, so data integrity is not fully guaranteed. Use `CHECK` or `STRICT` tables to enforce it.

```python
import sqlite3
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t (age INTEGER)")
conn.execute("INSERT INTO t VALUES ('abc')")
print(conn.execute("SELECT age, typeof(age) FROM t").fetchone())  # ('abc', 'text')
conn.close()
```

## 2. History
- Created by **D. Richard Hipp** in **2000**, who still leads its development.
- Built as a lighter alternative to MySQL and PostgreSQL.
- Open source and **public domain**: free to use and modify.

## 3. Why use SQLite?
| Reason | Detail |
|---|---|
| Easy to use | Little to learn before starting |
| Embeddable | Ships inside your application |
| Small | Low memory and disk use |
| Serverless | Nothing to run or manage |
| Cross-platform | Works on major operating systems |
| Single file | Easy to copy and back up |
| Reliable | Well tested and widely deployed |

## 4. Features
- **ACID transactions** that survive crashes and power failures.
- **Zero configuration.**
- **Full SQL support**, plus partial indexes, indexes on expressions, JSON functions and common table expressions (CTEs).
- **Speed:** can be faster than direct file input/output.
- **Large capacity:** terabyte-sized databases, and large strings and BLOBs (default limit 1 billion bytes).
- **Cross-platform** and the **whole database in one file**.

## 5. Applications
- **Embedded devices:** mobile phones, PDAs, MP3 players, set-top boxes.
- **File format:** replaces writing XML, JSON, CSV or custom files to disk.
- **Websites:** small to medium traffic.
- **Tools:** supported by many third-party tools.

## 6. Getting started
Unlike MySQL, there is no server to install.
1. Download the **Sakila** sample database.
2. Install a GUI tool such as **Beekeeper Studio** or **DBeaver**.
3. Open the `.db` file in it.

## 7. Installation
**Windows**
1. Download the SQLite zip from [sqlite.org/download.html](https://www.sqlite.org/download.html) (`sqlite-tools` for the command line).
2. Extract it to a folder.
3. Add that folder to `PATH`.
4. Run `sqlite3` in Command Prompt, or open `sqlite3.exe` directly.

**Linux (Ubuntu / Debian)**
```bash
sudo apt-get install sqlite3 libsqlite3-dev   # press Y to confirm
sqlite3                                       # verify
```

**Python:** the `sqlite3` module is built in.

## 8. Using SQLite from C
Syntax:
```c
int sqlite3_open(const char *filename, sqlite3 **db);
int sqlite3_close(sqlite3 *db);
```
Example:
```c
#include <stdio.h>
#include <sqlite3.h>
int main(void) {
    sqlite3 *db;
    if (sqlite3_open("school.db", &db) != SQLITE_OK) {   /* opens or creates */
        printf("Error: %s\n", sqlite3_errmsg(db));
        sqlite3_close(db);
        return 1;
    }
    printf("Database opened\n");   /* Database opened */
    sqlite3_close(db);
    return 0;
}
```
Compile: `gcc main.c -lsqlite3`

## 9. Dot commands
They work only in the `sqlite3` shell and take **no semicolon**.

| Command | Purpose |
|---|---|
| `.help` | List all dot commands |
| `.open file.db` | Open or create a database |
| `.databases` | List attached databases |
| `.tables` | List tables |
| `.schema` | Show `CREATE` statements |
| `.headers on` | Show column names |
| `.mode box` | Boxed output |
| `.quit` | Exit |

## 10. SQL commands
| Group | Command | Purpose |
|---|---|---|
| DDL | `CREATE TABLE` | Make a table |
| DDL | `ALTER TABLE` | Change a table |
| DDL | `DROP TABLE` | Delete a table |
| DDL | `CREATE INDEX` | Make an index for faster search |
| DDL | `DROP INDEX` | Delete an index |
| DML | `INSERT INTO` | Add rows |
| DML | `UPDATE` | Change rows |
| DML | `DELETE FROM` | Remove rows |
| DQL | `SELECT` | Read data |
| DQL | `JOIN` | Combine tables |
| DQL | `GROUP BY` | Group rows |
| DQL | `HAVING` | Filter groups |

```python
import sqlite3
conn = sqlite3.connect(":memory:")
conn.executescript("""
CREATE TABLE city (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE student (name TEXT, city_id INTEGER);
ALTER TABLE student ADD COLUMN marks INTEGER;
CREATE INDEX idx_city ON student(city_id);
INSERT INTO city VALUES (1, 'Delhi'), (2, 'Pune');
INSERT INTO student VALUES ('Alice', 1, 80), ('Bob', 1, 70), ('John', 2, 90);
UPDATE student SET marks = 75 WHERE name = 'Bob';
DELETE FROM student WHERE name = 'John';
""")
query = """SELECT c.name, COUNT(*) FROM student s JOIN city c ON c.id = s.city_id
           GROUP BY c.name HAVING COUNT(*) > 1"""
print(conn.execute(query).fetchall())   # [('Delhi', 2)]
conn.executescript("DROP INDEX idx_city; DROP TABLE student;")
conn.close()
```

## 11. SQL vs SQLite
| Aspect | SQL | SQLite |
|---|---|---|
| What it is | A query language | A database engine that uses SQL |
| Runs as | Needs an engine to execute it | Library inside the app |
| Typing | Standard defines fixed column types | Dynamic by default |

## 12. Limitations
| Limitation | Detail |
|---|---|
| Concurrency | File-based locking allows one writer at a time |
| No stored procedures | Keep that logic in application code |
| Few data types | `NULL`, `INTEGER`, `REAL`, `TEXT`, `BLOB`; no array or JSON type |
| Scalability | Not suited to very large, high-concurrency workloads |
| Triggers | GFG lists "no triggers", but this is **wrong**: SQLite supports them |

## 13. Conclusion
SQLite suits embedded and local storage: it is light, easy to use and ACID-reliable. For many simultaneous writers, choose a client-server database.