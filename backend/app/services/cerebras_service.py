"""Configurable Cerebras AI integration with structured JSON validation and fallback."""

import json
import logging
import re
from typing import Any

import httpx
from pydantic import ValidationError

from backend.app.core.config import get_settings
from backend.app.db.models import AssessmentRecord, AthleteProfile, DailyLog
from backend.app.schemas.ai_report import (
    DailySessionSlot,
    GoalItem,
    MacroTargets,
    RoadmapPhase,
    StructuredAIReportPayload,
)
from backend.app.schemas.analytics import AnalyticsResponse
from backend.app.services.nutrition_service import (
    SAFETY_MEDICAL_NOTICE,
    build_nutrition_plan,
)
from backend.app.services.training_service import generate_weekly_routine

logger = logging.getLogger(__name__)


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from raw model text (handling markdown code fences)."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", cleaned)
    if not match:
        raise ValueError("No JSON object found in Cerebras response.")
    parsed = json.loads(match.group(0))
    if not isinstance(parsed, dict):
        raise ValueError("Parsed Cerebras JSON root is not an object.")
    return parsed


def _build_athlete_context_packet(
    athlete: AthleteProfile,
    analytics: AnalyticsResponse,
    recent_logs: list[DailyLog],
    assessments: list[AssessmentRecord],
    focus_question: str,
) -> dict[str, Any]:
    """Build a compact, factual context packet so AI never hallucinates missing metrics."""
    nut_plan = build_nutrition_plan(
        athlete,
        analytics.summary_stats.get("avg_training_duration_min"),
        analytics.summary_stats.get("avg_training_intensity"),
    )

    recent_sample = [
        {
            "date": str(l.log_date),
            "sleep_h": l.sleep_hours,
            "calories": l.calories_kcal,
            "protein_g": l.protein_g,
            "water_l": l.water_liters,
            "recovery": l.recovery_score,
            "fatigue": l.fatigue_level,
            "duration_min": l.training_duration_min,
            "intensity": l.training_intensity,
            "is_rest_day": l.is_rest_day,
            "sport_metrics": (
                {
                    "rating": l.chess_rating_snapshot,
                    "puzzle_acc": l.puzzle_accuracy_pct,
                    "calc_depth": l.calculation_depth_score,
                    "blunder_rate": l.blunder_rate,
                    "focus_min": l.focus_endurance_min,
                }
                if athlete.category == "chess"
                else {
                    "vo2_max": l.vo2_max_est,
                    "hrv_ms": l.hrv_ms,
                    "rhr_bpm": l.resting_hr_bpm,
                    "strength_idx": l.strength_index,
                    "distance_km": l.endurance_distance_km,
                }
            ),
        }
        for l in recent_logs[-10:]
    ]

    return {
        "profile": {
            "name": athlete.name,
            "age": athlete.age,
            "gender": athlete.gender,
            "height_cm": athlete.height_cm,
            "weight_kg": athlete.weight_kg,
            "bmi": athlete.bmi,
            "category": athlete.category,
            "sport_discipline": athlete.sport_discipline,
            "experience_level": athlete.experience_level,
            "performance_goals": athlete.performance_goals,
            "dietary_preference": athlete.dietary_preference,
            "target_sleep_hours": athlete.target_sleep_hours,
            "target_water_liters": athlete.target_water_liters,
        },
        "data_sufficiency": {
            "status": analytics.data_sufficiency,
            "total_logs": analytics.total_logs,
            "date_range": f"{analytics.date_range_start} to {analytics.date_range_end}",
            "missing_data_notes": analytics.missing_data_notes,
        },
        "statistical_summary": analytics.summary_stats,
        "category_metrics": analytics.category_metrics,
        "trends": [t.model_dump() for t in analytics.trends],
        "risk_flags": [f.model_dump() for f in analytics.risk_flags],
        "correlations": [c.model_dump() for c in analytics.correlations[:5]],
        "progress_summary": analytics.progress_summary.model_dump(),
        "nutrition_baseline_estimates": nut_plan.model_dump(),
        "recent_logs_sample": recent_sample,
        "assessments": [
            {
                "date": str(a.assessment_date),
                "name": a.assessment_name,
                "overall_score": a.overall_score,
                "metrics": a.metrics_json,
            }
            for a in assessments[-5:]
        ],
        "focus_question": focus_question or "Provide a comprehensive performance, nutrition, training, and recovery evaluation.",
    }


