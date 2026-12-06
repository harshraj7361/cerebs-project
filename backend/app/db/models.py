"""SQLAlchemy ORM models for users, athletes, historical logs, plans, AI reports, and coach reviews."""

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.session import Base


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class User(Base):
    """Application user account supporting athlete and coach roles."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="athlete")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    athlete_profile: Mapped["AthleteProfile | None"] = relationship(
        "AthleteProfile",
        back_populates="user",
        foreign_keys="AthleteProfile.user_id",
        uselist=False,
        cascade="all, delete-orphan",
    )


class AthleteProfile(Base):
    """Athlete profile capturing personal info, category, baseline, and targets."""

    __tablename__ = "athlete_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    coach_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    bmi: Mapped[float] = mapped_column(Float, nullable=False)

    baseline_weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_bmi: Mapped[float] = mapped_column(Float, nullable=False)

    category: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # "chess" | "physical"
    sport_discipline: Mapped[str] = mapped_column(String(120), nullable=False)
    experience_level: Mapped[str] = mapped_column(String(30), nullable=False)
    performance_goals: Mapped[str] = mapped_column(Text, nullable=False)

    target_metric_name: Mapped[str] = mapped_column(String(80), nullable=False, default="Overall Score")
    baseline_metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    dietary_preference: Mapped[str] = mapped_column(String(60), nullable=False, default="balanced")
    target_training_days_per_week: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    target_sleep_hours: Mapped[float] = mapped_column(Float, nullable=False, default=8.0)
    target_water_liters: Mapped[float] = mapped_column(Float, nullable=False, default=2.8)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship("User", back_populates="athlete_profile", foreign_keys=[user_id])
    coach: Mapped["User | None"] = relationship("User", foreign_keys=[coach_id])
    daily_logs: Mapped[list["DailyLog"]] = relationship(
        "DailyLog", back_populates="athlete", cascade="all, delete-orphan"
    )
    assessments: Mapped[list["AssessmentRecord"]] = relationship(
        "AssessmentRecord", back_populates="athlete", cascade="all, delete-orphan"
    )
    training_plans: Mapped[list["TrainingPlan"]] = relationship(
        "TrainingPlan", back_populates="athlete", cascade="all, delete-orphan"
    )
    ai_reports: Mapped[list["AIReport"]] = relationship(
        "AIReport", back_populates="athlete", cascade="all, delete-orphan"
    )
    coach_observations: Mapped[list["CoachObservation"]] = relationship(
        "CoachObservation", back_populates="athlete", cascade="all, delete-orphan"
    )


class DailyLog(Base):
    """Historical daily lifestyle, nutrition, sleep, training, and sport-metric entry."""

    __tablename__ = "daily_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    athlete_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("athlete_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    log_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)

    # Body metrics
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    bmi: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Lifestyle & nutrition
    meal_timings: Mapped[str] = mapped_column(String(200), nullable=False, default="08:00, 13:00, 19:30")
    meals_count: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    eating_habits_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    calories_kcal: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Float, nullable=False)
    fats_g: Mapped[float] = mapped_column(Float, nullable=False)
    water_liters: Mapped[float] = mapped_column(Float, nullable=False)

    # Sleep, recovery & readiness
    sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    sleep_quality: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    is_rest_day: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    recovery_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    energy_level: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    fatigue_level: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    stress_level: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    screen_break_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Training activity
    session_type: Mapped[str] = mapped_column(String(80), nullable=False)
    training_duration_min: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    training_intensity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)  # 1-10 RPE
    training_load: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    session_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Chess-specific metrics (nullable for physical athletes)
    chess_rating_snapshot: Mapped[float | None] = mapped_column(Float, nullable=True)
    puzzles_solved: Mapped[int | None] = mapped_column(Integer, nullable=True)
    puzzle_accuracy_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    calculation_depth_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    focus_endurance_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    games_played: Mapped[int | None] = mapped_column(Integer, nullable=True)
    win_rate_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    blunder_rate: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Physical-sport metrics (nullable for chess athletes)
    resting_hr_bpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    hrv_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    vo2_max_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    endurance_distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    sprint_speed_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    strength_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    mobility_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    athlete: Mapped["AthleteProfile"] = relationship("AthleteProfile", back_populates="daily_logs")


class AssessmentRecord(Base):
    """Periodic physical fitness or cognitive chess assessment record."""

    __tablename__ = "assessment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    athlete_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("athlete_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assessment_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    assessment_name: Mapped[str] = mapped_column(String(160), nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    athlete: Mapped["AthleteProfile"] = relationship("AthleteProfile", back_populates="assessments")


class TrainingPlan(Base):
    """Personalized weekly training, nutrition, and recovery plan with coach approval workflow."""

    __tablename__ = "training_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    athlete_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("athlete_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="personalized_engine")
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    weekly_schedule_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    nutrition_plan_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    recovery_protocol_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    coach_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending_review")
    coach_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    coach_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    athlete: Mapped["AthleteProfile"] = relationship("AthleteProfile", back_populates="training_plans")


class AIReport(Base):
    """Persisted Cerebras AI (or fallback) structured 12-section analysis report."""

    __tablename__ = "ai_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    athlete_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("athlete_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    data_sufficiency_flags_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    coach_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending_review")
    coach_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    athlete: Mapped["AthleteProfile"] = relationship("AthleteProfile", back_populates="ai_reports")


class CoachObservation(Base):
    """Coach observations, adherence reviews, and actionable guidance."""

    __tablename__ = "coach_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    athlete_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("athlete_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    coach_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    observation_date: Mapped[date] = mapped_column(Date, nullable=False)
    focus_area: Mapped[str] = mapped_column(String(100), nullable=False)
    adherence_rating: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-10
    observation_text: Mapped[str] = mapped_column(Text, nullable=False)
    action_items: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    athlete: Mapped["AthleteProfile"] = relationship("AthleteProfile", back_populates="coach_observations")
