"""Database initialization and realistic multi-athlete sample data seeder."""

from datetime import date, timedelta
import math
import random

from sqlalchemy.orm import Session

from backend.app.core.security import hash_password
from backend.app.db.models import (
    AssessmentRecord,
    AthleteProfile,
    CoachObservation,
    DailyLog,
    User,
)


def compute_bmi(weight_kg: float, height_cm: float) -> float:
    """Compute Body Mass Index rounded to 2 decimal places."""
    height_m = height_cm / 100.0
    if height_m <= 0:
        return 0.0
    return round(weight_kg / (height_m * height_m), 2)


def seed_database(db: Session) -> dict[str, int]:
    """Populate realistic sample accounts, historical logs, assessments, and coach notes if empty."""
    existing_users = db.query(User).count()
    if existing_users > 0:
        return {"users": existing_users, "seeded": 0}

    rng = random.Random(42)
    today = date.today()

    # 1. Coach account
    coach = User(
        email="coach@apexathletics.com",
        full_name="Coach Elena Vance",
        hashed_password=hash_password("coach123"),
        role="coach",
    )
    db.add(coach)
    db.flush()

    # 2. Chess Athlete 1: Aarav Mehta (30 days, positive progression with sleep-performance correlation)
    aarav_user = User(
        email="aarav.chess@apexathletics.com",
        full_name="Aarav Mehta",
        hashed_password=hash_password("athlete123"),
        role="athlete",
    )
    db.add(aarav_user)
    db.flush()

    aarav_profile = AthleteProfile(
        user_id=aarav_user.id,
        coach_id=coach.id,
        name="Aarav Mehta",
        age=22,
        gender="male",
        height_cm=175.0,
        weight_kg=68.2,
        bmi=compute_bmi(68.2, 175.0),
        baseline_weight_kg=69.5,
        baseline_bmi=compute_bmi(69.5, 175.0),
        category="chess",
        sport_discipline="Classical & Rapid Chess",
        experience_level="advanced",
        performance_goals="Reach 2250 FIDE rating and sustain 5-hour classical endgame concentration without late-game blunders.",
        target_metric_name="FIDE Rating",
        baseline_metric_value=2140.0,
        target_metric_value=2250.0,
        dietary_preference="vegetarian",
        target_training_days_per_week=6,
        target_sleep_hours=8.0,
        target_water_liters=2.8,
    )
    db.add(aarav_profile)
    db.flush()

    chess_sessions = [
        "Tactical Calculation",
        "Endgame Theory",
        "Opening Prep",
        "Classical Game Analysis",
        "Concentration & Blindfold",
    ]

    for day_idx in range(30):
        d = today - timedelta(days=29 - day_idx)
        is_rest = d.weekday() == 6  # Sunday mental recovery
        # Introduce occasional short-sleep days mid-month to create real statistical signal
        sleep_h = round(
            7.9 + (0.3 if is_rest else 0.0) - (1.6 if day_idx in (8, 9, 18, 19) else 0.0) + rng.uniform(-0.35, 0.35),
            2,
        )
        sleep_q = max(3, min(10, int(round(sleep_h + rng.uniform(-0.8, 1.2)))))
        screen_break = 75 if is_rest else (15 if day_idx in (8, 9, 18, 19) else rng.randint(40, 65))
        duration = 0 if is_rest else rng.randint(150, 230)
        intensity = 1 if is_rest else rng.randint(6, 9)

        # Performance tracks progress + sleep + screen breaks
        progress_factor = day_idx / 29.0
        sleep_bonus = (sleep_h - 7.5) * 3.2
        puzzle_acc = round(min(96.0, max(64.0, 77.0 + progress_factor * 8.5 + sleep_bonus + rng.uniform(-2.0, 2.0))), 1)
        calc_depth = round(min(95.0, max(60.0, 74.0 + progress_factor * 9.0 + sleep_bonus + rng.uniform(-2.0, 2.0))), 1)
        rating = round(2140 + progress_factor * 54 + (sleep_h - 7.5) * 4 + rng.uniform(-4, 5), 0)
        blunders = round(max(0.1, 1.45 - progress_factor * 0.55 - (sleep_h - 7.2) * 0.28 + rng.uniform(-0.15, 0.15)), 2)

        weight = round(69.5 - progress_factor * 1.3 + rng.uniform(-0.2, 0.2), 1)
        calories = 2250 if is_rest else 2480 + rng.randint(-120, 140)
        protein = round(calories * 0.20 / 4.0, 1)
        carbs = round(calories * 0.50 / 4.0, 1)
        fats = round(calories * 0.30 / 9.0, 1)

        db.add(
            DailyLog(
                athlete_id=aarav_profile.id,
                log_date=d,
                weight_kg=weight,
                bmi=compute_bmi(weight, aarav_profile.height_cm),
                meal_timings="08:00, 12:45, 16:30, 20:00",
                meals_count=4,
                eating_habits_notes="Whole grains, paneer/lentils, walnuts, low refined sugar before calculation blocks.",
                calories_kcal=float(calories),
                protein_g=protein,
                carbs_g=carbs,
                fats_g=fats,
                water_liters=round(2.7 + rng.uniform(-0.3, 0.4), 2),
                sleep_hours=sleep_h,
                sleep_quality=sleep_q,
                is_rest_day=is_rest,
                recovery_score=max(3, min(10, int(round(sleep_h + (1.0 if is_rest else 0.0))))),
                energy_level=max(3, min(10, int(round(sleep_h + rng.uniform(-0.7, 0.8))))),
                fatigue_level=max(2, min(9, int(round(10.5 - sleep_h + (intensity * 0.15))))),
                stress_level=max(2, min(8, int(round(6.5 - sleep_h * 0.3 + rng.uniform(-1, 1))))),
                screen_break_minutes=screen_break,
                session_type="Mental Recovery & Walk" if is_rest else chess_sessions[day_idx % len(chess_sessions)],
                training_duration_min=duration,
                training_intensity=intensity,
                training_load=float(duration * intensity),
                session_completed=True,
                chess_rating_snapshot=rating,
                puzzles_solved=0 if is_rest else rng.randint(25, 48),
                puzzle_accuracy_pct=None if is_rest else puzzle_acc,
                calculation_depth_score=None if is_rest else calc_depth,
                focus_endurance_min=0 if is_rest else int(120 + progress_factor * 55 + (sleep_h - 7.0) * 15),
                games_played=0 if is_rest else (2 if day_idx % 3 == 0 else 1),
                win_rate_pct=None if is_rest else round(min(90.0, 56.0 + progress_factor * 14.0 + rng.uniform(-6, 6)), 1),
                blunder_rate=None if is_rest else blunders,
                notes="Sharp calculation after 8h sleep." if sleep_h >= 7.8 else "Noticed late-session calculation drift; less screen break.",
            )
        )

    db.add_all([
        AssessmentRecord(
            athlete_id=aarav_profile.id,
            assessment_date=today - timedelta(days=25),
            category="chess",
            assessment_name="Baseline Cognitive & Endgame Battery",
            overall_score=76.5,
            metrics_json={
                "tactical_vision": 79,
                "endgame_precision": 73,
                "calculation_depth": 75,
                "concentration_4h": 74,
            },
            notes="Solid opening recall; fatigue appears around hour 3.5.",
        ),
        AssessmentRecord(
            athlete_id=aarav_profile.id,
            assessment_date=today - timedelta(days=3),
            category="chess",
            assessment_name="Mid-Cycle Cognitive & Endgame Battery",
            overall_score=84.2,
            metrics_json={
                "tactical_vision": 86,
                "endgame_precision": 82,
                "calculation_depth": 85,
                "concentration_4h": 84,
            },
            notes="Clear improvement in rook endgame conversion and late-round accuracy.",
        ),
    ])

    # 3. Chess Athlete 2: Sofia Lindqvist (21 days, irregular sleep & hydration attention flags)
    sofia_user = User(
        email="sofia.chess@apexathletics.com",
        full_name="Sofia Lindqvist",
        hashed_password=hash_password("athlete123"),
        role="athlete",
    )
    db.add(sofia_user)
    db.flush()

    sofia_profile = AthleteProfile(
        user_id=sofia_user.id,
        coach_id=coach.id,
        name="Sofia Lindqvist",
        age=19,
        gender="female",
        height_cm=166.0,
        weight_kg=57.4,
        bmi=compute_bmi(57.4, 166.0),
        baseline_weight_kg=57.8,
        baseline_bmi=compute_bmi(57.8, 166.0),
        category="chess",
        sport_discipline="Rapid & Blitz Chess",
        experience_level="intermediate",
        performance_goals="Break 1950 FIDE Rapid rating and reduce time-trouble blunders.",
        target_metric_name="FIDE Rating",
        baseline_metric_value=1845.0,
        target_metric_value=1950.0,
        dietary_preference="pescatarian",
        target_training_days_per_week=5,
        target_sleep_hours=8.0,
        target_water_liters=2.5,
    )
    db.add(sofia_profile)
    db.flush()

    for day_idx in range(21):
        d = today - timedelta(days=20 - day_idx)
        is_rest = d.weekday() == 5
        # Last 7 days show sleep deficit and screen fatigue -> triggers Coach Attention flags
        recent_slump = day_idx >= 14
        sleep_h = round(5.9 + rng.uniform(-0.4, 0.5) if recent_slump else 7.4 + rng.uniform(-0.6, 0.6), 2)
        duration = 0 if is_rest else rng.randint(130, 210)
        intensity = 1 if is_rest else rng.randint(6, 9)
        db.add(
            DailyLog(
                athlete_id=sofia_profile.id,
                log_date=d,
                weight_kg=round(57.8 - day_idx * 0.02, 1),
                bmi=compute_bmi(57.8 - day_idx * 0.02, sofia_profile.height_cm),
                meal_timings="10:30, 15:30, 22:00" if recent_slump else "08:30, 13:00, 19:30",
                meals_count=3,
                eating_habits_notes="Late dinner after online blitz sessions." if recent_slump else "Balanced fish and salads.",
                calories_kcal=1680.0 if recent_slump else 2050.0,
                protein_g=72.0 if recent_slump else 95.0,
                carbs_g=195.0 if recent_slump else 255.0,
                fats_g=58.0,
                water_liters=1.45 if recent_slump else 2.2,
                sleep_hours=sleep_h,
                sleep_quality=5 if recent_slump else 7,
                is_rest_day=is_rest,
                recovery_score=4 if recent_slump else 7,
                energy_level=4 if recent_slump else 7,
                fatigue_level=8 if recent_slump else 4,
                stress_level=8 if recent_slump else 5,
                screen_break_minutes=10 if recent_slump else 35,
                session_type="Rest" if is_rest else "Blitz & Tactical Drills",
                training_duration_min=duration,
                training_intensity=intensity,
                training_load=float(duration * intensity),
                session_completed=not (recent_slump and day_idx % 3 == 0),
                chess_rating_snapshot=round(1845 + (15 if not recent_slump else -12) + rng.uniform(-5, 5), 0),
                puzzles_solved=0 if is_rest else rng.randint(20, 38),
                puzzle_accuracy_pct=None if is_rest else round(68.0 if recent_slump else 76.5 + rng.uniform(-2, 2), 1),
                calculation_depth_score=None if is_rest else round(65.0 if recent_slump else 74.0 + rng.uniform(-2, 2), 1),
                focus_endurance_min=0 if is_rest else (75 if recent_slump else 115),
                games_played=0 if is_rest else rng.randint(4, 10),
                win_rate_pct=None if is_rest else round(46.0 if recent_slump else 57.0 + rng.uniform(-4, 4), 1),
                blunder_rate=None if is_rest else round(2.15 if recent_slump else 1.25 + rng.uniform(-0.15, 0.15), 2),
                notes="Late night online tournament caused eye strain." if recent_slump else "Steady tactical sharpness.",
            )
        )

    # 4. Physical Athlete 1: Marcus Cole (30 days, Track 1500m/5K, strong aerobic build)
    marcus_user = User(
        email="marcus.track@apexathletics.com",
        full_name="Marcus Cole",
        hashed_password=hash_password("athlete123"),
        role="athlete",
    )
    db.add(marcus_user)
    db.flush()

    marcus_profile = AthleteProfile(
        user_id=marcus_user.id,
        coach_id=coach.id,
        name="Marcus Cole",
        age=24,
        gender="male",
        height_cm=182.0,
        weight_kg=74.8,
        bmi=compute_bmi(74.8, 182.0),
        baseline_weight_kg=76.2,
        baseline_bmi=compute_bmi(76.2, 182.0),
        category="physical",
        sport_discipline="Track & Field (1500m / 5K)",
        experience_level="advanced",
        performance_goals="Improve 5K race readiness, raise VO2 max to 68 ml/kg/min, and maintain posterior-chain strength.",
        target_metric_name="VO2 Max (ml/kg/min)",
        baseline_metric_value=62.5,
        target_metric_value=68.0,
        dietary_preference="high-protein",
        target_training_days_per_week=6,
        target_sleep_hours=8.2,
        target_water_liters=3.5,
    )
    db.add(marcus_profile)
    db.flush()

    phys_sessions = [
        "Threshold Intervals",
        "Strength & Power",
        "Aerobic Base Run",
        "Mobility & Core",
        "VO2 Max Track Repeats",
        "Long Endurance Run",
    ]

    for day_idx in range(30):
        d = today - timedelta(days=29 - day_idx)
        is_rest = d.weekday() == 6
        progress = day_idx / 29.0
        sleep_h = round(8.1 + (0.4 if is_rest else 0.0) + rng.uniform(-0.4, 0.35), 2)
        duration = 25 if is_rest else rng.randint(65, 110)
        intensity = 2 if is_rest else rng.randint(5, 9)
        session_t = "Active Recovery & Stretching" if is_rest else phys_sessions[day_idx % len(phys_sessions)]
        weight = round(76.2 - progress * 1.4 + rng.uniform(-0.2, 0.2), 1)

        calories = 2650 if is_rest else 3180 + rng.randint(-150, 180)
        protein = round(weight * 2.0, 1)
        fats = round(calories * 0.25 / 9.0, 1)
        carbs = round((calories - protein * 4.0 - fats * 9.0) / 4.0, 1)

        vo2 = round(62.5 + progress * 3.8 + (sleep_h - 7.8) * 0.4 + rng.uniform(-0.3, 0.3), 1)
        rhr = round(48.0 - progress * 2.5 - (sleep_h - 8.0) * 1.1 + rng.uniform(-0.8, 0.8), 1)
        hrv = round(74.0 + progress * 11.0 + (sleep_h - 7.8) * 5.0 + rng.uniform(-2.5, 2.5), 1)
        dist = 0.0 if is_rest else (4.0 if "Strength" in session_t or "Mobility" in session_t else round(10.0 + progress * 4.5 + rng.uniform(-1.5, 2.0), 1))

        db.add(
            DailyLog(
                athlete_id=marcus_profile.id,
                log_date=d,
                weight_kg=weight,
                bmi=compute_bmi(weight, marcus_profile.height_cm),
                meal_timings="07:00, 10:30, 13:30, 17:30, 20:30",
                meals_count=5,
                eating_habits_notes="Pre-track oats + banana, post-run whey/chicken + rice bowl.",
                calories_kcal=float(calories),
                protein_g=protein,
                carbs_g=carbs,
                fats_g=fats,
                water_liters=round(3.4 + (0.4 if not is_rest else 0.0) + rng.uniform(-0.25, 0.3), 2),
                sleep_hours=sleep_h,
                sleep_quality=max(5, min(10, int(round(sleep_h + rng.uniform(-0.5, 1.0))))),
                is_rest_day=is_rest,
                recovery_score=max(5, min(10, int(round(sleep_h + (0.8 if is_rest else 0.0))))),
                energy_level=max(5, min(10, int(round(sleep_h + rng.uniform(-0.6, 0.8))))),
                fatigue_level=max(2, min(8, int(round(intensity * 0.65 + rng.uniform(-0.5, 0.8))))),
                stress_level=max(2, min(6, int(round(3.5 + rng.uniform(-1.0, 1.0))))),
                screen_break_minutes=45,
                session_type=session_t,
                training_duration_min=duration,
                training_intensity=intensity,
                training_load=float(duration * intensity),
                session_completed=True,
                resting_hr_bpm=rhr,
                hrv_ms=hrv,
                vo2_max_est=vo2,
                endurance_distance_km=dist,
                sprint_speed_kmh=round(27.5 + progress * 1.4 + rng.uniform(-0.3, 0.3), 1),
                strength_index=round(78.0 + progress * 7.5 + rng.uniform(-1.0, 1.0), 1),
                mobility_score=round(74.0 + progress * 8.0 + rng.uniform(-1.0, 1.0), 1),
                notes="Strong split consistency and controlled heart rate recovery.",
            )
        )

    db.add_all([
        AssessmentRecord(
            athlete_id=marcus_profile.id,
            assessment_date=today - timedelta(days=26),
            category="physical",
            assessment_name="Baseline Aerobic & Strength Combine",
            overall_score=79.0,
            metrics_json={
                "vo2_max": 62.5,
                "squat_rel_bw": 1.65,
                "ankle_mobility_deg": 38,
                "lactate_threshold_kmh": 17.8,
            },
            notes="Strong aerobic floor; hip/ankle mobility can gain 10%.",
        ),
        AssessmentRecord(
            athlete_id=marcus_profile.id,
            assessment_date=today - timedelta(days=2),
            category="physical",
            assessment_name="Mid-Cycle Aerobic & Strength Combine",
            overall_score=86.4,
            metrics_json={
                "vo2_max": 66.1,
                "squat_rel_bw": 1.78,
                "ankle_mobility_deg": 42,
                "lactate_threshold_kmh": 18.6,
            },
            notes="Noticeable improvement in threshold pace and HRV readiness.",
        ),
    ])

    # 5. Physical Athlete 2: Priya Nair (21 days, Tennis, recent training overload & low recovery)
    priya_user = User(
        email="priya.tennis@apexathletics.com",
        full_name="Priya Nair",
        hashed_password=hash_password("athlete123"),
        role="athlete",
    )
    db.add(priya_user)
    db.flush()

    priya_profile = AthleteProfile(
        user_id=priya_user.id,
        coach_id=coach.id,
        name="Priya Nair",
        age=21,
        gender="female",
        height_cm=170.0,
        weight_kg=62.0,
        bmi=compute_bmi(62.0, 170.0),
        baseline_weight_kg=62.5,
        baseline_bmi=compute_bmi(62.5, 170.0),
        category="physical",
        sport_discipline="Competitive Tennis",
        experience_level="intermediate",
        performance_goals="Increase first-step court speed, shoulder stability, and 3-set match stamina.",
        target_metric_name="Strength & Conditioning Index",
        baseline_metric_value=71.0,
        target_metric_value=85.0,
        dietary_preference="balanced",
        target_training_days_per_week=5,
        target_sleep_hours=8.0,
        target_water_liters=3.0,
    )
    db.add(priya_profile)
    db.flush()

    for day_idx in range(21):
        d = today - timedelta(days=20 - day_idx)
        # No rest days in last 8 days -> triggers overload / insufficient recovery flag!
        overload = day_idx >= 13
        is_rest = (d.weekday() == 6) and not overload
        duration = 0 if is_rest else (rng.randint(135, 175) if overload else rng.randint(75, 105))
        intensity = 1 if is_rest else (rng.randint(8, 10) if overload else rng.randint(5, 7))
        sleep_h = round(6.2 if overload else 7.7 + rng.uniform(-0.3, 0.3), 2)

        db.add(
            DailyLog(
                athlete_id=priya_profile.id,
                log_date=d,
                weight_kg=round(62.5 - day_idx * 0.03, 1),
                bmi=compute_bmi(62.5 - day_idx * 0.03, priya_profile.height_cm),
                meal_timings="08:00, 13:30, 20:00",
                meals_count=3,
                eating_habits_notes="Skipped post-match carb recovery on double-session days." if overload else "Balanced meals.",
                calories_kcal=2050.0 if overload else 2450.0,
                protein_g=92.0 if overload else 118.0,
                carbs_g=220.0 if overload else 310.0,
                fats_g=72.0,
                water_liters=2.1 if overload else 2.9,
                sleep_hours=sleep_h,
                sleep_quality=5 if overload else 8,
                is_rest_day=is_rest,
                recovery_score=3 if overload else 8,
                energy_level=4 if overload else 8,
                fatigue_level=9 if overload else 4,
                stress_level=7 if overload else 4,
                screen_break_minutes=30,
                session_type="Rest" if is_rest else ("Double Court + Conditioning" if overload else "Court Footwork & Strength"),
                training_duration_min=duration,
                training_intensity=intensity,
                training_load=float(duration * intensity),
                session_completed=True,
                resting_hr_bpm=63.0 if overload else 55.0,
                hrv_ms=44.0 if overload else 68.0,
                vo2_max_est=51.5 if overload else 53.2,
                endurance_distance_km=8.5 if overload else 5.5,
                sprint_speed_kmh=24.8 if overload else 25.9,
                strength_index=round(71.0 + (0.2 * day_idx if not overload else -1.5), 1),
                mobility_score=round(72.0 - (4.0 if overload else 0.0), 1),
                notes="Heavy legs and elevated morning pulse during tournament prep." if overload else "Crisp lateral movement.",
            )
        )

    # Initial coach observations
    db.add_all([
        CoachObservation(
            athlete_id=aarav_profile.id,
            coach_id=coach.id,
            observation_date=today - timedelta(days=2),
            focus_area="Sleep & Endgame Calculation",
            adherence_rating=9,
            observation_text="Excellent adherence to the 6-day cognitive block. Noticeable drop in blunder rate whenever sleep exceeds 7.8 hours.",
            action_items="Protect 45-minute screen-free wind-down before sleep; maintain Sunday walk.",
        ),
        CoachObservation(
            athlete_id=marcus_profile.id,
            coach_id=coach.id,
            observation_date=today - timedelta(days=1),
            focus_area="Aerobic Threshold Progression",
            adherence_rating=9,
            observation_text="HRV and resting HR trends show positive adaptation to threshold volume without signs of overreaching.",
            action_items="Keep carbohydrate intake high on VO2 track days.",
        ),
        CoachObservation(
            athlete_id=priya_profile.id,
            coach_id=coach.id,
            observation_date=today,
            focus_area="Training Load Management",
            adherence_rating=6,
            observation_text="Elevated fatigue and rising resting HR over the past 7 days due to skipped rest day and under-fueling.",
            action_items="Insert immediate 48-hour deload and raise post-session carbs + hydration.",
        ),
    ])

    db.commit()
    return {"users": 5, "seeded": 1}
