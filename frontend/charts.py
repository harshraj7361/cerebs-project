"""Reusable interactive Plotly charts for athlete analytics and progress tracking."""

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def plot_sleep_and_readiness(logs: list[dict[str, Any]], target_sleep: float) -> go.Figure:
    """Plot sleep duration vs target alongside recovery and fatigue trends."""
    df = pd.DataFrame(logs)
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(
            x=df["log_date"],
            y=df["sleep_hours"],
            name="Sleep (h)",
            marker_color="#3b82f6",
            opacity=0.65,
        ),
        secondary_y=False,
    )
    fig.add_hline(
        y=target_sleep,
        line_dash="dash",
        line_color="#10b981",
        annotation_text=f"Target {target_sleep}h",
    )
    fig.add_trace(
        go.Scatter(
            x=df["log_date"],
            y=df["recovery_score"],
            name="Recovery (1-10)",
            mode="lines+markers",
            line=dict(color="#10b981", width=2.5),
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=df["log_date"],
            y=df["fatigue_level"],
            name="Fatigue (1-10)",
            mode="lines+markers",
            line=dict(color="#ef4444", width=2.2, dash="dot"),
        ),
        secondary_y=True,
    )
    fig.update_layout(
        title="Sleep Duration, Recovery & Fatigue",
        height=370,
        margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_yaxes(title_text="Sleep Hours", secondary_y=False)
    fig.update_yaxes(title_text="Score (1-10)", range=[0, 10.5], secondary_y=True)
    return fig


def plot_category_performance(logs: list[dict[str, Any]], category: str) -> go.Figure:
    """Plot category-specific performance KPIs (Chess cognitive vs Physical conditioning)."""
    df = pd.DataFrame(logs)
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    if category == "chess":
        sub = df.dropna(subset=["puzzle_accuracy_pct"])
        if not sub.empty:
            fig.add_trace(
                go.Scatter(
                    x=sub["log_date"],
                    y=sub["puzzle_accuracy_pct"],
                    name="Puzzle Accuracy (%)",
                    mode="lines+markers",
                    line=dict(color="#7c3aed", width=2.5),
                ),
                secondary_y=False,
            )
        sub_calc = df.dropna(subset=["calculation_depth_score"])
        if not sub_calc.empty:
            fig.add_trace(
                go.Scatter(
                    x=sub_calc["log_date"],
                    y=sub_calc["calculation_depth_score"],
                    name="Calculation Depth",
                    mode="lines+markers",
                    line=dict(color="#0284c7", width=2),
                ),
                secondary_y=False,
            )
        sub_blunder = df.dropna(subset=["blunder_rate"])
        if not sub_blunder.empty:
            fig.add_trace(
                go.Scatter(
                    x=sub_blunder["log_date"],
                    y=sub_blunder["blunder_rate"],
                    name="Blunder Rate / Game",
                    mode="lines+markers",
                    line=dict(color="#ea580c", width=2, dash="dash"),
                ),
                secondary_y=True,
            )
        fig.update_layout(title="Chess Cognitive Performance Metrics")
        fig.update_yaxes(title_text="Accuracy / Depth Score", secondary_y=False)
        fig.update_yaxes(title_text="Blunders / Game", secondary_y=True)
    else:
        sub_vo2 = df.dropna(subset=["vo2_max_est"])
        if not sub_vo2.empty:
            fig.add_trace(
                go.Scatter(
                    x=sub_vo2["log_date"],
                    y=sub_vo2["vo2_max_est"],
                    name="VO2 Max (est)",
                    mode="lines+markers",
                    line=dict(color="#0284c7", width=2.5),
                ),
                secondary_y=False,
            )
        sub_str = df.dropna(subset=["strength_index"])
        if not sub_str.empty:
            fig.add_trace(
                go.Scatter(
                    x=sub_str["log_date"],
                    y=sub_str["strength_index"],
                    name="Strength Index",
                    mode="lines+markers",
                    line=dict(color="#7c3aed", width=2),
                ),
                secondary_y=False,
            )
        sub_hrv = df.dropna(subset=["hrv_ms"])
        if not sub_hrv.empty:
            fig.add_trace(
                go.Scatter(
                    x=sub_hrv["log_date"],
                    y=sub_hrv["hrv_ms"],
                    name="HRV (ms)",
                    mode="lines+markers",
                    line=dict(color="#10b981", width=2, dash="dot"),
                ),
                secondary_y=True,
            )
        fig.update_layout(title="Physical Conditioning & Readiness Metrics")
        fig.update_yaxes(title_text="VO2 Max / Strength Index", secondary_y=False)
        fig.update_yaxes(title_text="HRV (ms)", secondary_y=True)

    fig.update_layout(
        height=370,
        margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def plot_nutrition_and_calories(logs: list[dict[str, Any]], target_kcal: int) -> go.Figure:
    """Plot daily calorie intake vs estimated target and macronutrient breakdown."""
    df = pd.DataFrame(logs)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["log_date"],
            y=df["calories_kcal"],
            name="Calories (kcal)",
            marker_color="#0ea5e9",
        )
    )
    fig.add_hline(
        y=target_kcal,
        line_dash="dash",
        line_color="#f59e0b",
        annotation_text=f"Training Target {target_kcal} kcal",
    )
    fig.update_layout(
        title="Daily Calorie Intake vs Target",
        height=340,
        margin=dict(l=20, r=20, t=45, b=20),
        yaxis_title="kcal",
    )
    return fig


