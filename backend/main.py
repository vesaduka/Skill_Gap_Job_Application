from __future__ import annotations

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from backend.routes.applications import router as applications_router
from backend.routes.auth import router as auth_router
from backend.routes.courses import router as courses_router
from backend.routes.jobs import router as jobs_router
from backend.routes.resumes import router as resumes_router
from backend.database import engine


app = FastAPI(title="Skill Gap Job Application API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            database = connection.execute(text("SELECT DATABASE()")).scalar_one()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc
    return {"status": "ok", "database": database}


@app.get("/health/ai")
def health_ai() -> dict[str, int | str | list[str]]:
    try:
        from backend.services.ai_engine_service import extract_skills, generate_semantic_vector

        skills = extract_skills("Python FastAPI")
        vector = generate_semantic_vector("Python FastAPI")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"AI pipeline unavailable: {exc}") from exc
    return {"status": "ok", "skills": skills, "vector_dimensions": len(vector)}


app.include_router(auth_router)
app.include_router(jobs_router)
app.include_router(resumes_router)
app.include_router(applications_router)
app.include_router(courses_router)
