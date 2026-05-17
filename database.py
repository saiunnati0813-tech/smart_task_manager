import sqlite3

# Connect to database
conn = sqlite3.connect("tasks.db")
cursor = conn.cursor()

# Create Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    category TEXT,
    priority TEXT,
    deadline TEXT,
    reminder_date TEXT,
    reminder_time TEXT,
    notes TEXT,
    status TEXT
)
""")

conn.commit()
conn.close()

print("Database created successfully!")