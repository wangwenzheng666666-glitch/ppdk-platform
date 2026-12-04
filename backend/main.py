"""PPDK backend entry point.

Run locally:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import assignments, attempts, dashboard, lessons, login, me
from .core import registry
from .repositories import db
from .services.attempt_service import MAX_RETRIES


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    db.seed_demo_users()
    registry.discover()
    yield


app = FastAPI(
    title="PPDK Learning Platform API",
    version="1.0.0",
    description="Prototype backend for the PPDK digital learning platform.",
    lifespan=lifespan,
)

# the Vite dev server runs on a different origin during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(lessons.router)
app.include_router(attempts.router)
app.include_router(dashboard.router)
app.include_router(login.router)
app.include_router(assignments.router)
app.include_router(me.router)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "lessons": len(registry.all_lessons()),
        "max_retries": MAX_RETRIES,
    }
