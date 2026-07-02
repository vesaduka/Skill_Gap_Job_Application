from __future__ import annotations

import sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text

from backend.database import SessionLocal
from backend.models.application import Application
from backend.models.course_recommendation import CourseRecommendation, CourseSourceEnum
from backend.models.job_listing import JobListing, JobStatusEnum
from backend.models.resume import Resume
from backend.models.skill_gap import SkillGap
from backend.models.user import Candidate, Recruiter, RoleEnum, User
from backend.services.ai_engine_service import (
    extract_skills,
    extract_text,
    generate_semantic_vector,
)
from backend.services.auth_service import hash_password
from backend.services.matching_service import get_match_score_and_gaps


DEMO_PASSWORD = "DemoPass123"
DEMO_CANDIDATE_EMAIL = "demo.candidate@example.com"
DEMO_RECRUITER_EMAIL = "demo.recruiter@example.com"


def demo_id(name: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"skill-gap-demo:{name}"))


def main() -> None:
    upload_dir = ROOT / "backend" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    resume_file = upload_dir / "demo_candidate_cv.pdf"
    source_pdf = ROOT / "tests" / "fixtures" / "sample_cv.pdf"
    resume_file.write_bytes(source_pdf.read_bytes())

    db = SessionLocal()
    try:
        db.execute(
            text(
                "DELETE FROM users WHERE email IN (:candidate_email, :recruiter_email)"
            ),
            {
                "candidate_email": DEMO_CANDIDATE_EMAIL,
                "recruiter_email": DEMO_RECRUITER_EMAIL,
            },
        )
        db.execute(
            text(
                "DELETE FROM course_recommendations "
                "WHERE skill_name IN ('Docker', 'Kubernetes')"
            )
        )
        db.flush()

        candidate_user = User(
            id=demo_id("candidate-user"),
            email=DEMO_CANDIDATE_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            role=RoleEnum.CANDIDATE,
        )
        recruiter_user = User(
            id=demo_id("recruiter-user"),
            email=DEMO_RECRUITER_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            role=RoleEnum.RECRUITER,
        )
        db.add_all([candidate_user, recruiter_user])
        db.flush()

        candidate = Candidate(
            user_id=candidate_user.id,
            first_name="Demo",
            last_name="Candidate",
            city="Tirana",
            professional_title="Backend Developer",
        )
        recruiter = Recruiter(
            user_id=recruiter_user.id,
            company_name="Demo Skills LLC",
            industry="Software",
            company_description="Demo company for the skill-gap platform preview.",
        )
        db.add_all([candidate, recruiter])
        db.flush()

        text_value = extract_text(str(resume_file))
        skills = extract_skills(text_value)
        resume_vector = generate_semantic_vector(text_value)
        resume = Resume(
            id=demo_id("resume"),
            candidate_id=candidate_user.id,
            file_path=resume_file.relative_to(ROOT).as_posix(),
            file_name="demo_candidate_cv.pdf",
            extracted_text=text_value,
            parsed_skills=skills,
            semantic_vector=resume_vector,
            is_processed=True,
            is_active=True,
        )
        db.add(resume)
        db.flush()
        candidate.default_resume_id = resume.id

        job_description = (
            "Backend developer role using Python, FastAPI, MySQL, REST API, "
            "JWT, Docker, Kubernetes, and React dashboard collaboration."
        )
        job = JobListing(
            id=demo_id("job"),
            recruiter_id=recruiter_user.id,
            title="Demo Backend Developer",
            description=job_description,
            location="Tirana / Remote",
            required_skills=["Python", "FastAPI", "Docker", "Kubernetes", "REST API"],
            semantic_vector=generate_semantic_vector(job_description),
            status=JobStatusEnum.OPEN,
            is_processed=True,
        )
        db.add(job)
        db.flush()

        match = get_match_score_and_gaps(resume.id, job.id, db)
        application = Application(
            id=demo_id("application"),
            candidate_id=candidate_user.id,
            resume_id=resume.id,
            job_id=job.id,
            match_score_at_apply=match["match_score"],
        )
        db.add(application)
        db.flush()
        for missing_skill in match["skill_gaps"]:
            db.add(
                SkillGap(
                    id=demo_id(f"skill-gap:{missing_skill}"),
                    application_id=application.id,
                    missing_skill_name=missing_skill,
                )
            )

        for skill in ("Docker", "Kubernetes"):
            db.merge(
                CourseRecommendation(
                    id=demo_id(f"course:{skill}"),
                    skill_name=skill,
                    source=CourseSourceEnum.LOCAL,
                    course_data=[
                        {
                            "title": f"Udemy search for {skill}",
                            "url": f"https://www.udemy.com/courses/search/?q={skill}",
                            "platform": "Udemy",
                            "rating": None,
                        },
                    ],
                )
            )

        db.commit()
        print("Demo data ready.")
        print(f"Candidate: {DEMO_CANDIDATE_EMAIL} / {DEMO_PASSWORD}")
        print(f"Recruiter:  {DEMO_RECRUITER_EMAIL} / {DEMO_PASSWORD}")
        print(f"Job:        {job.title}")
        print(f"Match:      {match['match_score']}%")
        print(f"Gaps:       {', '.join(match['skill_gaps']) or 'None'}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
