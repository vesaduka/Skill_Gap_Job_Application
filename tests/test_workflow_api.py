from __future__ import annotations

import time
from datetime import date, timedelta
from pathlib import Path

import fitz
from sqlalchemy import text

from backend.database import engine
import backend.services.matching_service as matching_service
import backend.services.recommendation_service as recommendation_service
from backend.services.recommendation_service import _parse_course_response


def _register_and_login(client, payload):
    client.post("/api/auth/register", json=payload)
    response = client.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _write_pdf(path: Path, text: str) -> None:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.save(path)
    document.close()


def test_paid_udemy_course_response_is_parsed():
    courses = _parse_course_response(
        [
            {
                "title": "React JS Fundamentals & State Management: Practice Exams",
                "coupon": "https://www.udemy.com/course/7207053/?couponCode=TEST",
                "platform": "Udemy",
                "rating": 4,
            }
        ]
    )

    assert courses == [
        {
            "title": "React JS Fundamentals & State Management: Practice Exams",
            "url": "https://www.udemy.com/course/7207053/?couponCode=TEST",
            "platform": "Udemy",
            "rating": 4.0,
        }
    ]


def test_course_lookup_uses_database_fallback_when_rapidapi_fails(client, db_cleanup, monkeypatch):
    candidate = {
        "email": "pytest.course-fallback.candidate@example.com",
        "password": "StrongPass123",
        "role": "CANDIDATE",
        "first_name": "Course",
        "last_name": "Fallback",
    }
    candidate_headers = _register_and_login(client, candidate)

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO course_recommendations (id, skill_name, source, course_data)
                VALUES (
                    'pytest-course-fallback',
                    'PytestFallbackSkill',
                    'LOCAL',
                    JSON_ARRAY(JSON_OBJECT(
                        'title', 'Stored fallback course',
                        'url', 'https://example.com/stored-fallback-course',
                        'platform', 'Local DB',
                        'rating', NULL
                    ))
                )
                ON DUPLICATE KEY UPDATE
                    source = VALUES(source),
                    course_data = VALUES(course_data)
                """
            )
        )

    async def fail_rapidapi(_skill_name):
        raise RuntimeError("RapidAPI unavailable")

    monkeypatch.setattr(recommendation_service, "_rapidapi_configured", lambda: True)
    monkeypatch.setattr(recommendation_service, "_fetch_from_rapidapi", fail_rapidapi)

    response = client.get(
        "/api/skills/PytestFallbackSkill/courses", headers=candidate_headers
    )

    assert response.status_code == 200
    assert response.json() == [
        {
            "title": "Stored fallback course",
            "url": "https://example.com/stored-fallback-course",
            "platform": "Local DB",
            "rating": None,
        }
    ]


def test_resume_job_matching_application_and_courses(client, db_cleanup, monkeypatch):
    candidate = {
        "email": "pytest.workflow.candidate@example.com",
        "password": "StrongPass123",
        "role": "CANDIDATE",
        "first_name": "Workflow",
        "last_name": "Candidate",
    }
    recruiter = {
        "email": "pytest.workflow.recruiter@example.com",
        "password": "StrongPass123",
        "role": "RECRUITER",
        "company_name": "Workflow LLC",
    }
    candidate_headers = _register_and_login(client, candidate)
    recruiter_headers = _register_and_login(client, recruiter)

    with Path("tests/fixtures/sample_cv.pdf").open("rb") as handle:
        upload = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("sample_cv.pdf", handle, "application/pdf")},
        )
    assert upload.status_code == 201
    resume_id = upload.json()["resume_id"]

    job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "Pytest Backend Role",
            "description": "Python FastAPI MySQL Docker Kubernetes REST API role.",
            "location": "Tirana / Remote",
            "required_skills": ["Python", "FastAPI", "Docker", "Kubernetes"],
        },
    )
    assert job.status_code == 201
    job_id = job.json()["job_id"]

    miss_start = time.perf_counter()
    miss = client.get(f"/api/jobs/{job_id}/match-score", headers=candidate_headers)
    miss_elapsed = time.perf_counter() - miss_start
    original_precise_match = matching_service._calculate_precise_match
    monkeypatch.setattr(
        matching_service,
        "_calculate_precise_match",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("cache hit should not recalculate match score")
        ),
    )
    hit_start = time.perf_counter()
    hit = client.get(f"/api/jobs/{job_id}/match-score", headers=candidate_headers)
    hit_elapsed = time.perf_counter() - hit_start
    assert miss.status_code == 200
    assert hit.json() == miss.json()
    assert miss_elapsed < 0.5
    assert hit_elapsed < 0.1
    monkeypatch.setattr(matching_service, "_calculate_precise_match", original_precise_match)
    assert {"match_score", "skill_match_score", "skill_gaps"}.issubset(
        miss.json()
    )
    assert "semantic_score" not in miss.json()
    assert "Docker" in miss.json()["skill_gaps"]

    inferred_job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "Container Platform Engineer",
            "description": "Build REST API services with Docker and Kubernetes for production teams.",
            "required_skills": [],
        },
    )
    assert inferred_job.status_code == 201
    inferred_match = client.get(
        f"/api/jobs/{inferred_job.json()['job_id']}/match-score",
        headers=candidate_headers,
    )
    assert inferred_match.status_code == 200
    assert {"Docker", "Kubernetes"}.issubset(set(inferred_match.json()["skill_gaps"]))
    assert inferred_match.json()["skill_match_score"] < 100

    pasted_requirements_job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "AI Engineer Internship",
            "description": (
                "Python developer working on AI/ML solutions, data preprocessing, "
                "evaluation metrics, RAG, vector databases, and OpenAI API integrations."
            ),
            "required_skills": [
                "and data preprocessing. You use Git",
                "and frameworks like LangChain/LlamaIndex. Familiarity with Azure OpenAI / OpenAI API and building simple APIs (FastAPI/Flask).",
                "Requirements Python & ML Foundations (Must-Have) You write clean Python; you're comfortable with NumPy/pandas",
                "vector databases (FAISS/Pinecone)",
            ],
        },
    )
    assert pasted_requirements_job.status_code == 201
    pasted_detail = client.get(
        f"/api/jobs/{pasted_requirements_job.json()['job_id']}",
        headers=recruiter_headers,
    )
    assert pasted_detail.status_code == 200
    pasted_skills = pasted_detail.json()["required_skills"]
    assert "and data preprocessing. You use Git" not in pasted_skills
    assert "Requirements Python & ML Foundations (Must-Have) You write clean Python; you're comfortable with NumPy/pandas" not in pasted_skills
    assert {"Python", "Git", "LangChain", "LlamaIndex", "OpenAI API", "FastAPI", "Flask", "NumPy", "Pandas", "FAISS", "Pinecone"}.issubset(set(pasted_skills))

    expired_job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "Expired Pytest Role",
            "description": "Expired role using Python and FastAPI.",
            "required_skills": ["Python", "FastAPI"],
            "deadline": (date.today() - timedelta(days=1)).isoformat(),
        },
    )
    assert expired_job.status_code == 201
    expired_apply = client.post(
        "/api/applications",
        headers=candidate_headers,
        json={"job_id": expired_job.json()["job_id"]},
    )
    assert expired_apply.status_code == 400
    assert expired_apply.json()["detail"] == "The application deadline has passed"

    aligned_job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "Aligned FastAPI Backend Developer",
            "description": (
                "Build REST API services with Python, FastAPI, SQLAlchemy, JWT, "
                "and MySQL for an AI matching platform."
            ),
            "required_skills": ["Python", "FastAPI", "SQLAlchemy", "JWT", "MySQL", "REST API"],
        },
    )
    assert aligned_job.status_code == 201
    aligned_match = client.get(
        f"/api/jobs/{aligned_job.json()['job_id']}/match-score",
        headers=candidate_headers,
    )
    assert aligned_match.status_code == 200
    assert aligned_match.json()["skill_gaps"] == []
    assert aligned_match.json()["skill_match_score"] == 100
    assert aligned_match.json()["match_score"] >= 85

    apply = client.post(
        "/api/applications",
        headers=candidate_headers,
        json={"job_id": job_id},
    )
    assert apply.status_code == 201
    assert client.post(
        "/api/applications",
        headers=candidate_headers,
        json={"job_id": job_id, "resume_id": resume_id},
    ).status_code == 409

    application_id = apply.json()["application_id"]
    status_update = client.patch(
        f"/api/applications/{application_id}/status",
        headers=recruiter_headers,
        json={"status": "INTERVIEW"},
    )
    assert status_update.status_code == 200

    assert client.delete("/api/resumes/current", headers=candidate_headers).status_code == 200
    with Path("tests/fixtures/sample_cv.pdf").open("rb") as handle:
        replacement_upload = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("replacement_cv.pdf", handle, "application/pdf")},
        )
    assert replacement_upload.status_code == 201
    duplicate_after_cv_replacement = client.post(
        "/api/applications",
        headers=candidate_headers,
        json={"job_id": job_id},
    )
    assert duplicate_after_cv_replacement.status_code == 409
    assert duplicate_after_cv_replacement.json()["detail"] == "You have already applied for this job"

    applicants = client.get(f"/api/jobs/{job_id}/applicants", headers=recruiter_headers)
    assert applicants.status_code == 200
    assert applicants.json()[0]["application_status"] == "INTERVIEW"
    assert applicants.json()[0]["skill_match_score"] >= 0
    assert "semantic_score" not in applicants.json()[0]
    assert applicants.json()[0]["cv_url"]
    assert client.get(
        applicants.json()[0]["cv_url"], headers=recruiter_headers
    ).status_code == 200

    delete_job = client.delete(f"/api/jobs/{inferred_job.json()['job_id']}", headers=recruiter_headers)
    assert delete_job.status_code == 200
    assert client.get(f"/api/jobs/{inferred_job.json()['job_id']}", headers=recruiter_headers).status_code == 404

    profile = client.patch(
        "/api/auth/profile",
        headers=candidate_headers,
        json={"city": "Tirana", "professional_title": "Updated Developer"},
    )
    assert profile.status_code == 200
    assert profile.json()["city"] == "Tirana"

    courses = client.get("/api/skills/PytestSkill/courses", headers=candidate_headers)
    assert courses.status_code == 200
    assert len(courses.json()) == 1

    with engine.begin() as conn:
        vector_length = conn.execute(
            text("SELECT JSON_LENGTH(semantic_vector) FROM resumes WHERE id=:id"),
            {"id": resume_id},
        ).scalar_one()
        paths = [
            row[0]
            for row in conn.execute(
                text("SELECT file_path FROM resumes WHERE candidate_id=(SELECT id FROM users WHERE email=:email)"),
                {"email": candidate["email"]},
            )
        ]
    assert vector_length == 384
    for relative in paths:
        path = Path(relative)
        if path.exists():
            path.unlink()


def test_candidate_has_one_deletable_exportable_cv(client, db_cleanup):
    candidate = {
        "email": "pytest.one-cv.candidate@example.com",
        "password": "StrongPass123",
        "role": "CANDIDATE",
        "first_name": "One",
        "last_name": "Cv",
    }
    candidate_headers = _register_and_login(client, candidate)

    with Path("tests/fixtures/sample_cv.pdf").open("rb") as handle:
        upload = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("sample_cv.pdf", handle, "application/pdf")},
        )
    assert upload.status_code == 201
    resume_id = upload.json()["resume_id"]

    current = client.get("/api/resumes/current", headers=candidate_headers)
    assert current.status_code == 200
    assert current.json()["resume_id"] == resume_id
    assert current.json()["download_url"] == f"/api/resumes/{resume_id}/download"

    download = client.get(current.json()["download_url"], headers=candidate_headers)
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"

    with Path("tests/fixtures/sample_cv.pdf").open("rb") as handle:
        duplicate = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("second_cv.pdf", handle, "application/pdf")},
        )
    assert duplicate.status_code == 409

    delete = client.delete("/api/resumes/current", headers=candidate_headers)
    assert delete.status_code == 200
    assert delete.json()["message"] == "CV deleted"
    assert client.get("/api/resumes/current", headers=candidate_headers).json() is None

    with Path("tests/fixtures/sample_cv.pdf").open("rb") as handle:
        replacement = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("replacement_cv.pdf", handle, "application/pdf")},
        )
    assert replacement.status_code == 201

    with engine.begin() as conn:
        paths = [
            row[0]
            for row in conn.execute(
                text("SELECT file_path FROM resumes WHERE candidate_id=(SELECT id FROM users WHERE email=:email)"),
                {"email": candidate["email"]},
            )
        ]
    for relative in paths:
        path = Path(relative)
        if path.exists():
            path.unlink()


def test_matching_uses_current_uploaded_cv_after_replacement(client, db_cleanup, tmp_path):
    candidate = {
        "email": "pytest.current-cv.candidate@example.com",
        "password": "StrongPass123",
        "role": "CANDIDATE",
        "first_name": "Current",
        "last_name": "Cv",
    }
    recruiter = {
        "email": "pytest.current-cv.recruiter@example.com",
        "password": "StrongPass123",
        "role": "RECRUITER",
        "company_name": "Current CV LLC",
    }
    candidate_headers = _register_and_login(client, candidate)
    recruiter_headers = _register_and_login(client, recruiter)

    first_cv = tmp_path / "backend_cv.pdf"
    second_cv = tmp_path / "platform_cv.pdf"
    _write_pdf(
        first_cv,
        "Backend profile with Python, FastAPI, SQLAlchemy, JWT, MySQL, and REST APIs.",
    )
    _write_pdf(
        second_cv,
        "Platform profile with Python, Docker, Kubernetes, PostgreSQL, Linux, and Git.",
    )

    with first_cv.open("rb") as handle:
        first_upload = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("backend_cv.pdf", handle, "application/pdf")},
        )
    assert first_upload.status_code == 201

    backend_job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "FastAPI Backend Engineer",
            "description": "Build REST APIs with Python, FastAPI, SQLAlchemy, JWT, and MySQL.",
            "required_skills": ["Python", "FastAPI", "SQLAlchemy", "JWT", "MySQL", "REST API"],
        },
    )
    assert backend_job.status_code == 201
    first_match = client.get(
        f"/api/jobs/{backend_job.json()['job_id']}/match-score",
        headers=candidate_headers,
    )
    assert first_match.status_code == 200
    assert first_match.json()["skill_gaps"] == []

    assert client.delete("/api/resumes/current", headers=candidate_headers).status_code == 200
    with second_cv.open("rb") as handle:
        second_upload = client.post(
            "/api/resumes/upload",
            headers=candidate_headers,
            files={"file": ("platform_cv.pdf", handle, "application/pdf")},
        )
    assert second_upload.status_code == 201

    platform_job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={
            "title": "Platform Engineer",
            "description": "Run services with Python, Docker, Kubernetes, PostgreSQL, Linux, and Git.",
            "required_skills": ["Python", "Docker", "Kubernetes", "PostgreSQL", "Linux", "Git"],
        },
    )
    assert platform_job.status_code == 201
    second_match = client.get(
        f"/api/jobs/{platform_job.json()['job_id']}/match-score",
        headers=candidate_headers,
    )
    assert second_match.status_code == 200
    assert second_match.json()["skill_match_score"] == 100
    assert second_match.json()["skill_gaps"] == []

    old_job_new_cv_match = client.get(
        f"/api/jobs/{backend_job.json()['job_id']}/match-score",
        headers=candidate_headers,
    )
    assert old_job_new_cv_match.status_code == 200
    assert {"FastAPI", "SQLAlchemy", "JWT", "MySQL", "REST API"}.issubset(
        set(old_job_new_cv_match.json()["skill_gaps"])
    )
