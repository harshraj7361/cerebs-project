"""Personalized training, nutrition, and recovery planner schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TrainingRoutineDay(BaseModel):
    """Daily routine entry with duration, intensity, objectives, and recovery."""

    day_of_week: str
    is_rest_day: bool
    session_title: str
    category_focus: str
    duration_min: int
    intensity_rpe: str
    objectives: list[str]
    drills_or_exercises: list[str]
    recovery_period_notes: str


class NutritionPlanDetail(BaseModel):
    """Personalized nutrition recommendation distinguishing training vs rest days."""

    estimated_bmr_kcal: int
    estimated_tdee_kcal: int
    training_day_calories_kcal: int
    rest_day_calories_kcal: int
    training_day_macros_g: dict[str, int]
    rest_day_macros_g: dict[str, int]
    hydration_liters_training_day: float
    hydration_liters_rest_day: float
    meal_timing_schedule: list[dict[str, str]]
    meal_suggestions: dict[str, list[str]]
    safety_and_medical_notice: str


class RecoveryProtocol(BaseModel):
    """Sleep, screen breaks, active recovery, and rest day schedule."""

    target_sleep_hours: float
    consistent_sleep_window: str
    weekly_rest_days: int
    screen_break_protocol: str
    active_recovery_modalities: list[str]
    overload_warning_triggers: list[str]


class TrainingPlanOut(BaseModel):
    """Persisted personalized training/nutrition/recovery plan."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    source: str
    title: str
    weekly_schedule_json: list[dict[str, Any]]
    nutrition_plan_json: dict[str, Any]
    recovery_protocol_json: dict[str, Any]
    coach_status: str
    coach_id: int | None
    coach_notes: str
    approved_at: datetime | None
    created_at: datetime


class PlanGenerateRequest(BaseModel):
    """Optional parameters when generating a fresh personalized plan."""

    title: str = Field(default="", max_length=180)
    goal_emphasis: str = Field(default="", max_length=300)
