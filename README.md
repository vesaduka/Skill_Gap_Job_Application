# SkillGap Jobs

SkillGap Jobs is a full-stack job matching platform. Candidates can upload a CV, extract skills, compare themselves against job listings, review skill gaps, get course recommendations, and apply. Recruiters can publish jobs and review ranked applicants.

## Tech Stack

- Frontend: React, Vite, React Router, Axios, Recharts, Lucide
- Backend: FastAPI, SQLAlchemy, PyMySQL, Pydantic, JWT authentication
- AI/NLP: PyMuPDF, spaCy, Sentence Transformers, NumPy, SciPy
- Database: MySQL
- Tests: pytest, Vite build, oxlint

## Requirements

- Windows PowerShell
- Python 3.10+
- Node.js 18+
- npm 9+
- MySQL 5.7+ or MySQL 8+
- Git

The helper scripts expect the local MySQL service to be named `MYSQL80` when automatic service startup is needed. If your MySQL service has another name, start MySQL manually before running the app.

## First-Time Setup

Create and install the backend environment:

```powershell
py -3.10 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Install frontend dependencies:

```powershell
cd frontend
npm install
cd ..
```

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set at least:

```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=job_platform
DB_USER=root
DB_PASSWORD=your_mysql_password
SECRET_KEY=replace_with_a_minimum_32_character_secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
UPLOAD_DIR=uploads/
```

RapidAPI settings are optional. If the course API is unavailable or not configured, the backend falls back to local/cached course recommendations.

Create the database schema:

```powershell
Get-Content -Raw backend/schema.sql | mysql -u root -p
```

## Run The App

Start the backend and frontend together:

```powershell
.\scripts\start.ps1
```

This starts:

- Frontend: `http://127.0.0.1:5173`
- Backend: `http://127.0.0.1:8000`
- API docs: `http://127.0.0.1:8000/docs`

The script also opens the frontend in your browser.

## Demo Preview

To seed demo data, run a smoke test, and start the full app:

```powershell
.\scripts\demo.ps1
```

Demo accounts:

```text
Candidate: demo.candidate@example.com / DemoPass123
Recruiter:  demo.recruiter@example.com / DemoPass123
```

The demo includes a candidate, recruiter, uploaded CV data, an open job, match score, skill gaps, course recommendations, and an application.

## Manual Run Commands

Backend only:

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Frontend only:

```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```

## Verification

Run backend tests:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Run frontend checks:

```powershell
cd frontend
npm run lint
npm run build
cd ..
```

Run a live smoke test against the running backend:

```powershell
.\venv\Scripts\python.exe scripts\smoke_test.py
```

Run the AI pipeline script:

```powershell
.\venv\Scripts\python.exe tests\test_pipeline.py
```

## Main Workflow

1. Register or sign in as a recruiter.
2. Create a job listing with required skills and details.
3. Register or sign in as a candidate.
4. Upload a CV, for example `tests/fixtures/sample_cv.pdf`.
5. Browse jobs and open a job detail page.
6. Review match score, matched skills, missing skills, and recommendations.
7. Apply as the candidate.
8. Sign in as the recruiter and review ranked applicants.

## Project Structure

```text
.
|-- ai_engine/              # CV parsing, skill extraction, semantic vectors
|-- backend/                # FastAPI app, routes, models, schemas, services
|-- frontend/               # React/Vite single-page app
|-- scripts/                # Start, demo seed, and smoke-test helpers
|-- tests/                  # Backend, workflow, auth, and AI tests
|-- requirements.txt        # Python dependencies
`-- README.md
```

## Notes

- `.env`, `venv/`, `node_modules/`, generated builds, uploaded PDFs, logs, and caches are ignored by Git.
- Authentication uses JWT access tokens.
- The frontend keeps the active token in React state.
- Uploaded CVs are processed into extracted skills and semantic vectors.
- Skill matching uses JSON-stored vectors from MySQL and NumPy/SciPy calculations in the backend.
- Course recommendation failures do not block the app; fallback results are returned instead.
