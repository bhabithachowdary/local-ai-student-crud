import sqlite3
from contextlib import contextmanager
from app.config import DATABASE_PATH

def initialize_database() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL CHECK(age BETWEEN 1 AND 120),
                class_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                roll_number TEXT NOT NULL DEFAULT '',
                department TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        existing_columns = [row[1] for row in connection.execute("PRAGMA table_info(students)")]
        if 'roll_number' not in existing_columns:
            connection.execute("ALTER TABLE students ADD COLUMN roll_number TEXT NOT NULL DEFAULT ''")
        if 'department' not in existing_columns:
            connection.execute("ALTER TABLE students ADD COLUMN department TEXT NOT NULL DEFAULT ''")
        connection.commit()
        
@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
