# -*- coding: utf-8 -*-
"""Probe the awkward cases that a happy-path test would miss."""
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

print("=== a test sent to a child who does not exist ===")
status, body = call("/api/dashboard/tests", teacher,
                    {"title": "Ghost", "question_ids": ["b-1"],
                     "child_ids": ["child-999"]})
if status == 201:
    print(f"  status 201  <- accepted a ghost recipient")
    print(f"  recipients: {body['recipients']}")
    call("/api/dashboard/tests/" + body["test_id"], teacher, method="DELETE")
else:
    print(f"  status {status}  (rejected, good)")

print()
print("=== the same question in two tests: does it pay twice? ===")
child = call("/api/login/child", payload={"user_id": "child-4"})[1]["token"]

_, first = call("/api/dashboard/tests", teacher,
                {"title": "A", "question_ids": ["b-2"], "child_ids": ["child-4"]})
status, res = call("/api/attempts", child,
                   {"lesson_id": "test-" + first["test_id"], "item_id": "b-2",
                    "answer": "3"})
print(f"  in test A : {status} points={res['points_awarded'] if res else None}")

_, second = call("/api/dashboard/tests", teacher,
                 {"title": "B", "question_ids": ["b-2"], "child_ids": ["child-4"]})
status, res = call("/api/attempts", child,
                   {"lesson_id": "test-" + second["test_id"], "item_id": "b-2",
                    "answer": "3"})
print(f"  in test B : {status} points={res['points_awarded'] if res else None}")

for tid in (first["test_id"], second["test_id"]):
    call("/api/dashboard/tests/" + tid, teacher, method="DELETE")

print()
print("=== recall while the child is mid-test ===")
_, live = call("/api/dashboard/tests", teacher,
               {"title": "Mid", "question_ids": ["b-6", "b-7"],
                "child_ids": ["child-4"]})
lesson = "test-" + live["test_id"]
print("  item 0 before recall:", call(f"/api/lessons/{lesson}/items/0", child)[0])
call("/api/dashboard/tests/" + live["test_id"] + "/recall", teacher,
     {"child_id": "child-4"})
print("  item 1 after recall :", call(f"/api/lessons/{lesson}/items/1", child)[0],
      "<- 404 expected")
call("/api/dashboard/tests/" + live["test_id"], teacher, method="DELETE")

print()
print("=== an empty title, and a very long one ===")
status, body = call("/api/dashboard/tests", teacher,
                    {"title": "   ", "question_ids": ["b-1"],
                     "child_ids": ["child-1"]})
print(f"  blank title -> {status}, stored as {body['title']!r}" if body else f"  blank title -> {status}")
if status == 201:
    call("/api/dashboard/tests/" + body["test_id"], teacher, method="DELETE")
status, _ = call("/api/dashboard/tests", teacher,
                 {"title": "x" * 200, "question_ids": ["b-1"],
                  "child_ids": ["child-1"]})
print(f"  title of 200 chars -> {status} (422 expected)")
