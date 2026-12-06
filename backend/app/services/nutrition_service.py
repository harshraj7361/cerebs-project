"""Personalized nutrition, hydration, and recovery calculation service."""

from backend.app.db.models import AthleteProfile
from backend.app.schemas.training import NutritionPlanDetail, RecoveryProtocol

SAFETY_MEDICAL_NOTICE = (
    "These calorie, macronutrient, and hydration figures are evidence-informed athletic estimates "
    "based on Mifflin-St Jeor energy expenditure equations and activity multipliers. They are NOT "
    "a medically prescribed diet, clinical nutrition therapy, or supplement/medication prescription. "
    "Consult a qualified sports dietitian or physician before making major dietary changes or if you "
    "have any medical conditions."
)


def calculate_bmr(weight_kg: float, height_cm: float, age: int, gender: str) -> float:
    """Estimate Basal Metabolic Rate (kcal/day) using Mifflin-St Jeor equation."""
    base = 10.0 * weight_kg + 6.25 * height_cm - 5.0 * age
    if gender == "male":
        return base + 5.0
    if gender == "female":
        return base - 161.0
    return base - 78.0


def estimate_energy_and_macros(
    athlete: AthleteProfile,
    avg_training_min: float | None = None,
    avg_intensity: float | None = None,
) -> dict[str, int | float]:
    """Compute safe, category-aware TDEE and training/rest day macro targets."""
    bmr = calculate_bmr(athlete.weight_kg, athlete.height_cm, athlete.age, athlete.gender)

    # Category-aware activity multiplier
    if athlete.category == "chess":
        # Cognitive sport: moderate NEAT + light-to-moderate physical conditioning
        multiplier = 1.42
        if avg_training_min and avg_training_min > 180:
            multiplier = 1.48
    else:
        exp_map = {
            "beginner": 1.55,
            "intermediate": 1.65,
            "advanced": 1.78,
            "elite": 1.90,
        }
        multiplier = exp_map.get(athlete.experience_level, 1.65)
        if avg_training_min is not None and avg_intensity is not None:
            if avg_training_min >= 90 and avg_intensity >= 7:
                multiplier = max(multiplier, 1.82)
            elif avg_training_min < 45:
                multiplier = min(multiplier, 1.58)

    tdee = round(bmr * multiplier)
    # Safe floor: never recommend unsafe calorie restriction below 1.15 * BMR or 1400 kcal
    safe_floor = max(1400, round(bmr * 1.15))

    if athlete.category == "chess":
        training_kcal = max(safe_floor, round(tdee * 1.04))
        rest_kcal = max(safe_floor, round(tdee * 0.94))
        protein_per_kg = 1.35
        fat_ratio_train = 0.28
        fat_ratio_rest = 0.32
    else:
        training_kcal = max(safe_floor, round(tdee * 1.08))
        rest_kcal = max(safe_floor, round(tdee * 0.92))
        protein_per_kg = 1.85 if athlete.experience_level in ("advanced", "elite") else 1.65
        fat_ratio_train = 0.24
        fat_ratio_rest = 0.28

    def _macros(kcal: int, fat_ratio: float, prot_mult: float) -> dict[str, int]:
        protein_g = round(athlete.weight_kg * prot_mult)
        fats_g = round((kcal * fat_ratio) / 9.0)
        remaining_kcal = max(kcal - protein_g * 4 - fats_g * 9, int(kcal * 0.30))
        carbs_g = round(remaining_kcal / 4.0)
        return {"protein_g": protein_g, "carbs_g": carbs_g, "fats_g": fats_g}

    train_macros = _macros(training_kcal, fat_ratio_train, protein_per_kg)
    rest_macros = _macros(rest_kcal, fat_ratio_rest, max(1.2, protein_per_kg - 0.1))

    water_base = max(athlete.target_water_liters, round(athlete.weight_kg * 0.035, 1))
    water_train = round(water_base + (0.6 if athlete.category == "physical" else 0.3), 1)

    return {
        "bmr_kcal": round(bmr),
        "tdee_kcal": tdee,
        "training_day_calories_kcal": training_kcal,
        "rest_day_calories_kcal": rest_kcal,
        "train_protein_g": train_macros["protein_g"],
        "train_carbs_g": train_macros["carbs_g"],
        "train_fats_g": train_macros["fats_g"],
        "rest_protein_g": rest_macros["protein_g"],
        "rest_carbs_g": rest_macros["carbs_g"],
        "rest_fats_g": rest_macros["fats_g"],
        "water_train_liters": water_train,
        "water_rest_liters": round(water_base, 1),
    }


