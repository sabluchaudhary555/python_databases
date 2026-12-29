# SQLite Data Types

A data type tells what kind of value you are saving, such as a number, some text or a file.

In MySQL or PostgreSQL, you fix the type of a column, and every value must match it. This is called **static typing**.

SQLite works differently. It checks the type of each **value**, not only the column. This is called **dynamic typing**. So one column can hold a number in one row and text in another.

This makes SQLite flexible, but wrong data can also get saved without any error.

## 1. Storage classes

A storage class is the form in which SQLite actually saves a value. There are only five, and every value belongs to one of them.

| Class | Stores | Size / detail | Python type |
|---|---|---|---|
| `NULL` | Missing value | No data | `None` |
| `INTEGER` | Whole numbers | 0, 1, 2, 3, 4, 6 or 8 bytes, by value | `int` |
| `REAL` | Decimal numbers | 8-byte floating point | `float` |
| `TEXT` | Strings | Database encoding (UTF-8 or UTF-16) | `str` |
| `BLOB` | Binary data | Stored exactly as given | `bytes` |

- There is **no separate date or time class**. Use `TEXT`, `INTEGER` or `REAL`.
- There is no boolean class either; use 0 and 1.

## 2. `typeof()`

`typeof()` tells you which storage class a value has. It helps you check what was really saved.

The way you write a value matters: `200` is an integer, `20.0` is real, `'200'` is text because of the quotes, and `x'2000'` is a blob.

Syntax:
```sql
typeof(expression)
```
Example:
```python
import sqlite3
conn = sqlite3.connect(":memory:")
print(conn.execute("SELECT typeof(200), typeof(20.0), typeof('200'), typeof(x'2000'), typeof(NULL)").fetchone())
# ('integer', 'real', 'text', 'blob', 'null')
conn.close()
```

## 3. Values in an untyped column

You can create a column without giving it a type. SQLite then saves every value as it is, without changing it. So the same column can hold numbers, text, `NULL` and blobs.

```python
import sqlite3
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE geek_test (Item)")   # no declared type
conn.execute("""INSERT INTO geek_test VALUES
    (1), (2), (10.1), (20.5), ('A'), ('B'), (NULL), (x'0010'), (x'0011')""")
for row in conn.execute("SELECT typeof(Item) FROM geek_test"):
    print(row[0], end=" ")
# integer integer real real text text null blob blob
conn.close()
```

## 4. Type affinity

Affinity means the type a column **prefers**. It is a preference, not a strict rule.

When you insert a value, SQLite tries to convert it to the preferred type. If it cannot, it saves the value as it is. For example, in an `INTEGER` column, `'25'` becomes the number `25`, but `'twenty'` stays text.

| Affinity | Behaviour |
|---|---|
| `TEXT` | Stores `NULL`, `TEXT` or `BLOB`; numbers are converted to text |
| `NUMERIC` | Can hold all classes; number-like text becomes `INTEGER` or `REAL` |
| `INTEGER` | Same as `NUMERIC`; differs only in `CAST` |
| `REAL` | Like `NUMERIC`, but integers become floating point |
| `BLOB` (called `NONE` on the page) | No preference and no conversion |

## 5. Rules for deciding affinity

SQLite finds the affinity by reading the type name you wrote. It looks for certain letters in that name.

The rules are checked from top to bottom, and the first match wins. Capital or small letters make no difference.

| Order | Declared type contains | Affinity |
|---|---|---|
| 1 | `INT` | `INTEGER` |
| 2 | `CHAR`, `CLOB` or `TEXT` | `TEXT` |
| 3 | `BLOB`, or no type | `BLOB` |
| 4 | `REAL`, `FLOA` or `DOUB` | `REAL` |
| 5 | Anything else | `NUMERIC` |

**Edge cases**
- `FLOATING POINT` gets `INTEGER`, because "POINT" contains `INT`.
- `STRING` gets `NUMERIC`, not `TEXT`.

## 6. Declared types and their affinity

You can use type names from other databases, and SQLite maps each one to an affinity.

| Declared types | Affinity |
|---|---|
| `INT`, `INTEGER`, `TINYINT`, `SMALLINT`, `MEDIUMINT`, `BIGINT`, `UNSIGNED BIG INT`, `INT2`, `INT8` | `INTEGER` |
| `CHARACTER(20)`, `VARCHAR(255)`, `VARYING CHARACTER(255)`, `NCHAR(55)`, `NATIVE CHARACTER(70)`, `NVARCHAR(100)`, `TEXT`, `CLOB` | `TEXT` |
| `BLOB`, no type | `BLOB` |
| `REAL`, `DOUBLE`, `DOUBLE PRECISION`, `FLOAT` | `REAL` |
| `NUMERIC`, `DECIMAL(10,5)`, `BOOLEAN`, `DATE`, `DATETIME` | `NUMERIC` |

Length limits such as `VARCHAR(255)` are **not enforced**.

## 7. Affinity in action

Here the same text `'50'` is inserted into five columns. Each column saves it according to its own affinity, so the results are different.

```python
import sqlite3
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t (a TEXT, b NUMERIC, c INTEGER, d REAL, e BLOB)")
conn.execute("INSERT INTO t VALUES ('50', '50', '50', '50', '50')")
print(conn.execute("SELECT typeof(a), typeof(b), typeof(c), typeof(d), typeof(e) FROM t").fetchone())
# ('text', 'integer', 'integer', 'real', 'text')
conn.close()
```

## 8. Conclusion

The storage class belongs to the value, and affinity belongs to the column. SQLite is flexible, so you should check your data yourself. Use `CHECK` or `STRICT` tables when the type must be exact.