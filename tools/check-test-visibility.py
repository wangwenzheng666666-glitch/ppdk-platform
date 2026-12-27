# -*- coding: utf-8 -*-
"""Can a teacher see what a child answered in a test they sent?"""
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
        return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        return exc.code, None


teacher = call("/api/login/teacher",
               payload={"username": "admin", "password": "admin123"})[1]["token"]

# clean slate for this check
call("/api/dashboard/reset", teacher, {"child_id": None, "confirm": True}, method="POST")

status, test = call("/api/dashboard/tests", teacher, {
    "title": "Visibility check", "question_ids": ["b-2", "b-6"],
    "child_ids": ["child-1"],
})
print("created test:", status, test["test_id"])

child = call("/api/login/child", payload={"user_id": "child-1"})[1]["token"]
lesson = "test-" + test["test_id"]

item = call(f"/api/lessons/{lesson}/items/0", child)[1]
# answer correctly: b-2 shows 6 chairs, answer 6
call("/api/attempts", child,
     {"lesson_id": lesson, "item_id": item["item_id"], "answer": "6"})

report = call("/api/dashboard/children/child-1/report", token=teacher)[1]
print()
print("report.tests :", json.dumps(report["tests"], ensure_ascii=True)[:400])
print()
print("recent_items :", json.dumps(report["recent_items"], ensure_ascii=True)[:300])
print()
print("per_lesson keys:", list(report["per_lesson"].keys()))
print("points:", report["points"], "solved:", report["solved_items"])

# clean up
call("/api/dashboard/tests/" + test["test_id"], teacher, method="DELETE")
call("/api/dashboard/reset", teacher, {"child_id": None, "confirm": True}, method="POST")
