"""Shared test fixtures: every test gets a throw-away SQLite file."""

from __future__ import annotations

import os
import sys
import tempfile

# make ``import backend...`` work when pytest is run from the repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from fastapi.testclient import TestClient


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


@pytest.fixture()
def child():
    return {"X-User-Id": "child-1"}


@pytest.fixture()
def teacher():
    return {"X-User-Id": "teacher-1"}
