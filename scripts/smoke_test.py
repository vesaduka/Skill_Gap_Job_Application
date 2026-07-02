from __future__ import annotations

import sys

import httpx


BASE_URL = "http://127.0.0.1:8000"
DEMO_PASSWORD = "DemoPass123"
DEMO_CANDIDATE_EMAIL = "demo.candidate@example.com"
DEMO_RECRUITER_EMAIL = "demo.recruiter@example.com"


def require(response: httpx.Response, label: str) -> dict | list:
    if response.status_code >= 400:
        raise RuntimeError(f"{label} failed: {response.status_code} {response.text}")
    if response.content:
        return response.json()
    return {}


def login(client: httpx.Client, email: str) -> str:
    data = require(
        client.post(
            "/api/auth/login",
            json={"email": email, "password": DEMO_PASSWORD},
        ),
        f"login {email}",
    )
    return data["access_token"]


def main() -> None:
    with httpx.Client(base_url=BASE_URL, timeout=60) as client:
        require(client.get("/health"), "health")
        require(client.get("/health/db"), "database health")
        require(client.get("/health/ai"), "AI health")

        candidate_token = login(client, DEMO_CANDIDATE_EMAIL)
        recruiter_token = login(client, DEMO_RECRUITER_EMAIL)
        candidate_headers = {"Authorization": f"Bearer {candidate_token}"}
        recruiter_headers = {"Authorization": f"Bearer {recruiter_token}"}

        jobs = require(client.get("/api/jobs", headers=candidate_headers), "list jobs")
        demo_jobs = [job for job in jobs if job["title"] == "Demo Backend Developer"]
        if not demo_jobs:
            raise RuntimeError("Demo job was not found. Run scripts/seed_demo.py.")
        job_id = demo_jobs[0]["job_id"]

        detail = require(
            client.get(f"/api/jobs/{job_id}", headers=candidate_headers),
            "job detail",
        )
        match = require(
            client.get(f"/api/jobs/{job_id}/match-score", headers=candidate_headers),
            "candidate match score",
        )
        applications = require(
            client.get("/api/applications/me", headers=candidate_headers),
            "candidate applications",
        )
        applicants = require(
            client.get(f"/api/jobs/{job_id}/applicants", headers=recruiter_headers),
            "recruiter applicants",
        )
        if not applicants or not applicants[0].get("cv_url"):
            raise RuntimeError("Applicant CV URL was not returned")
        cv_response = client.get(applicants[0]["cv_url"], headers=recruiter_headers)
        if cv_response.status_code >= 400:
            raise RuntimeError(f"CV download failed: {cv_response.status_code}")
        first_gap = match["skill_gaps"][0] if match["skill_gaps"] else "Docker"
        courses = require(
            client.get(
                f"/api/skills/{first_gap}/courses",
                headers=candidate_headers,
            ),
            "course recommendations",
        )

    print("Smoke test passed.")
    print(f"Job:          {detail['title']}")
    print(f"Match score:  {match['match_score']}%")
    print(f"Skill gaps:   {', '.join(match['skill_gaps']) or 'None'}")
    print(f"Applications: {len(applications)}")
    print(f"Applicants:   {len(applicants)}")
    print(f"Courses:      {len(courses)} for {first_gap}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Smoke test failed: {exc}", file=sys.stderr)
        sys.exit(1)
