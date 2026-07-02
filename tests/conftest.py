from __future__ import annotations

import os
from pathlib import Path

import pymysql
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import text


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ["DB_NAME"] = "job_platform_test"


def _reset_test_database() -> None:
    password = os.getenv("DB_PASSWORD", "")
    connection = pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=password,
        autocommit=True,
    )
    schema = (ROOT / "backend" / "schema.sql").read_text(encoding="utf-8")
    schema = schema.replace("job_platform", "job_platform_test")
    statements = [statement.strip() for statement in schema.split(";") if statement.strip()]
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
    connection.close()


_reset_test_database()

from backend.database import engine  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def db_cleanup():
    yield
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM users WHERE email LIKE 'pytest.%@example.com'"))
        conn.execute(text("DELETE FROM course_recommendations WHERE skill_name LIKE 'Pytest%'"))

