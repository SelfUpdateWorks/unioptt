from typing import Optional, Literal
from pydantic import BaseModel, Field


class FeedbackCreate(BaseModel):
    feedback_type: Literal[
        "confusing",
        "bug",
        "suggestion",
        "general",
        "assessment_insight",
    ]

    # Free-text message — optional for all types
    message: Optional[str] = Field(default=None, max_length=5000)

    # Browser-side metadata (captured automatically, never by the user)
    current_page: Optional[str] = Field(default=None, max_length=512)
    browser_info: Optional[str] = Field(default=None, max_length=512)

    # Only set when feedback_type == "assessment_insight"
    insight_response: Optional[Literal["definitely", "maybe", "not_really"]] = None

    # Optional base64 image — validated for size in the router
    screenshot_data: Optional[str] = None

    # Anonymous session UUID from the analytics module
    session_id: Optional[str] = Field(default=None, max_length=128)


class FeedbackResponse(BaseModel):
    id: str
    status: str = "received"
