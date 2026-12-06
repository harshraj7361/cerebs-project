"""Tests for coach dashboard triage, plan approval, observations, and PDF report export."""

from datetime import date

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_coach_workflow_and_pdf_generation(client: TestClient) -> None:
    coach_h = auth_headers(client, "coach@apexathletics.com", "coach123")
    overview = client.get("/api/v1/coach/overview", headers=coach_h)
    assert overview.status_code == 200
    roster = overview.json()
    assert len(roster) == 4
    statuses = {r["name"]: r["attention_status"] for r in roster}
    assert statuses["Priya Nair"] == "needs_attention"

    priya_id = next(r["athlete_id"] for r in roster if r["name"] == "Priya Nair")

    # Generate plan & AI report, then approve them as coach
    plan = client.post(
        f"/api/v1/athletes/{priya_id}/plans",
        headers=coach_h,
        json={"title": "Priya Deload Week"},
    ).json()
    approved_plan = client.patch(
        f"/api/v1/coach/plans/{plan['id']}/review",
        headers=coach_h,
        json={"status": "approved", "coach_notes": "Approved immediate 48h deload."},
    )
    assert approved_plan.status_code == 200
    assert approved_plan.json()["coach_status"] == "approved"

    ai_rep = client.post(
        f"/api/v1/athletes/{priya_id}/ai-reports",
        headers=coach_h,
        json={"focus_question": "Overload recovery"},
    ).json()
    approved_ai = client.patch(
        f"/api/v1/coach/ai-reports/{ai_rep['id']}/review",
        headers=coach_h,
        json={"status": "approved", "coach_notes": "Aligned with deload targets."},
    )
    assert approved_ai.status_code == 200
    assert approved_ai.json()["coach_status"] == "approved"

    obs = client.post(
        "/api/v1/coach/observations",
        headers=coach_h,
        json={
            "athlete_id": priya_id,
            "observation_date": str(date.today()),
            "focus_area": "Load & Hydration",
            "adherence_rating": 7,
            "observation_text": "Responding well after deload initiation.",
            "action_items": "Maintain 3L hydration daily.",
        },
    )
    assert obs.status_code == 201

    # Generate downloadable PDF
    pdf_res = client.get(f"/api/v1/athletes/{priya_id}/reports/pdf", headers=coach_h)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"
    assert len(pdf_res.content) > 5000
