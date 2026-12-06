"""Cerebras AI-powered recommendation generator and structured 12-section report viewer."""

from typing import Any

import pandas as pd
import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def _render_structured_report(report_record: dict[str, Any]) -> None:
    """Render all 12 required structured AI report sections cleanly."""
    rep = report_record["report_json"]
    provider = report_record["provider"]
    model_name = report_record["model_name"]
    coach_status = report_record["coach_status"]

    b1, b2, b3 = st.columns(3)
    b1.info(f"**Provider:** `{provider}` ({model_name})")
    b2.info(f"**Coach Status:** `{coach_status}`")
    b3.info(f"**Generated:** {report_record['created_at'][:19].replace('T', ' ')} UTC")

    if report_record.get("coach_notes"):
        st.success(f"**Coach Review Notes:** {report_record['coach_notes']}")

    flags = report_record.get("data_sufficiency_flags_json") or rep.get("assumptions_and_data_gaps") or []
    if flags:
        with st.expander("Assumptions & Data Sufficiency Flags", expanded=True):
            for f in flags:
                st.warning(f)

    st.subheader("1. Performance Overview")
    st.write(rep.get("performance_overview", ""))

    col_s, col_w = st.columns(2)
    with col_s:
        st.subheader("2a. Strengths")
        for s in rep.get("strengths", []):
            st.markdown(f"- {s}")
    with col_w:
        st.subheader("2b. Weaknesses")
        for w in rep.get("weaknesses", []):
            st.markdown(f"- {w}")

    st.subheader("3-5. Nutrition Analysis, Calorie & Macronutrient Targets")
    st.write(rep.get("nutrition_analysis_and_calorie_requirements", ""))
    macros = rep.get("recommended_calories_and_macros", {})
    if macros:
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Training Day", f"{macros.get('training_day_calories_kcal', 'N/A')} kcal")
        m2.metric("Rest Day", f"{macros.get('rest_day_calories_kcal', 'N/A')} kcal")
        m3.metric("Protein", f"{macros.get('protein_g', 'N/A')} g")
        m4.metric("Carbohydrates", f"{macros.get('carbohydrates_g', 'N/A')} g")
        m5.metric("Fats / Water", f"{macros.get('fats_g', 'N/A')} g / {macros.get('hydration_liters', 'N/A')} L")
        if macros.get("rationale"):
            st.caption(macros["rationale"])

    pcf = rep.get("protein_carbs_fat_recommendations", {})
    if pcf:
        for k, v in pcf.items():
            st.markdown(f"- **{k.title()}:** {v}")

    st.subheader("6. Personalized Meal & Dietary Suggestions")
    for meal in rep.get("personalized_meal_and_dietary_suggestions", []):
        st.markdown(f"- {meal}")

    st.subheader("7. Recommended Weekly Training Schedule")
    sched = rep.get("weekly_training_schedule", [])
    if sched:
        sched_rows = [
            {
                "Day": d.get("day"),
                "Focus": d.get("focus"),
                "Duration (min)": d.get("duration_min"),
                "Intensity": d.get("intensity"),
                "Objectives": "; ".join(d.get("objectives", [])),
                "Recovery": d.get("recovery_notes"),
            }
            for d in sched
        ]
        st.dataframe(pd.DataFrame(sched_rows), use_container_width=True, hide_index=True)

    st.subheader("8. Category-Specific Training Focus")
    for item in rep.get("category_specific_training_focus", []):
        st.markdown(f"- {item}")

    st.subheader("9. Sleep, Recovery & Rest-Day Recommendations")
    for item in rep.get("sleep_recovery_and_rest_recommendations", []):
        st.markdown(f"- {item}")

    st.subheader("10. Performance Gaps & Improvement Opportunities")
    for item in rep.get("performance_gaps_and_opportunities", []):
        st.markdown(f"- {item}")

    st.subheader("11. Short-Term & Long-Term Measurable Goals")
    goals = rep.get("measurable_goals", [])
    if goals:
        st.dataframe(pd.DataFrame(goals), use_container_width=True, hide_index=True)

    st.subheader("12. Structured Improvement Roadmap")
    roadmap = rep.get("improvement_roadmap", [])
    if roadmap:
        rm_rows = [
            {
                "Phase": r.get("phase"),
                "Duration (Weeks)": r.get("duration_weeks"),
                "Primary Focus": r.get("primary_focus"),
                "Milestones": "; ".join(r.get("key_milestones", [])),
            }
            for r in roadmap
        ]
        st.dataframe(pd.DataFrame(rm_rows), use_container_width=True, hide_index=True)

    st.caption(f"Medical Notice: {rep.get('medical_disclaimer', '')}")


def render_ai_view(client: APIClient, athlete: dict[str, Any]) -> None:
    """Trigger Cerebras AI generation and inspect historical AI reports."""
    st.header(f"AI Performance Coach (Cerebras) — {athlete['name']}")

    with st.form("generate_ai_form"):
        c1, c2 = st.columns([3, 1])
        focus_q = c1.text_input(
            "Optional Focus Question or Coaching Priority",
            placeholder="e.g., How can I eliminate late-game fatigue or adjust macros for tournament week?",
        )
        days_window = c2.number_input("Analysis Window (days)", min_value=7, max_value=365, value=30)
        run_ai = st.form_submit_button("Generate AI Performance Report", type="primary", use_container_width=True)

    if run_ai:
        try:
            with st.spinner("Analyzing athlete telemetry and querying Cerebras AI..."):
                new_report = client.generate_ai_report(
                    athlete["id"], focus_question=focus_q.strip(), days_window=int(days_window)
                )
            st.success(f"Report #{new_report['id']} generated via `{new_report['provider']}`!")
            st.rerun()
        except BackendAPIError as exc:
            st.error(exc.detail)

    try:
        reports = client.list_ai_reports(athlete["id"])
    except BackendAPIError as exc:
        st.error(exc.detail)
        return

    if not reports:
        st.info("No AI reports generated yet for this athlete. Click above to generate the first structured report.")
        return

    options = {
        f"Report #{r['id']} — {r['created_at'][:10]} ({r['provider']} | {r['coach_status']})": r
        for r in reports
    }
    selected_label = st.selectbox("Select AI Report", list(options.keys()))
    _render_structured_report(options[selected_label])
