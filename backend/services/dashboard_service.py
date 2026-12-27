"""Dashboard Service.

Assignment 1, Table 2: *"Coordinate task assignment and tracking; assemble
progress, reward summaries and reports for teachers."*

That is what lives here: what a test is, who holds it, and the reports a teacher
reads. The API layer only validates input and shapes the response.
"""

from __future__ import annotations

from ..core import registry
from ..repositories import (
    progress_repo,
    reward_event_repo,
    reward_repo,
    test_repo,
    user_repo,
)
from . import progress_service, test_service


class UnknownChild(LookupError):
    pass


class UnknownLesson(LookupError):
    pass


def _require_child(child_id: str) -> None:
    child = user_repo.get(child_id)
    if child is None or child.role != "child":
        raise UnknownChild(child_id)


def _require_lesson(lesson_id: str):
    lesson = registry.get(lesson_id)
    if lesson is None:
        raise UnknownLesson(lesson_id)
    return lesson


# --------------------------------------------------------------------------
# progress rollup
# --------------------------------------------------------------------------
def chapter_view(per_lesson: dict) -> list[dict]:
    """Completion rolled up to the chapters the child's screen is organised by.

    The teacher dashboard and the practice screen then talk about the same
    units, rather than the dashboard showing a flat list of activities that
    does not match what the child sees.
    """
    chapters = []
    for chapter in registry.chapters():
        lessons = []
        for lesson in chapter["lessons"]:
            row = per_lesson.get(lesson["lesson_id"], {})
            solved = row.get("solved", 0)
            total = lesson["item_count"]
            lessons.append(
                {
                    "lesson_id": lesson["lesson_id"],
                    "title": lesson["title"],
                    "skill": lesson["skill"],
                    "solved": solved,
                    "total": total,
                    "percent": round(solved / total * 100) if total else 0,
                }
            )
        solved = sum(l["solved"] for l in lessons)
        total = sum(l["total"] for l in lessons)
        chapters.append(
            {
                "chapter_id": chapter["chapter_id"],
                "number": chapter["number"],
                "title": chapter["title"],
                "solved": solved,
                "total": total,
                "percent": round(solved / total * 100) if total else 0,
                "lessons": lessons,
            }
        )
    return chapters


# --------------------------------------------------------------------------
# rewards
# --------------------------------------------------------------------------
def award_bonus(child_id: str, points: int, reason: str, awarded_by: str) -> dict:
    """Teacher-managed reward: add points and keep the reason.

    Points can only be added. Taking points away from a child with special
    needs is not a capability this product should offer, so the API rejects it
    rather than the interface hiding it.
    """
    _require_child(child_id)
    if points <= 0:
        raise ValueError("points must be a positive number")
    if not reason.strip():
        raise ValueError("a reason is required for a manual reward")
    reward_event_repo.log(child_id, points, reason.strip(), awarded_by)
    total = reward_repo.add_points(child_id, points).points
    return {"child_id": child_id, "points_awarded": points, "reward_total": total}


def reward_history(child_id: str, limit: int = 10) -> list[dict]:
    _require_child(child_id)
    return [
        {
            "points": e.points,
            "reason": e.reason,
            "awarded_by": e.awarded_by,
            "awarded_at": e.awarded_at,
        }
        for e in reward_event_repo.for_child(child_id, limit)
    ]


# --------------------------------------------------------------------------
# overview and reports
# --------------------------------------------------------------------------
def children_overview() -> list[dict]:
    """One row per child: completion against every activity plus points."""
    rows = []
    for child in user_repo.list_children():
        per_lesson = progress_service.summary(child.user_id)
        overall = progress_service.overall(child.user_id)
        tests = test_service.assigned_tests(child.user_id)
        rows.append(
            {
                "child_id": child.user_id,
                "name": child.name,
                "avatar": child.avatar,
                "points": reward_repo.get(child.user_id).points,
                "solved_items": overall["solved"],
                "total_items": overall["total"],
                "percent": overall["percent"],
                "per_lesson": per_lesson,
                "per_chapter": chapter_view(per_lesson),
                "test_count": len(tests),
                "tests_complete": sum(1 for t in tests if t["complete"]),
            }
        )
    return rows


