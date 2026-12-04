# -*- coding: utf-8 -*-
"""Exercise the teacher-authored question flow end to end."""
import json
import urllib.error
import urllib.request

B = "http://127.0.0.1:8000"


def call(path, token=None, payload=None, method=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(B + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
        return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        return {"__status": exc.code, "detail": exc.read().decode()[:120]}


teacher = call("/api/login/teacher", payload={"username": "admin", "password": "admin123"})["token"]

print("chapters before:", [(c["number"], c["title"], c["item_count"]) for c in call("/api/lessons/chapters", teacher)])

created = call(
    "/api/dashboard/questions",
    teacher,
    {
        "prompt": "What colour is the sky?",
        "answer": "Blue",
        "distractor_a": "Red",
        "distractor_b": "Green",
        "visual": "☁️",
    },
)
print("created:", created["question_id"], "|", created["prompt"], created["choices"])

bad = call(
    "/api/dashboard/questions",
    teacher,
    {"prompt": "Same answers", "answer": "Red", "distractor_a": "red", "distractor_b": "Blue"},
)
print("duplicate answers rejected:", bad.get("__status"))

print("chapters after :", [(c["number"], c["title"], c["item_count"]) for c in call("/api/lessons/chapters", teacher)])

child = call("/api/login/child", payload={"user_id": "child-1"})["token"]
item = call("/api/lessons/teacher/items/0", child)
print("child sees item :", item["prompt"], "| choices:", [c["value"] for c in item["choices"]])

for choice in item["choices"]:
    result = call(
        "/api/attempts",
        child,
        {"lesson_id": "teacher", "item_id": item["item_id"], "answer": choice["value"]},
    )
    if result.get("correct"):
        print("answered        :", choice["value"], "-> correct, +", result["points_awarded"])
        break

print("delete          :", call(f"/api/dashboard/questions/{created['question_id']}", teacher, method="DELETE") or "204")
print("chapters final  :", [(c["number"], c["title"], c["item_count"]) for c in call("/api/lessons/chapters", teacher)])
