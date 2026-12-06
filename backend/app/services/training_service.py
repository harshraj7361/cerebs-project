"""Personalized daily & weekly training routine generator for Chess and Physical athletes."""

from backend.app.db.models import AthleteProfile
from backend.app.schemas.analytics import AnalyticsResponse
from backend.app.schemas.training import TrainingRoutineDay
from backend.app.services.nutrition_service import build_nutrition_plan, build_recovery_protocol


def generate_weekly_routine(
    athlete: AthleteProfile,
    analytics: AnalyticsResponse,
    goal_emphasis: str = "",
) -> list[TrainingRoutineDay]:
    """Generate a 7-day category-specific routine with duration, intensity, objectives, and recovery."""
    flag_codes = {f.code for f in analytics.risk_flags}
    has_overload = "training_overload" in flag_codes or "insufficient_recovery" in flag_codes
    intensity_cap = "RPE 5-6 (Deload)" if has_overload else "RPE 7-8 (Target)"

    if athlete.category == "chess":
        routine = [
            TrainingRoutineDay(
                day_of_week="Monday",
                is_rest_day=False,
                session_title="Deep Calculation & Pattern Recognition",
                category_focus="Cognitive & Tactical",
                duration_min=150 if not has_overload else 110,
                intensity_rpe=intensity_cap,
                objectives=[
                    "Sharpen candidate-move tree visualization without moving pieces",
                    "Eliminate one-move tactical oversights",
                ],
                drills_or_exercises=[
                    "30 min themed tactical puzzles (pins, deflection, intermediate moves)",
                    "60 min Stoyko-style deep calculation on 4 complex middlegame positions",
                    "30 min Zone-2 brisk walk without screens",
                ],
                recovery_period_notes="10 min eye/posture break after every 50 min block; 60 min screen-free before bed.",
            ),
            TrainingRoutineDay(
                day_of_week="Tuesday",
                is_rest_day=False,
                session_title="Opening Repertoire & Pawn Structures",
                category_focus="Opening & Strategic Planning",
                duration_min=140 if not has_overload else 100,
                intensity_rpe="RPE 6-7",
                objectives=[
                    "Consolidate critical middlegame plans emerging from main openings",
                    "Build spaced-repetition recall for sharp lines",
                ],
                drills_or_exercises=[
                    "45 min spaced-repetition opening review on physical board + database",
                    "50 min model master game study (typical pawn breaks & piece maneuvers)",
                    "25 min core & thoracic posture mobility",
                ],
                recovery_period_notes="Hydrate 500 ml between blocks; avoid blitz tilt late at night.",
            ),
            TrainingRoutineDay(
                day_of_week="Wednesday",
                is_rest_day=False,
                session_title="Endgame Technique & Precision",
                category_focus="Endgame Practice",
                duration_min=150 if not has_overload else 110,
                intensity_rpe=intensity_cap,
                objectives=[
                    "Improve technical conversion in rook and minor-piece endgames",
                    "Maintain accuracy under low-time pressure",
                ],
                drills_or_exercises=[
                    "50 min theoretical rook & pawn endgame drills against engine/sparring partner",
                    "45 min practical endgame conversion sparring (15+10)",
                    "20 min mindfulness / box-breathing concentration reset",
                ],
                recovery_period_notes="Mandatory 15 min outdoor daylight break mid-session.",
            ),
            TrainingRoutineDay(
                day_of_week="Thursday",
                is_rest_day=False,
                session_title="Mental Endurance & Classical Simulation",
                category_focus="Concentration & Stamina",
                duration_min=180 if not has_overload else 120,
                intensity_rpe="RPE 7-8" if not has_overload else "RPE 5-6",
                objectives=[
                    "Sustain focus through move 40+ without calculation drop-off",
                    "Practice blunder-check checklist before every critical move",
                ],
                drills_or_exercises=[
                    "90-120 min classical training game (60+30) on physical board",
                    "45 min immediate game annotation without engine first, then engine audit",
                ],
                recovery_period_notes="Post-game protein/complex-carb meal; no screens 90 min before sleep.",
            ),
            TrainingRoutineDay(
                day_of_week="Friday",
                is_rest_day=False,
                session_title="Middlegame Strategy & Weak-Point Audit",
                category_focus="Analytical Review",
                duration_min=130 if not has_overload else 95,
                intensity_rpe="RPE 6",
                objectives=[
                    "Audit recent blunders and recurring positional misunderstandings",
                    "Strengthen prophylaxis and opponent-resource checks",
                ],
                drills_or_exercises=[
                    "45 min blunder-journal classification from Thursday's game",
                    "45 min positional decision exercises (weak squares, piece exchanges)",
                    "35 min aerobic conditioning (jog, cycle, or swim)",
                ],
                recovery_period_notes="Keep cognitive intensity moderate; focus on sleep consistency.",
            ),
            TrainingRoutineDay(
                day_of_week="Saturday",
                is_rest_day=has_overload,
                session_title="Mental Recovery" if has_overload else "Competitive Sparring & Time Management",
                category_focus="Recovery" if has_overload else "Match Readiness",
                duration_min=30 if has_overload else 150,
                intensity_rpe="RPE 2 (Rest)" if has_overload else "RPE 7-8",
                objectives=(
                    ["Clear cognitive fatigue and restore sleep debt"]
                    if has_overload
                    else ["Apply repertoire under tournament clock discipline"]
                ),
                drills_or_exercises=(
                    ["Light outdoor walk, stretching, zero tactical puzzles"]
                    if has_overload
                    else ["2x Rapid sparring games (25+10)", "40 min post-game critical moment review"]
                ),
                recovery_period_notes="Prioritize hydration and early bedtime.",
            ),
            TrainingRoutineDay(
                day_of_week="Sunday",
                is_rest_day=True,
                session_title="Complete Cognitive Rest & Screen Detox",
                category_focus="Mental Recovery",
                duration_min=30,
                intensity_rpe="RPE 1-2 (Rest)",
                objectives=[
                    "Restore neurotransmitter readiness and eye comfort",
                    "Prepare physically and mentally for the upcoming training week",
                ],
                drills_or_exercises=[
                    "30-40 min relaxed nature walk or light mobility",
                    "Optional casual reading away from chess engines",
                ],
                recovery_period_notes="Full day away from competitive rated play and tactical grinders.",
            ),
        ]
    else:
        discipline = athlete.sport_discipline
        routine = [
            TrainingRoutineDay(
                day_of_week="Monday",
                is_rest_day=False,
                session_title=f"Foundational Strength & Power ({discipline})",
                category_focus="Strength & Conditioning",
                duration_min=75 if not has_overload else 50,
                intensity_rpe=intensity_cap,
                objectives=[
                    "Build lower- and upper-body force production with crisp form",
                    "Reinforce joint stability and injury resilience",
                ],
                drills_or_exercises=[
                    "15 min dynamic warm-up & hip/shoulder activation",
                    "40 min compound strength (squat/hinge, push/pull, single-leg stability)",
                    "15 min anti-rotation core & eccentric tendon prep",
                ],
                recovery_period_notes="Consume 25-35g protein + carbs within 45 min post-session; 8h+ sleep target.",
            ),
            TrainingRoutineDay(
                day_of_week="Tuesday",
                is_rest_day=False,
                session_title=f"Cardiovascular Intervals & Sport Speed ({discipline})",
                category_focus="Cardio & Conditioning",
                duration_min=70 if not has_overload else 45,
                intensity_rpe="RPE 8" if not has_overload else "RPE 5-6",
                objectives=[
                    "Raise lactate threshold and repeat-effort recovery rate",
                    "Sharpen sport-specific movement mechanics under controlled fatigue",
                ],
                drills_or_exercises=[
                    "15 min progressive aerobic warm-up + drills",
                    "35 min structured intervals (e.g., 5x4 min @ threshold or sport-specific court/track repeats)",
                    "15 min cooldown jog + calf/hamstring mobility",
                ],
                recovery_period_notes="Replenish electrolytes and 500-750 ml fluid immediately post-session.",
            ),
            TrainingRoutineDay(
                day_of_week="Wednesday",
                is_rest_day=False,
                session_title="Mobility, Flexibility & Aerobic Flush",
                category_focus="Mobility & Active Recovery",
                duration_min=55,
                intensity_rpe="RPE 4-5",
                objectives=[
                    "Improve joint range of motion and tissue quality",
                    "Promote parasympathetic recovery between high-output days",
                ],
                drills_or_exercises=[
                    "25 min Zone-1/2 low-impact aerobic session (cycle, swim, or easy jog)",
                    "30 min thoracic, hip-flexor, ankle, and shoulder mobility flow",
                ],
                recovery_period_notes="Keep heart rate below 65% max; monitor morning resting HR/HRV.",
            ),
            TrainingRoutineDay(
                day_of_week="Thursday",
                is_rest_day=False,
                session_title=f"Sport-Specific Technical & Agility Session ({discipline})",
                category_focus="Sport-Specific Performance",
                duration_min=85 if not has_overload else 55,
                intensity_rpe=intensity_cap,
                objectives=[
                    "Transfer strength gains into sport-specific agility and skill execution",
                    "Maintain high technical precision during decision-making drills",
                ],
                drills_or_exercises=[
                    "15 min neuromuscular plyometrics & acceleration mechanics",
                    "50 min sport-specific skill, pace, or tactical match-play drills",
                    "15 min cooldown & breathing reset",
                ],
                recovery_period_notes="Prioritize pre-session carbohydrates and 8h overnight sleep.",
            ),
            TrainingRoutineDay(
                day_of_week="Friday",
                is_rest_day=False,
                session_title="Posterior Chain Strength & Conditioning",
                category_focus="Strength & Endurance",
                duration_min=70 if not has_overload else 45,
                intensity_rpe="RPE 7" if not has_overload else "RPE 5",
                objectives=[
                    "Develop muscular endurance and unilateral balance",
                    "Maintain trunk stiffness under fatigue",
                ],
                drills_or_exercises=[
                    "12 min mobility prep",
                    "40 min unilateral strength + posterior chain circuit (RDL, split squats, rows, sled/carries)",
                    "15 min Zone-2 aerobic finisher + stretching",
                ],
                recovery_period_notes="48h window before next maximal lower-body strength load.",
            ),
            TrainingRoutineDay(
                day_of_week="Saturday",
                is_rest_day=has_overload,
                session_title="Deload Recovery" if has_overload else f"Long Endurance / Match Simulation ({discipline})",
                category_focus="Recovery" if has_overload else "Endurance & Stamina",
                duration_min=30 if has_overload else 95,
                intensity_rpe="RPE 2 (Rest)" if has_overload else "RPE 6-7",
                objectives=(
                    ["Dissipate accumulated acute fatigue and restore HRV"]
                    if has_overload
                    else ["Expand aerobic base and late-game stamina"]
                ),
                drills_or_exercises=(
                    ["20 min easy walk + gentle stretching"]
                    if has_overload
                    else ["75 min steady aerobic / competitive simulation", "20 min stretching & foam rolling"]
                ),
                recovery_period_notes="Extra hydration and carbohydrate replenishment post-long session.",
            ),
            TrainingRoutineDay(
                day_of_week="Sunday",
                is_rest_day=True,
                session_title="Full Physical Rest & Tissue Recovery",
                category_focus="Rest Day",
                duration_min=20,
                intensity_rpe="RPE 1 (Rest)",
                objectives=[
                    "Maximize tissue repair, glycogen restoration, and nervous system recovery",
                ],
                drills_or_exercises=[
                    "Optional 20 min relaxed walk and light stretching only",
                ],
                recovery_period_notes="Follow rest-day nutrition targets and aim for early sleep.",
            ),
        ]

    if goal_emphasis.strip():
        routine[0].objectives.append(f"Goal emphasis: {goal_emphasis.strip()}")
    return routine


