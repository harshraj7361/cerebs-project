"""FastAPI application entrypoint, startup initialization, and route registration."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import ai, analytics, athletes, auth, coach, logs, plans, reports
from backend.app.core.config import get_settings
from backend.app.db.seed import seed_database
from backend.app.db.session import SessionLocal, init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite schema and seed realistic sample data on first startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Full-stack Athlete Performance Analysis & AI Training Recommendation System "
        "supporting Mental (Chess) and Physical Sports athletes."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Lightweight health check endpoint."""
    return {"status": "ok", "app": settings.APP_NAME}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(athletes.router, prefix="/api/v1")
app.include_router(logs.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(plans.router, prefix="/api/v1")
app.include_router(coach.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
