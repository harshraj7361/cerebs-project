"""Athlete registration and profile management view."""

from typing import Any

import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def render_profile_view(
    client: APIClient,
    user: dict[str, Any],
    athlete: dict[str, Any] | None,
) -> None:
    """Create or update an athlete's personal, category, and goal profile."""
    st.header("Athlete Profile & Baseline")

    if athlete is None and user["role"] == "coach":
        st.info("Select an athlete from the sidebar or Coach Dashboard to view or edit their profile.")
        return

    is_new = athlete is None

    if not is_new:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Current Weight", f"{athlete['weight_kg']} kg", f"{athlete['weight_kg'] - athlete['baseline_weight_kg']:+.1f} kg vs baseline")
        col2.metric("Current BMI", f"{athlete['bmi']}", f"{athlete['bmi'] - athlete['baseline_bmi']:+.2f} vs baseline")
        col3.metric("Category", athlete["category"].title(), athlete["sport_discipline"])
        col4.metric("Experience", athlete["experience_level"].title())

    with st.form("athlete_profile_form"):
        c1, c2, c3 = st.columns(3)
        name = c1.text_input("Full Name", value=athlete["name"] if athlete else user["full_name"])
        age = c2.number_input("Age", min_value=10, max_value=90, value=int(athlete["age"]) if athlete else 22)
        gender_opts = ["male", "female", "other"]
        gender = c3.selectbox(
            "Gender",
            options=gender_opts,
            index=gender_opts.index(athlete["gender"]) if athlete and athlete["gender"] in gender_opts else 0,
        )

        c4, c5, c6 = st.columns(3)
        height_cm = c4.number_input(
            "Height (cm)", min_value=100.0, max_value=245.0, value=float(athlete["height_cm"]) if athlete else 175.0, step=0.5
        )
        weight_kg = c5.number_input(
            "Current Weight (kg)", min_value=28.0, max_value=250.0, value=float(athlete["weight_kg"]) if athlete else 70.0, step=0.2
        )
        cat_opts = ["chess", "physical"]
        category = c6.selectbox(
            "Athlete Category",
            options=cat_opts,
            index=cat_opts.index(athlete["category"]) if athlete and athlete["category"] in cat_opts else 0,
        )

        c7, c8, c9 = st.columns(3)
        sport_discipline = c7.text_input(
            "Sport / Discipline",
            value=athlete["sport_discipline"] if athlete else ("Classical & Rapid Chess" if category == "chess" else "Track & Field"),
        )
        exp_opts = ["beginner", "intermediate", "advanced", "elite"]
        experience_level = c8.selectbox(
            "Experience Level",
            options=exp_opts,
            index=exp_opts.index(athlete["experience_level"]) if athlete and athlete["experience_level"] in exp_opts else 1,
        )
        dietary_preference = c9.text_input(
            "Dietary Preference",
            value=athlete["dietary_preference"] if athlete else "balanced",
            help="e.g., balanced, vegetarian, vegan, pescatarian, high-protein",
        )

        performance_goals = st.text_area(
            "Performance Goals",
            value=athlete["performance_goals"] if athlete else "",
            placeholder="Describe short-term and long-term performance targets...",
        )

        c10, c11, c12 = st.columns(3)
        target_metric_name = c10.text_input(
            "Primary Target Metric Name",
            value=athlete["target_metric_name"] if athlete else ("FIDE Rating" if category == "chess" else "VO2 Max (ml/kg/min)"),
        )
        baseline_metric_value = c11.number_input(
            "Baseline Metric Value",
            value=float(athlete["baseline_metric_value"]) if athlete and athlete["baseline_metric_value"] is not None else 0.0,
        )
        target_metric_value = c12.number_input(
            "Target Metric Value",
            value=float(athlete["target_metric_value"]) if athlete and athlete["target_metric_value"] is not None else 0.0,
        )

        c13, c14, c15 = st.columns(3)
        target_training_days = c13.slider(
            "Target Training Days / Week",
            min_value=1,
            max_value=7,
            value=int(athlete["target_training_days_per_week"]) if athlete else 5,
        )
        target_sleep = c14.number_input(
            "Target Sleep Hours / Night",
            min_value=5.0,
            max_value=12.0,
            value=float(athlete["target_sleep_hours"]) if athlete else 8.0,
            step=0.25,
        )
        target_water = c15.number_input(
            "Target Hydration (L/day)",
            min_value=1.0,
            max_value=8.0,
            value=float(athlete["target_water_liters"]) if athlete else 2.8,
            step=0.1,
        )

        btn_label = "Create Athlete Profile" if is_new else "Save Profile Updates"
        submitted = st.form_submit_button(btn_label, type="primary", use_container_width=True)

    if submitted:
        payload = {
            "name": name.strip(),
            "age": int(age),
            "gender": gender,
            "height_cm": float(height_cm),
            "weight_kg": float(weight_kg),
            "category": category,
            "sport_discipline": sport_discipline.strip(),
            "experience_level": experience_level,
            "performance_goals": performance_goals.strip() or "Improve overall competitive performance and recovery.",
            "target_metric_name": target_metric_name.strip() or "Overall Score",
            "baseline_metric_value": float(baseline_metric_value) if baseline_metric_value else None,
            "target_metric_value": float(target_metric_value) if target_metric_value else None,
            "dietary_preference": dietary_preference.strip() or "balanced",
            "target_training_days_per_week": int(target_training_days),
            "target_sleep_hours": float(target_sleep),
            "target_water_liters": float(target_water),
        }
        try:
            with st.spinner("Saving profile..."):
                if is_new:
                    updated = client.create_athlete_profile(payload)
                    st.success("Athlete profile created!")
                else:
                    updated = client.update_athlete_profile(athlete["id"], payload)
                    st.success("Profile updated and BMI recalculated.")
            st.session_state["selected_athlete_id"] = updated["id"]
            st.rerun()
        except BackendAPIError as exc:
            st.error(exc.detail)
