"""Coach dashboard, plan approval, and observation schemas."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CoachObservationCreate(BaseModel):
    """Create a coach observation and adherence evaluation for an athlete."""

    athlete_id: int
    observation_date: date
    focus_area: str = Field(..., min_length=2, max_length=100)
    adherence_rating: int = Field(..., ge=1, le=10)
    observation_text: str = Field(..., min_length=4, max_length=2000)
    action_items: str = Field(default="", max_length=1000)


class CoachObservationOut(BaseModel):
    """Persisted coach observation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    coach_id: int
    observation_date: date
    focus_area: str
    adherence_rating: int
    observation_text: str
    action_items: str
    created_at: datetime


class PlanApprovalRequest(BaseModel):
    """Approve or request revisions on an athlete's training plan or AI report."""

    status: Literal["approved", "revision_requested", "pending_review"]
    coach_notes: str = Field(default="", max_length=1000)


class AthleteAttentionItem(BaseModel):
    """Summary row for coach athlete roster and attention triage."""

    athlete_id: int
    name: str
    category: str
    sport_discipline: str
    experience_level: str
    total_logs: int
    latest_log_date: str | None
    adherence_pct: float
    high_risk_flags: int
    moderate_risk_flags: int
    attention_status: str  # "needs_attention" | "monitor" | "on_track"
    attention_reasons: list[str]
    pending_plans: int
    latest_ai_report_id: int | None
