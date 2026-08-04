from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    birth_year: int


class ParentConsentRequest(BaseModel):
    """
    Sent by the parent to complete the minor's registration.

    `user_id` identifies whose code this is. Without it the server had to scan
    every pending code for a match, which meant two students holding the same
    six digits could verify each other's accounts.
    """
    user_id: str
    token: str          # the emailed OTP
    parent_email: EmailStr
    parent_phone: str = ""
    consent_given: bool


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    is_minor: bool
    consent_verified: bool
    student_profile_id: Optional[str] = None


class UserOut(BaseModel):
    id: str
    email: str
    is_minor: bool
    consent_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True
