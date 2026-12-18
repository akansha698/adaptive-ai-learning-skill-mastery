
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.database import engine

from app.services.mastery import (
    update_topic_mastery,
    generate_knowledge_gap_report,
    recommend_learning_topics
)

app = FastAPI(
    title="Adaptive AI Learning Platform",
    description="Backend API for Adaptive Learning",
    version="1.0.0"
)


# Student registration model
class StudentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    goal: str | None = None
    language: str | None = None
    level: str | None = None
    available_time: int | None = Field(default=None, ge=0)


# Home API
@app.get("/")
def home():
    return {
        "message": "Welcome to Adaptive AI Learning Platform",
        "status": "Backend is running"
    }


# Database health check
@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception as e:
        print("DATABASE ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Database connection failed"
        )


# Get all students
@app.get("/students")
def get_students():

    query = text("""
        SELECT id, name, goal, language, level, available_time
        FROM users
        ORDER BY id
    """)

    with engine.connect() as connection:
        result = connection.execute(query)
        students = result.mappings().all()

    return [dict(student) for student in students]


# Register a new student
@app.post("/students")
def create_student(student: StudentCreate):

    query = text("""
        INSERT INTO users
        (name, goal, language, level, available_time)
        VALUES
        (:name, :goal, :language, :level, :available_time)
        RETURNING id, name, goal, language, level, available_time
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            student.model_dump()
        )

        new_student = result.mappings().one()

    return {
        "message": "Student registered successfully",
        "student": dict(new_student)
    }


# Get student performance
@app.get("/students/{user_id}/performance")
def get_student_performance(user_id: int):

    query = text("""
        SELECT *
        FROM student_performance_summary
        WHERE user_id = :user_id
    """)

    with engine.connect() as connection:
        result = connection.execute(
            query,
            {"user_id": user_id}
        )

        performance = result.mappings().first()

    if performance is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found or no performance record"
        )

    return dict(performance)


# Update topic mastery
@app.post("/students/{user_id}/mastery/{topic_id}")
def update_mastery(user_id: int, topic_id: int):

    try:
        result = update_topic_mastery(user_id, topic_id)

        if result["mastery_score"] is None:
            raise HTTPException(
                status_code=400,
                detail=result["message"]
            )

        return result

    except HTTPException:
        raise

    except Exception as e:
        print("MASTERY ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Unable to update topic mastery"
        )


# Get student knowledge gaps
@app.get("/students/{user_id}/knowledge-gaps")
def get_knowledge_gaps(user_id: int):

    try:
        report = generate_knowledge_gap_report(user_id)

        return {
            "user_id": user_id,
            "knowledge_gaps": report
        }

    except Exception as e:
        print("KNOWLEDGE GAP ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Unable to generate knowledge gap report"
        )


# Get recommended topics
@app.get("/students/{user_id}/recommendations")
def get_recommendations(user_id: int):

    try:
        recommendations = recommend_learning_topics(user_id)

        return {
            "user_id": user_id,
            "recommendations": recommendations
        }

    except Exception as e:
        print("RECOMMENDATION ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Unable to generate recommendations"
        )
