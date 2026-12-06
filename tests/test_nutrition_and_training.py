"""Tests for personalized training, nutrition (training vs rest), and recovery plans."""

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_nutrition_and_training_plan_generation(client: TestClient) -> None:
    aarav_h = auth_headers(client, "aarav.chess@apexathletics.com", "athlete123")
    aarav = client.get("/api/v1/athletes/me", headers=aarav_h).json()

    nut = client.get(f"/api/v1/athletes/{aarav['id']}/plans/nutrition-preview", headers=aarav_h)
    assert nut.status_code == 200
    n_data = nut.json()
    assert n_data["training_day_calories_kcal"] >= 1400
    assert n_data["training_day_calories_kcal"] > n_data["rest_day_calories_kcal"]
    assert "NOT a medically prescribed diet" in n_data["safety_and_medical_notice"]

    plan = client.post(
        f"/api/v1/athletes/{aarav['id']}/plans",
        headers=aarav_h,
        json={"title": "Chess Peak Cycle", "goal_emphasis": "Endgame stamina"},
    )
    assert plan.status_code == 201
    p_data = plan.json()
    assert len(p_data["weekly_schedule_json"]) == 7
    assert p_data["coach_status"] == "pending_review"
