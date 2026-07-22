from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.feedback import Feedback
from app.schemas.feedback import FeedbackCreate, FeedbackResponse

router = APIRouter()

# 2 MB base64 cap ≈ 1.5 MB raw image
_MAX_SCREENSHOT_B64_LEN = 2 * 1024 * 1024


@router.post("/", response_model=FeedbackResponse)
async def submit_feedback(
    body: FeedbackCreate,
    db: AsyncSession = Depends(get_db),
) -> FeedbackResponse:
    """
    Receive a feedback submission from the Alpha UI.
    No authentication required — the widget must work even if auth is broken.
    """
    if body.screenshot_data and len(body.screenshot_data) > _MAX_SCREENSHOT_B64_LEN:
        raise HTTPException(
            status_code=413,
            detail="Ekran görüntüsü çok büyük. Maksimum 1.5 MB olmalıdır.",
        )

    feedback = Feedback(
        id=str(uuid4()),
        feedback_type=body.feedback_type,
        message=body.message,
        current_page=body.current_page,
        browser_info=body.browser_info,
        insight_response=body.insight_response,
        screenshot_data=body.screenshot_data,
        session_id=body.session_id,
    )
    db.add(feedback)
    await db.commit()

    return FeedbackResponse(id=feedback.id)
