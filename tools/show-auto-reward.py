# -*- coding: utf-8 -*-
"""Show that a correct answer awards points with no teacher involved."""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core import registry  # noqa: E402

BASE = "http://127.0.0.1:8000"


def call(path: str, token: str | None = None, payload: dict | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else {}


token = call("/api/login/child", payload={"user_id": "child-6"})["token"]
before = call("/api/dashboard/me", token)["points"]
print("Zhi Hao before      :", before, "points")

item = call("/api/lessons/picture/items/0", token)
lesson = registry.get("picture")
assert lesson is not None

correct = None
for index in range(lesson.item_count):
    candidate = lesson.item(index)
    if candidate.item_id != item["item_id"]:
        continue
    for choice in candidate.choices:
        if lesson.grade(candidate, choice.value).correct:
            correct = choice.value
assert correct is not None

result = call(
    "/api/attempts",
    token,
    {"lesson_id": "picture", "item_id": item["item_id"], "answer": correct},
)
print("answered correctly  :", result["correct"])
print("awarded by the system:", result["points_awarded"], "points")

after = call("/api/dashboard/me", token)["points"]
print("Zhi Hao after       :", after, "points")
print()
print("No teacher action took place anywhere in this run.")