def _meal_suggestions_for_preference(category: str, dietary_preference: str) -> dict[str, list[str]]:
    """Build practical whole-food meal suggestions tailored to category and diet preference."""
    pref = (dietary_preference or "balanced").lower()
    is_veg = any(k in pref for k in ("veg", "vegan"))
    is_pesc = "pesc" in pref

    if is_veg:
        protein_breakfast = "Greek yogurt / soy skyr with rolled oats, chia seeds, berries, and walnuts"
        protein_lunch = "Lentil-quinoa bowl with paneer or tofu, roasted vegetables, and olive oil"
        protein_dinner = "Chickpea & spinach curry with brown rice or buckwheat and mixed greens"
    elif is_pesc:
        protein_breakfast = "Steel-cut oats with berries, flaxseed, and scrambled eggs or cottage cheese"
        protein_lunch = "Grilled salmon or mackerel bowl with quinoa, avocado, and steamed greens"
        protein_dinner = "Baked cod or herb tofu with sweet potato and roasted broccoli"
    else:
        protein_breakfast = "Oatmeal with whey/Greek yogurt, banana, almonds, and eggs"
        protein_lunch = "Grilled chicken or turkey breast with brown rice, mixed vegetables, and olive oil"
        protein_dinner = "Lean beef, salmon, or tempeh with quinoa/potatoes and colorful salad"

    if category == "chess":
        return {
            "breakfast_cognitive_fuel": [
                protein_breakfast,
                "Low-glycemic steady-energy breakfast to prevent mid-morning glucose dips during calculation.",
            ],
            "midday_tournament_or_study_meal": [
                protein_lunch,
                "Moderate portion size to avoid post-prandial sluggishness before afternoon study or round 2.",
            ],
            "pre_session_snack": [
                "Handful of walnuts/almonds + blueberries or an apple with nut butter (60 min pre-session)",
                "Green tea or water with electrolytes; avoid sugary drinks or heavy fried snacks.",
            ],
            "evening_recovery_dinner": [
                protein_dinner,
                "Finish dinner at least 2.5 hours before sleep to protect deep sleep quality.",
            ],
        }

    return {
        "pre_training_fuel": [
            protein_breakfast,
            "90-120 min prior to hard conditioning: easily digestible carbs (banana, toast with honey, or oats).",
        ],
        "post_training_recovery": [
            protein_lunch,
            "Within 45-60 min after heavy sessions: 25-35g protein + 1.0g/kg carbohydrates for glycogen replenishment.",
        ],
        "training_day_dinner": [
            protein_dinner,
            "Add extra complex carbohydrates (rice, pasta, potatoes) on high-volume double-session days.",
        ],
        "rest_day_adjustments": [
            "Keep protein steady to support tissue repair while tapering starchy carbohydrates slightly.",
            "Prioritize micronutrient-dense salads, berries, fermented foods, and steady hydration.",
        ],
    }


