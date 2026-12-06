"""Typed HTTP client for communicating with the FastAPI backend."""

import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


def get_backend_url() -> str:
    """Resolve FastAPI backend base URL without exposing any AI API keys."""
    return os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")


class BackendAPIError(Exception):
    """Raised when the FastAPI backend returns a non-2xx error or is unreachable."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"[{status_code}] {detail}")


class APIClient:
    """Thin authenticated wrapper around FastAPI REST endpoints."""

    def __init__(self, token: str | None = None, base_url: str | None = None) -> None:
        self.base_url = (base_url or get_backend_url()).rstrip("/")
        self.token = token

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float = 60.0,
        expect_bytes: bool = False,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.request(
                    method=method,
                    url=url,
                    headers=self._headers(),
                    json=json_body,
                    params=params,
                )
        except httpx.RequestError as exc:
            raise BackendAPIError(
                0,
                f"Unable to reach backend at {self.base_url}. Ensure FastAPI server is running ({exc}).",
            ) from exc

        if resp.status_code >= 400:
            detail = resp.text
            try:
                err_json = resp.json()
                detail = err_json.get("detail", str(err_json))
            except ValueError:
                pass
            raise BackendAPIError(resp.status_code, str(detail))

        if expect_bytes:
            return resp.content
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    # Auth
    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._request("POST", "/api/v1/auth/login", {"email": email, "password": password})

    def register(self, email: str, full_name: str, password: str, role: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/auth/register",
            {"email": email, "full_name": full_name, "password": password, "role": role},
        )

    def get_me(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/auth/me")

    # Athletes
    def list_athletes(self, category: str | None = None) -> list[dict[str, Any]]:
        params = {"category": category} if category else None
        return self._request("GET", "/api/v1/athletes", params=params)

    def get_my_athlete_profile(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/athletes/me")

    def create_athlete_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/athletes", payload)

    def update_athlete_profile(self, athlete_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/api/v1/athletes/{athlete_id}", payload)

    # Logs & Assessments
    def create_daily_log(self, athlete_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/athletes/{athlete_id}/logs", payload)

    def list_daily_logs(self, athlete_id: int, limit: int = 180) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/logs", params={"limit": limit})

    def create_assessment(self, athlete_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/athletes/{athlete_id}/assessments", payload)

    def list_assessments(self, athlete_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/assessments")

    # Analytics
    def get_analytics(self, athlete_id: int, days_window: int | None = None) -> dict[str, Any]:
        params = {"days_window": days_window} if days_window else None
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/analytics", params=params)

    # AI Reports
    def generate_ai_report(
        self, athlete_id: int, focus_question: str = "", days_window: int = 30
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/athletes/{athlete_id}/ai-reports",
            {"focus_question": focus_question, "days_window": days_window},
            timeout=90.0,
        )

    def list_ai_reports(self, athlete_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/ai-reports")

    # Plans & Nutrition
    def preview_nutrition(self, athlete_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/plans/nutrition-preview")

    def generate_plan(
        self, athlete_id: int, title: str = "", goal_emphasis: str = ""
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/athletes/{athlete_id}/plans",
            {"title": title, "goal_emphasis": goal_emphasis},
        )

    def list_plans(self, athlete_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/plans")

    # Coach
    def get_coach_overview(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/coach/overview")

    def add_coach_observation(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/coach/observations", payload)

    def list_observations(self, athlete_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/athletes/{athlete_id}/observations")

    def review_plan(self, plan_id: int, status: str, coach_notes: str = "") -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/coach/plans/{plan_id}/review",
            {"status": status, "coach_notes": coach_notes},
        )

    def review_ai_report(self, report_id: int, status: str, coach_notes: str = "") -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/coach/ai-reports/{report_id}/review",
            {"status": status, "coach_notes": coach_notes},
        )

    # PDF Report
    def download_pdf_report(self, athlete_id: int) -> bytes:
        return self._request(
            "GET",
            f"/api/v1/athletes/{athlete_id}/reports/pdf",
            timeout=60.0,
            expect_bytes=True,
        )
