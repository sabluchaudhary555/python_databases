import sqlite3

connection = sqlite3.connect("table.db")
cursor = connection.cursor()

cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        age INTEGER NOT NULL
    )
    """
)

connection.commit()
cursor.close()
connection.close()