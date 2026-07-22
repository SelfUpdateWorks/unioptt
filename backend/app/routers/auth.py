"""
Authentication router — fully wired to PostgreSQL.
"""
from __future__ import annotations
import uuid
import random
import string
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Request, status, Depends
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.database import get_db
from app.models.user import User, ParentConsentLog
from app.models.student import StudentProfile
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, ParentConsentRequest

router = APIRouter()
settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_otp_store: dict[str, str] = {}


def _make_token(user_id: str, is_minor: bool, consent_verified: bool) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": user_id, "is_minor": is_minor, "consent_verified": consent_verified, "exp": expire},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


def _gen_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Bu e-posta adresi zaten kayitli.")

    current_year = datetime.now().year
    age = current_year - body.birth_year
    is_minor = age < 18

    # bcrypt hard-limits passwords at 72 bytes; truncate silently
    safe_password = body.password[:72]
    user = User(
        id=str(uuid.uuid4()),
        email=body.email,
        password_hash=pwd_context.hash(safe_password),
        is_minor=is_minor,
        consent_verified=not is_minor,
    )
    db.add(user)

    profile = StudentProfile(
        id=str(uuid.uuid4()),
        user_id=user.id,
        birth_year=body.birth_year,
        city_of_residence="",
        primary_citizenship="TR",
        curriculum_type="STANDARD_YKS",
        gpa_unweighted=0.0,
        max_annual_budget_usd=0.0,
    )
    db.add(profile)
    await db.commit()

    if is_minor:
        otp = _gen_otp()
        _otp_store[user.id] = otp
        print(f"[DEV] Parental OTP for user {user.id}: {otp}")
        return {
            "status": "pending_consent",
            "user_id": user.id,
            "student_profile_id": profile.id,
            "is_minor": True,
            "message": "Veli dogrulama kodu sunucu loglarinda goruntuleyin (gelistirme modu).",
        }

    return {
        "status": "created",
        "user_id": user.id,
        "student_profile_id": profile.id,
        "is_minor": False,
        "token": _make_token(user.id, is_minor=False, consent_verified=True),
    }


@router.post("/consent/verify", response_model=TokenResponse)
async def verify_parental_consent(
    body: ParentConsentRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user_id = None
    for uid, stored_otp in _otp_store.items():
        if stored_otp == body.token:
            user_id = uid
            break

    if not user_id:
        raise HTTPException(status_code=400, detail="Gecersiz veya suresi dolmus dogrulama kodu.")

    if not body.consent_given:
        raise HTTPException(status_code=400, detail="Veli onay vermedi.")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanici bulunamadi.")

    user.consent_verified = True
    user.consent_verified_at = datetime.now(timezone.utc)
    user.parent_email = body.parent_email
    user.parent_phone = body.parent_phone

    log = ParentConsentLog(
        id=str(uuid.uuid4()),
        user_id=user_id,
        verified_ip=request.client.host if request.client else "unknown",
        verification_method="SMS_OTP",
        consent_blob=f"Parent: {body.parent_email} | {body.parent_phone} | Consent: True",
    )
    db.add(log)
    await db.commit()
    _otp_store.pop(user_id, None)

    profile_result = await db.execute(
        select(StudentProfile).where(StudentProfile.user_id == user_id)
    )
    profile = profile_result.scalar_one_or_none()

    return TokenResponse(
        access_token=_make_token(user_id, is_minor=True, consent_verified=True),
        is_minor=True,
        consent_verified=True,
        student_profile_id=profile.id if profile else None,
    )


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not pwd_context.verify(body.password[:72], user.password_hash):
        raise HTTPException(status_code=401, detail="E-posta veya sifre hatali.")

    if user.is_minor and not user.consent_verified:
        raise HTTPException(status_code=403, detail="Veli onayi bekleniyor.")

    # Fetch the student profile id so the frontend can persist it
    profile_result = await db.execute(
        select(StudentProfile).where(StudentProfile.user_id == user.id)
    )
    profile = profile_result.scalar_one_or_none()

    return TokenResponse(
        access_token=_make_token(user.id, user.is_minor, user.consent_verified),
        is_minor=user.is_minor,
        consent_verified=user.consent_verified,
        student_profile_id=profile.id if profile else None,
    )
