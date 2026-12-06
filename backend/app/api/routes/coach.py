"""Coach dashboard routes: athlete triage, observations, and plan/AI approvals."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user, require_coach
from backend.app.db.models import (
    AIReport,
    AssessmentRecord,
    AthleteProfile,
    CoachObservation,
    DailyLog,
    TrainingPlan,
    User,
)
from backend.app.db.session import get_db
from backend.app.schemas.ai_report import AIReportOut
from backend.app.schemas.coach import (
    AthleteAttentionItem,
    CoachObservationCreate,
    CoachObservationOut,
    PlanApprovalRequest,
)
from backend.app.schemas.training import TrainingPlanOut
from backend.app.services.analytics_service import analyze_athlete_performance

router = APIRouter(tags=["Coach Dashboard"])


@router.get("/coach/overview", response_model=list[AthleteAttentionItem])
def get_coach_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_coach),
) -> list[AthleteAttentionItem]:
    """Return all registered athletes with adherence, risk flags, and attention triage."""
    athletes = db.query(AthleteProfile).order_by(AthleteProfile.name.asc()).all()
    roster: list[AthleteAttentionItem] = []

    for athlete in athletes:
        logs = (
            db.query(DailyLog)
            .filter(DailyLog.athlete_id == athlete.id)
            .order_by(DailyLog.log_date.asc(), DailyLog.id.asc())
            .all()
        )
        assessments = (
            db.query(AssessmentRecord)
            .filter(AssessmentRecord.athlete_id == athlete.id)
            .all()
        )
        analytics = analyze_athlete_performance(athlete, logs, assessments)
        high_flags = [f for f in analytics.risk_flags if f.severity == "high"]
        mod_flags = [f for f in analytics.risk_flags if f.severity == "moderate"]

        pending_plans = (
            db.query(TrainingPlan)
            .filter(
                TrainingPlan.athlete_id == athlete.id,
                TrainingPlan.coach_status == "pending_review",
            )
            .count()
        )
        latest_ai = (
            db.query(AIReport)
            .filter(AIReport.athlete_id == athlete.id)
            .order_by(AIReport.created_at.desc(), AIReport.id.desc())
            .first()
        )

        reasons = [f"{f.title}" for f in analytics.risk_flags]
        if analytics.progress_summary.adherence_score_pct < 70 and analytics.total_logs > 0:
            reasons.append(f"Low routine adherence ({analytics.progress_summary.adherence_score_pct:.0f}%)")
        if analytics.total_logs == 0:
            reasons.append("No training/lifestyle logs submitted yet")

        if high_flags or analytics.progress_summary.adherence_score_pct < 60:
            attention_status = "needs_attention"
        elif mod_flags or pending_plans > 0 or analytics.total_logs < 5:
            attention_status = "monitor"
        else:
            attention_status = "on_track"

        roster.append(
            AthleteAttentionItem(
                athlete_id=athlete.id,
                name=athlete.name,
                category=athlete.category,
                sport_discipline=athlete.sport_discipline,
                experience_level=athlete.experience_level,
                total_logs=analytics.total_logs,
                latest_log_date=analytics.date_range_end,
                adherence_pct=analytics.progress_summary.adherence_score_pct,
                high_risk_flags=len(high_flags),
                moderate_risk_flags=len(mod_flags),
                attention_status=attention_status,
                attention_reasons=reasons,
                pending_plans=pending_plans,
                latest_ai_report_id=latest_ai.id if latest_ai else None,
            )
        )

    priority = {"needs_attention": 0, "monitor": 1, "on_track": 2}
    roster.sort(key=lambda item: (priority.get(item.attention_status, 3), item.name))
    return roster


@router.post("/coach/observations", response_model=CoachObservationOut, status_code=status.HTTP_201_CREATED)
def add_coach_observation(
    payload: CoachObservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_coach),
) -> CoachObservationOut:
    """Create a coach observation & adherence review for an athlete."""
    athlete = db.query(AthleteProfile).filter(AthleteProfile.id == payload.athlete_id).first()
    if athlete is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Athlete not found.")

    obs = CoachObservation(
        athlete_id=athlete.id,
        coach_id=current_user.id,
        observation_date=payload.observation_date,
        focus_area=payload.focus_area.strip(),
        adherence_rating=payload.adherence_rating,
        observation_text=payload.observation_text.strip(),
        action_items=payload.action_items.strip(),
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)
    return CoachObservationOut.model_validate(obs)


@router.get("/athletes/{athlete_id}/observations", response_model=list[CoachObservationOut])
def list_athlete_observations(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CoachObservationOut]:
    """List coach observations for an athlete (accessible by the athlete or any coach)."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    rows = (
        db.query(CoachObservation)
        .filter(CoachObservation.athlete_id == athlete.id)
        .order_by(CoachObservation.observation_date.desc(), CoachObservation.id.desc())
        .all()
    )
    return [CoachObservationOut.model_validate(r) for r in rows]


@router.patch("/coach/plans/{plan_id}/review", response_model=TrainingPlanOut)
def review_training_plan(
    plan_id: int,
    payload: PlanApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_coach),
) -> TrainingPlanOut:
    """Approve or request revision on a personalized training plan."""
    plan = db.query(TrainingPlan).filter(TrainingPlan.id == plan_id).first()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training plan not found.")

    plan.coach_status = payload.status
    plan.coach_id = current_user.id
    plan.coach_notes = payload.coach_notes.strip()
    plan.approved_at = datetime.now(timezone.utc) if payload.status == "approved" else None
    db.commit()
    db.refresh(plan)
    return TrainingPlanOut.model_validate(plan)


@router.patch("/coach/ai-reports/{report_id}/review", response_model=AIReportOut)
def review_ai_report(
    report_id: int,
    payload: PlanApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_coach),
) -> AIReportOut:
    """Approve or request revision on an AI-generated recommendation report."""
    report = db.query(AIReport).filter(AIReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI report not found.")

    report.coach_status = payload.status
    report.coach_notes = payload.coach_notes.strip()
    db.commit()
    db.refresh(report)
    return AIReportOut.model_validate(report)
