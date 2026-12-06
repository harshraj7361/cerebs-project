# Athlete Performance Analysis & AI Training Recommendation System

A full-stack, Python-powered performance management platform for **Mental Athletes (Chess)** and **Physical Sports Athletes**, built with **FastAPI**, **SQLAlchemy (SQLite)**, **Pandas / NumPy / SciPy**, **Plotly**, **Matplotlib + ReportLab**, **Streamlit**, and the **Cerebras AI API**.

---

## Key Capabilities

- **Role-Based Authentication & Security**: JWT authentication with separate `athlete` and `coach` roles, bcrypt password hashing, and strict access boundaries.
- **Category-Separated Analytics (Chess vs. Physical)**:
  - **Chess Athletes**: FIDE rating snapshot, puzzle accuracy, calculation depth, focus endurance, win rate, blunder rate, and screen-break hygiene.
  - **Physical Athletes**: Estimated VO2 max, HRV, resting heart rate, endurance distance, sprint speed, strength index, and mobility score.
  - Statistical linear regression trends (`scipy.stats.linregress`), lifestyle-to-performance Pearson correlations (`scipy.stats.pearsonr`), period-over-period comparisons, and automated risk flags (sleep deficit/irregularity, insufficient recovery, ACWR training overload, inconsistent nutrition/hydration, cognitive screen strain).
- **Cerebras AI Integration (12-Section Structured Reports)**:
  - Uses configurable `CEREBRAS_API_KEY`, `CEREBRAS_BASE_URL`, `CEREBRAS_MODEL`, and `CEREBRAS_TIMEOUT_SECONDS` from `.env` (never exposed to frontend code).
  - Validates AI output strictly through Pydantic (`StructuredAIReportPayload`).
  - Explicitly flags insufficient data & assumptions and falls back gracefully to a deterministic statistical report if the API key is missing, times out, or fails.
- **Personalized Training, Nutrition & Recovery Planner**:
  - Generates 7-day schedules tailored to Chess cognitive endurance or Physical conditioning.
  - Computes BMR, TDEE, training-day vs. rest-day calories/macros, meal timing, and hydration, with clear disclaimers distinguishing estimated athletic guidance from medical prescriptions.
- **Coach Command Dashboard & PDF Reporting**:
  - Roster triage (`NEEDS ATTENTION`, `MONITOR`, `ON TRACK`), coach observations, and approval workflows for training plans and AI reports.
  - One-click downloadable **PDF Performance Report** rendered with Matplotlib trend charts and ReportLab.

---

## Project Structure

```text
cerebras-project/
├── .env.example
├── requirements.txt
├── README.md
├── backend/
│   └── app/
│       ├── main.py                  # FastAPI entrypoint & SQLite startup seeding
│       ├── core/                    # Config (.env) & JWT/bcrypt security
│       ├── db/                      # SQLAlchemy models, session, sample seeder
│       ├── schemas/                 # Pydantic validation models
│       ├── services/                # Analytics, Nutrition, Training, Cerebras AI, PDF
│       └── api/routes/              # REST endpoints (/api/v1/...)
├── frontend/
│   ├── streamlit_app.py             # Multi-module Streamlit UI
│   ├── api_client.py                # Authenticated HTTP client to FastAPI
│   ├── charts.py                    # Interactive Plotly visualizations
│   └── views/                       # 9 UI modules (Auth, Profile, Entry, Analytics, AI, Planner, Progress, Coach, PDF)
└── tests/                           # Automated pytest suite
```

---

## Setup & Installation

1. **Create and activate a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   Copy `.env.example` to `.env` and add your Cerebras API key:
   ```bash
   copy .env.example .env
   ```
   Edit `.env`:
   ```env
   SECRET_KEY=replace-with-a-strong-random-secret
   CEREBRAS_API_KEY=your-actual-cerebras-api-key
   CEREBRAS_MODEL=llama3.1-8b
   ```

---

## Running the Application

Start **both** the FastAPI backend and the Streamlit frontend in separate terminals:

### 1. Start the FastAPI Backend
```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive API docs: `http://127.0.0.1:8000/docs`
- On first startup, SQLite (`athlete_performance.db`) is automatically initialized and seeded with realistic sample data for both Chess and Physical athletes.

### 2. Start the Streamlit Frontend
```bash
python -m streamlit run frontend/streamlit_app.py --server.port 8501
```
- Open `http://localhost:8501` in your browser.

---

## Sample Demo Credentials

| Role | Email | Password | Profile |
|---|---|---|---|
| Coach | `coach@apexathletics.com` | `coach123` | Manages all athletes |
| Chess Athlete | `aarav.chess@apexathletics.com` | `athlete123` | Classical & Rapid Chess (30 days history) |
| Chess Athlete (Flags) | `sofia.chess@apexathletics.com` | `athlete123` | Rapid & Blitz Chess (sleep/hydration flags) |
| Physical Athlete | `marcus.track@apexathletics.com` | `athlete123` | Track & Field 1500m/5K (30 days history) |
| Physical Athlete (Overload) | `priya.tennis@apexathletics.com` | `athlete123` | Competitive Tennis (overload flags) |

---

## Running Automated Tests

```bash
python -m pytest -v
```
