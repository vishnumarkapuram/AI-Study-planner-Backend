from pydantic import BaseModel, EmailStr, Field
from typing import List, Dict, Any, Optional
import datetime

# User schemas
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    username: str
    password: str

class UserOut(BaseModel):
    user_id: int
    username: str
    email: EmailStr
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    user_id: Optional[int] = None

# Study Plan schemas
class SubjectInput(BaseModel):
    name: str
    difficulty: str  # 'High', 'Medium', 'Low'
    syllabus: Optional[str] = ""


class StudyPlanCreate(BaseModel):
    exam_date: datetime.date
    daily_hours: float = Field(..., gt=0, le=24)
    subjects: List[SubjectInput]

class StudyPlanOut(BaseModel):
    plan_id: int
    user_id: int
    exam_date: datetime.date
    daily_hours: float
    subjects: List[Dict[str, Any]]
    plan_data: Dict[str, Any]
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# Task schemas
class TaskOut(BaseModel):
    task_id: int
    plan_id: int
    user_id: int
    subject: str
    topic: str
    study_guide: Optional[str] = None
    scheduled_date: datetime.date
    is_done: bool


    class Config:
        from_attributes = True

class TaskCompleteToggle(BaseModel):
    is_done: bool

# Chat schemas
class ChatCreate(BaseModel):
    message: str

class ChatOut(BaseModel):
    chat_id: int
    user_id: int
    role: str
    message: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# PDF schemas
class PDFDocumentOut(BaseModel):
    doc_id: int
    filename: str
    uploaded_at: datetime.datetime

    class Config:
        from_attributes = True

class PDFQuestion(BaseModel):
    question: str
    doc_id: Optional[int] = None


class PDFAnswer(BaseModel):
    answer: str
    source_reference: Optional[str] = None

# Dashboard schemas
class SubjectProgress(BaseModel):
    subject: str
    total_tasks: int
    completed_tasks: int
    progress_percentage: float

class DashboardOut(BaseModel):
    overall_progress: float
    completed_tasks: int
    pending_tasks: int
    streak_counter: int
    subject_progress: List[SubjectProgress]

# Profile schemas
class ProfileUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=100)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=6)

class ProfileOut(BaseModel):
    user_id: int
    username: str
    email: EmailStr
    created_at: datetime.datetime
    total_plans: int
    total_pdfs: int

    class Config:
        from_attributes = True
