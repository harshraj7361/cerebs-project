"""Daily health, lifestyle, training, and periodic assessment data entry view."""

from datetime import date
from typing import Any

import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def render_entry_view(client: APIClient, athlete: dict[str, Any]) -> None:
    """Render forms to log daily lifestyle/training metrics and periodic assessments."""
    st.header(f"Data Entry — {athlete['name']} ({athlete['category'].title()})")
    st.caption("All entries are appended as historical records so trends and baselines remain preserved.")

    tab_daily, tab_assess = st.tabs(["Daily Lifestyle & Training Log", "Periodic Assessment Score"])

    with tab_daily:
        with st.form("daily_log_form"):
            c1, c2, c3, c4 = st.columns(4)
            log_date = c1.date_input("Date", value=date.today())
            weight_kg = c2.number_input(
                "Weight (kg)",
                min_value=28.0,
                max_value=250.0,
                value=float(athlete["weight_kg"]),
                step=0.1,
            )
            is_rest_day = c3.checkbox("Rest / Recovery Day", value=False)
            session_completed = c4.checkbox("Planned Session Completed", value=True)

            st.subheader("Nutrition & Eating Habits")
            n1, n2, n3, n4 = st.columns(4)
            calories_kcal = n1.number_input("Calories (kcal)", min_value=400.0, max_value=10000.0, value=2400.0, step=50.0)
            protein_g = n2.number_input("Protein (g)", min_value=0.0, max_value=500.0, value=120.0, step=5.0)
            carbs_g = n3.number_input("Carbs (g)", min_value=0.0, max_value=1200.0, value=280.0, step=5.0)
            fats_g = n4.number_input("Fats (g)", min_value=0.0, max_value=400.0, value=75.0, step=5.0)

            h1, h2, h3 = st.columns(3)
            water_liters = h1.number_input("Water Intake (L)", min_value=0.0, max_value=12.0, value=float(athlete["target_water_liters"]), step=0.1)
            meals_count = h2.number_input("Meals Count", min_value=1, max_value=10, value=4)
            meal_timings = h3.text_input("Meal Timings", value="08:00, 12:30, 16:30, 20:00")
            eating_habits_notes = st.text_input("Eating Habits Notes", placeholder="Whole foods, hydration timing, pre-session snack...")

            st.subheader("Sleep, Recovery & Perceived State")
            s1, s2, s3, s4 = st.columns(4)
            sleep_hours = s1.number_input("Sleep Duration (h)", min_value=0.0, max_value=24.0, value=float(athlete["target_sleep_hours"]), step=0.25)
            sleep_quality = s2.slider("Sleep Quality (1-10)", 1, 10, 8)
            recovery_score = s3.slider("Recovery / Readiness (1-10)", 1, 10, 8)
            screen_break_minutes = s4.number_input("Screen Breaks (min/day)", min_value=0, max_value=600, value=45)

            p1, p2, p3 = st.columns(3)
            energy_level = p1.slider("Energy Level (1-10)", 1, 10, 8)
            fatigue_level = p2.slider("Fatigue Level (1-10)", 1, 10, 4)
            stress_level = p3.slider("Perceived Stress (1-10)", 1, 10, 4)

            st.subheader("Training Session")
            t1, t2, t3 = st.columns(3)
            default_sess = (
                "Tactical Calculation"
                if athlete["category"] == "chess"
                else "Strength & Conditioning"
            )
            session_type = t1.text_input("Session Type", value="Rest / Recovery" if is_rest_day else default_sess)
            training_duration_min = t2.number_input("Duration (min)", min_value=0, max_value=600, value=0 if is_rest_day else 90)
            training_intensity = t3.slider("Intensity RPE (1-10)", 1, 10, 2 if is_rest_day else 7)

            chess_payload: dict[str, Any] = {}
            phys_payload: dict[str, Any] = {}

            if athlete["category"] == "chess":
                st.subheader("Chess Cognitive Performance Metrics")
                c_a, c_b, c_c, c_d = st.columns(4)
                rating_snap = c_a.number_input("Rating Snapshot", min_value=100.0, max_value=3500.0, value=2150.0, step=5.0)
                puzzles_solved = c_b.number_input("Puzzles Solved", min_value=0, max_value=1000, value=30)
                puzzle_acc = c_c.number_input("Puzzle Accuracy (%)", min_value=0.0, max_value=100.0, value=82.0, step=0.5)
                calc_depth = c_d.number_input("Calculation Depth (0-100)", min_value=0.0, max_value=100.0, value=80.0, step=1.0)

                c_e, c_f, c_g, c_h = st.columns(4)
                focus_min = c_e.number_input("Focus Endurance (min)", min_value=0, max_value=600, value=140)
                games_played = c_f.number_input("Games Played", min_value=0, max_value=100, value=2)
                win_rate = c_g.number_input("Win Rate (%)", min_value=0.0, max_value=100.0, value=60.0, step=1.0)
                blunder_rate = c_h.number_input("Blunders / Game", min_value=0.0, max_value=30.0, value=0.8, step=0.1)
                chess_payload = {
                    "chess_rating_snapshot": None if is_rest_day else float(rating_snap),
                    "puzzles_solved": 0 if is_rest_day else int(puzzles_solved),
                    "puzzle_accuracy_pct": None if is_rest_day else float(puzzle_acc),
                    "calculation_depth_score": None if is_rest_day else float(calc_depth),
                    "focus_endurance_min": 0 if is_rest_day else int(focus_min),
                    "games_played": 0 if is_rest_day else int(games_played),
                    "win_rate_pct": None if is_rest_day else float(win_rate),
                    "blunder_rate": None if is_rest_day else float(blunder_rate),
                }
            else:
                st.subheader("Physical Sport Performance Metrics")
                p_a, p_b, p_c, p_d = st.columns(4)
                rhr = p_a.number_input("Resting HR (bpm)", min_value=25.0, max_value=220.0, value=52.0, step=1.0)
                hrv = p_b.number_input("HRV (ms)", min_value=5.0, max_value=250.0, value=72.0, step=1.0)
                vo2 = p_c.number_input("Est. VO2 Max", min_value=15.0, max_value=100.0, value=58.0, step=0.5)
                dist = p_d.number_input("Endurance Distance (km)", min_value=0.0, max_value=250.0, value=0.0 if is_rest_day else 8.0, step=0.5)

                p_e, p_f, p_g = st.columns(3)
                speed = p_e.number_input("Sprint Speed (km/h)", min_value=0.0, max_value=50.0, value=26.5, step=0.2)
                strength_idx = p_f.number_input("Strength Index (0-100)", min_value=0.0, max_value=100.0, value=78.0, step=0.5)
                mobility_idx = p_g.number_input("Mobility Score (0-100)", min_value=0.0, max_value=100.0, value=76.0, step=0.5)
                phys_payload = {
                    "resting_hr_bpm": float(rhr),
                    "hrv_ms": float(hrv),
                    "vo2_max_est": float(vo2),
                    "endurance_distance_km": float(dist),
                    "sprint_speed_kmh": float(speed),
                    "strength_index": float(strength_idx),
                    "mobility_score": float(mobility_idx),
                }

            notes = st.text_area("Session / Wellness Notes", placeholder="How did you feel during and after today's block?")
            submit_daily = st.form_submit_button("Save Daily Log", type="primary", use_container_width=True)

        if submit_daily:
            payload = {
                "log_date": str(log_date),
                "weight_kg": float(weight_kg),
                "meal_timings": meal_timings.strip(),
                "meals_count": int(meals_count),
                "eating_habits_notes": eating_habits_notes.strip(),
                "calories_kcal": float(calories_kcal),
                "protein_g": float(protein_g),
                "carbs_g": float(carbs_g),
                "fats_g": float(fats_g),
                "water_liters": float(water_liters),
                "sleep_hours": float(sleep_hours),
                "sleep_quality": int(sleep_quality),
                "is_rest_day": bool(is_rest_day),
                "recovery_score": int(recovery_score),
                "energy_level": int(energy_level),
                "fatigue_level": int(fatigue_level),
                "stress_level": int(stress_level),
                "screen_break_minutes": int(screen_break_minutes),
                "session_type": session_type.strip() or "Training",
                "training_duration_min": int(training_duration_min),
                "training_intensity": int(training_intensity),
                "session_completed": bool(session_completed),
                "notes": notes.strip(),
                **chess_payload,
                **phys_payload,
            }
            try:
                with st.spinner("Saving historical log..."):
                    client.create_daily_log(athlete["id"], payload)
                st.success(f"Daily log for {log_date} recorded successfully!")
                st.rerun()
            except BackendAPIError as exc:
                st.error(exc.detail)

    with tab_assess:
        with st.form("assessment_form"):
            a1, a2, a3 = st.columns(3)
            assess_date = a1.date_input("Assessment Date", value=date.today())
            default_name = (
                "Cognitive & Calculation Battery"
                if athlete["category"] == "chess"
                else "Fitness & Conditioning Combine"
            )
            assess_name = a2.text_input("Assessment Name", value=default_name)
            overall_score = a3.number_input("Overall Score (0-100)", min_value=0.0, max_value=100.0, value=80.0, step=0.5)

            st.caption("Sub-scores:")
            m1, m2, m3, m4 = st.columns(4)
            if athlete["category"] == "chess":
                k1, k2, k3, k4 = "tactical_vision", "endgame_precision", "calculation_depth", "concentration_4h"
            else:
                k1, k2, k3, k4 = "strength_score", "aerobic_capacity", "agility_score", "mobility_score"
            v1 = m1.number_input(k1.replace("_", " ").title(), 0.0, 100.0, 80.0)
            v2 = m2.number_input(k2.replace("_", " ").title(), 0.0, 100.0, 78.0)
            v3 = m3.number_input(k3.replace("_", " ").title(), 0.0, 100.0, 82.0)
            v4 = m4.number_input(k4.replace("_", " ").title(), 0.0, 100.0, 76.0)
            assess_notes = st.text_area("Assessment Notes")
            submit_assess = st.form_submit_button("Save Periodic Assessment", type="primary", use_container_width=True)

        if submit_assess:
            try:
                with st.spinner("Saving assessment..."):
                    client.create_assessment(
                        athlete["id"],
                        {
                            "assessment_date": str(assess_date),
                            "category": athlete["category"],
                            "assessment_name": assess_name.strip(),
                            "overall_score": float(overall_score),
                            "metrics_json": {k1: v1, k2: v2, k3: v3, k4: v4},
                            "notes": assess_notes.strip(),
                        },
                    )
                st.success("Periodic assessment saved!")
                st.rerun()
            except BackendAPIError as exc:
                st.error(exc.detail)
