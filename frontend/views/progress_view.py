"""Historical progress tracking view (daily, weekly, monthly, baseline comparisons, logs)."""

from typing import Any

import pandas as pd
import streamlit as st

from frontend.api_client import APIClient, BackendAPIError
from frontend.charts import (
    plot_category_performance,
    plot_nutrition_and_calories,
    plot_training_load,
    plot_weight_and_bmi,
)


def render_progress_view(client: APIClient, athlete: dict[str, Any]) -> None:
    """Display historical progress tracking against baseline and goal percentages."""
    st.header(f"Progress Tracking & History — {athlete['name']}")

    try:
        analytics = client.get_analytics(athlete["id"])
        logs = client.list_daily_logs(athlete["id"], limit=365)
        assessments = client.list_assessments(athlete["id"])
        nutrition_preview = client.preview_nutrition(athlete["id"])
    except BackendAPIError as exc:
        st.error(exc.detail)
        return

    prog = analytics["progress_summary"]

    # Baseline & Goal Progress KPIs
    p1, p2, p3, p4, p5 = st.columns(5)
    p1.metric("Weight vs Baseline", f"{prog['current_weight_kg']} kg", f"{prog['weight_change_kg']:+.2f} kg")
    p2.metric("BMI Status", f"{prog['current_bmi']} ({prog['bmi_category']})", f"Base {prog['baseline_bmi']}")
    p3.metric("Calorie Adherence", f"{prog['calorie_adherence_pct']:.1f}%")
    p4.metric("Sleep Consistency", f"{prog['sleep_consistency_pct']:.1f}%")
    goal_val = f"{prog['goal_completion_pct']:.1f}%" if prog["goal_completion_pct"] is not None else "N/A"
    p5.metric(f"Goal ({prog['target_metric_name']})", goal_val)

    if prog["goal_completion_pct"] is not None:
        st.progress(min(max(prog["goal_completion_pct"] / 100.0, 0.0), 1.0), text=f"Target Metric Progress: {prog['current_metric_value']} / {prog['target_metric_value']} (Baseline {prog['baseline_metric_value']})")

    if not logs:
        st.info("No historical logs available yet. Add entries in Daily Data Entry to populate charts.")
        return

    cadence = st.radio("Dashboard Granularity", ["Daily", "Weekly", "Monthly"], horizontal=True)

    if cadence == "Daily":
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(plot_weight_and_bmi(logs, prog["baseline_weight_kg"]), use_container_width=True)
            st.plotly_chart(
                plot_nutrition_and_calories(logs, nutrition_preview["training_day_calories_kcal"]),
                use_container_width=True,
            )
        with c2:
            st.plotly_chart(plot_training_load(logs), use_container_width=True)
            st.plotly_chart(plot_category_performance(logs, athlete["category"]), use_container_width=True)
    elif cadence == "Weekly":
        wk = analytics.get("weekly_aggregates", [])
        if wk:
            st.subheader("Weekly Progress Summary")
            st.dataframe(pd.DataFrame(wk), use_container_width=True, hide_index=True)
        else:
            st.info("Not enough logs for weekly aggregation.")
    else:
        mo = analytics.get("monthly_aggregates", [])
        if mo:
            st.subheader("Monthly Progress Summary")
            st.dataframe(pd.DataFrame(mo), use_container_width=True, hide_index=True)
        else:
            st.info("Not enough logs for monthly aggregation.")

    tab_logs, tab_assess = st.tabs(["Historical Training & Lifestyle Logs", "Periodic Assessments"])
    with tab_logs:
        df_logs = pd.DataFrame(logs)
        base_cols = [
            "log_date",
            "weight_kg",
            "calories_kcal",
            "protein_g",
            "water_liters",
            "sleep_hours",
            "recovery_score",
            "fatigue_level",
            "session_type",
            "training_duration_min",
            "training_intensity",
            "training_load",
            "is_rest_day",
        ]
        cat_cols = (
            ["chess_rating_snapshot", "puzzle_accuracy_pct", "calculation_depth_score", "blunder_rate", "focus_endurance_min"]
            if athlete["category"] == "chess"
            else ["vo2_max_est", "hrv_ms", "resting_hr_bpm", "strength_index", "endurance_distance_km"]
        )
        display_cols = [c for c in base_cols + cat_cols if c in df_logs.columns]
        st.dataframe(df_logs[display_cols].iloc[::-1], use_container_width=True, hide_index=True)

    with tab_assess:
        if assessments:
            st.dataframe(pd.DataFrame(assessments), use_container_width=True, hide_index=True)
        else:
            st.info("No periodic assessments recorded yet.")
