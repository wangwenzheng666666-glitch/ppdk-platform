# -*- coding: utf-8 -*-
"""Put the prototype into a realistic demonstration state.

Run against a freshly reset database so the screenshots and the demo video show
progress, a sent test and reward history rather than an empty dashboard.

    python tools/seed-demo.py
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(path: str, method: str = "GET", body: dict | None = None,
         token: str | None = None) -> dict | list:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else {}


def login_teacher() -> str:
    return call("/api/login/teacher", "POST",
                {"username": "admin", "password": "admin123"})["token"]


def login_child(user_id: str) -> str:
    return call("/api/login/child", "POST", {"user_id": user_id})["token"]


def correct_answer(lesson_id: str, item: dict) -> str:
    """Ask the registry for the right choice, so seeding never burns retries."""
    sys.path.insert(0, ".")
    from backend.core import registry  # noqa: E402  (needs the repo on the path)

    lesson = registry.get(lesson_id)
    assert lesson is not None
    wanted = item["item_id"]
    for index in range(lesson.item_count):
        candidate = lesson.item(index)
        if candidate.item_id != wanted:
            continue
        for choice in candidate.choices:
            if lesson.grade(candidate, choice.value).correct:
                return choice.value
    raise RuntimeError(f"no correct answer for {lesson_id}/{wanted}")


def answer_first(lesson_id: str, child_id: str, count: int, start: int = 0) -> int:
    """Answer ``count`` items correctly, beginning at ``start``."""
    token = login_child(child_id)
    done = 0
    item = call(f"/api/lessons/{lesson_id}/items/0", token=token)
    last = min(start + count, item["item_count"])
    for index in range(start, last):
        item = call(f"/api/lessons/{lesson_id}/items/{index}", token=token)
        answer = correct_answer(lesson_id, item)
        result = call("/api/attempts", "POST",
                      {"lesson_id": lesson_id, "item_id": item["item_id"],
                       "answer": answer}, token=token)
        if result.get("correct"):
            done += 1
    return done


def main() -> None:
    try:
        teacher = login_teacher()
    except urllib.error.HTTPError as exc:
        raise SystemExit(
            f"teacher sign-in failed ({exc.code}). Is the backend running with a "
            f"seeded database?"
        ) from exc

    # progress: Adi finishes shapes (so one chapter shows as completed) and
    # answers two counting items, leaving the first for the live capture;
    # Mei Ling answers one shape
    print("Adi answered",
          answer_first("shapes", "child-1", 99), "shapes items (all of them)")
    print("Adi answered", answer_first("counting", "child-1", 2, start=1),
          "counting items")
    print("Mei Ling answered", answer_first("shapes", "child-2", 1), "shapes items")

    # one manual reward so the history is not empty
    call("/api/dashboard/rewards", "POST",
         {"child_id": "child-1", "points": 15, "reason": "Great effort this week"},
         token=teacher)
    print("gave Adi a 15 point reward")

    # a test from the second bank: three questions of the teacher's choosing,
    # sent to two children. This is what makes "From your teacher" appear.
    if not call("/api/dashboard/tests", token=teacher):
        bank = call("/api/dashboard/bank", token=teacher)
        chosen = [bank[0]["question_id"], bank[1]["question_id"], bank[8]["question_id"]]
        created = call("/api/dashboard/tests", "POST",
                       {"title": "Week 1 check", "question_ids": chosen,
                        "child_ids": ["child-1", "child-2"]}, token=teacher)
        print(f"sent test '{created['title']}' ({created['question_count']} questions) "
              f"to {len(created['recipients'])} children")
    else:
        print("a test already exists")

    report = call("/api/dashboard/reports", token=teacher)
    totals = report["totals"]
    print()
    print("--- state ---")
    print(f"children {totals['children']}  tests {totals['tests']}  "
          f"sent {totals['sent']}  points {totals['points_awarded']}")
    for row in report["children"]:
        print(f"  {row['name']:9s} {row['points']:3d} pts  "
              f"{row['solved_items']}/{row['total_items']} ({row['percent']}%)  "
              f"tests {row['tests_complete']}/{row['test_count']}")


if __name__ == "__main__":
    main()
