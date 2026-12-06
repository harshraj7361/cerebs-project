"""Professional downloadable PDF athlete performance report generator using Matplotlib + ReportLab."""

from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.app.db.models import (
    AIReport,
    AthleteProfile,
    CoachObservation,
    DailyLog,
    TrainingPlan,
)
from backend.app.schemas.analytics import AnalyticsResponse
from backend.app.services.nutrition_service import SAFETY_MEDICAL_NOTICE, build_nutrition_plan


def _safe_text(text: Any) -> str:
    """Escape XML special characters for ReportLab Paragraph."""
    if text is None:
        return ""
    return escape(str(text))


def _render_lifestyle_chart(athlete: AthleteProfile, logs: list[DailyLog]) -> BytesIO | None:
    """Render sleep, recovery, and fatigue trends to a PNG BytesIO buffer."""
    if len(logs) < 2:
        return None

    ordered = sorted(logs, key=lambda x: x.log_date)
    dates = [l.log_date for l in ordered]
    sleep = [l.sleep_hours for l in ordered]
    recovery = [l.recovery_score for l in ordered]
    fatigue = [l.fatigue_level for l in ordered]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.2, 4.2), sharex=True, dpi=150)
    fig.patch.set_facecolor("white")

    ax1.plot(dates, sleep, marker="o", markersize=3, linewidth=1.8, color="#1d4ed8", label="Sleep (h)")
    ax1.axhline(athlete.target_sleep_hours, linestyle="--", linewidth=1.1, color="#059669", label=f"Target ({athlete.target_sleep_hours}h)")
    ax1.set_ylabel("Hours")
    ax1.set_title("Sleep Duration & Readiness Trends", fontsize=10, fontweight="bold", color="#0f172a")
    ax1.grid(alpha=0.25)
    ax1.legend(loc="upper right", fontsize=8)

    ax2.plot(dates, recovery, marker="o", markersize=3, linewidth=1.8, color="#059669", label="Recovery (1-10)")
    ax2.plot(dates, fatigue, marker="s", markersize=3, linewidth=1.6, color="#dc2626", label="Fatigue (1-10)")
    ax2.set_ylabel("Score (1-10)")
    ax2.set_ylim(0, 10.5)
    ax2.grid(alpha=0.25)
    ax2.legend(loc="upper right", fontsize=8)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    fig.autofmt_xdate(rotation=25)
    plt.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_sport_chart(athlete: AthleteProfile, logs: list[DailyLog]) -> BytesIO | None:
    """Render category-specific sport KPI trends to a PNG BytesIO buffer."""
    if len(logs) < 2:
        return None

    ordered = sorted(logs, key=lambda x: x.log_date)
    dates = [l.log_date for l in ordered]
    loads = [l.training_load for l in ordered]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.2, 4.2), sharex=True, dpi=150)
    fig.patch.set_facecolor("white")

    if athlete.category == "chess":
        pts = [(l.log_date, l.puzzle_accuracy_pct) for l in ordered if l.puzzle_accuracy_pct is not None]
        blunders = [(l.log_date, l.blunder_rate) for l in ordered if l.blunder_rate is not None]
        if pts:
            ax1.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", markersize=3.5, color="#7c3aed", label="Puzzle Accuracy (%)")
        ax1.set_ylabel("Accuracy %")
        ax1.set_title("Chess Cognitive Performance & Training Load", fontsize=10, fontweight="bold", color="#0f172a")
        ax1.grid(alpha=0.25)
        if pts:
            ax1.legend(loc="upper left", fontsize=8)

        if blunders:
            ax1b = ax1.twinx()
            ax1b.plot([b[0] for b in blunders], [b[1] for b in blunders], marker="^", markersize=3, linestyle="--", color="#ea580c", label="Blunder Rate")
            ax1b.set_ylabel("Blunders/Game")
            ax1b.legend(loc="upper right", fontsize=8)
    else:
        vo2 = [(l.log_date, l.vo2_max_est) for l in ordered if l.vo2_max_est is not None]
        hrv = [(l.log_date, l.hrv_ms) for l in ordered if l.hrv_ms is not None]
        if vo2:
            ax1.plot([p[0] for p in vo2], [p[1] for p in vo2], marker="o", markersize=3.5, color="#0284c7", label="VO2 Max (est)")
        ax1.set_ylabel("VO2 Max")
        ax1.set_title("Physical Conditioning KPIs & Training Load", fontsize=10, fontweight="bold", color="#0f172a")
        ax1.grid(alpha=0.25)
        if vo2:
            ax1.legend(loc="upper left", fontsize=8)

        if hrv:
            ax1b = ax1.twinx()
            ax1b.plot([h[0] for h in hrv], [h[1] for h in hrv], marker="^", markersize=3, linestyle="--", color="#059669", label="HRV (ms)")
            ax1b.set_ylabel("HRV (ms)")
            ax1b.legend(loc="upper right", fontsize=8)

    ax2.bar(dates, loads, color="#334155", alpha=0.8, label="Daily Training Load (RPE x min)")
    ax2.set_ylabel("Load (AU)")
    ax2.grid(alpha=0.25)
    ax2.legend(loc="upper right", fontsize=8)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    fig.autofmt_xdate(rotation=25)
    plt.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _styled_table(data: list[list[str]], col_widths: list[float] | None = None) -> Table:
    """Create a styled ReportLab table with alternating row shading."""
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    return tbl


