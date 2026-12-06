"""Personalized training, nutrition (training vs rest day), and recovery planner view."""

from typing import Any

import pandas as pd
import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def render_planner_view(client: APIClient, athlete: dict[str, Any]) -> None:
    """Display live nutrition targets and generate/view weekly personalized training plans."""
    st.header(f"Personalized Training & Nutrition Planner — {athlete['name']}")

    try:
        nutrition_preview = client.preview_nutrition(athlete["id"])
        plans = client.list_plans(athlete["id"])
    except BackendAPIError as exc:
        st.error(exc.detail)
        return

    tab_plan, tab_nut, tab_rec = st.tabs(
        ["Weekly Training Routine", "Nutrition & Hydration (Training vs Rest)", "Sleep & Recovery Schedule"]
    )

    with tab_plan:
        with st.form("create_plan_form"):
            c1, c2 = st.columns(2)
            plan_title = c1.text_input("Custom Plan Title (optional)", placeholder="4-Week Pre-Tournament Block")
            goal_emp = c2.text_input("Goal Emphasis (optional)", placeholder="Endgame endurance & sleep consistency")
            gen_btn = st.form_submit_button("Generate New Personalized Plan", type="primary", use_container_width=True)

        if gen_btn:
            try:
                with st.spinner("Building personalized training, nutrition & recovery plan..."):
                    client.generate_plan(athlete["id"], title=plan_title, goal_emphasis=goal_emp)
                st.success("New personalized plan generated and queued for coach review!")
                st.rerun()
            except BackendAPIError as exc:
                st.error(exc.detail)

        if not plans:
            st.info("No saved training plans yet. Click above to generate a tailored weekly schedule.")
        else:
            plan_map = {
                f"Plan #{p['id']} — {p['title']} [{p['coach_status']}]": p for p in plans
            }
            sel = st.selectbox("Saved Plans", list(plan_map.keys()))
            active_plan = plan_map[sel]

            st.info(f"**Coach Status:** `{active_plan['coach_status']}`")
            if active_plan.get("coach_notes"):
                st.success(f"**Coach Notes:** {active_plan['coach_notes']}")

            for day in active_plan["weekly_schedule_json"]:
                badge = "REST / RECOVERY" if day["is_rest_day"] else day["category_focus"]
                with st.expander(
                    f"{day['day_of_week']} — {day['session_title']} ({day['duration_min']} min | {day['intensity_rpe']} | {badge})",
                    expanded=not day["is_rest_day"],
                ):
                    st.markdown("**Objectives:**")
                    for obj in day["objectives"]:
                        st.markdown(f"- {obj}")
                    st.markdown("**Drills / Exercises:**")
                    for dr in day["drills_or_exercises"]:
                        st.markdown(f"- {dr}")
                    st.caption(f"Recovery Period: {day['recovery_period_notes']}")

    with tab_nut:
        nut = plans[0]["nutrition_plan_json"] if plans else nutrition_preview
        st.info(nut["safety_and_medical_notice"])

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Estimated BMR", f"{nut['estimated_bmr_kcal']} kcal")
        m2.metric("Estimated TDEE", f"{nut['estimated_tdee_kcal']} kcal")
        m3.metric("Training Day Target", f"{nut['training_day_calories_kcal']} kcal", f"{nut['hydration_liters_training_day']} L water")
        m4.metric("Rest Day Target", f"{nut['rest_day_calories_kcal']} kcal", f"{nut['hydration_liters_rest_day']} L water")

        c_train, c_rest = st.columns(2)
        with c_train:
            st.subheader("Training-Day Macros (g)")
            tm = nut["training_day_macros_g"]
            st.dataframe(
                pd.DataFrame([
                    {"Macronutrient": "Protein", "Grams": tm["protein_g"]},
                    {"Macronutrient": "Carbohydrates", "Grams": tm["carbs_g"]},
                    {"Macronutrient": "Fats", "Grams": tm["fats_g"]},
                ]),
                use_container_width=True,
                hide_index=True,
            )
        with c_rest:
            st.subheader("Rest-Day Macros (g)")
            rm = nut["rest_day_macros_g"]
            st.dataframe(
                pd.DataFrame([
                    {"Macronutrient": "Protein", "Grams": rm["protein_g"]},
                    {"Macronutrient": "Carbohydrates", "Grams": rm["carbs_g"]},
                    {"Macronutrient": "Fats", "Grams": rm["fats_g"]},
                ]),
                use_container_width=True,
                hide_index=True,
            )

        st.subheader("Recommended Meal Timings")
        st.dataframe(pd.DataFrame(nut["meal_timing_schedule"]), use_container_width=True, hide_index=True)

        st.subheader("Practical Meal Suggestions")
        for group_name, items in nut["meal_suggestions"].items():
            st.markdown(f"**{group_name.replace('_', ' ').title()}**")
            for item in items:
                st.markdown(f"- {item}")

    with tab_rec:
        if plans and plans[0].get("recovery_protocol_json"):
            rec = plans[0]["recovery_protocol_json"]
            r1, r2, r3 = st.columns(3)
            r1.metric("Target Sleep", f"{rec['target_sleep_hours']} h")
            r2.metric("Weekly Rest Days", rec["weekly_rest_days"])
            r3.metric("Sleep Window", rec["consistent_sleep_window"].split("(")[0].strip())

            st.subheader("Screen & Cognitive Hygiene")
            st.write(rec["screen_break_protocol"])

            st.subheader("Active Recovery Modalities")
            for m in rec["active_recovery_modalities"]:
                st.markdown(f"- {m}")

            st.subheader("Overload Warning Triggers")
            for t in rec["overload_warning_triggers"]:
                st.markdown(f"- {t}")
        else:
            st.info("Generate a personalized plan in the first tab to populate your recovery protocol.")
