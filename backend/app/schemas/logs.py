"""Daily lifestyle/training log and periodic assessment schemas."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class DailyLogCreate(BaseModel):
    """Historical daily log entry for lifestyle, nutrition, sleep, training, and sport metrics."""

    log_date: date
    weight_kg: float | None = Field(default=None, ge=28.0, le=250.0)

    meal_timings: str = Field(default="08:00, 13:00, 19:30", max_length=200)
    meals_count: int = Field(default=3, ge=1, le=10)
    eating_habits_notes: str = Field(default="", max_length=500)
    calories_kcal: float = Field(..., ge=400.0, le=10000.0)
    protein_g: float = Field(..., ge=0.0, le=500.0)
    carbs_g: float = Field(..., ge=0.0, le=1200.0)
    fats_g: float = Field(..., ge=0.0, le=400.0)
    water_liters: float = Field(..., ge=0.0, le=12.0)

    sleep_hours: float = Field(..., ge=0.0, le=24.0)
    sleep_quality: int = Field(..., ge=1, le=10)
    is_rest_day: bool = False
    recovery_score: int = Field(..., ge=1, le=10)
    energy_level: int = Field(..., ge=1, le=10)
    fatigue_level: int = Field(..., ge=1, le=10)
    stress_level: int = Field(..., ge=1, le=10)
    screen_break_minutes: int = Field(default=0, ge=0, le=600)

    session_type: str = Field(..., min_length=2, max_length=80)
    training_duration_min: int = Field(..., ge=0, le=600)
    training_intensity: int = Field(..., ge=1, le=10)
    session_completed: bool = True

    # Chess-specific optional metrics
    chess_rating_snapshot: float | None = Field(default=None, ge=100.0, le=3500.0)
    puzzles_solved: int | None = Field(default=None, ge=0, le=1000)
    puzzle_accuracy_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    calculation_depth_score: float | None = Field(default=None, ge=0.0, le=100.0)
    focus_endurance_min: int | None = Field(default=None, ge=0, le=600)
    games_played: int | None = Field(default=None, ge=0, le=100)
    win_rate_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    blunder_rate: float | None = Field(default=None, ge=0.0, le=30.0)

    # Physical-specific optional metrics
    resting_hr_bpm: float | None = Field(default=None, ge=25.0, le=220.0)
    hrv_ms: float | None = Field(default=None, ge=5.0, le=250.0)
    vo2_max_est: float | None = Field(default=None, ge=15.0, le=100.0)
    endurance_distance_km: float | None = Field(default=None, ge=0.0, le=250.0)
    sprint_speed_kmh: float | None = Field(default=None, ge=0.0, le=50.0)
    strength_index: float | None = Field(default=None, ge=0.0, le=100.0)
    mobility_score: float | None = Field(default=None, ge=0.0, le=100.0)

    notes: str = Field(default="", max_length=1000)


class DailyLogOut(DailyLogCreate):
    """Persisted daily log response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    bmi: float | None
    training_load: float
    created_at: datetime


class AssessmentCreate(BaseModel):
    """Periodic physical fitness or cognitive chess assessment submission."""

    assessment_date: date
    category: Literal["chess", "physical"] | None = None
    assessment_name: str = Field(..., min_length=3, max_length=160)
    overall_score: float = Field(..., ge=0.0, le=100.0)
    metrics_json: dict[str, Any] = Field(default_factory=dict)
    notes: str = Field(default="", max_length=1000)


class AssessmentOut(BaseModel):
    """Persisted assessment response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    assessment_date: date
    category: str
    assessment_name: str
    overall_score: float
    metrics_json: dict[str, Any]
    notes: str
    created_at: datetime
