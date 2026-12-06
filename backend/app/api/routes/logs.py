"""Historical daily log and periodic assessment routes."""

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user
from backend.app.db.models import AssessmentRecord, DailyLog, User
from backend.app.db.seed import compute_bmi
from backend.app.db.session import get_db
from backend.app.schemas.logs import (
    AssessmentCreate,
    AssessmentOut,
    DailyLogCreate,
    DailyLogOut,
)

router = APIRouter(prefix="/athletes/{athlete_id}", tags=["Historical Logs & Assessments"])


@router.post("/logs", response_model=DailyLogOut, status_code=status.HTTP_201_CREATED)
def create_daily_log(
    athlete_id: int,
    payload: DailyLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DailyLogOut:
    """Record a new historical daily log entry without overwriting past records."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)

    weight = payload.weight_kg
    bmi = compute_bmi(weight, athlete.height_cm) if weight is not None else None
    training_load = float(payload.training_duration_min * payload.training_intensity)

    entry = DailyLog(
        athlete_id=athlete.id,
        **payload.model_dump(),
        bmi=bmi,
        training_load=training_load,
    )
    db.add(entry)

    # Keep athlete profile's latest weight & BMI synchronized while preserving baseline
    if weight is not None:
        athlete.weight_kg = weight
        athlete.bmi = compute_bmi(weight, athlete.height_cm)

    db.commit()
    db.refresh(entry)
    return DailyLogOut.model_validate(entry)


@router.get("/logs", response_model=list[DailyLogOut])
def list_daily_logs(
    athlete_id: int,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=180, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DailyLogOut]:
    """List historical daily logs ordered chronologically."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    query = db.query(DailyLog).filter(DailyLog.athlete_id == athlete.id)
    if start_date is not None:
        query = query.filter(DailyLog.log_date >= start_date)
    if end_date is not None:
        query = query.filter(DailyLog.log_date <= end_date)

    logs = (
        query.order_by(DailyLog.log_date.desc(), DailyLog.id.desc())
        .limit(limit)
        .all()
    )
    logs.reverse()
    return [DailyLogOut.model_validate(item) for item in logs]


@router.post("/assessments", response_model=AssessmentOut, status_code=status.HTTP_201_CREATED)
def create_assessment(
    athlete_id: int,
    payload: AssessmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssessmentOut:
    """Record a periodic cognitive (chess) or fitness (physical) assessment."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    record = AssessmentRecord(
        athlete_id=athlete.id,
        assessment_date=payload.assessment_date,
        category=payload.category or athlete.category,
        assessment_name=payload.assessment_name.strip(),
        overall_score=payload.overall_score,
        metrics_json=payload.metrics_json,
        notes=payload.notes.strip(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return AssessmentOut.model_validate(record)


@router.get("/assessments", response_model=list[AssessmentOut])
def list_assessments(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AssessmentOut]:
    """List all periodic assessments for an athlete."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    records = (
        db.query(AssessmentRecord)
        .filter(AssessmentRecord.athlete_id == athlete.id)
        .order_by(AssessmentRecord.assessment_date.asc(), AssessmentRecord.id.asc())
        .all()
    )
    return [AssessmentOut.model_validate(r) for r in records]
