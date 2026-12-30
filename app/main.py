import logging
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from app.config import OLLAMA_URL, OLLAMA_MODEL
from app.database import initialize_database
from app.schemas import StudentCreate, StudentUpdate, StudentOut, AskRequest, AskResponse
from app import student_service
from app.ai_service import answer_student_question

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
logger = logging.getLogger("student-api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    logger.info("Database initialized. Student API starting.")
    yield
    logger.info("Student API shutting down.")

app = FastAPI(
    title="Local AI-Powered Student CRUD API",
    description="Student CRUD operations and natural-language questions answered by a local Ollama model.",
    version="1.0.0",
    lifespan=lifespan
)

# Restrict this list to your actual frontend origin if you add a browser frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

@app.get("/", tags=["System"])
def root():
    return {"message": "Student API is running", "docs": "/docs"}

@app.get("/health", tags=["System"])
def health():
    return {"status": "ok", "service": "student-api"}

@app.get("/system/status", tags=["System"])
async def system_status():
    """Backend-only system status, including whether the local Ollama service responds."""
    ollama_status = "unavailable"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(f"{OLLAMA_URL.rstrip('/')}/api/tags")
            response.raise_for_status()
            ollama_status = "available"
    except Exception:
        pass
    return {
        "backend": "running",
        "database": "configured",
        "ollama": ollama_status,
        "ollama_model_configured": OLLAMA_MODEL
    }

@app.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED, tags=["Students"])
def create_student(student: StudentCreate):
    logger.info("Creating student with email=%s", student.email)
    return student_service.create_student(student.model_dump())

@app.get("/students", response_model=list[StudentOut], tags=["Students"])
def list_students():
    return student_service.list_students()

@app.get("/students/{student_id}", response_model=StudentOut, tags=["Students"])
def get_student(student_id: int):
    return student_service.get_student(student_id)

@app.put("/students/{student_id}", response_model=StudentOut, tags=["Students"])
def update_student(student_id: int, student: StudentUpdate):
    logger.info("Updating student id=%s", student_id)
    return student_service.update_student(student_id, student.model_dump(exclude_unset=True))

@app.delete("/students/{student_id}", tags=["Students"])
def delete_student(student_id: int):
    logger.info("Deleting student id=%s", student_id)
    return student_service.delete_student(student_id)

@app.post("/ask", response_model=AskResponse, tags=["Local AI"])
async def ask_question(request: AskRequest):
    students = student_service.list_students()
    answer = await answer_student_question(request.question, students)
    logger.info("Answered natural-language question using %d student records", len(students))
    return AskResponse(
        question=request.question,
        answer=answer,
        records_considered=len(students),
        model=OLLAMA_MODEL
    )
