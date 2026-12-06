# -*- coding: utf-8 -*-
"""Clear everything through the API, then show the state a demo would start in."""
import json
import urllib.request

B = "http://127.0.0.1:8000"


def call(path, token=None, payload=None, method=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(B + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read()
    return json.loads(raw) if raw else None


teacher = call("/api/login/teacher",
               payload={"username": "admin", "password": "admin123"})["token"]

before = call("/api/dashboard/reports", token=teacher)
print("before: points", before["totals"]["points_awarded"],
      "| tests", before["totals"]["tests"],
      "| answered", sum(r["solved_items"] for r in before["children"]))

cleared = call("/api/dashboard/reset", teacher,
               {"child_id": None, "confirm": True}, method="POST")
print("cleared:", cleared)

after = call("/api/dashboard/reports", token=teacher)
print("after : points", after["totals"]["points_awarded"],
      "| tests", after["totals"]["tests"],
      "| answered", sum(r["solved_items"] for r in after["children"]))
for row in after["children"]:
    print(f"   {row['name']:9s} {row['points']:3d} pts  {row['solved_items']}/{row['total_items']}")
