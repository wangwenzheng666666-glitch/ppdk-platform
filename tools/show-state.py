# -*- coding: utf-8 -*-
"""Print what a teacher would see right now."""
import json
import urllib.request

B = "http://127.0.0.1:8000"


def call(path, token=None, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(B + path, data=data)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


token = call("/api/login/teacher", payload={"username": "admin", "password": "admin123"})["token"]
report = call("/api/dashboard/reports", token=token)

print("children:", report["totals"]["children"],
      "| tests:", report["totals"]["tests"],
      "| sends:", report["totals"]["sent"],
      "| points:", report["totals"]["points_awarded"])
for row in report["children"]:
    print(f"  {row['name']:9s} {row['points']:3d} pts  "
          f"{row['solved_items']}/{row['total_items']}  "
          f"tests {row['tests_complete']}/{row['test_count']}")
print()
for test in report["tests"]:
    held = [r["child_id"] for r in test["recipients"] if r["active"]]
    print(f"  test '{test['title']}' {test['question_count']} questions -> {held}")
