"""Statistical analytics, trend detection, correlation, and progress schemas."""

from typing import Any

from pydantic import BaseModel, Field


class TrendMetric(BaseModel):
    """Linear trend summary for a single tracked metric."""

    metric: str
    direction: str  # "improving" | "declining" | "stable" | "insufficient_data"
    slope_per_day: float
    p_value: float | None = None
    percent_change: float | None = None
    latest_value: float | None = None
    mean_value: float | None = None
    std_value: float | None = None


class CorrelationFinding(BaseModel):
    """Statistically evaluated correlation between two lifestyle/performance variables."""

    factor_x: str
    metric_y: str
    pearson_r: float
    p_value: float
    sample_size: int
    strength: str  # "strong" | "moderate" | "weak"
    interpretation: str


class RiskFlag(BaseModel):
    """Detected lifestyle, recovery, nutrition, or training overload indicator."""

    code: str
    severity: str  # "low" | "moderate" | "high"
    title: str
    detail: str
    recommendation: str


class PeriodComparison(BaseModel):
    """Comparison of recent period against prior period."""

    recent_label: str
    previous_label: str
    recent_days: int
    previous_days: int
    metrics: dict[str, dict[str, float | None]]


class ProgressSummary(BaseModel):
    """Progress against baseline and target goal completion."""

    baseline_weight_kg: float
    current_weight_kg: float
    weight_change_kg: float
    baseline_bmi: float
    current_bmi: float
    bmi_category: str
    target_metric_name: str
    baseline_metric_value: float | None
    current_metric_value: float | None
    target_metric_value: float | None
    goal_completion_pct: float | None
    calorie_adherence_pct: float
    sleep_consistency_pct: float
    training_frequency_per_week: float
    adherence_score_pct: float


class AnalyticsResponse(BaseModel):
    """Full statistical analysis payload for an athlete (category-specific)."""

    athlete_id: int
    athlete_name: str
    category: str
    total_logs: int
    date_range_start: str | None
    date_range_end: str | None
    data_sufficiency: str  # "sufficient" | "limited" | "insufficient"
    missing_data_notes: list[str] = Field(default_factory=list)

    summary_stats: dict[str, Any]
    category_metrics: dict[str, Any]
    trends: list[TrendMetric]
    risk_flags: list[RiskFlag]
    correlations: list[CorrelationFinding]
    period_comparison: PeriodComparison | None = None
    progress_summary: ProgressSummary
    insights: list[str]
    weekly_aggregates: list[dict[str, Any]]
    monthly_aggregates: list[dict[str, Any]]