def plot_weight_and_bmi(logs: list[dict[str, Any]], baseline_weight: float) -> go.Figure:
    """Plot weight trajectory relative to initial baseline."""
    df = pd.DataFrame(logs).dropna(subset=["weight_kg"])
    fig = go.Figure()
    if not df.empty:
        fig.add_trace(
            go.Scatter(
                x=df["log_date"],
                y=df["weight_kg"],
                mode="lines+markers",
                name="Weight (kg)",
                line=dict(color="#0f766e", width=2.5),
            )
        )
        fig.add_hline(
            y=baseline_weight,
            line_dash="dot",
            line_color="#64748b",
            annotation_text=f"Baseline {baseline_weight} kg",
        )
    fig.update_layout(
        title="Weight Progression vs Initial Baseline",
        height=330,
        margin=dict(l=20, r=20, t=45, b=20),
        yaxis_title="Weight (kg)",
    )
    return fig


def plot_training_load(logs: list[dict[str, Any]]) -> go.Figure:
    """Plot daily session-RPE training load and rolling 7-day average."""
    df = pd.DataFrame(logs)
    df["load_7d_avg"] = df["training_load"].rolling(window=7, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["log_date"],
            y=df["training_load"],
            name="Daily Load (min x RPE)",
            marker_color="#475569",
            opacity=0.6,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["log_date"],
            y=df["load_7d_avg"],
            name="7-Day Rolling Avg",
            mode="lines",
            line=dict(color="#e11d48", width=2.5),
        )
    )
    fig.update_layout(
        title="Training Load & 7-Day Rolling Trend",
        height=340,
        margin=dict(l=20, r=20, t=45, b=20),
        yaxis_title="Arbitrary Units (AU)",
    )
    return fig


def plot_correlation_bars(correlations: list[dict[str, Any]]) -> go.Figure:
    """Plot Pearson correlation strengths between lifestyle habits and performance."""
    if not correlations:
        return go.Figure()
    df = pd.DataFrame(correlations)
    df["pair"] = df["factor_x"] + " vs " + df["metric_y"]
    fig = px.bar(
        df,
        x="pearson_r",
        y="pair",
        orientation="h",
        color="pearson_r",
        color_continuous_scale="RdBu",
        range_color=[-1, 1],
        title="Lifestyle-to-Performance Correlations (Pearson r)",
    )
    fig.update_layout(height=320, margin=dict(l=20, r=20, t=45, b=20), xaxis_range=[-1, 1])
    return fig