def generate_athlete_pdf_report(
    athlete: AthleteProfile,
    analytics: AnalyticsResponse,
    logs: list[DailyLog],
    latest_plan: TrainingPlan | None,
    latest_ai_report: AIReport | None,
    observations: list[CoachObservation],
) -> bytes:
    """Build and return a complete downloadable PDF performance report."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodySmall",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
    )
    bullet_style = ParagraphStyle(
        "BulletSmall",
        parent=body_style,
        leftIndent=12,
        spaceAfter=2,
    )

    story: list[Any] = []

    # Header
    story.append(Paragraph("Athlete Performance & AI Training Report", title_style))
    story.append(
        Paragraph(
            f"<b>{_safe_text(athlete.name)}</b> | Category: {_safe_text(athlete.category.title())} "
            f"({_safe_text(athlete.sport_discipline)}) | Level: {_safe_text(athlete.experience_level.title())} | "
            f"Window: {_safe_text(analytics.date_range_start or 'N/A')} to {_safe_text(analytics.date_range_end or 'N/A')}",
            subtitle_style,
        )
    )

    # 1. Athlete Profile & Baseline
    story.append(Paragraph("1. Athlete Profile & Baseline Summary", h2_style))
    prog = analytics.progress_summary
    profile_rows = [
        ["Attribute", "Baseline / Target", "Current Status", "Attribute", "Value"],
        [
            "Age / Gender",
            f"{athlete.age} yrs / {athlete.gender.title()}",
            f"Height: {athlete.height_cm:.1f} cm",
            "Adherence Score",
            f"{prog.adherence_score_pct:.1f}%",
        ],
        [
            "Weight (kg)",
            f"Baseline: {prog.baseline_weight_kg:.1f} kg",
            f"Current: {prog.current_weight_kg:.1f} kg ({prog.weight_change_kg:+.1f})",
            "Training Freq",
            f"{prog.training_frequency_per_week:.1f} sessions/wk",
        ],
        [
            "BMI",
            f"Baseline: {prog.baseline_bmi:.1f}",
            f"Current: {prog.current_bmi:.1f} ({prog.bmi_category})",
            "Goal Completion",
            f"{prog.goal_completion_pct:.1f}%" if prog.goal_completion_pct is not None else "In progress",
        ],
    ]
    story.append(_styled_table(profile_rows, col_widths=[1.15 * inch, 1.45 * inch, 1.75 * inch, 1.2 * inch, 1.75 * inch]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Performance Goal:</b> {_safe_text(athlete.performance_goals)}", body_style))

    # 2. Lifestyle & Nutrition Analysis
    story.append(Paragraph("2. Lifestyle, Sleep & Nutrition Analysis", h2_style))
    s = analytics.summary_stats
    nut = build_nutrition_plan(
        athlete,
        s.get("avg_training_duration_min"),
        s.get("avg_training_intensity"),
    )
    lifestyle_rows = [
        ["Metric", "Logged Average", "Recommended Target", "Metric", "Logged Average"],
        [
            "Daily Calories",
            f"{s.get('avg_calories_kcal', 'N/A')} kcal",
            f"{nut.training_day_calories_kcal} train / {nut.rest_day_calories_kcal} rest",
            "Sleep Duration",
            f"{s.get('avg_sleep_hours', 'N/A')} h (SD {s.get('sleep_std_hours', 'N/A')}h)",
        ],
        [
            "Protein / Carbs / Fats",
            f"{s.get('avg_protein_g', 'N/A')}g / {s.get('avg_carbs_g', 'N/A')}g / {s.get('avg_fats_g', 'N/A')}g",
            f"{nut.training_day_macros_g['protein_g']}g / {nut.training_day_macros_g['carbs_g']}g / {nut.training_day_macros_g['fats_g']}g",
            "Recovery / Fatigue",
            f"{s.get('avg_recovery_score', 'N/A')}/10 rec | {s.get('avg_fatigue_level', 'N/A')}/10 fat",
        ],
        [
            "Hydration",
            f"{s.get('avg_water_liters', 'N/A')} L/day",
            f"{nut.hydration_liters_training_day} L train / {nut.hydration_liters_rest_day} L rest",
            "Calorie Adherence",
            f"{prog.calorie_adherence_pct:.1f}% (Sleep consistency {prog.sleep_consistency_pct:.1f}%)",
        ],
    ]
    story.append(_styled_table(lifestyle_rows, col_widths=[1.2 * inch, 1.45 * inch, 1.85 * inch, 1.2 * inch, 1.6 * inch]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<i>Note: {_safe_text(SAFETY_MEDICAL_NOTICE)}</i>", body_style))

    # 3. Training, Risk Flags & Statistical Insights
    story.append(Paragraph("3. Training, Recovery & Statistical Findings", h2_style))
    for insight in analytics.insights[:5]:
        story.append(Paragraph(f"• {_safe_text(insight)}", bullet_style))

    if analytics.risk_flags:
        story.append(Spacer(1, 4))
        flag_rows = [["Severity", "Detected Flag", "Detail", "Recommended Action"]]
        for f in analytics.risk_flags:
            flag_rows.append([
                f.severity.upper(),
                Paragraph(_safe_text(f.title), body_style),
                Paragraph(_safe_text(f.detail), body_style),
                Paragraph(_safe_text(f.recommendation), body_style),
            ])
        story.append(_styled_table(flag_rows, col_widths=[0.75 * inch, 1.65 * inch, 2.4 * inch, 2.5 * inch]))

    # 4. Performance Charts
    lifestyle_img = _render_lifestyle_chart(athlete, logs)
    sport_img = _render_sport_chart(athlete, logs)
    if lifestyle_img or sport_img:
        story.append(PageBreak())
        story.append(Paragraph("4. Performance & Lifestyle Trend Visualizations", h2_style))
        if lifestyle_img:
            story.append(Image(lifestyle_img, width=6.8 * inch, height=3.9 * inch))
            story.append(Spacer(1, 8))
        if sport_img:
            story.append(Image(sport_img, width=6.8 * inch, height=3.9 * inch))

    # 5. AI-Generated Recommendations & Roadmap
    if latest_ai_report is not None:
        story.append(PageBreak())
        story.append(
            Paragraph(
                f"5. AI Performance Recommendations (Provider: {_safe_text(latest_ai_report.provider)} | Status: {_safe_text(latest_ai_report.coach_status)})",
                h2_style,
            )
        )
        rep = latest_ai_report.report_json
        story.append(Paragraph(f"<b>Overview:</b> {_safe_text(rep.get('performance_overview', ''))}", body_style))
        story.append(Spacer(1, 4))
        for label, key in [
            ("Key Strengths", "strengths"),
            ("Identified Weaknesses & Gaps", "weaknesses"),
            ("Category-Specific Training Focus", "category_specific_training_focus"),
            ("Sleep & Recovery Recommendations", "sleep_recovery_and_rest_recommendations"),
        ]:
            items = rep.get(key) or []
            if items:
                story.append(Paragraph(f"<b>{label}:</b>", body_style))
                for item in items[:5]:
                    story.append(Paragraph(f"• {_safe_text(item)}", bullet_style))

        roadmap = rep.get("improvement_roadmap") or []
        if roadmap:
            story.append(Spacer(1, 6))
            story.append(Paragraph("<b>Improvement Roadmap:</b>", body_style))
            rm_rows = [["Phase", "Weeks", "Primary Focus", "Key Milestones"]]
            for ph in roadmap:
                rm_rows.append([
                    Paragraph(_safe_text(ph.get("phase", "")), body_style),
                    str(ph.get("duration_weeks", "")),
                    Paragraph(_safe_text(ph.get("primary_focus", "")), body_style),
                    Paragraph(_safe_text("; ".join(ph.get("key_milestones", []))), body_style),
                ])
            story.append(_styled_table(rm_rows, col_widths=[1.6 * inch, 0.65 * inch, 2.35 * inch, 2.7 * inch]))

    # 6. Weekly Routine
    if latest_plan is not None and latest_plan.weekly_schedule_json:
        story.append(Spacer(1, 8))
        story.append(
            Paragraph(
                f"6. Weekly Training Routine ({_safe_text(latest_plan.title)} - {_safe_text(latest_plan.coach_status)})",
                h2_style,
            )
        )
        sched_rows = [["Day", "Session", "Dur (m)", "Intensity", "Recovery Guidance"]]
        for d in latest_plan.weekly_schedule_json:
            sched_rows.append([
                _safe_text(d.get("day_of_week", "")),
                Paragraph(_safe_text(d.get("session_title", "")), body_style),
                str(d.get("duration_min", 0)),
                _safe_text(d.get("intensity_rpe", "")),
                Paragraph(_safe_text(d.get("recovery_period_notes", "")), body_style),
            ])
        story.append(_styled_table(sched_rows, col_widths=[0.85 * inch, 2.1 * inch, 0.65 * inch, 1.15 * inch, 2.55 * inch]))

    # 7. Coach Observations & Evaluation
    story.append(Spacer(1, 10))
    story.append(Paragraph("7. Coach Observations & Progress Evaluation", h2_style))
    if observations:
        obs_rows = [["Date", "Focus Area", "Adherence", "Observation & Action Items"]]
        for obs in observations[:8]:
            obs_rows.append([
                str(obs.observation_date),
                Paragraph(_safe_text(obs.focus_area), body_style),
                f"{obs.adherence_rating}/10",
                Paragraph(
                    f"{_safe_text(obs.observation_text)}<br/><b>Action:</b> {_safe_text(obs.action_items)}",
                    body_style,
                ),
            ])
        story.append(_styled_table(obs_rows, col_widths=[0.95 * inch, 1.45 * inch, 0.75 * inch, 4.15 * inch]))
    else:
        story.append(Paragraph("No coach observations recorded yet for this review cycle.", body_style))

    doc.build(story)
    return buffer.getvalue()