def report(child_id: str) -> dict:
    """Everything a teacher report needs about one child."""
    _require_child(child_id)
    child = user_repo.get(child_id)
    assert child is not None
    per_lesson = progress_service.summary(child_id)
    overall = progress_service.overall(child_id)
    entries = progress_service.for_child(child_id)
    prompts = _prompt_index()

    recent_items = sorted(
        entries, key=lambda e: e.updated_at or "", reverse=True
    )[:10]

    return {
        "child_id": child_id,
        "name": child.name,
        "points": reward_repo.get(child_id).points,
        "solved_items": overall["solved"],
        "total_items": overall["total"],
        "percent": overall["percent"],
        "per_lesson": per_lesson,
        "per_chapter": chapter_view(per_lesson),
        "tests": test_service.assigned_tests(child_id),
        "recent_items": [
            {
                "lesson_id": e.lesson_id,
                "item_id": e.item_id,
                # a teacher reads "How many apples?", not "c-1"
                "prompt": _prompt_for(e.lesson_id, e.item_id, prompts),
                "attempts": e.attempts,
                "solved": e.solved,
                "final_answer": e.final_answer,
                "updated_at": e.updated_at,
            }
            for e in recent_items
        ],
        "reward_history": reward_history(child_id),
    }


def _prompt_for(
    lesson_id: str, item_id: str, index: dict[tuple[str, str], str]
) -> str:
    """The question a teacher would recognise, or the id as a last resort.

    A sent test is not in the registry — it is assembled from the bank at run
    time — so its questions were missing from the index and the record showed
    "b-2" where the teacher should read "How many chairs can you see in the
    picture?".
    """
    prompt = index.get((lesson_id, item_id))
    if prompt:
        return prompt
    bank = registry.get("bank")
    if bank is not None and lesson_id.startswith("test-"):
        item = bank.by_id(item_id)
        if item is not None:
            return item.prompt
    return item_id


def _prompt_index() -> dict[tuple[str, str], str]:
    """item id -> the question a teacher would recognise, for every activity."""
    index: dict[tuple[str, str], str] = {}
    for lesson in registry.all_lessons():
        for i in range(lesson.item_count):
            item = lesson.item(i)
            index[(lesson.lesson_id, item.item_id)] = item.prompt
    return index


def summary_report() -> dict:
    """A class-level report: who is behind, what was sent, what is complete."""
    rows = children_overview()
    tests = test_service.all_tests()

    return {
        "children": rows,
        "tests": tests,
        "totals": {
            "children": len(rows),
            "tests": len(tests),
            "sent": sum(
                1 for t in tests for r in t["recipients"] if r["active"]
            ),
            "points_awarded": sum(r["points"] for r in rows),
        },
        "recent_rewards": [
            {
                "child_id": e.child_id,
                "points": e.points,
                "reason": e.reason,
                "awarded_by": e.awarded_by,
                "awarded_at": e.awarded_at,
            }
            for e in reward_event_repo.recent(10)
        ],
    }


# --------------------------------------------------------------------------
# data reset
# --------------------------------------------------------------------------
def reset(child_id: str | None = None) -> dict:
    """Clear recorded answers, rewards and sent work.

    A demonstration needs a clean slate — "reset the demo" — and a teacher
    fixing a mistake needs the same thing for one child. Accounts are never
    removed: this deletes what was recorded *about* a child, not the child.
    """
    if child_id is not None:
        _require_child(child_id)

    tests_deleted = 0
    if child_id is None:
        tests_deleted = len(test_repo.list_tests())
        for record in test_repo.list_tests():
            test_repo.delete(record.test_id)
    else:
        for record in test_repo.active_tests_for_child(child_id):
            if test_repo.recall(record.test_id, child_id):
                tests_deleted += 1

    return {
        "scope": child_id or "all",
        "answers_deleted": progress_repo.clear(child_id),
        "rewards_deleted": reward_repo.clear(child_id),
        "reward_events_deleted": reward_event_repo.clear(child_id),
        "tests_deleted": tests_deleted,
    }