def _build_statistical_fallback_report(
    athlete: AthleteProfile,
    analytics: AnalyticsResponse,
    insufficiency_flags: list[str],
) -> StructuredAIReportPayload:
    """Deterministic, data-grounded fallback report when Cerebras API key is unset or unavailable."""
    nut = build_nutrition_plan(
        athlete,
        analytics.summary_stats.get("avg_training_duration_min"),
        analytics.summary_stats.get("avg_training_intensity"),
    )
    routine = generate_weekly_routine(athlete, analytics)

    improving = [t for t in analytics.trends if t.direction == "improving"]
    declining = [t for t in analytics.trends if t.direction == "declining"]
    strengths = [
        f"{t.metric} is improving ({t.percent_change:+.1f}%, latest={t.latest_value})."
        for t in improving[:4]
    ]
    if analytics.progress_summary.adherence_score_pct >= 75:
        strengths.append(
            f"Strong overall routine adherence at {analytics.progress_summary.adherence_score_pct:.1f}%."
        )
    if not strengths:
        strengths.append(
            f"Baseline profile established ({athlete.sport_discipline}, {athlete.experience_level} level) with {analytics.total_logs} log(s)."
        )

    weaknesses = [f"{f.title}: {f.detail}" for f in analytics.risk_flags]
    weaknesses.extend(
        f"{t.metric} shows a declining trend ({t.percent_change:+.1f}%)."
        for t in declining[:3]
    )
    if not weaknesses:
        weaknesses.append("No critical negative trend detected in current data window; maintain consistent logging.")

    avg_cal = analytics.summary_stats.get("avg_calories_kcal")
    avg_prot = analytics.summary_stats.get("avg_protein_g")
    nut_summary = (
        f"Estimated BMR is {nut.estimated_bmr_kcal} kcal/day and estimated TDEE is {nut.estimated_tdee_kcal} kcal/day "
        f"(BMI {athlete.bmi}, {analytics.progress_summary.bmi_category}). "
    )
    if avg_cal is not None:
        nut_summary += (
            f"Logged intake averages {avg_cal:.0f} kcal/day and {avg_prot:.0f}g protein/day "
            f"against a training-day target of {nut.training_day_calories_kcal} kcal and "
            f"{nut.training_day_macros_g['protein_g']}g protein."
        )
    else:
        nut_summary += "No daily nutrition logs recorded yet; targets are calculated solely from anthropometric baseline."

    cat_focus = (
        [
            "Daily 30-45 min tactical calculation without moving pieces (candidate moves & prophylaxis).",
            "Dedicated endgame conversion drills (rook & minor-piece structures) 2x/week.",
            "Long-game concentration blocks (90-120 min) paired with 50/10 screen breaks and Zone-2 walks.",
        ]
        if athlete.category == "chess"
        else [
            f"Progressive strength & joint-stability sessions tailored for {athlete.sport_discipline}.",
            "Structured Zone-2 aerobic base paired with controlled high-intensity intervals.",
            "Dedicated mobility, flexibility, and neuromuscular recovery blocks to sustain load.",
        ]
    )

    goals = [
        GoalItem(
            horizon="short_term",
            metric="Sleep & Recovery Consistency",
            target=f">= {athlete.target_sleep_hours:.1f}h/night on at least 6 of 7 days",
            timeframe="2-4 weeks",
            action_driver="Fixed sleep/wake schedule and 60-min pre-sleep screen wind-down",
        ),
        GoalItem(
            horizon="short_term",
            metric="Nutrition & Hydration Adherence",
            target=f"Hit {nut.training_day_macros_g['protein_g']}g protein & {nut.hydration_liters_training_day}L water on training days",
            timeframe="4 weeks",
            action_driver="Scheduled meal windows and post-session recovery fueling",
        ),
        GoalItem(
            horizon="long_term",
            metric=athlete.target_metric_name,
            target=str(athlete.target_metric_value or athlete.performance_goals),
            timeframe="12-16 weeks",
            action_driver="Periodized training blocks reviewed weekly with coach",
        ),
    ]

    roadmap = [
        RoadmapPhase(
            phase="Phase 1: Stabilization & Baseline Consistency",
            duration_weeks=2,
            primary_focus="Resolve active sleep, hydration, and recovery flags while locking in daily tracking.",
            key_milestones=[
                "Complete >= 90% of daily logs",
                "Eliminate consecutive <7h sleep nights",
            ],
        ),
        RoadmapPhase(
            phase="Phase 2: Targeted Progressive Overload",
            duration_weeks=6,
            primary_focus=(
                "Increase calculation depth and endgame stamina"
                if athlete.category == "chess"
                else "Build aerobic ceiling, strength index, and sport-specific speed"
            ),
            key_milestones=[
                "Complete mid-cycle periodic assessment",
                "Demonstrate positive trend in primary sport KPI",
            ],
        ),
        RoadmapPhase(
            phase="Phase 3: Peak Readiness & Taper",
            duration_weeks=4,
            primary_focus="Sharpen competition readiness while moderating fatigue before target event.",
            key_milestones=[
                "Achieve target readiness score >= 8/10",
                "Evaluate progress against baseline and set next macrocycle",
            ],
        ),
    ]

    meal_suggestions_flat = [
        f"{k.replace('_', ' ').title()}: {' | '.join(v)}"
        for k, v in nut.meal_suggestions.items()
    ]

    return StructuredAIReportPayload(
        performance_overview=(
            f"{athlete.name} ({athlete.category.title()} - {athlete.sport_discipline}, {athlete.experience_level}) "
            f"has {analytics.total_logs} historical log(s) ({analytics.date_range_start or 'N/A'} to "
            f"{analytics.date_range_end or 'N/A'}). Adherence score is {analytics.progress_summary.adherence_score_pct:.1f}% "
            f"with {len(analytics.risk_flags)} active risk flag(s)."
        ),
        strengths=strengths,
        weaknesses=weaknesses,
        nutrition_analysis_and_calorie_requirements=nut_summary,
        recommended_calories_and_macros=MacroTargets(
            training_day_calories_kcal=nut.training_day_calories_kcal,
            rest_day_calories_kcal=nut.rest_day_calories_kcal,
            protein_g=nut.training_day_macros_g["protein_g"],
            carbohydrates_g=nut.training_day_macros_g["carbs_g"],
            fats_g=nut.training_day_macros_g["fats_g"],
            hydration_liters=nut.hydration_liters_training_day,
            rationale=(
                f"Derived from Mifflin-St Jeor BMR ({nut.estimated_bmr_kcal} kcal) and activity-adjusted TDEE "
                f"({nut.estimated_tdee_kcal} kcal) for {athlete.category} demands."
            ),
        ),
        protein_carbs_fat_recommendations={
            "protein": f"{nut.training_day_macros_g['protein_g']}g/day on training days ({nut.rest_day_macros_g['protein_g']}g rest days) for tissue/neurotransmitter repair.",
            "carbohydrates": f"{nut.training_day_macros_g['carbs_g']}g/day on training days ({nut.rest_day_macros_g['carbs_g']}g rest days) to fuel sustained cognitive/muscular output.",
            "fats": f"{nut.training_day_macros_g['fats_g']}g/day on training days ({nut.rest_day_macros_g['fats_g']}g rest days) emphasizing omega-3 and monounsaturated sources.",
        },
        personalized_meal_and_dietary_suggestions=meal_suggestions_flat,
        weekly_training_schedule=[
            DailySessionSlot(
                day=d.day_of_week,
                focus=d.session_title,
                duration_min=d.duration_min,
                intensity=d.intensity_rpe,
                objectives=d.objectives,
                recovery_notes=d.recovery_period_notes,
            )
            for d in routine
        ],
        category_specific_training_focus=cat_focus,
        sleep_recovery_and_rest_recommendations=[
            f"Target {athlete.target_sleep_hours:.1f}h sleep nightly with consistent +/- 30 min wake time.",
            "Maintain at least 1-2 structured rest/active-recovery days weekly (2 if overload flag is active).",
            (
                "Enforce 50/10 screen breaks and zero tactical screens 60 min prior to sleep."
                if athlete.category == "chess"
                else "Include 15 min post-session mobility and monitor resting HR / HRV daily."
            ),
        ],
        performance_gaps_and_opportunities=[
            c.interpretation for c in analytics.correlations[:3]
        ] or [
            "Log at least 7-14 days of complete lifestyle and performance metrics to uncover statistical correlations."
        ],
        measurable_goals=goals,
        improvement_roadmap=roadmap,
        assumptions_and_data_gaps=insufficiency_flags,
        medical_disclaimer=SAFETY_MEDICAL_NOTICE,
    )


