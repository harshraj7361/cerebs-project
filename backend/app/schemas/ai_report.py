"""Structured Pydantic schemas for the 12-section Cerebras AI performance report."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DailySessionSlot(BaseModel):
    """Single day training slot inside an AI-recommended weekly schedule."""

    day: str
    focus: str
    duration_min: int = Field(..., ge=0, le=360)
    intensity: str
    objectives: list[str]
    recovery_notes: str


class MacroTargets(BaseModel):
    """Recommended daily calories and macronutrient distribution."""

    training_day_calories_kcal: int
    rest_day_calories_kcal: int
    protein_g: int
    carbohydrates_g: int
    fats_g: int
    hydration_liters: float
    rationale: str


class GoalItem(BaseModel):
    """Measurable short-term or long-term goal."""

    horizon: str  # "short_term" | "long_term"
    metric: str
    target: str
    timeframe: str
    action_driver: str


class RoadmapPhase(BaseModel):
    """Phase in the structured improvement roadmap."""

    phase: str
    duration_weeks: int
    primary_focus: str
    key_milestones: list[str]


class StructuredAIReportPayload(BaseModel):
    """Strict 12-section structured JSON output required from Cerebras AI (or fallback)."""

    performance_overview: str
    strengths: list[str]
    weaknesses: list[str]
    nutrition_analysis_and_calorie_requirements: str
    recommended_calories_and_macros: MacroTargets
    protein_carbs_fat_recommendations: dict[str, str]
    personalized_meal_and_dietary_suggestions: list[str]
    weekly_training_schedule: list[DailySessionSlot]
    category_specific_training_focus: list[str]
    sleep_recovery_and_rest_recommendations: list[str]
    performance_gaps_and_opportunities: list[str]
    measurable_goals: list[GoalItem]
    improvement_roadmap: list[RoadmapPhase]

    assumptions_and_data_gaps: list[str] = Field(default_factory=list)
    medical_disclaimer: str = (
        "Estimated nutritional and training guidance only; not a medical prescription or clinical diet."
    )


class AIReportGenerateRequest(BaseModel):
    """Request parameters for generating an AI report."""

    focus_question: str = Field(default="", max_length=500)
    days_window: int = Field(default=30, ge=7, le=365)


class AIReportOut(BaseModel):
    """Persisted AI report response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    provider: str
    model_name: str
    report_json: dict[str, Any]
    data_sufficiency_flags_json: list[str]
    coach_status: str
    coach_notes: str
    created_at: datetime
