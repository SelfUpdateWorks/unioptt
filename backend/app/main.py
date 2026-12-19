from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import get_settings
from sqlalchemy import text

from app.database import engine, Base

# Import all models so SQLAlchemy registers them before create_all
import app.models.user      # noqa: F401
import app.models.student   # noqa: F401
import app.models.feedback  # noqa: F401
import app.models.analytics # noqa: F401
import app.models.shortlist   # noqa: F401
import app.models.consent_otp # noqa: F401
import app.models.research    # noqa: F401

from app.routers import (
    auth, profile, assessment, match, report,
    feedback, analytics, admin, shortlist, requirements,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # create_all creates missing tables but never adds a column to an
        # existing one. Additive, nullable columns introduced after launch are
        # added here; IF NOT EXISTS makes this a no-op once they exist.
        if conn.dialect.name == "postgresql":
            await conn.execute(text(
                "ALTER TABLE student_profiles "
                "ADD COLUMN IF NOT EXISTS high_school_track VARCHAR"
            ))
    yield
    await engine.dispose()


app = FastAPI(
    title="KDDE Global Matching & Financial Engine",
    description=(
        "Unbiased AI-driven university matching combining psychometric profiling "
        "(OFFPP-37, RIASEC, MPQ-40), academic credential validation, and real-time "
        "cost-of-attendance estimation. KVKK & GDPR compliant."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(profile.router, prefix="/profile", tags=["Student Profile"])
app.include_router(assessment.router, prefix="/assessment", tags=["Psychometric Assessment"])
app.include_router(match.router, prefix="/match", tags=["University Matching"])
app.include_router(report.router, prefix="/report", tags=["Reports"])
app.include_router(shortlist.router,  prefix="/shortlist",  tags=["Shortlist"])
app.include_router(feedback.router,   prefix="/feedback",   tags=["Alpha Feedback"])
app.include_router(analytics.router,  prefix="/analytics",  tags=["Analytics Ingest"])
app.include_router(admin.router,      prefix="/admin",      tags=["Founder Mode"])
app.include_router(requirements.router, prefix="/requirements", tags=["Verified Requirements"])


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
