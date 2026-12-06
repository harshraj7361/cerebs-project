"""Personalized training, nutrition, and recovery planner routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user
from backend.app.db.models import AssessmentRecord, DailyLog, TrainingPlan, User
from backend.app.db.session import get_db
from backend.app.schemas.training import (
    NutritionPlanDetail,
    PlanGenerateRequest,
    TrainingPlanOut,
)
from backend.app.services.analytics_service import analyze_athlete_performance
from backend.app.services.nutrition_service import build_nutrition_plan
from backend.app.services.training_service import build_complete_plan_payload

router = APIRouter(prefix="/athletes/{athlete_id}/plans", tags=["Training & Nutrition Plans"])


@router.get("/nutrition-preview", response_model=NutritionPlanDetail)
def preview_nutrition_recommendations(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NutritionPlanDetail:
    """Calculate real-time personalized nutrition targets (training vs rest day)."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    logs = (
        db.query(DailyLog)
        .filter(DailyLog.athlete_id == athlete.id, DailyLog.is_rest_day.is_(False))
        .all()
    )
    avg_min = sum(l.training_duration_min for l in logs) / len(logs) if logs else None
    avg_int = sum(l.training_intensity for l in logs) / len(logs) if logs else None
    return build_nutrition_plan(athlete, avg_min, avg_int)


@router.post("", response_model=TrainingPlanOut, status_code=status.HTTP_201_CREATED)
def generate_and_save_plan(
    athlete_id: int,
    payload: PlanGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TrainingPlanOut:
    """Generate and persist a new weekly training, nutrition, and recovery plan."""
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
    plan_data = build_complete_plan_payload(
        athlete=athlete,
        analytics=analytics,
        title=payload.title,
        goal_emphasis=payload.goal_emphasis,
    )
    plan = TrainingPlan(
        athlete_id=athlete.id,
        source="personalized_engine",
        title=plan_data["title"],
        weekly_schedule_json=plan_data["weekly_schedule_json"],
        nutrition_plan_json=plan_data["nutrition_plan_json"],
        recovery_protocol_json=plan_data["recovery_protocol_json"],
        coach_status="pending_review",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return TrainingPlanOut.model_validate(plan)


@router.get("", response_model=list[TrainingPlanOut])
def list_plans(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TrainingPlanOut]:
    """List historical personalized training plans for an athlete."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    plans = (
        db.query(TrainingPlan)
        .filter(TrainingPlan.athlete_id == athlete.id)
        .order_by(TrainingPlan.created_at.desc(), TrainingPlan.id.desc())
        .all()
    )
    return [TrainingPlanOut.model_validate(p) for p in plans]
