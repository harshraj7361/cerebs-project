"""Statistical performance analytics dashboard view."""

from typing import Any

import pandas as pd
import streamlit as st

from frontend.api_client import APIClient, BackendAPIError
from frontend.charts import (
    plot_category_performance,
    plot_correlation_bars,
    plot_sleep_and_readiness,
)


def render_analytics_view(client: APIClient, athlete: dict[str, Any]) -> None:
    """Display category-specific statistical analytics, anomalies, trends, and correlations."""
    st.header(f"Performance Analytics — {athlete['name']}")

    window_label = st.selectbox(
        "Analysis Window",
        options=["All Logged History", "Last 30 Days", "Last 14 Days", "Last 7 Days"],
        index=0,
    )
    window_map = {
        "All Logged History": None,
        "Last 30 Days": 30,
        "Last 14 Days": 14,
        "Last 7 Days": 7,
    }

    try:
        with st.spinner("Running statistical analysis..."):
            analytics = client.get_analytics(athlete["id"], days_window=window_map[window_label])
            logs = client.list_daily_logs(athlete["id"], limit=180)
    except BackendAPIError as exc:
        st.error(exc.detail)
        return

    if analytics["data_sufficiency"] != "sufficient":
        st.warning(
            f"Data sufficiency: **{analytics['data_sufficiency'].upper()}** — "
            + " ".join(analytics["missing_data_notes"])
        )

    prog = analytics["progress_summary"]
    stats_map = analytics["summary_stats"]

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Logged Days", analytics["total_logs"])
    k2.metric("Adherence Score", f"{prog['adherence_score_pct']:.1f}%")
    k3.metric("Avg Sleep", f"{stats_map.get('avg_sleep_hours', 'N/A')} h")
    k4.metric("Avg Recovery", f"{stats_map.get('avg_recovery_score', 'N/A')} / 10")
    k5.metric("Risk Flags", len(analytics["risk_flags"]))

    # Category-specific KPI strip
    cat_m = analytics["category_metrics"]
    if athlete["category"] == "chess":
        st.subheader("Chess Cognitive Indicators")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Latest Rating", cat_m.get("latest_chess_rating") or "N/A")
        c2.metric("Avg Puzzle Accuracy", f"{cat_m.get('avg_puzzle_accuracy_pct') or 'N/A'}%")
        c3.metric("Avg Calc Depth", cat_m.get("avg_calculation_depth_score") or "N/A")
        c4.metric("Avg Blunder Rate", cat_m.get("avg_blunder_rate") or "N/A")
    else:
        st.subheader("Physical Conditioning Indicators")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Latest VO2 Max", cat_m.get("latest_vo2_max") or "N/A")
        c2.metric("Avg HRV", f"{cat_m.get('avg_hrv_ms') or 'N/A'} ms")
        c3.metric("Avg Resting HR", f"{cat_m.get('avg_resting_hr_bpm') or 'N/A'} bpm")
        c4.metric("Avg Strength Index", cat_m.get("avg_strength_index") or "N/A")

    # Risk Flags & Overload Alerts
    st.subheader("Detected Patterns & Risk Indicators")
    if analytics["risk_flags"]:
        for flag in analytics["risk_flags"]:
            if flag["severity"] == "high":
                st.error(f"**[HIGH] {flag['title']}**: {flag['detail']} — *Action:* {flag['recommendation']}")
            else:
                st.warning(f"**[{flag['severity'].upper()}] {flag['title']}**: {flag['detail']} — *Action:* {flag['recommendation']}")
    else:
        st.success("No irregular sleep, overload, recovery deficit, or nutrition consistency flags detected.")

    # Charts
    if logs:
        col_l, col_r = st.columns(2)
        with col_l:
            st.plotly_chart(
                plot_sleep_and_readiness(logs, athlete["target_sleep_hours"]),
                use_container_width=True,
            )
        with col_r:
            st.plotly_chart(
                plot_category_performance(logs, athlete["category"]),
                use_container_width=True,
            )

    # Trends & Correlations
    col_t, col_c = st.columns(2)
    with col_t:
        st.subheader("Statistical Trends (Linear Regression)")
        if analytics["trends"]:
            t_df = pd.DataFrame(analytics["trends"])[
                ["metric", "direction", "percent_change", "mean_value", "latest_value", "p_value"]
            ]
            st.dataframe(t_df, use_container_width=True, hide_index=True)
        else:
            st.info("Not enough logs to compute trends.")

    with col_c:
        st.subheader("Lifestyle-Performance Correlations")
        if analytics["correlations"]:
            st.plotly_chart(
                plot_correlation_bars(analytics["correlations"]),
                use_container_width=True,
            )
        else:
            st.info("At least 5 logged days with variance are required for Pearson correlations.")

    # Period Comparison & Insights
    if analytics.get("period_comparison"):
        pc = analytics["period_comparison"]
        st.subheader(f"Period Comparison ({pc['recent_label']} vs {pc['previous_label']})")
        rows = []
        for metric_name, vals in pc["metrics"].items():
            rows.append(
                {
                    "Metric": metric_name,
                    "Previous Avg": vals["previous_avg"],
                    "Recent Avg": vals["recent_avg"],
                    "Delta": vals["delta"],
                    "% Change": vals["pct_change"],
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.subheader("Statistical Insights")
    for item in analytics["insights"]:
        st.markdown(f"- {item}")
