"""Tests for authentication, role-based access control, profiles, and historical logs."""

from datetime import date

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_register_login_and_role_isolation(client: TestClient) -> None:
    # Register a new athlete
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.runner@example.com",
            "full_name": "New Runner",
            "password": "securepassword",
            "role": "athlete",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    athlete_headers = {"Authorization": f"Bearer {token}"}

    # Athlete cannot access coach endpoints
    coach_resp = client.get("/api/v1/coach/overview", headers=athlete_headers)
    assert coach_resp.status_code == 403

    # Create profile for new athlete
    prof = client.post(
        "/api/v1/athletes",
        headers=athlete_headers,
        json={
            "name": "New Runner",
            "age": 25,
            "gender": "female",
            "height_cm": 168.0,
            "weight_kg": 60.0,
            "category": "physical",
            "sport_discipline": "10K Road Running",
            "experience_level": "intermediate",
            "performance_goals": "Run sub-42 minute 10K",
            "target_metric_name": "VO2 Max",
            "baseline_metric_value": 50.0,
            "target_metric_value": 56.0,
        },
    )
    assert prof.status_code == 201
    data = prof.json()
    assert data["bmi"] == 21.26
    assert data["baseline_weight_kg"] == 60.0

    # Athlete cannot access seeded athlete #1
    aarav_headers = auth_headers(client, "aarav.chess@apexathletics.com", "athlete123")
    aarav_me = client.get("/api/v1/athletes/me", headers=aarav_headers).json()
    forbidden = client.get(f"/api/v1/athletes/{aarav_me['id']}", headers=athlete_headers)
    assert forbidden.status_code == 403


def test_historical_logs_preserve_history_and_update_weight(client: TestClient) -> None:
    headers = auth_headers(client, "aarav.chess@apexathletics.com", "athlete123")
    profile = client.get("/api/v1/athletes/me", headers=headers).json()
    aid = profile["id"]

    before_logs = client.get(f"/api/v1/athletes/{aid}/logs", headers=headers).json()
    initial_count = len(before_logs)

    new_log = {
        "log_date": str(date.today()),
        "weight_kg": 67.5,
        "calories_kcal": 2450,
        "protein_g": 110,
        "carbs_g": 310,
        "fats_g": 75,
        "water_liters": 2.9,
        "sleep_hours": 8.2,
        "sleep_quality": 9,
        "is_rest_day": False,
        "recovery_score": 9,
        "energy_level": 8,
        "fatigue_level": 3,
        "stress_level": 3,
        "screen_break_minutes": 50,
        "session_type": "Endgame Calculation",
        "training_duration_min": 160,
        "training_intensity": 7,
        "chess_rating_snapshot": 2202,
        "puzzles_solved": 35,
        "puzzle_accuracy_pct": 89.0,
        "calculation_depth_score": 87.0,
        "focus_endurance_min": 180,
        "games_played": 2,
        "win_rate_pct": 75.0,
        "blunder_rate": 0.4,
    }
    created = client.post(f"/api/v1/athletes/{aid}/logs", headers=headers, json=new_log)
    assert created.status_code == 201
    assert created.json()["training_load"] == 1120.0

    after_logs = client.get(f"/api/v1/athletes/{aid}/logs", headers=headers).json()
    assert len(after_logs) == initial_count + 1

    updated_profile = client.get("/api/v1/athletes/me", headers=headers).json()
    assert updated_profile["weight_kg"] == 67.5
    assert updated_profile["baseline_weight_kg"] == 69.5
