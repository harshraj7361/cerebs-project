"""Downloadable PDF report generation routes."""

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user
from backend.app.db.models import (
    AIReport,
    AssessmentRecord,
    CoachObservation,
    DailyLog,
    TrainingPlan,
    User,
)
from backend.app.db.session import get_db
from backend.app.services.analytics_service import analyze_athlete_performance
from backend.app.services.pdf_service import generate_athlete_pdf_report

router = APIRouter(prefix="/athletes/{athlete_id}/reports", tags=["PDF Reports"])


@router.get("/pdf")
def download_athlete_pdf_report(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Generate and stream a downloadable PDF athlete performance report."""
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
    analytics = analyze_athlete_performance(athlete, logs, assessments)

    latest_plan = (
        db.query(TrainingPlan)
        .filter(TrainingPlan.athlete_id == athlete.id)
        .order_by(TrainingPlan.created_at.desc(), TrainingPlan.id.desc())
        .first()
    )
    latest_ai = (
        db.query(AIReport)
        .filter(AIReport.athlete_id == athlete.id)
        .order_by(AIReport.created_at.desc(), AIReport.id.desc())
        .first()
    )
    observations = (
        db.query(CoachObservation)
        .filter(CoachObservation.athlete_id == athlete.id)
        .order_by(CoachObservation.observation_date.desc(), CoachObservation.id.desc())
        .all()
    )

    pdf_bytes = generate_athlete_pdf_report(
        athlete=athlete,
        analytics=analytics,
        logs=logs,
        latest_plan=latest_plan,
        latest_ai_report=latest_ai,
        observations=observations,
    )
    safe_name = athlete.name.lower().replace(" ", "_")
    filename = f"{safe_name}_performance_report.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
