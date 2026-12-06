"""Dedicated coach dashboard: athlete roster triage, plan approvals, and observations."""

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def render_coach_view(client: APIClient, athletes: list[dict[str, Any]]) -> None:
    """Render coach overview, attention alerts, plan/AI approvals, and observations."""
    st.header("Coach Command Dashboard")

    try:
        roster = client.get_coach_overview()
    except BackendAPIError as exc:
        st.error(exc.detail)
        return

    if not roster:
        st.info("No registered athletes found yet.")
        return

    needs_att = sum(1 for r in roster if r["attention_status"] == "needs_attention")
    monitor_cnt = sum(1 for r in roster if r["attention_status"] == "monitor")
    pending_cnt = sum(r["pending_plans"] for r in roster)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Registered Athletes", len(roster))
    k2.metric("Needs Attention", needs_att)
    k3.metric("Monitor Closely", monitor_cnt)
    k4.metric("Pending Plan Reviews", pending_cnt)

    st.subheader("Athlete Roster & Attention Triage")
    roster_df = pd.DataFrame([
        {
            "ID": r["athlete_id"],
            "Athlete": r["name"],
            "Category": r["category"].title(),
            "Discipline": r["sport_discipline"],
            "Logs": r["total_logs"],
            "Latest Log": r["latest_log_date"] or "None",
            "Adherence %": r["adherence_pct"],
            "High Flags": r["high_risk_flags"],
            "Status": r["attention_status"].replace("_", " ").upper(),
            "Attention Reasons": "; ".join(r["attention_reasons"]) or "On track",
        }
        for r in roster
    ])
    st.dataframe(roster_df, use_container_width=True, hide_index=True)

    # Select athlete for deep coach management
    athlete_options = {f"{a['name']} ({a['category'].title()} - {a['sport_discipline']})": a for a in athletes}
    if not athlete_options:
        return
    chosen_label = st.selectbox("Manage Athlete", list(athlete_options.keys()), key="coach_manage_select")
    target = athlete_options[chosen_label]
    st.session_state["selected_athlete_id"] = target["id"]

    try:
        plans = client.list_plans(target["id"])
        ai_reports = client.list_ai_reports(target["id"])
        observations = client.list_observations(target["id"])
    except BackendAPIError as exc:
        st.error(exc.detail)
        return

    tab_approve, tab_obs = st.tabs(["Review & Approve Plans / AI Reports", "Coach Observations & Evaluation"])

    with tab_approve:
        c_p, c_a = st.columns(2)
        with c_p:
            st.subheader("Training Plans")
            if not plans:
                st.info("No generated training plans for this athlete yet.")
            for p in plans[:5]:
                with st.expander(f"Plan #{p['id']}: {p['title']} [{p['coach_status']}]", expanded=p["coach_status"] == "pending_review"):
                    with st.form(f"approve_plan_{p['id']}"):
                        new_status = st.selectbox(
                            "Decision",
                            ["approved", "revision_requested", "pending_review"],
                            index=["approved", "revision_requested", "pending_review"].index(p["coach_status"]),
                        )
                        notes = st.text_area("Coach Notes", value=p.get("coach_notes", ""))
                        if st.form_submit_button("Submit Plan Review"):
                            try:
                                client.review_plan(p["id"], new_status, notes)
                                st.success("Plan review updated!")
                                st.rerun()
                            except BackendAPIError as exc:
                                st.error(exc.detail)

        with c_a:
            st.subheader("AI Recommendation Reports")
            if not ai_reports:
                st.info("No AI reports generated for this athlete yet.")
            for rep in ai_reports[:5]:
                with st.expander(f"AI Report #{rep['id']} ({rep['provider']}) [{rep['coach_status']}]"):
                    st.write(rep["report_json"].get("performance_overview", ""))
                    with st.form(f"approve_ai_{rep['id']}"):
                        new_status = st.selectbox(
                            "Decision",
                            ["approved", "revision_requested", "pending_review"],
                            index=["approved", "revision_requested", "pending_review"].index(rep["coach_status"]),
                        )
                        notes = st.text_area("Coach Notes", value=rep.get("coach_notes", ""))
                        if st.form_submit_button("Submit AI Report Review"):
                            try:
                                client.review_ai_report(rep["id"], new_status, notes)
                                st.success("AI report review updated!")
                                st.rerun()
                            except BackendAPIError as exc:
                                st.error(exc.detail)

    with tab_obs:
        with st.form("coach_obs_form"):
            o1, o2, o3 = st.columns(3)
            obs_date = o1.date_input("Observation Date", value=date.today())
            focus_area = o2.text_input("Focus Area", value="Training & Recovery Adherence")
            adherence_rating = o3.slider("Adherence Rating (1-10)", 1, 10, 8)
            obs_text = st.text_area("Coach Observation", placeholder="Detailed evaluation of execution, fatigue, or technique...")
            action_items = st.text_input("Action Items", placeholder="Specific adjustments for the next 7 days...")
            if st.form_submit_button("Save Observation", type="primary"):
                if len(obs_text.strip()) < 4:
                    st.error("Please enter an observation.")
                else:
                    try:
                        client.add_coach_observation({
                            "athlete_id": target["id"],
                            "observation_date": str(obs_date),
                            "focus_area": focus_area.strip(),
                            "adherence_rating": int(adherence_rating),
                            "observation_text": obs_text.strip(),
                            "action_items": action_items.strip(),
                        })
                        st.success("Coach observation saved!")
                        st.rerun()
                    except BackendAPIError as exc:
                        st.error(exc.detail)

        st.subheader("Past Coach Observations")
        if observations:
            st.dataframe(
                pd.DataFrame(observations)[
                    ["observation_date", "focus_area", "adherence_rating", "observation_text", "action_items"]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No observations recorded yet for this athlete.")
