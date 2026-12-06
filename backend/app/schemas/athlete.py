"""Athlete profile schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AthleteProfileCreate(BaseModel):
    """Create or initialize an athlete profile."""

    name: str = Field(..., min_length=2, max_length=120)
    age: int = Field(..., ge=10, le=90)
    gender: Literal["male", "female", "other"]
    height_cm: float = Field(..., ge=100.0, le=245.0)
    weight_kg: float = Field(..., ge=28.0, le=250.0)
    category: Literal["chess", "physical"]
    sport_discipline: str = Field(..., min_length=2, max_length=120)
    experience_level: Literal["beginner", "intermediate", "advanced", "elite"]
    performance_goals: str = Field(..., min_length=4, max_length=1000)

    target_metric_name: str = Field(default="Overall Score", min_length=2, max_length=80)
    baseline_metric_value: float | None = None
    target_metric_value: float | None = None

    dietary_preference: str = Field(default="balanced", max_length=60)
    target_training_days_per_week: int = Field(default=5, ge=1, le=7)
    target_sleep_hours: float = Field(default=8.0, ge=5.0, le=12.0)
    target_water_liters: float = Field(default=2.8, ge=1.0, le=8.0)
    coach_id: int | None = None


class AthleteProfileUpdate(BaseModel):
    """Update mutable fields of an athlete profile."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    age: int | None = Field(default=None, ge=10, le=90)
    gender: Literal["male", "female", "other"] | None = None
    height_cm: float | None = Field(default=None, ge=100.0, le=245.0)
    weight_kg: float | None = Field(default=None, ge=28.0, le=250.0)
    category: Literal["chess", "physical"] | None = None
    sport_discipline: str | None = Field(default=None, min_length=2, max_length=120)
    experience_level: Literal["beginner", "intermediate", "advanced", "elite"] | None = None
    performance_goals: str | None = Field(default=None, min_length=4, max_length=1000)

    target_metric_name: str | None = Field(default=None, min_length=2, max_length=80)
    baseline_metric_value: float | None = None
    target_metric_value: float | None = None

    dietary_preference: str | None = Field(default=None, max_length=60)
    target_training_days_per_week: int | None = Field(default=None, ge=1, le=7)
    target_sleep_hours: float | None = Field(default=None, ge=5.0, le=12.0)
    target_water_liters: float | None = Field(default=None, ge=1.0, le=8.0)
    coach_id: int | None = None


class AthleteProfileOut(BaseModel):
    """Public athlete profile representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    coach_id: int | None
    name: str
    age: int
    gender: str
    height_cm: float
    weight_kg: float
    bmi: float
    baseline_weight_kg: float
    baseline_bmi: float
    category: str
    sport_discipline: str
    experience_level: str
    performance_goals: str
    target_metric_name: str
    baseline_metric_value: float | None
    target_metric_value: float | None
    dietary_preference: str
    target_training_days_per_week: int
    target_sleep_hours: float
    target_water_liters: float
    created_at: datetime
    updated_at: datetime
