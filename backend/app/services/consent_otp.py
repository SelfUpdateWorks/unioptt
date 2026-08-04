"""
Parental consent OTP — issue, deliver, verify.

Delivery is by email to the parent's address. Email was chosen over SMS
deliberately: the parent's email is already collected during registration,
SMTP is already configured for parent reports, and SMS to Turkish carriers
requires a provider account, per-message cost, and sender-ID registration —
none of which should stand between a student and an account during a pilot.

If SMTP is not configured the code cannot be delivered. That case is reported
honestly to the caller rather than pretended away: previously the code was
printed to the server log while the interface told the parent to check their
phone, which meant no real user could ever complete registration.
"""
from __future__ import annotations

import logging
import random
import smtplib
import string
import uuid
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.consent_otp import ParentConsentOTP

logger   = logging.getLogger(__name__)
settings = get_settings()

# Same scheme as passwords; a six-digit code is low entropy, so hashing is
# about not storing it in the clear rather than about resisting brute force.
_hasher = CryptContext(schemes=["bcrypt"], deprecated="auto")

OTP_TTL_HOURS   = 24   # generous: a parent may not be at their desk
MAX_ATTEMPTS    = 8


def _generate_code(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def _build_email(student_email: str, code: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="tr"><body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,sans-serif;
  max-width:520px;margin:0 auto;padding:24px;color:#1e293b;line-height:1.6;">
  <div style="border-top:4px solid #4f46e5;padding-top:18px;margin-bottom:22px;">
    <h1 style="font-size:19px;font-weight:800;margin:0;">Unioptt — Veli Onayı</h1>
  </div>
  <p>Sayın Veli,</p>
  <p>
    <strong>{student_email}</strong> e-posta adresiyle Unioptt'ta bir öğrenci hesabı
    oluşturuldu. 18 yaş altı kullanıcılar için hesabın etkinleşmesi KVKK gereği
    veli onayına bağlıdır.
  </p>
  <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;
              padding:20px;margin:22px 0;text-align:center;">
    <p style="margin:0 0 8px 0;font-size:13px;color:#64748b;">Onay kodunuz</p>
    <p style="margin:0;font-size:30px;font-weight:700;letter-spacing:7px;
              font-family:monospace;color:#4f46e5;">{code}</p>
    <p style="margin:10px 0 0 0;font-size:12px;color:#94a3b8;">
      Bu kod {OTP_TTL_HOURS} saat geçerlidir.
    </p>
  </div>
  <p style="font-size:13px;color:#64748b;">
    Bu hesabı siz veya çocuğunuz oluşturmadıysanız bu e-postayı yok sayabilirsiniz;
    onay verilmeden hesap etkinleşmez.
  </p>
</body></html>"""


def _send_email(to_address: str, student_email: str, code: str) -> bool:
    """Returns True when the message was handed to the SMTP server."""
    if not settings.smtp_host:
        logger.error(
            "SMTP is not configured — parental consent code cannot be delivered. "
            "Set SMTP_HOST/SMTP_USER/SMTP_PASSWORD to enable minor registration."
        )
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Unioptt — Veli Onay Kodu"
        msg["From"]    = settings.smtp_from
        msg["To"]      = to_address
        msg.attach(MIMEText(_build_email(student_email, code), "html", "utf-8"))

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as srv:
            srv.ehlo()
            srv.starttls()
            if settings.smtp_user:
                srv.login(settings.smtp_user, settings.smtp_password)
            srv.send_message(msg)
        return True
    except Exception:
        logger.exception("Failed to send parental consent email to %s", to_address)
        return False


async def issue_otp(
    db: AsyncSession,
    user_id: str,
    student_email: str,
    parent_email: str | None,
) -> tuple[bool, str]:
    """
    Create (or replace) the pending code for a user and attempt delivery.

    Returns (delivered, delivery_channel). Any earlier unconsumed code for the
    same user is invalidated, so a resend always supersedes the previous code.
    """
    existing = await db.execute(
        select(ParentConsentOTP).where(
            ParentConsentOTP.user_id == user_id,
            ParentConsentOTP.consumed_at.is_(None),
        )
    )
    for row in existing.scalars().all():
        # Expire rather than delete — the attempt history is worth keeping.
        row.expires_at = datetime.now(timezone.utc)

    code = _generate_code()
    db.add(
        ParentConsentOTP(
            id=str(uuid.uuid4()),
            user_id=user_id,
            code_hash=_hasher.hash(code),
            parent_email=parent_email,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=OTP_TTL_HOURS),
        )
    )
    await db.commit()

    if not parent_email:
        return False, "no_parent_email"

    delivered = _send_email(parent_email, student_email, code)
    return delivered, ("email" if delivered else "unavailable")


async def verify_otp(db: AsyncSession, user_id: str, code: str) -> tuple[bool, str]:
    """
    Check a submitted code against the pending record for this user.

    Looked up by user, never by scanning codes — scanning meant one student's
    code could verify another student's account.

    Returns (ok, reason). `reason` is a short machine key for the caller to map
    to a message.
    """
    result = await db.execute(
        select(ParentConsentOTP)
        .where(
            ParentConsentOTP.user_id == user_id,
            ParentConsentOTP.consumed_at.is_(None),
        )
        .order_by(ParentConsentOTP.created_at.desc())
    )
    row = result.scalars().first()

    if row is None:
        return False, "not_found"

    now = datetime.now(timezone.utc)
    expires = row.expires_at
    if expires.tzinfo is None:                 # some drivers return naive datetimes
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= now:
        return False, "expired"

    if row.attempts >= MAX_ATTEMPTS:
        return False, "too_many_attempts"

    row.attempts += 1

    if not _hasher.verify(code, row.code_hash):
        await db.commit()                      # persist the attempt count
        return False, "mismatch"

    row.consumed_at = now
    await db.commit()
    return True, "ok"
