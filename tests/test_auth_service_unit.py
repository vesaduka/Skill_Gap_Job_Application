from __future__ import annotations

import pytest
from jose import jwt

from backend.config import settings
from backend.services.auth_service import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_is_not_plain_text_and_verifies():
    hashed = hash_password("StrongPass123")

    assert hashed != "StrongPass123"
    assert verify_password("StrongPass123", hashed) is True
    assert verify_password("WrongPass123", hashed) is False


def test_access_token_can_be_decoded_with_expected_claims():
    token = create_access_token({"sub": "user-1", "role": "CANDIDATE"})

    decoded = decode_token(token)

    assert decoded["sub"] == "user-1"
    assert decoded["role"] == "CANDIDATE"
    assert "exp" in decoded


def test_decode_token_rejects_tampered_token():
    token = jwt.encode(
        {"sub": "user-1"},
        "wrong-secret",
        algorithm=settings.algorithm,
    )

    with pytest.raises(ValueError, match="Invalid or expired token"):
        decode_token(token)
