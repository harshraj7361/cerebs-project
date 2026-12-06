"""Cerebras AI performance report generation and history routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user
from backend.app.db.models import AIReport, AssessmentRecord, DailyLog, User
from backend.app.db.session import get_db
from backend.app.schemas.ai_report import AIReportGenerateRequest, AIReportOut
from backend.app.services.analytics_service import analyze_athlete_performance
from backend.app.services.cerebras_service import generate_cerebras_report

router = APIRouter(prefix="/athletes/{athlete_id}/ai-reports", tags=["Cerebras AI Reports"])


@router.post("", response_model=AIReportOut, status_code=status.HTTP_201_CREATED)
def create_ai_report(
    athlete_id: int,
    payload: AIReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AIReportOut:
    """Generate and persist a structured 12-section Cerebras AI performance report."""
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
    analytics = analyze_athlete_performance(
        athlete, logs, assessments, days_window=payload.days_window
    )
    structured, provider, model_name, flags = generate_cerebras_report(
        athlete=athlete,
        analytics=analytics,
        recent_logs=logs,
        assessments=assessments,
        focus_question=payload.focus_question,
    )

    record = AIReport(
        athlete_id=athlete.id,
        provider=provider,
        model_name=model_name,
        report_json=structured.model_dump(),
        data_sufficiency_flags_json=flags,
        coach_status="pending_review",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return AIReportOut.model_validate(record)


@router.get("", response_model=list[AIReportOut])
def list_ai_reports(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AIReportOut]:
    """List historical AI reports for an athlete, newest first."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    reports = (
        db.query(AIReport)
        .filter(AIReport.athlete_id == athlete.id)
        .order_by(AIReport.created_at.desc(), AIReport.id.desc())
        .all()
    )
    return [AIReportOut.model_validate(r) for r in reports]
