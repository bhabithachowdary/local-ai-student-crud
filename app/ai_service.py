import re
from collections import Counter

import httpx
from fastapi import HTTPException
from app.config import OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT_SECONDS


def answer_from_database(question: str, students: list[dict]) -> str | None:
    """Handle questions that require exact database calculations."""

    q = question.lower().strip()

    if not students:
        return "There are currently no students in the database."

    # Student analytics summary
    if any(phrase in q for phrase in [
        "student analytics",
        "student summary",
        "overall summary",
        "database summary",
        "give me an overview",
        "summarize all students"
    ]):
        total_students = len(students)
        average_age = sum(s["age"] for s in students) / total_students

        youngest = min(students, key=lambda s: s["age"])
        oldest = max(students, key=lambda s: s["age"])

        department_count = len(set(s["department"] for s in students))
        class_count = len(set(s["class_name"] for s in students))

        return (
            f"STUDENT DATABASE SUMMARY\n"
            f"------------------------\n"
            f"Total students: {total_students}\n"
            f"Average age: {average_age:.2f} years\n"
            f"Youngest student: {youngest['name']} ({youngest['age']} years)\n"
            f"Oldest student: {oldest['name']} ({oldest['age']} years)\n"
            f"Total departments: {department_count}\n"
            f"Total classes: {class_count}"
        )
    
    # 1. Count all students
    if any(phrase in q for phrase in [
        "how many students are there",
        "how many students do we have",
        "total number of students",
        "total student count",
        "count all students",
        "overall student count"
    ]):
        return f"There are {len(students)} student(s) in the database."

    # 2. Department-wise student count
    if any(phrase in q for phrase in [
        "department-wise", "department wise",
        "count by department", "students per department",
        "department distribution", "department breakdown"
    ]):
        departments = {}

        for student in students:
            department = student["department"]
            departments.setdefault(department, []).append(student["name"])

        result = "\n".join(
            f"- {department}: {len(names)} ({', '.join(names)})"
            for department, names in sorted(departments.items())
        )

        return f"Department-wise student count:\n{result}"

    # 3. Department with the most students
    if any(phrase in q for phrase in [
        "most students", "highest number of students",
        "largest department", "top department"
    ]):
        departments = Counter(s["department"] for s in students)
        highest = max(departments.values())
        winners = [
            name for name, count in departments.items()
            if count == highest
        ]
        result = ", ".join(
            f"{name} ({departments[name]} student(s))"
            for name in winners
        )
        return f"Department(s) with the most students: {result}."

    # 4. Class-wise student count
    if any(phrase in q for phrase in [
        "class-wise", "class wise",
        "count by class", "class distribution",
        "class breakdown"
    ]):
        classes = {}

        for student in students:
            class_name = student["class_name"]
            classes.setdefault(class_name, []).append(student["name"])

        result = "\n".join(
            f"- {class_name}: {len(names)} ({', '.join(names)})"
            for class_name, names in sorted(classes.items())
        )

        return f"Class-wise student count:\n{result}"

    # 5. Filter students by class
    class_match = re.search(
        r"\b(?:in|from|of)\s+class\s+([A-Za-z0-9-]+)\b",
        q
    )

    if class_match:
        requested_class = class_match.group(1).upper()
        matching = [
            s for s in students
            if s["class_name"].upper() == requested_class
        ]

        if not matching:
            return f"No students found in class {requested_class}."

        return f"Students in class {requested_class}:\n" + "\n".join(
            f"- {s['name']} (ID: {s['id']}), "
            f"Department: {s['department']}"
            for s in matching
        )

    # 6. Youngest student
    if any(word in q for word in ["youngest", "lowest age", "minimum age"]):
        lowest_age = min(s["age"] for s in students)
        youngest = [s for s in students if s["age"] == lowest_age]

        return "Youngest student(s):\n" + "\n".join(
            f"- {s['name']} (ID: {s['id']}), age {s['age']}"
            for s in youngest
        )

    # 7. Oldest student
    if any(word in q for word in ["oldest", "eldest", "highest age"]):
        highest_age = max(s["age"] for s in students)
        oldest = [s for s in students if s["age"] == highest_age]

        return "Oldest student(s):\n" + "\n".join(
            f"- {s['name']} (ID: {s['id']}), age {s['age']}"
            for s in oldest
        )

    # 8. Average age
    if any(phrase in q for phrase in ["average age", "mean age"]):
        average = sum(s["age"] for s in students) / len(students)
        return f"The average age of students is {average:.2f} years."

    # 9. Find student by roll number
    roll_match = re.search(
        r"\b(?:roll number|roll no|roll)\s*(?:is\s*)?([A-Za-z0-9-]+)\b",
        q
    )

    if roll_match:
        roll_number = roll_match.group(1).upper()
        matching = [
            s for s in students
            if s["roll_number"].upper() == roll_number
        ]

        if not matching:
            return f"No student found with roll number {roll_number}."

        return "\n".join(
            f"- {s['name']} (ID: {s['id']}), "
            f"Roll number: {s['roll_number']}, "
            f"Department: {s['department']}, Age: {s['age']}"
            for s in matching
        )

    # 10. Students within an age range
    range_match = re.search(r"\bbetween\s+(\d+)\s+and\s+(\d+)\b", q)

    if range_match:
        lower = int(range_match.group(1))
        upper = int(range_match.group(2))

        matching = [
            s for s in students
            if lower <= s["age"] <= upper
        ]

        if not matching:
            return f"No students found between ages {lower} and {upper}."

        return "Students in the requested age range:\n" + "\n".join(
            f"- {s['name']}, age {s['age']}"
            for s in matching
        )

    # 11. Students above a specified age
    age_match = re.search(
        r"\b(?:above|over|older than|greater than)\s+(\d+)\b",
        q
    )

    if age_match:
        age_limit = int(age_match.group(1))
        matching = [s for s in students if s["age"] > age_limit]

        if not matching:
            return f"No students are older than {age_limit}."

        return f"Students older than {age_limit}:\n" + "\n".join(
            f"- {s['name']} (ID: {s['id']}), age {s['age']}"
            for s in matching
        )

    # 12. Students in a particular department
    department_match = re.search(
        r"\b(?:in|from|belonging to)\s+(?:the\s+)?(.+?)\s+department\b",
        q
    )

    if department_match:
        requested_department = department_match.group(1).strip()
        matching = [
            s for s in students
            if s["department"].lower() == requested_department
        ]

        if not matching:
            return f"No students were found in the {requested_department} department."

        return f"Students in the {requested_department} department:\n" + "\n".join(
            f"- {s['name']} (ID: {s['id']}), "
            f"Roll number: {s['roll_number']}, Age: {s['age']}"
            for s in matching
        )

    # 13. List all students
    if any(phrase in q for phrase in [
        "list all students", "show all students",
        "list students", "show students", "all students"
    ]):
        return "Student records:\n" + "\n".join(
            f"- {s['name']} (ID: {s['id']}), "
            f"Roll number: {s['roll_number']}, "
            f"Department: {s['department']}"
            for s in students
        )

    return None


