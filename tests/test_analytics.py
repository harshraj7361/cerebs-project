"""Tests for category-separated statistical analysis, trend detection, and risk flags."""

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_chess_and_physical_analytics_separation(client: TestClient) -> None:
    # Chess athlete analytics
    aarav_h = auth_headers(client, "aarav.chess@apexathletics.com", "athlete123")
    aarav = client.get("/api/v1/athletes/me", headers=aarav_h).json()
    chess_res = client.get(f"/api/v1/athletes/{aarav['id']}/analytics", headers=aarav_h)
    assert chess_res.status_code == 200
    c_data = chess_res.json()
    assert c_data["category"] == "chess"
    assert c_data["total_logs"] == 30
    assert c_data["data_sufficiency"] == "sufficient"
    assert "avg_puzzle_accuracy_pct" in c_data["category_metrics"]
    assert "latest_vo2_max" not in c_data["category_metrics"]
    assert len(c_data["correlations"]) >= 1
    assert len(c_data["weekly_aggregates"]) >= 4

    # Physical athlete analytics
    marcus_h = auth_headers(client, "marcus.track@apexathletics.com", "athlete123")
    marcus = client.get("/api/v1/athletes/me", headers=marcus_h).json()
    phys_res = client.get(f"/api/v1/athletes/{marcus['id']}/analytics", headers=marcus_h)
    assert phys_res.status_code == 200
    p_data = phys_res.json()
    assert p_data["category"] == "physical"
    assert "latest_vo2_max" in p_data["category_metrics"]
    assert "avg_puzzle_accuracy_pct" not in p_data["category_metrics"]
    assert p_data["progress_summary"]["goal_completion_pct"] is not None


def test_overload_and_sleep_risk_flags_detected(client: TestClient) -> None:
    # Priya has intentional overload + insufficient recovery in recent week
    priya_h = auth_headers(client, "priya.tennis@apexathletics.com", "athlete123")
    priya = client.get("/api/v1/athletes/me", headers=priya_h).json()
    res = client.get(f"/api/v1/athletes/{priya['id']}/analytics", headers=priya_h)
    assert res.status_code == 200
    codes = {f["code"] for f in res.json()["risk_flags"]}
    assert "insufficient_recovery" in codes
    assert "training_overload" in codes or "irregular_sleep" in codes
