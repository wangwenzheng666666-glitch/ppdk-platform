# -*- coding: utf-8 -*-
"""Put the prototype into a realistic demonstration state.

Run against a freshly reset database so the screenshots and the demo video show
assignments, progress and reward history rather than an empty dashboard.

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
    """Answer ``count`` items correctly, beginning at ``start``.

    The first item of an activity is deliberately left alone in some demos so
    the capture scripts can answer it live and show "+10 points".
    """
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

    # tasks: two for Adi, one for Mei Ling
    for child_id, lesson_id, note in (
        ("child-1", "shapes", "Practise before Friday"),
        ("child-1", "literacy", None),
        ("child-2", "counting", "Finish this one"),
    ):
        call("/api/dashboard/assignments", "POST",
             {"child_id": child_id, "lesson_id": lesson_id, "note": note},
             token=teacher)
        print(f"assigned {lesson_id} -> {child_id}")

    # progress: Adi finishes shapes (so one task shows as completed), answers two
    # counting items while leaving the first for the live capture; Mei Ling one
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

    # the teacher's own questions, kept in their own chapter. Only seeded once,
    # because running this script twice should not duplicate them.
    existing = call("/api/dashboard/questions", token=teacher)
    if not existing:
        for prompt, answer, a, b, visual in (
            ("What colour is the sky?", "Blue", "Red", "Green", "\u2601\uFE0F"),
            ("Which one says woof?", "Dog", "Cat", "Cow", "\U0001F436"),
        ):
            call("/api/dashboard/questions", "POST",
                 {"prompt": prompt, "answer": answer, "distractor_a": a,
                  "distractor_b": b, "visual": visual}, token=teacher)
        print("added 2 questions of the teacher's own")
    else:
        print(f"teacher already has {len(existing)} own questions")

    report = call("/api/dashboard/reports", token=teacher)
    totals = report["totals"]
    print()
    print("--- state ---")
    print(f"children {totals['children']}  tasks {totals['assignments']}  "
          f"completed {totals['completed_assignments']}  "
          f"points {totals['points_awarded']}")
    for row in report["children"]:
        print(f"  {row['name']:9s} {row['points']:3d} pts  "
              f"{row['solved_items']}/{row['total_items']} ({row['percent']}%)  "
              f"tasks {row['assigned_completed']}/{row['assigned_count']}")


if __name__ == "__main__":
    main()