async def answer_student_question(question: str, students: list[dict]) -> str:
    # First, try exact answers using Python and database records.
    database_answer = answer_from_database(question, students)

    if database_answer is not None:
        return database_answer

    # If the question needs a descriptive answer, use Ollama.
    context = "\n".join(
        f"ID={s['id']}; name={s['name']}; age={s['age']}; "
        f"class={s['class_name']}; email={s['email']}; "
        f"roll_number={s['roll_number']}; department={s['department']}"
        for s in students
    ) or "There are currently no student records."

    prompt = f"""
You are a student-record assistant. Answer the user's question using ONLY the
student data supplied below. Do not invent students, fields, or facts.
If the data does not contain the answer, say so.
Do not claim to create, update, or delete records.
Be concise and identify students by name and ID when useful.

STUDENT DATA:
{context}

USER QUESTION:
{question}

ANSWER:
""".strip()

    try:
        async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT_SECONDS) as client:
            response = await client.post(
                f"{OLLAMA_URL.rstrip('/')}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False
                }
            )
            response.raise_for_status()
            payload = response.json()
            answer = payload.get("response", "").strip()

            if not answer:
                raise HTTPException(
                    status_code=502,
                    detail="Ollama returned an empty response."
                )

            return answer

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail=f"Cannot connect to Ollama at {OLLAMA_URL}. Start Ollama and verify the model is installed."
        )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Ollama took too long to respond."
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama returned HTTP {exc.response.status_code}."
        )