def build_complete_plan_payload(
    athlete: AthleteProfile,
    analytics: AnalyticsResponse,
    title: str = "",
    goal_emphasis: str = "",
) -> dict:
    """Assemble weekly schedule, nutrition plan, and recovery protocol into a persistable payload."""
    avg_train_min = analytics.summary_stats.get("avg_training_duration_min")
    avg_intensity = analytics.summary_stats.get("avg_training_intensity")
    flag_codes = {f.code for f in analytics.risk_flags}

    schedule = generate_weekly_routine(athlete, analytics, goal_emphasis=goal_emphasis)
    nutrition = build_nutrition_plan(athlete, avg_train_min, avg_intensity)
    recovery = build_recovery_protocol(
        athlete,
        has_overload_flag=("training_overload" in flag_codes or "insufficient_recovery" in flag_codes),
        has_sleep_flag=("irregular_sleep" in flag_codes),
    )

    plan_title = title.strip() or (
        f"{athlete.name} - Personalized {'Cognitive Chess' if athlete.category == 'chess' else 'Physical Performance'} Plan"
    )
    return {
        "title": plan_title,
        "weekly_schedule_json": [day.model_dump() for day in schedule],
        "nutrition_plan_json": nutrition.model_dump(),
        "recovery_protocol_json": recovery.model_dump(),
    }
