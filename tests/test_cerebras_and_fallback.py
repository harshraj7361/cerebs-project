"""Tests for Cerebras AI integration: structured response validation and safe fallback."""

import json

import httpx
from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.schemas.ai_report import StructuredAIReportPayload
from tests.conftest import auth_headers


def test_ai_report_fallback_when_key_missing(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("CEREBRAS_API_KEY", "")
    get_settings.cache_clear()

    aarav_h = auth_headers(client, "aarav.chess@apexathletics.com", "athlete123")
    aarav = client.get("/api/v1/athletes/me", headers=aarav_h).json()

    res = client.post(
        f"/api/v1/athletes/{aarav['id']}/ai-reports",
        headers=aarav_h,
        json={"focus_question": "How to sustain endgame focus?", "days_window": 30},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["provider"] == "statistical_fallback"
    validated = StructuredAIReportPayload.model_validate(data["report_json"])
    assert len(validated.weekly_training_schedule) == 7
    assert len(validated.measurable_goals) >= 1
    assert any("Cerebras API key" in f for f in data["data_sufficiency_flags_json"])


def test_ai_report_cerebras_success_and_timeout_fallback(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("CEREBRAS_API_KEY", "test-cerebras-key")
    get_settings.cache_clear()

    marcus_h = auth_headers(client, "marcus.track@apexathletics.com", "athlete123")
    marcus = client.get("/api/v1/athletes/me", headers=marcus_h).json()

    # 1. Mock valid Cerebras JSON response
    valid_payload = {
        "performance_overview": "Strong aerobic adaptation across 30 logged days.",
        "strengths": ["Consistent 8h+ sleep", "Rising VO2 max estimate"],
        "weaknesses": ["Hip mobility can improve"],
        "nutrition_analysis_and_calorie_requirements": "Calorie intake matches heavy aerobic build.",
        "recommended_calories_and_macros": {
            "training_day_calories_kcal": 3200,
            "rest_day_calories_kcal": 2700,
            "protein_g": 140,
            "carbohydrates_g": 430,
            "fats_g": 90,
            "hydration_liters": 3.8,
            "rationale": "Supports 6-day track volume.",
        },
        "protein_carbs_fat_recommendations": {
            "protein": "140g/day split across 5 feedings",
            "carbohydrates": "430g/day prioritizing peri-workout glycogen",
            "fats": "90g/day from olive oil, nuts, and fish",
        },
        "personalized_meal_and_dietary_suggestions": ["Oats + whey pre-track", "Chicken rice recovery bowl"],
        "weekly_training_schedule": [
            {
                "day": "Monday",
                "focus": "Threshold Intervals",
                "duration_min": 75,
                "intensity": "RPE 8",
                "objectives": ["Raise lactate threshold"],
                "recovery_notes": "Post-run carbs + 8h sleep",
            }
        ],
        "category_specific_training_focus": ["VO2 max repeats", "Posterior chain strength"],
        "sleep_recovery_and_rest_recommendations": ["Maintain 8.2h sleep window"],
        "performance_gaps_and_opportunities": ["Ankle dorsiflexion mobility"],
        "measurable_goals": [
            {
                "horizon": "short_term",
                "metric": "VO2 Max",
                "target": "67.0",
                "timeframe": "4 weeks",
                "action_driver": "Weekly threshold repeats",
            }
        ],
        "improvement_roadmap": [
            {
                "phase": "Build Phase",
                "duration_weeks": 4,
                "primary_focus": "Aerobic power",
                "key_milestones": ["Hit 67 VO2 max"],
            }
        ],
        "assumptions_and_data_gaps": ["VO2 max values are field estimates."],
        "medical_disclaimer": "Estimated guidance only; not a medical prescription.",
    }

    class _MockResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": json.dumps(valid_payload)}}]}

    class _MockClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, *args, **kwargs):
            return _MockResponse()

    monkeypatch.setattr(httpx, "Client", _MockClient)
    ok_res = client.post(
        f"/api/v1/athletes/{marcus['id']}/ai-reports",
        headers=marcus_h,
        json={"focus_question": "5K taper advice", "days_window": 30},
    )
    assert ok_res.status_code == 201
    assert ok_res.json()["provider"] == "cerebras"

    # 2. Mock timeout -> verify graceful fallback
    class _TimeoutClient(_MockClient):
        def post(self, *args, **kwargs):
            raise httpx.TimeoutException("Request timed out")

    monkeypatch.setattr(httpx, "Client", _TimeoutClient)
    fb_res = client.post(
        f"/api/v1/athletes/{marcus['id']}/ai-reports",
        headers=marcus_h,
        json={"focus_question": "5K taper advice", "days_window": 30},
    )
    assert fb_res.status_code == 201
    assert fb_res.json()["provider"] == "statistical_fallback"
    get_settings.cache_clear()
