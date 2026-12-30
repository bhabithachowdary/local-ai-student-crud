import sqlite3
from fastapi import HTTPException
from app.database import get_connection

def row_to_dict(row):
    return dict(row) if row else None

def create_student(data: dict):
    try:
        with get_connection() as db:
            cursor = db.execute(
                """INSERT INTO students (name, age, class_name, email,roll_number, department)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (data["name"], data["age"], data["class_name"], data["email"], data["roll_number"], data["department"])
            )
            row = db.execute("SELECT * FROM students WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return row_to_dict(row)
    except sqlite3.IntegrityError as exc:
        if "email" in str(exc).lower():
            raise HTTPException(status_code=409, detail="A student with this email already exists.")
        raise HTTPException(status_code=400, detail="Student data violates a database constraint.")

def list_students():
    with get_connection() as db:
        rows = db.execute("SELECT * FROM students ORDER BY id").fetchall()
        return [dict(row) for row in rows]

def get_student(student_id: int):
    with get_connection() as db:
        row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Student not found.")
        return dict(row)

def update_student(student_id: int, changes: dict):
    changes = {key: value for key, value in changes.items() if value is not None}
    if not changes:
        raise HTTPException(status_code=400, detail="Provide at least one field to update.")
    allowed = {"name", "age", "class_name", "email", "roll_number", "department"}
    if not set(changes).issubset(allowed):
        raise HTTPException(status_code=400, detail="Unsupported field.")
    assignments = ", ".join(f"{key} = ?" for key in changes)
    values = list(changes.values()) + [student_id]
    try:
        with get_connection() as db:
            cursor = db.execute(
                f"UPDATE students SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                values
            )
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Student not found.")
            row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
            return dict(row)
    except sqlite3.IntegrityError as exc:
        if "email" in str(exc).lower():
            raise HTTPException(status_code=409, detail="A student with this email already exists.")
        raise HTTPException(status_code=400, detail="Student data violates a database constraint.")

def delete_student(student_id: int):
    with get_connection() as db:
        cursor = db.execute("DELETE FROM students WHERE id = ?", (student_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Student not found.")
    return {"message": "Student deleted successfully.", "student_id": student_id}
