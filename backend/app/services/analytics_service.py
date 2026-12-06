"""Statistical analytics, trend detection, anomaly flagging, and correlation engine."""

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from backend.app.db.models import AssessmentRecord, AthleteProfile, DailyLog
from backend.app.schemas.analytics import (
    AnalyticsResponse,
    CorrelationFinding,
    PeriodComparison,
    ProgressSummary,
    RiskFlag,
    TrendMetric,
)
from backend.app.services.nutrition_service import estimate_energy_and_macros


def classify_bmi(bmi: float) -> str:
    """Classify BMI into standard descriptive bracket."""
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25.0:
        return "Normal"
    if bmi < 30.0:
        return "Overweight"
    return "Obese"


def _safe_float(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    try:
        return round(float(val), 2)
    except (TypeError, ValueError):
        return None


def _compute_trend(
    df: pd.DataFrame,
    col: str,
    lower_is_better: bool = False,
    label: str | None = None,
) -> TrendMetric:
    """Compute linear regression slope and p-value over time for a metric column."""
    metric_name = label or col
    if col not in df.columns:
        return TrendMetric(
            metric=metric_name,
            direction="insufficient_data",
            slope_per_day=0.0,
        )

    sub = df[["day_num", col]].dropna()
    if len(sub) < 3:
        latest = _safe_float(sub[col].iloc[-1]) if len(sub) > 0 else None
        mean_v = _safe_float(sub[col].mean()) if len(sub) > 0 else None
        return TrendMetric(
            metric=metric_name,
            direction="insufficient_data",
            slope_per_day=0.0,
            latest_value=latest,
            mean_value=mean_v,
        )

    x = sub["day_num"].to_numpy(dtype=float)
    y = sub[col].to_numpy(dtype=float)

    if np.allclose(y, y[0]) or np.allclose(x, x[0]):
        return TrendMetric(
            metric=metric_name,
            direction="stable",
            slope_per_day=0.0,
            p_value=1.0,
            percent_change=0.0,
            latest_value=_safe_float(y[-1]),
            mean_value=_safe_float(np.mean(y)),
            std_value=_safe_float(np.std(y, ddof=1)),
        )

    res = stats.linregress(x, y)
    slope = float(res.slope)
    p_val = float(res.pvalue)

    first_val = float(y[0])
    last_val = float(y[-1])
    pct_change = ((last_val - first_val) / abs(first_val) * 100.0) if abs(first_val) > 1e-6 else 0.0

    # Determine meaningful direction
    span = max(float(x[-1] - x[0]), 1.0)
    total_predicted_shift = slope * span
    rel_shift = abs(total_predicted_shift) / max(abs(float(np.mean(y))), 1e-6)

    if rel_shift < 0.015 and p_val > 0.15:
        direction = "stable"
    else:
        positive_slope = slope > 0
        is_improving = (not positive_slope) if lower_is_better else positive_slope
        direction = "improving" if is_improving else "declining"

    return TrendMetric(
        metric=metric_name,
        direction=direction,
        slope_per_day=round(slope, 4),
        p_value=round(p_val, 4),
        percent_change=round(pct_change, 2),
        latest_value=_safe_float(last_val),
        mean_value=_safe_float(np.mean(y)),
        std_value=_safe_float(np.std(y, ddof=1)),
    )


def _compute_correlations(
    df: pd.DataFrame,
    pairs: list[tuple[str, str, str, str]],
) -> list[CorrelationFinding]:
    """Compute Pearson correlations for curated lifestyle-vs-performance pairs."""
    findings: list[CorrelationFinding] = []
    for col_x, col_y, label_x, label_y in pairs:
        if col_x not in df.columns or col_y not in df.columns:
            continue
        sub = df[[col_x, col_y]].dropna()
        if len(sub) < 5:
            continue
        x = sub[col_x].to_numpy(dtype=float)
        y = sub[col_y].to_numpy(dtype=float)
        if np.std(x) < 1e-6 or np.std(y) < 1e-6:
            continue
        r, p = stats.pearsonr(x, y)
        abs_r = abs(float(r))
        if abs_r < 0.25:
            strength = "weak"
        elif abs_r < 0.55:
            strength = "moderate"
        else:
            strength = "strong"

        relation_word = "positively" if r > 0 else "negatively"
        sig_note = "statistically significant" if p < 0.05 else "directional (not yet p<0.05)"
        interpretation = (
            f"{label_x} is {relation_word} correlated with {label_y} "
            f"(r={r:.2f}, {strength}, {sig_note}, n={len(sub)})."
        )
        findings.append(
            CorrelationFinding(
                factor_x=label_x,
                metric_y=label_y,
                pearson_r=round(float(r), 3),
                p_value=round(float(p), 4),
                sample_size=len(sub),
                strength=strength,
                interpretation=interpretation,
            )
        )

    findings.sort(key=lambda item: abs(item.pearson_r), reverse=True)
    return findings


def _build_period_comparison(df: pd.DataFrame, cols: list[str]) -> PeriodComparison | None:
    """Compare the most recent 7 logged days against the preceding logged window."""
    if len(df) < 6:
        return None
    split_idx = max(len(df) - 7, len(df) // 2)
    prev_df = df.iloc[:split_idx]
    recent_df = df.iloc[split_idx:]
    if len(prev_df) == 0 or len(recent_df) == 0:
        return None

    metrics_cmp: dict[str, dict[str, float | None]] = {}
    for col in cols:
        if col not in df.columns:
            continue
        prev_val = _safe_float(prev_df[col].dropna().mean()) if len(prev_df[col].dropna()) else None
        recent_val = _safe_float(recent_df[col].dropna().mean()) if len(recent_df[col].dropna()) else None
        delta = None
        pct = None
        if prev_val is not None and recent_val is not None:
            delta = round(recent_val - prev_val, 2)
            if abs(prev_val) > 1e-6:
                pct = round((recent_val - prev_val) / abs(prev_val) * 100.0, 2)
        metrics_cmp[col] = {
            "previous_avg": prev_val,
            "recent_avg": recent_val,
            "delta": delta,
            "pct_change": pct,
        }

    return PeriodComparison(
        recent_label=f"Last {len(recent_df)} entries",
        previous_label=f"Prior {len(prev_df)} entries",
        recent_days=len(recent_df),
        previous_days=len(prev_df),
        metrics=metrics_cmp,
    )


def _detect_risk_flags(
    athlete: AthleteProfile,
    df: pd.DataFrame,
    tdee_kcal: float,
) -> list[RiskFlag]:
    """Detect irregular sleep, insufficient recovery, inconsistent nutrition, and overload."""
    flags: list[RiskFlag] = []
    recent = df.tail(7)

    # 1. Sleep irregularity & deficit
    sleep_std = float(df["sleep_hours"].std(ddof=1)) if len(df) >= 3 else 0.0
    recent_sleep = float(recent["sleep_hours"].mean())
    if recent_sleep < max(6.5, athlete.target_sleep_hours - 0.85) or sleep_std > 1.05:
        severity = "high" if (recent_sleep < 6.5 or sleep_std > 1.35) else "moderate"
        flags.append(
            RiskFlag(
                code="irregular_sleep",
                severity=severity,
                title="Sleep Deficit or Irregularity Detected",
                detail=(
                    f"Recent 7-day average sleep is {recent_sleep:.1f}h (target {athlete.target_sleep_hours:.1f}h) "
                    f"with historical SD of {sleep_std:.2f}h."
                ),
                recommendation="Stabilize bedtime/wake window within 30 minutes and target >= 7.5-8.0 hours nightly.",
            )
        )

    # 2. Insufficient recovery / missing rest days
    rest_days_recent = int(recent["is_rest_day"].sum())
    recent_recovery = float(recent["recovery_score"].mean())
    recent_fatigue = float(recent["fatigue_level"].mean())
    if (len(recent) >= 7 and rest_days_recent == 0) or recent_recovery <= 4.5 or recent_fatigue >= 7.5:
        severity = "high" if (recent_recovery <= 4.0 and recent_fatigue >= 7.5) or (len(recent) >= 7 and rest_days_recent == 0 and recent_fatigue >= 7.0) else "moderate"
        flags.append(
            RiskFlag(
                code="insufficient_recovery",
                severity=severity,
                title="Insufficient Recovery & Elevated Fatigue",
                detail=(
                    f"Recent recovery avg {recent_recovery:.1f}/10, fatigue avg {recent_fatigue:.1f}/10, "
                    f"rest days in last {len(recent)} entries: {rest_days_recent}."
                ),
                recommendation="Schedule an immediate recovery or active-rest day and reduce session intensity by 20-30% for 48 hours.",
            )
        )

    # 3. Training overload indicator (ACWR)
    if len(df) >= 10:
        acute_load = float(df.tail(7)["training_load"].mean())
        chronic_load = float(df.tail(28)["training_load"].mean())
        if chronic_load > 1e-6:
            acwr = acute_load / chronic_load
            if acwr > 1.35:
                flags.append(
                    RiskFlag(
                        code="training_overload",
                        severity="high" if acwr >= 1.5 else "moderate",
                        title="Training Overload Indicator (Elevated ACWR)",
                        detail=(
                            f"7-day average load ({acute_load:.0f}) vs 28-day baseline ({chronic_load:.0f}) "
                            f"gives Acute:Chronic ratio of {acwr:.2f}."
                        ),
                        recommendation="Cap high-intensity volume this week and insert structured recovery before progression.",
                    )
                )

    # 4. Inconsistent nutrition & hydration
    cal_mean = float(df["calories_kcal"].mean())
    cal_std = float(df["calories_kcal"].std(ddof=1)) if len(df) >= 3 else 0.0
    cal_cv = cal_std / max(cal_mean, 1.0)
    recent_cal = float(recent["calories_kcal"].mean())
    recent_protein = float(recent["protein_g"].mean())
    recent_water = float(recent["water_liters"].mean())
    min_protein = athlete.weight_kg * (1.2 if athlete.category == "physical" else 0.95)

    nutrition_issues: list[str] = []
    if cal_cv > 0.20:
        nutrition_issues.append(f"high daily calorie variability (CV={cal_cv:.2f})")
    if recent_cal < tdee_kcal * 0.78:
        nutrition_issues.append(f"recent intake ({recent_cal:.0f} kcal) well below estimated TDEE ({tdee_kcal:.0f} kcal)")
    if recent_protein < min_protein:
        nutrition_issues.append(f"protein avg ({recent_protein:.0f}g) below {min_protein:.0f}g baseline")
    if recent_water < athlete.target_water_liters * 0.72:
        nutrition_issues.append(f"hydration avg ({recent_water:.2f}L) below target ({athlete.target_water_liters:.1f}L)")

    if nutrition_issues:
        flags.append(
            RiskFlag(
                code="inconsistent_nutrition",
                severity="high" if len(nutrition_issues) >= 2 else "moderate",
                title="Nutrition or Hydration Consistency Gap",
                detail="Detected: " + "; ".join(nutrition_issues) + ".",
                recommendation="Standardize meal timings, pre-plan protein anchors, and carry a measured water bottle.",
            )
        )

    # 5. Category-specific flag: chess screen fatigue
    if athlete.category == "chess" and "screen_break_minutes" in recent.columns:
        avg_breaks = float(recent["screen_break_minutes"].mean())
        if avg_breaks < 25 and (recent_fatigue >= 6.0 or float(recent["stress_level"].mean()) >= 6.5):
            flags.append(
                RiskFlag(
                    code="cognitive_screen_strain",
                    severity="moderate",
                    title="Elevated Screen Load & Low Cognitive Breaks",
                    detail=f"Recent screen breaks average {avg_breaks:.0f} min/day alongside elevated fatigue/stress.",
                    recommendation="Adopt 50/10 screen breaks and shift evening opening review to physical boards/books.",
                )
            )

    return flags


def analyze_athlete_performance(
    athlete: AthleteProfile,
    logs: list[DailyLog],
    assessments: list[AssessmentRecord],
    days_window: int | None = None,
) -> AnalyticsResponse:
    """Run full category-separated statistical analysis using Pandas, NumPy, and SciPy."""
    missing_notes: list[str] = []
    if days_window is not None and len(logs) > 0:
        cutoff = max(l.log_date for l in logs) - pd.Timedelta(days=days_window - 1)
        filtered_logs = [l for l in logs if l.log_date >= cutoff]
    else:
        filtered_logs = logs

    if not filtered_logs:
        missing_notes.append("No daily lifestyle or training logs recorded yet.")
        nut_est = estimate_energy_and_macros(athlete)
        return AnalyticsResponse(
            athlete_id=athlete.id,
            athlete_name=athlete.name,
            category=athlete.category,
            total_logs=0,
            date_range_start=None,
            date_range_end=None,
            data_sufficiency="insufficient",
            missing_data_notes=missing_notes,
            summary_stats={"estimated_tdee_kcal": nut_est["tdee_kcal"]},
            category_metrics={},
            trends=[],
            risk_flags=[],
            correlations=[],
            period_comparison=None,
            progress_summary=ProgressSummary(
                baseline_weight_kg=athlete.baseline_weight_kg,
                current_weight_kg=athlete.weight_kg,
                weight_change_kg=round(athlete.weight_kg - athlete.baseline_weight_kg, 2),
                baseline_bmi=athlete.baseline_bmi,
                current_bmi=athlete.bmi,
                bmi_category=classify_bmi(athlete.bmi),
                target_metric_name=athlete.target_metric_name,
                baseline_metric_value=athlete.baseline_metric_value,
                current_metric_value=None,
                target_metric_value=athlete.target_metric_value,
                goal_completion_pct=0.0,
                calorie_adherence_pct=0.0,
                sleep_consistency_pct=0.0,
                training_frequency_per_week=0.0,
                adherence_score_pct=0.0,
            ),
            insights=["Log at least 5-7 days of sleep, nutrition, and training sessions to unlock trend and correlation analytics."],
            weekly_aggregates=[],
            monthly_aggregates=[],
        )

    rows = []
    for log in sorted(filtered_logs, key=lambda x: (x.log_date, x.id)):
        rows.append(
            {
                "log_date": pd.Timestamp(log.log_date),
                "weight_kg": log.weight_kg,
                "bmi": log.bmi,
                "calories_kcal": log.calories_kcal,
                "protein_g": log.protein_g,
                "carbs_g": log.carbs_g,
                "fats_g": log.fats_g,
                "water_liters": log.water_liters,
                "sleep_hours": log.sleep_hours,
                "sleep_quality": log.sleep_quality,
                "is_rest_day": bool(log.is_rest_day),
                "recovery_score": log.recovery_score,
                "energy_level": log.energy_level,
                "fatigue_level": log.fatigue_level,
                "stress_level": log.stress_level,
                "screen_break_minutes": log.screen_break_minutes,
                "training_duration_min": log.training_duration_min,
                "training_intensity": log.training_intensity,
                "training_load": log.training_load,
                "session_completed": bool(log.session_completed),
                # Chess fields
                "chess_rating_snapshot": log.chess_rating_snapshot,
                "puzzles_solved": log.puzzles_solved,
                "puzzle_accuracy_pct": log.puzzle_accuracy_pct,
                "calculation_depth_score": log.calculation_depth_score,
                "focus_endurance_min": log.focus_endurance_min,
                "win_rate_pct": log.win_rate_pct,
                "blunder_rate": log.blunder_rate,
                # Physical fields
                "resting_hr_bpm": log.resting_hr_bpm,
                "hrv_ms": log.hrv_ms,
                "vo2_max_est": log.vo2_max_est,
                "endurance_distance_km": log.endurance_distance_km,
                "sprint_speed_kmh": log.sprint_speed_kmh,
                "strength_index": log.strength_index,
                "mobility_score": log.mobility_score,
            }
        )

    df = pd.DataFrame(rows)
    start_ts = df["log_date"].min()
    df["day_num"] = (df["log_date"] - start_ts).dt.days.astype(float)

    n_logs = len(df)
    if n_logs < 7:
        sufficiency = "insufficient"
        missing_notes.append(f"Only {n_logs} logged day(s) available; statistical correlations require >= 5-7 days.")
    elif n_logs < 14:
        sufficiency = "limited"
        missing_notes.append(f"{n_logs} logged days available; 14+ days recommended for stronger statistical confidence.")
    else:
        sufficiency = "sufficient"

    if not assessments:
        missing_notes.append("No periodic cognitive/fitness assessments recorded yet.")

    active_df = df[~df["is_rest_day"]]
    avg_train_min = float(active_df["training_duration_min"].mean()) if len(active_df) else 0.0
    avg_intensity = float(active_df["training_intensity"].mean()) if len(active_df) else 0.0
    nut_est = estimate_energy_and_macros(athlete, avg_train_min, avg_intensity)
    tdee_kcal = float(nut_est["tdee_kcal"])

    summary_stats = {
        "avg_calories_kcal": _safe_float(df["calories_kcal"].mean()),
        "estimated_tdee_kcal": int(tdee_kcal),
        "avg_protein_g": _safe_float(df["protein_g"].mean()),
        "avg_carbs_g": _safe_float(df["carbs_g"].mean()),
        "avg_fats_g": _safe_float(df["fats_g"].mean()),
        "avg_water_liters": _safe_float(df["water_liters"].mean()),
        "avg_sleep_hours": _safe_float(df["sleep_hours"].mean()),
        "sleep_std_hours": _safe_float(df["sleep_hours"].std(ddof=1)) if n_logs >= 2 else 0.0,
        "avg_sleep_quality": _safe_float(df["sleep_quality"].mean()),
        "avg_recovery_score": _safe_float(df["recovery_score"].mean()),
        "avg_energy_level": _safe_float(df["energy_level"].mean()),
        "avg_fatigue_level": _safe_float(df["fatigue_level"].mean()),
        "avg_stress_level": _safe_float(df["stress_level"].mean()),
        "avg_training_duration_min": _safe_float(active_df["training_duration_min"].mean()) if len(active_df) else 0.0,
        "avg_training_intensity": _safe_float(active_df["training_intensity"].mean()) if len(active_df) else 0.0,
        "avg_daily_load": _safe_float(df["training_load"].mean()),
        "total_training_sessions": int(len(active_df)),
        "rest_days_count": int(df["is_rest_day"].sum()),
        "assessments_count": len(assessments),
    }

    # Category-separated analysis pipelines
    trends: list[TrendMetric] = [
        _compute_trend(df, "sleep_hours", label="Sleep Duration (h)"),
        _compute_trend(df, "recovery_score", label="Recovery Score"),
        _compute_trend(df, "fatigue_level", lower_is_better=True, label="Fatigue Level"),
        _compute_trend(df, "calories_kcal", label="Calorie Intake (kcal)"),
        _compute_trend(df, "weight_kg", label="Weight (kg)"),
    ]

    category_metrics: dict[str, Any] = {}
    if athlete.category == "chess":
        category_metrics = {
            "latest_chess_rating": _safe_float(df["chess_rating_snapshot"].dropna().iloc[-1]) if df["chess_rating_snapshot"].notna().any() else None,
            "avg_puzzle_accuracy_pct": _safe_float(df["puzzle_accuracy_pct"].mean()),
            "avg_calculation_depth_score": _safe_float(df["calculation_depth_score"].mean()),
            "avg_focus_endurance_min": _safe_float(df["focus_endurance_min"].mean()),
            "avg_win_rate_pct": _safe_float(df["win_rate_pct"].mean()),
            "avg_blunder_rate": _safe_float(df["blunder_rate"].mean()),
            "avg_screen_break_minutes": _safe_float(df["screen_break_minutes"].mean()),
            "total_puzzles_solved": int(df["puzzles_solved"].fillna(0).sum()),
        }
        trends.extend([
            _compute_trend(df, "chess_rating_snapshot", label="Chess Rating"),
            _compute_trend(df, "puzzle_accuracy_pct", label="Puzzle Accuracy (%)"),
            _compute_trend(df, "calculation_depth_score", label="Calculation Depth"),
            _compute_trend(df, "focus_endurance_min", label="Focus Endurance (min)"),
            _compute_trend(df, "blunder_rate", lower_is_better=True, label="Blunder Rate"),
        ])
        corr_pairs = [
            ("sleep_hours", "puzzle_accuracy_pct", "Sleep Hours", "Puzzle Accuracy (%)"),
            ("sleep_hours", "blunder_rate", "Sleep Hours", "Blunder Rate"),
            ("screen_break_minutes", "calculation_depth_score", "Screen Break Minutes", "Calculation Depth"),
            ("water_liters", "focus_endurance_min", "Hydration (L)", "Focus Endurance (min)"),
            ("fatigue_level", "blunder_rate", "Fatigue Level", "Blunder Rate"),
        ]
        cmp_cols = [
            "sleep_hours",
            "recovery_score",
            "puzzle_accuracy_pct",
            "calculation_depth_score",
            "blunder_rate",
            "focus_endurance_min",
        ]
        current_metric = (
            category_metrics["latest_chess_rating"]
            if "rating" in athlete.target_metric_name.lower()
            else category_metrics["avg_puzzle_accuracy_pct"]
        )
    else:
        category_metrics = {
            "latest_vo2_max": _safe_float(df["vo2_max_est"].dropna().iloc[-1]) if df["vo2_max_est"].notna().any() else None,
            "avg_resting_hr_bpm": _safe_float(df["resting_hr_bpm"].mean()),
            "avg_hrv_ms": _safe_float(df["hrv_ms"].mean()),
            "total_endurance_km": _safe_float(df["endurance_distance_km"].fillna(0).sum()),
            "avg_sprint_speed_kmh": _safe_float(df["sprint_speed_kmh"].mean()),
            "avg_strength_index": _safe_float(df["strength_index"].mean()),
            "avg_mobility_score": _safe_float(df["mobility_score"].mean()),
        }
        trends.extend([
            _compute_trend(df, "vo2_max_est", label="VO2 Max (est)"),
            _compute_trend(df, "hrv_ms", label="HRV (ms)"),
            _compute_trend(df, "resting_hr_bpm", lower_is_better=True, label="Resting HR (bpm)"),
            _compute_trend(df, "strength_index", label="Strength Index"),
            _compute_trend(df, "mobility_score", label="Mobility Score"),
        ])
        corr_pairs = [
            ("sleep_hours", "hrv_ms", "Sleep Hours", "HRV (ms)"),
            ("sleep_hours", "recovery_score", "Sleep Hours", "Recovery Score"),
            ("protein_g", "strength_index", "Protein Intake (g)", "Strength Index"),
            ("training_load", "fatigue_level", "Training Load", "Fatigue Level"),
            ("water_liters", "vo2_max_est", "Hydration (L)", "VO2 Max"),
        ]
        cmp_cols = [
            "sleep_hours",
            "recovery_score",
            "training_load",
            "vo2_max_est",
            "hrv_ms",
            "resting_hr_bpm",
            "strength_index",
        ]
        if "vo2" in athlete.target_metric_name.lower():
            current_metric = category_metrics["latest_vo2_max"]
        else:
            current_metric = category_metrics["avg_strength_index"]

    correlations = _compute_correlations(df, corr_pairs)
    period_cmp = _build_period_comparison(df, cmp_cols)
    risk_flags = _detect_risk_flags(athlete, df, tdee_kcal)

    # Adherence & Goal completion calculations
    target_kcal = float(nut_est["training_day_calories_kcal"])
    cal_deviations = np.abs(df["calories_kcal"] - target_kcal) / max(target_kcal, 1.0)
    calorie_adherence = float(np.clip(100.0 * (1.0 - cal_deviations.mean()), 0.0, 100.0))

    sleep_deviations = np.abs(df["sleep_hours"] - athlete.target_sleep_hours) / max(athlete.target_sleep_hours, 1.0)
    sleep_consistency = float(np.clip(100.0 * (1.0 - sleep_deviations.mean()), 0.0, 100.0))

    span_days = max(int((df["log_date"].max() - df["log_date"].min()).days) + 1, 1)
    freq_per_week = round(len(active_df) / (span_days / 7.0), 2)
    session_completion_pct = float(df["session_completed"].mean() * 100.0)
    adherence_score = round((calorie_adherence * 0.35 + sleep_consistency * 0.35 + session_completion_pct * 0.30), 1)

    goal_pct: float | None = None
    if (
        athlete.baseline_metric_value is not None
        and athlete.target_metric_value is not None
        and current_metric is not None
        and abs(athlete.target_metric_value - athlete.baseline_metric_value) > 1e-6
    ):
        raw_pct = (
            (current_metric - athlete.baseline_metric_value)
            / (athlete.target_metric_value - athlete.baseline_metric_value)
            * 100.0
        )
        goal_pct = round(float(np.clip(raw_pct, 0.0, 100.0)), 1)

    latest_weight = float(df["weight_kg"].dropna().iloc[-1]) if df["weight_kg"].notna().any() else athlete.weight_kg
    latest_bmi = float(df["bmi"].dropna().iloc[-1]) if df["bmi"].notna().any() else athlete.bmi

    progress_summary = ProgressSummary(
        baseline_weight_kg=athlete.baseline_weight_kg,
        current_weight_kg=round(latest_weight, 2),
        weight_change_kg=round(latest_weight - athlete.baseline_weight_kg, 2),
        baseline_bmi=athlete.baseline_bmi,
        current_bmi=round(latest_bmi, 2),
        bmi_category=classify_bmi(latest_bmi),
        target_metric_name=athlete.target_metric_name,
        baseline_metric_value=athlete.baseline_metric_value,
        current_metric_value=current_metric,
        target_metric_value=athlete.target_metric_value,
        goal_completion_pct=goal_pct,
        calorie_adherence_pct=round(calorie_adherence, 1),
        sleep_consistency_pct=round(sleep_consistency, 1),
        training_frequency_per_week=freq_per_week,
        adherence_score_pct=adherence_score,
    )

    # Generate concise statistical insights from real findings
    insights: list[str] = []
    for t in trends:
        if t.direction == "improving" and t.percent_change is not None:
            insights.append(f"{t.metric} is improving ({t.percent_change:+.1f}% across logged window, mean {t.mean_value}).")
        elif t.direction == "declining" and t.percent_change is not None:
            insights.append(f"{t.metric} is trending negatively ({t.percent_change:+.1f}% across logged window); monitor closely.")

    for corr in correlations[:2]:
        insights.append(corr.interpretation)

    if assessments and len(assessments) >= 2:
        delta_assess = assessments[-1].overall_score - assessments[0].overall_score
        insights.append(
            f"Periodic assessment score moved from {assessments[0].overall_score:.1f} to "
            f"{assessments[-1].overall_score:.1f} ({delta_assess:+.1f} pts)."
        )

    if not insights:
        insights.append("Metrics are currently stable; continue consistent logging to surface sharper trend signals.")

    # Weekly & monthly aggregates for progress tracking dashboards
    df_idx = df.set_index("log_date")
    agg_spec: dict[str, Any] = {
        "calories_kcal": "mean",
        "protein_g": "mean",
        "sleep_hours": "mean",
        "recovery_score": "mean",
        "fatigue_level": "mean",
        "training_load": "sum",
        "training_duration_min": "sum",
        "water_liters": "mean",
    }
    if athlete.category == "chess":
        agg_spec.update({
            "puzzle_accuracy_pct": "mean",
            "calculation_depth_score": "mean",
            "blunder_rate": "mean",
            "chess_rating_snapshot": "last",
        })
    else:
        agg_spec.update({
            "vo2_max_est": "mean",
            "hrv_ms": "mean",
            "resting_hr_bpm": "mean",
            "strength_index": "mean",
            "endurance_distance_km": "sum",
        })

    def _agg_period(freq: str) -> list[dict[str, Any]]:
        grouped = df_idx.resample(freq).agg(agg_spec).dropna(how="all")
        out: list[dict[str, Any]] = []
        for idx_ts, row in grouped.iterrows():
            entry = {"period": idx_ts.strftime("%Y-%m-%d" if freq == "W" else "%Y-%m")}
            for k, v in row.items():
                entry[k] = _safe_float(v)
            out.append(entry)
        return out

    return AnalyticsResponse(
        athlete_id=athlete.id,
        athlete_name=athlete.name,
        category=athlete.category,
        total_logs=n_logs,
        date_range_start=df["log_date"].min().strftime("%Y-%m-%d"),
        date_range_end=df["log_date"].max().strftime("%Y-%m-%d"),
        data_sufficiency=sufficiency,
        missing_data_notes=missing_notes,
        summary_stats=summary_stats,
        category_metrics=category_metrics,
        trends=trends,
        risk_flags=risk_flags,
        correlations=correlations,
        period_comparison=period_cmp,
        progress_summary=progress_summary,
        insights=insights,
        weekly_aggregates=_agg_period("W"),
        monthly_aggregates=_agg_period("ME"),
    )
