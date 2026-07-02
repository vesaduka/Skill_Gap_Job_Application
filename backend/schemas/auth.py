from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.models.user import RoleEnum


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: RoleEnum
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=120)
    professional_title: str | None = Field(default=None, max_length=160)
    company_name: str | None = Field(default=None, max_length=180)
    industry: str | None = Field(default=None, max_length=120)
    company_description: str | None = None

    @model_validator(mode="after")
    def validate_role_fields(self) -> "RegisterRequest":
        if self.role == RoleEnum.CANDIDATE and (
            not self.first_name or not self.last_name
        ):
            raise ValueError("Candidate registration requires first_name and last_name")
        if self.role == RoleEnum.RECRUITER and not self.company_name:
            raise ValueError("Recruiter registration requires company_name")
        return self


class RegisterResponse(BaseModel):
    message: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    role: RoleEnum


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordResponse(BaseModel):
    message: str


class CurrentUserResponse(BaseModel):
    id: str
    email: EmailStr
    role: RoleEnum


class ProfileUpdateRequest(BaseModel):
    email: EmailStr | None = None
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=120)
    professional_title: str | None = Field(default=None, max_length=160)
    company_name: str | None = Field(default=None, max_length=180)
    industry: str | None = Field(default=None, max_length=120)
    company_description: str | None = None


class ProfileResponse(BaseModel):
    id: str
    email: EmailStr
    role: RoleEnum
    profile_picture_url: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    city: str | None = None
    professional_title: str | None = None
    company_name: str | None = None
    industry: str | None = None
    company_description: str | None = None
