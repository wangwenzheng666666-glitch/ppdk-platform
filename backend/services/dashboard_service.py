"""Dashboard Service.

Assignment 1, Table 2: *"Coordinate task assignment and tracking; assemble
progress, reward summaries and reports for teachers."*

That is exactly what lives here. The API layer only validates input and shapes
the response; the rules about what "assigned", "in progress" and "completed"
mean are in this module.
"""

from __future__ import annotations

from ..core import registry
from ..repositories import (
    assignment_repo,
    progress_repo,
    reward_event_repo,
    reward_repo,
    user_repo,
)
from . import progress_service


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
# assignment
# --------------------------------------------------------------------------
def assign(child_id: str, lesson_id: str, assigned_by: str,
           note: str | None = None) -> dict:
    """Set an activity as a task for one child."""
    _require_child(child_id)
    _require_lesson(lesson_id)
    record = assignment_repo.assign(child_id, lesson_id, assigned_by, note)
    return _assignment_view(record, child_id)


def unassign(child_id: str, lesson_id: str) -> bool:
    _require_child(child_id)
    return assignment_repo.remove(child_id, lesson_id)


def assignments_for_child(child_id: str) -> list[dict]:
    """The child's own task list, with how far through each one they are."""
    _require_child(child_id)
    progress = progress_service.summary(child_id)
    return [
        _assignment_view(a, child_id, progress.get(a.lesson_id))
        for a in assignment_repo.for_child(child_id)
    ]


def _assignment_view(record, child_id: str, progress: dict | None = None) -> dict:
    lesson = registry.get(record.lesson_id)
    if progress is None:
        progress = progress_service.summary(child_id).get(record.lesson_id, {})
    solved = progress.get("solved", 0)
    total = progress.get("total", lesson.item_count if lesson else 0)
    if total and solved >= total:
        status = "completed"
    elif solved > 0:
        status = "in_progress"
    else:
        status = "not_started"
    return {
        "assignment_id": record.assignment_id,
        "child_id": record.child_id,
        "lesson_id": record.lesson_id,
        "lesson_title": lesson.title if lesson else record.lesson_id,
        "assigned_by": record.assigned_by,
        "assigned_at": record.assigned_at,
        "note": record.note,
        "solved": solved,
        "total": total,
        "percent": round(solved / total * 100) if total else 0,
        "status": status,
    }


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


def children_overview() -> list[dict]:
    """One row per child: completion against every activity plus points."""
    rows = []
    for child in user_repo.list_children():
        per_lesson = progress_service.summary(child.user_id)
        overall = progress_service.overall(child.user_id)
        assignments = assignment_repo.for_child(child.user_id)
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
                "assigned_count": len(assignments),
                "assigned_completed": sum(
                    1
                    for a in assignments
                    if _assignment_view(a, child.user_id, per_lesson.get(a.lesson_id))
                    ["status"] == "completed"
                ),
            }
        )
    return rows


def _prompt_index() -> dict[tuple[str, str], str]:
    """item id -> the question a teacher would recognise, for every activity."""
    index: dict[tuple[str, str], str] = {}
    for lesson in registry.all_lessons():
        for i in range(lesson.item_count):
            item = lesson.item(i)
            index[(lesson.lesson_id, item.item_id)] = item.prompt
    return index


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
        "assignments": assignments_for_child(child_id),
        "recent_items": [
            {
                "lesson_id": e.lesson_id,
                "item_id": e.item_id,
                # a teacher reads "How many apples?", not "c-1"
                "prompt": prompts.get((e.lesson_id, e.item_id), e.item_id),
                "attempts": e.attempts,
                "solved": e.solved,
                "final_answer": e.final_answer,
                "updated_at": e.updated_at,
            }
            for e in recent_items
        ],
        "reward_history": reward_history(child_id),
    }


def summary_report() -> dict:
    """A class-level report: who is behind, what is assigned, what is complete."""
    rows = children_overview()
    assignments = []
    for child in rows:
        for a in assignments_for_child(child["child_id"]):
            assignments.append(a)

    return {
        "children": rows,
        "assignments": assignments,
        "totals": {
            "children": len(rows),
            "assignments": len(assignments),
            "completed_assignments": sum(
                1 for a in assignments if a["status"] == "completed"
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
    """Clear recorded answers, rewards and tasks.

    A demonstration needs a clean slate — "reset the demo" — and a teacher
    fixing a mistake needs the same thing for one child. Accounts are never
    removed: this deletes what was recorded *about* a child, not the child.
    """
    if child_id is not None:
        _require_child(child_id)

    return {
        "scope": child_id or "all",
        "answers_deleted": progress_repo.clear(child_id),
        "rewards_deleted": reward_repo.clear(child_id),
        "reward_events_deleted": reward_event_repo.clear(child_id),
        "assignments_deleted": assignment_repo.clear(child_id),
    }
