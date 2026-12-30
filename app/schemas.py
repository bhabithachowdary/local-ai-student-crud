from pydantic import BaseModel, ConfigDict, EmailStr, Field

class StudentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    age: int = Field(ge=1, le=120)
    class_name: str = Field(min_length=1, max_length=50)
    email: EmailStr
    roll_number: str = Field(min_length=1, max_length=30)
    department: str = Field(min_length=1, max_length=100)

class StudentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    age: int | None = Field(default=None, ge=1, le=120)
    class_name: str | None = Field(default=None, min_length=1, max_length=50)
    email: EmailStr | None = None
    roll_number: str | None = Field(default=None, min_length=1, max_length=30)
    department: str | None = Field(default=None, min_length=1, max_length=100)

class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    age: int
    class_name: str
    email: str
    roll_number: str
    department: str
    created_at: str
    updated_at: str

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)

class AskResponse(BaseModel):
    question: str
    answer: str
    records_considered: int
    model: str