def build_nutrition_plan(
    athlete: AthleteProfile,
    avg_training_min: float | None = None,
    avg_intensity: float | None = None,
) -> NutritionPlanDetail:
    """Construct complete NutritionPlanDetail for an athlete."""
    calc = estimate_energy_and_macros(athlete, avg_training_min, avg_intensity)
    meal_suggestions = _meal_suggestions_for_preference(
        athlete.category, athlete.dietary_preference
    )

    if athlete.category == "chess":
        timings = [
            {"window": "07:30 - 08:15", "purpose": "Breakfast (steady-release carbs + omega-3 fats + protein)"},
            {"window": "11:00 - 11:15", "purpose": "Hydration & light brain snack during study break"},
            {"window": "13:00 - 13:45", "purpose": "Balanced midday meal (moderate glycemic load)"},
            {"window": "16:30 - 17:00", "purpose": "Pre-afternoon calculation / physical walk snack"},
            {"window": "19:30 - 20:15", "purpose": "Recovery dinner (2.5h+ before bedtime)"},
        ]
    else:
        timings = [
            {"window": "07:00 - 07:45", "purpose": "Breakfast & baseline hydration (500 ml water)"},
            {"window": "60-90m Pre-Session", "purpose": "Targeted carbohydrate + light protein priming"},
            {"window": "Within 45m Post-Session", "purpose": "Recovery protein + glycogen replenishment"},
            {"window": "13:00 - 13:45", "purpose": "Balanced midday meal with electrolytes & greens"},
            {"window": "19:30 - 20:30", "purpose": "Evening repair dinner (lean protein + complex carbs)"},
        ]

    return NutritionPlanDetail(
        estimated_bmr_kcal=int(calc["bmr_kcal"]),
        estimated_tdee_kcal=int(calc["tdee_kcal"]),
        training_day_calories_kcal=int(calc["training_day_calories_kcal"]),
        rest_day_calories_kcal=int(calc["rest_day_calories_kcal"]),
        training_day_macros_g={
            "protein_g": int(calc["train_protein_g"]),
            "carbs_g": int(calc["train_carbs_g"]),
            "fats_g": int(calc["train_fats_g"]),
        },
        rest_day_macros_g={
            "protein_g": int(calc["rest_protein_g"]),
            "carbs_g": int(calc["rest_carbs_g"]),
            "fats_g": int(calc["rest_fats_g"]),
        },
        hydration_liters_training_day=float(calc["water_train_liters"]),
        hydration_liters_rest_day=float(calc["water_rest_liters"]),
        meal_timing_schedule=timings,
        meal_suggestions=meal_suggestions,
        safety_and_medical_notice=SAFETY_MEDICAL_NOTICE,
    )


def build_recovery_protocol(
    athlete: AthleteProfile,
    has_overload_flag: bool = False,
    has_sleep_flag: bool = False,
) -> RecoveryProtocol:
    """Build sleep, screen-break, and recovery schedule tailored to athlete category and flags."""
    rest_days = max(1, 7 - athlete.target_training_days_per_week)
    if has_overload_flag:
        rest_days = max(rest_days, 2)

    target_sleep = max(athlete.target_sleep_hours, 8.0 if has_sleep_flag else athlete.target_sleep_hours)

    if athlete.category == "chess":
        screen_protocol = (
            "Follow 50/10 cognitive blocks: 50 min focused board/screen analysis followed by 10 min "
            "eye rest (20-20-20 rule) and light movement. Stop all tactical screens 60 min before sleep."
        )
        modalities = [
            "30-40 min brisk outdoor walk or Zone-2 aerobic cardio 4x/week to boost cerebral blood flow",
            "10 min box breathing or mindfulness post-tournament/study block to lower cortisol",
            "Cervical/thoracic posture mobility (neck, shoulders, wrists) between long study sessions",
        ]
        triggers = [
            "Blunder rate rising > 1.5/game or puzzle accuracy dropping > 6% vs 14-day baseline",
            "Sleep < 7.0 hours on 2 consecutive nights or screen breaks < 25 min/day",
            "Perceived mental fatigue >= 7/10 before calculation sessions",
        ]
    else:
        screen_protocol = (
            "Limit bright screens 45-60 min prior to bedtime to protect melatonin onset and overnight HRV recovery."
        )
        modalities = [
            "15-20 min dynamic mobility & foam rolling after high-intensity conditioning days",
            "Zone-1 active recovery walk, light swim, or spin on designated rest/deload days",
            "Contrast showers or gentle parasympathetic breathing (4-7-8) post-evening training",
        ]
        triggers = [
            "Acute:Chronic Workload Ratio (ACWR) exceeding 1.40 or zero rest days in 7 consecutive days",
            "Resting heart rate elevated >= 5 bpm above baseline or HRV drop > 15%",
            "Perceived fatigue >= 8/10 paired with sleep < 7.0 hours",
        ]

    return RecoveryProtocol(
        target_sleep_hours=round(target_sleep, 1),
        consistent_sleep_window="22:30 - 06:30 (keep wake time within +/- 30 min daily)",
        weekly_rest_days=rest_days,
        screen_break_protocol=screen_protocol,
        active_recovery_modalities=modalities,
        overload_warning_triggers=triggers,
    )
