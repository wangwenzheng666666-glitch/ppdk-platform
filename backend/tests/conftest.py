"""Shared test fixtures: every test gets a throw-away SQLite file."""

from __future__ import annotations

import os
import sys

# make ``import backend...`` work when pytest is run from the repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from fastapi.testclient import TestClient

from backend.repositories.db import DEMO_TEACHER_PASSWORD, DEMO_TEACHER_USERNAME

DEMO_TEACHER = DEMO_TEACHER_USERNAME
DEMO_PASSWORD = DEMO_TEACHER_PASSWORD


@pytest.fixture()
def client(monkeypatch, tmp_path):
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("PPDK_DB", str(db_file))

    from backend.main import app
    from backend.repositories import db

    db.init_db()
    db.seed_demo_users()
    with TestClient(app) as c:
        yield c


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def child(client):
    """A signed-in child: the fixture logs in so tests never fake identity."""
    r = client.post("/api/login/child", json={"user_id": "child-1"})
    assert r.status_code == 200, r.text
    return _auth(r.json()["token"])


@pytest.fixture()
def teacher(client):
    """A signed-in teacher, using the real password path."""
    r = client.post(
        "/api/login/teacher",
        json={"username": DEMO_TEACHER, "password": DEMO_PASSWORD},
    )
    assert r.status_code == 200, r.text
    return _auth(r.json()["token"])
