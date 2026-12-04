# -*- coding: utf-8 -*-
"""Answer the first question of a child's test, the way a child would.

Used to confirm from the outside that a right answer is marked right.
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core import registry  # noqa: E402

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


child = call("/api/login/child", payload={"user_id": "child-1"})["token"]
chapters = call("/api/lessons/chapters", child)
own = [c for c in chapters if c["chapter_id"] == "ch-teacher"]
if not own:
    raise SystemExit("this child holds no test")

lesson_id = own[0]["lessons"][0]["lesson_id"]
item = call(f"/api/lessons/{lesson_id}/items/0", child)

bank = registry.get("bank")
assert bank is not None
question = bank.by_id(item["item_id"])
assert question is not None
correct = next(
    c.value for c in question.choices if bank.grade(question, c.value).correct
)

print(f"question : {item['prompt']}")
print(f"picture  : {len(item['visual'] or '')} objects")
print(f"choices  : {[c['value'] for c in item['choices']]}")
print(f"answering: {correct}")

result = call(
    "/api/attempts",
    child,
    {"lesson_id": lesson_id, "item_id": item["item_id"], "answer": correct},
)
print(f"verdict  : {'correct' if result['correct'] else 'WRONG'}"
      f"  (+{result['points_awarded']} points)")