def generate_cerebras_report(
    athlete: AthleteProfile,
    analytics: AnalyticsResponse,
    recent_logs: list[DailyLog],
    assessments: list[AssessmentRecord],
    focus_question: str = "",
) -> tuple[StructuredAIReportPayload, str, str, list[str]]:
    """Generate a structured 12-section report via Cerebras API, with safe fallback on failure."""
    settings = get_settings()
    insufficiency_flags = list(analytics.missing_data_notes)
    if analytics.data_sufficiency != "sufficient":
        insufficiency_flags.append(
            f"Data sufficiency status is '{analytics.data_sufficiency}' ({analytics.total_logs} logs). "
            "Recommendations state assumptions explicitly rather than fabricating missing measurements."
        )

    api_key = (settings.CEREBRAS_API_KEY or "").strip()
    if not api_key or api_key == "your-cerebras-api-key-here":
        insufficiency_flags.append(
            "Cerebras API key is not configured in .env; generated deterministic statistical fallback report."
        )
        fallback = _build_statistical_fallback_report(athlete, analytics, insufficiency_flags)
        return fallback, "statistical_fallback", "deterministic-analytics-v1", insufficiency_flags

    context_packet = _build_athlete_context_packet(
        athlete, analytics, recent_logs, assessments, focus_question
    )

    schema_example = StructuredAIReportPayload.model_json_schema()
    system_prompt = (
        "You are an elite sports & cognitive performance scientist and registered performance analyst. "
        "Analyze ONLY the structured JSON athlete data provided. NEVER invent unrecorded measurements, "
        "test scores, or lab values. If data is sparse or missing, explicitly note the gap in "
        "'assumptions_and_data_gaps' and state conservative assumptions. "
        "Never prescribe unsafe calorie restriction (<1400 kcal or <1.15x BMR), supplements, or medical treatments. "
        "Always distinguish estimated nutritional needs from clinical medical prescriptions. "
        "Keep Chess (cognitive endurance, calculation depth, blunder rate, screen breaks) and Physical Sports "
        "(strength, VO2 max, HRV, conditioning, physical recovery) strictly appropriate to the athlete's category. "
        "Return ONLY valid JSON conforming strictly to the provided JSON schema."
    )

    user_prompt = (
        "Generate a complete 12-section personalized athlete performance report in strict JSON format.\n\n"
        f"JSON Schema:\n{json.dumps(schema_example)}\n\n"
        f"Athlete Data Packet:\n{json.dumps(context_packet, default=str)}"
    )

    endpoint = settings.CEREBRAS_BASE_URL.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.CEREBRAS_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 3500,
        "response_format": {"type": "json_object"},
    }

    try:
        with httpx.Client(timeout=float(settings.CEREBRAS_TIMEOUT_SECONDS)) as client:
            resp = client.post(endpoint, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()

        raw_content = data["choices"][0]["message"]["content"]
        parsed_dict = _extract_json_object(raw_content)
        validated = StructuredAIReportPayload.model_validate(parsed_dict)

        # Ensure data gap notes and medical notice are always preserved
        merged_gaps = list(dict.fromkeys([*insufficiency_flags, *validated.assumptions_and_data_gaps]))
        validated.assumptions_and_data_gaps = merged_gaps
        if not validated.medical_disclaimer:
            validated.medical_disclaimer = SAFETY_MEDICAL_NOTICE

        return validated, "cerebras", settings.CEREBRAS_MODEL, merged_gaps

    except (httpx.HTTPError, httpx.TimeoutException, KeyError, IndexError, ValueError, ValidationError) as exc:
        logger.warning("Cerebras API call failed or returned invalid schema; using fallback: %s", exc)
        insufficiency_flags.append(
            f"Cerebras API unavailable or validation fallback triggered ({type(exc).__name__}); "
            "report built from verified statistical engine."
        )
        fallback = _build_statistical_fallback_report(athlete, analytics, insufficiency_flags)
        return fallback, "statistical_fallback", f"{settings.CEREBRAS_MODEL}-fallback", insufficiency_flags
