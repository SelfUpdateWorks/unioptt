"""
Authentication router — fully wired to PostgreSQL.
"""
from __future__ import annotations
import uuid
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Request, status, Depends
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from pydantic import BaseModel, EmailStr

from app.config import get_settings
from app.database import get_db
from app.models.user import User, ParentConsentLog
from app.models.student import StudentProfile
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, ParentConsentRequest
from app.services.consent_otp import issue_otp, verify_otp

router = APIRouter()
settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _make_token(user_id: str, is_minor: bool, consent_verified: bool) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": user_id, "is_minor": is_minor, "consent_verified": consent_verified, "exp": expire},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


# Maps the verifier's machine-readable reason onto a message for the student.
_OTP_ERRORS = {
    "not_found":         "Bekleyen bir onay kodu bulunamadı. Yeni kod isteyin.",
    "expired":           "Kodun süresi doldu. Yeni bir kod isteyin.",
    "too_many_attempts": "Çok fazla hatalı deneme yapıldı. Yeni bir kod isteyin.",
    "mismatch":          "Kod hatalı. Lütfen tekrar kontrol edin.",
}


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
        # The code is issued only once the parent's email is known, which
        # happens at the consent step — see /auth/consent/request.
        return {
            "status": "pending_consent",
            "user_id": user.id,
            "student_profile_id": profile.id,
            "is_minor": True,
            "message": "Veli onayı gerekiyor.",
        }

    return {
        "status": "created",
        "user_id": user.id,
        "student_profile_id": profile.id,
        "is_minor": False,
        "token": _make_token(user.id, is_minor=False, consent_verified=True),
    }


class ConsentRequestBody(BaseModel):
    user_id: str
    parent_email: EmailStr
    parent_phone: str = ""


@router.post("/consent/request")
async def request_parental_consent(
    body: ConsentRequestBody,
    db: AsyncSession = Depends(get_db),
):
    """
    Issue a consent code and email it to the parent.

    Also used to resend: any previous unconsumed code for this user is
    superseded, so the most recently delivered code is always the valid one.
    """
    result = await db.execute(select(User).where(User.id == body.user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")
    if user.consent_verified:
        return {"status": "already_verified", "delivery": "none"}

    delivered, channel = await issue_otp(
        db,
        user_id=user.id,
        student_email=user.email,
        parent_email=body.parent_email,
    )

    if not delivered:
        # Honest failure: the parent will never receive a code, so saying
        # "check your inbox" would strand the student permanently.
        raise HTTPException(
            status_code=503,
            detail=(
                "Onay e-postası şu anda gönderilemiyor. "
                "Lütfen kısa süre sonra tekrar deneyin veya destek ile iletişime geçin."
            ),
        )

    return {"status": "sent", "delivery": channel, "parent_email": body.parent_email}


@router.post("/consent/verify", response_model=TokenResponse)
async def verify_parental_consent(
    body: ParentConsentRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if not body.consent_given:
        raise HTTPException(status_code=400, detail="Veli onay vermedi.")

    if not body.user_id:
        raise HTTPException(status_code=400, detail="Kullanıcı bilgisi eksik.")

    ok, reason = await verify_otp(db, user_id=body.user_id, code=body.token)
    if not ok:
        raise HTTPException(
            status_code=400,
            detail=_OTP_ERRORS.get(reason, "Doğrulama başarısız."),
        )

    user_id = body.user_id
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
        # Structured so the client can offer to resume — and, critically, to
        # correct a mistyped parent email. Returning only a message left the
        # student at a dead end: the account exists, cannot be activated, and
        # their address is already taken, so they cannot start over either.
        raise HTTPException(
            status_code=403,
            detail={
                "code": "consent_pending",
                "user_id": user.id,
                "message": "Veli onayı bekleniyor.",
            },
        )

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
