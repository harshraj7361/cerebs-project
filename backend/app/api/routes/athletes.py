"""Athlete profile management routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_athlete, get_current_user
from backend.app.db.models import AthleteProfile, User
from backend.app.db.seed import compute_bmi
from backend.app.db.session import get_db
from backend.app.schemas.athlete import (
    AthleteProfileCreate,
    AthleteProfileOut,
    AthleteProfileUpdate,
)

router = APIRouter(prefix="/athletes", tags=["Athletes"])


@router.post("", response_model=AthleteProfileOut, status_code=status.HTTP_201_CREATED)
def create_athlete_profile(
    payload: AthleteProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AthleteProfileOut:
    """Create the authenticated athlete's profile (with initial baseline BMI/weight)."""
    if current_user.role != "athlete":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only athlete accounts can create their own athlete profile.",
        )
    existing = (
        db.query(AthleteProfile)
        .filter(AthleteProfile.user_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Athlete profile already exists for this account. Use PATCH to update it.",
        )

    coach_id = payload.coach_id
    if coach_id is None:
        default_coach = db.query(User).filter(User.role == "coach").first()
        coach_id = default_coach.id if default_coach else None
    else:
        coach = db.query(User).filter(User.id == coach_id, User.role == "coach").first()
        if coach is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Specified coach_id does not belong to a valid coach account.",
            )

    bmi = compute_bmi(payload.weight_kg, payload.height_cm)
    profile = AthleteProfile(
        user_id=current_user.id,
        coach_id=coach_id,
        name=payload.name.strip(),
        age=payload.age,
        gender=payload.gender,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        bmi=bmi,
        baseline_weight_kg=payload.weight_kg,
        baseline_bmi=bmi,
        category=payload.category,
        sport_discipline=payload.sport_discipline.strip(),
        experience_level=payload.experience_level,
        performance_goals=payload.performance_goals.strip(),
        target_metric_name=payload.target_metric_name.strip(),
        baseline_metric_value=payload.baseline_metric_value,
        target_metric_value=payload.target_metric_value,
        dietary_preference=payload.dietary_preference.strip(),
        target_training_days_per_week=payload.target_training_days_per_week,
        target_sleep_hours=payload.target_sleep_hours,
        target_water_liters=payload.target_water_liters,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return AthleteProfileOut.model_validate(profile)


@router.get("/me", response_model=AthleteProfileOut)
def get_my_athlete_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AthleteProfileOut:
    """Return the authenticated athlete's own profile."""
    profile = (
        db.query(AthleteProfile)
        .filter(AthleteProfile.user_id == current_user.id)
        .first()
    )
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No athlete profile found for the current user.",
        )
    return AthleteProfileOut.model_validate(profile)


@router.get("", response_model=list[AthleteProfileOut])
def list_athletes(
    category: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AthleteProfileOut]:
    """List athletes accessible to the user (all for coaches, own profile for athletes)."""
    query = db.query(AthleteProfile)
    if current_user.role != "coach":
        query = query.filter(AthleteProfile.user_id == current_user.id)
    if category in ("chess", "physical"):
        query = query.filter(AthleteProfile.category == category)
    profiles = query.order_by(AthleteProfile.name.asc()).all()
    return [AthleteProfileOut.model_validate(p) for p in profiles]


@router.get("/{athlete_id}", response_model=AthleteProfileOut)
def get_athlete_profile(
    athlete_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AthleteProfileOut:
    """Fetch a single athlete profile by ID."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    return AthleteProfileOut.model_validate(athlete)


@router.patch("/{athlete_id}", response_model=AthleteProfileOut)
def update_athlete_profile(
    athlete_id: int,
    payload: AthleteProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AthleteProfileOut:
    """Update athlete profile fields and recalculate BMI automatically."""
    athlete = get_accessible_athlete(athlete_id, db, current_user)
    updates = payload.model_dump(exclude_unset=True)

    if "coach_id" in updates and updates["coach_id"] is not None:
        coach = (
            db.query(User)
            .filter(User.id == updates["coach_id"], User.role == "coach")
            .first()
        )
        if coach is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Specified coach_id does not belong to a valid coach account.",
            )

    for key, value in updates.items():
        setattr(athlete, key, value.strip() if isinstance(value, str) else value)

    athlete.bmi = compute_bmi(athlete.weight_kg, athlete.height_cm)
    db.commit()
    db.refresh(athlete)
    return AthleteProfileOut.model_validate(athlete)
