from __future__ import annotations

from io import BytesIO


def test_register_login_and_rbac(client, db_cleanup):
    candidate = {
        "email": "pytest.candidate@example.com",
        "password": "StrongPass123",
        "role": "CANDIDATE",
        "first_name": "Py",
        "last_name": "Test",
    }
    recruiter = {
        "email": "pytest.recruiter@example.com",
        "password": "StrongPass123",
        "role": "RECRUITER",
        "company_name": "Pytest LLC",
    }

    assert client.post("/api/auth/register", json=candidate).status_code == 201
    assert client.post("/api/auth/register", json=recruiter).status_code == 201
    assert client.post("/api/auth/register", json=candidate).status_code == 409

    login = client.post(
        "/api/auth/login",
        json={"email": candidate["email"], "password": candidate["password"]},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.get("/api/auth/recruiter-check", headers=headers).status_code == 403
    picture = client.post(
        "/api/auth/profile-picture",
        headers=headers,
        files={"file": ("profile.png", BytesIO(b"fake-image"), "image/png")},
    )
    assert picture.status_code == 200
    assert picture.json()["profile_picture_url"]
    assert client.get(picture.json()["profile_picture_url"]).status_code == 200
    assert client.post(
        "/api/auth/login",
        json={"email": candidate["email"], "password": "bad-password"},
    ).status_code == 401
    reset = client.post(
        "/api/auth/forgot-password",
        json={"email": candidate["email"], "new_password": "NewStrongPass123"},
    )
    assert reset.status_code == 200
    assert reset.json()["message"] == "Password changed successfully"
    assert client.post(
        "/api/auth/login",
        json={"email": candidate["email"], "password": candidate["password"]},
    ).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": candidate["email"], "password": "NewStrongPass123"},
    ).status_code == 200
    assert client.post(
        "/api/auth/forgot-password",
        json={"email": "missing@example.com", "new_password": "NewStrongPass123"},
    ).status_code == 404
