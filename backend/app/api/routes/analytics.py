"""Statistical analytics and progress tracking routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user
from backend.app.db.models import AssessmentRecord, DailyLog, User
from backend.app.db.session import get_db
from backend.app.schemas.analytics import AnalyticsResponse
from backend.app.services.analytics_service import analyze_athlete_performance

router = APIRouter(prefix="/athletes/{athlete_id}/analytics", tags=["Analytics"])


@router.get("", response_model=AnalyticsResponse)
def get_athlete_analytics(
    athlete_id: int,
    days_window: int | None = Query(default=None, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsResponse:
    """Compute category-specific statistical analysis, trends, correlations, and risk flags."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    logs = (
        db.query(DailyLog)
        .filter(DailyLog.athlete_id == athlete.id)
        .order_by(DailyLog.log_date.asc(), DailyLog.id.asc())
        .all()
    )
    assessments = (
        db.query(AssessmentRecord)
        .filter(AssessmentRecord.athlete_id == athlete.id)
        .order_by(AssessmentRecord.assessment_date.asc(), AssessmentRecord.id.asc())
        .all()
    )
    return analyze_athlete_performance(athlete, logs, assessments, days_window=days_window)
