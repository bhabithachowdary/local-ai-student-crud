import os
import tempfile
from fastapi.testclient import TestClient

# Use a temporary database before importing the application.
tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
tmp_db.close()
os.environ["DATABASE_PATH"] = tmp_db.name

from app.main import app

def test_crud_student():
    with TestClient(app) as client:
        payload = {
            "name": "Asha Rao",
            "age": 16,
            "class_name": "10A",
            "email": "asha.rao@example.com"
        }
        created = client.post("/students", json=payload)
        assert created.status_code == 201
        student_id = created.json()["id"]

        fetched = client.get(f"/students/{student_id}")
        assert fetched.status_code == 200
        assert fetched.json()["name"] == "Asha Rao"

        updated = client.put(f"/students/{student_id}", json={"class_name": "11A"})
        assert updated.status_code == 200
        assert updated.json()["class_name"] == "11A"

        deleted = client.delete(f"/students/{student_id}")
        assert deleted.status_code == 200
        assert client.get(f"/students/{student_id}").status_code == 404
