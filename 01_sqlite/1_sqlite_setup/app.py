import sqlite3

conn = sqlite3.connect("test.db")
print(conn)

cursor = conn.cursor()
print(cursor)

cursor.close()
conn.close()