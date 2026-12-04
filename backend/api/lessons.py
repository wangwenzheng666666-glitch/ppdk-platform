"""Lesson listing and item delivery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import current_user
from ..core import registry
from ..models.entities import User
from ..services import lesson_service, test_service

router = APIRouter(prefix="/api/lessons", tags=["lessons"])

TEACHER_CHAPTER = {
    "chapter_id": "ch-teacher",
    "title": "From your teacher",
    "number": 0,
    "order": 90,
}


@router.get("")
def list_lessons(user: User = Depends(current_user)) -> list[dict]:
    """Every activity this user can start.

    The curriculum, then the tests sent to this child. A test is one activity,
    which is why it appears here and not only in the chapter listing.
    """
    out = [
        {
            "lesson_id": lesson.lesson_id,
            "title": lesson.title,
            "skill": lesson.skill,
            "item_count": lesson.item_count,
            "chapter_id": lesson.chapter_id,
            "chapter_title": lesson.chapter_title,
            "chapter_order": lesson.chapter_order,
        }
        for lesson in registry.all_lessons()
        if lesson.item_count > 0 and not getattr(lesson, "hidden", False)
    ]
    if user.role == "child":
        for test in test_service.assigned_tests(user.user_id):
            out.append(
                {
                    "lesson_id": test["lesson_id"],
                    "title": test["title"],
                    "skill": "test",
                    "item_count": test["total"],
                    "chapter_id": TEACHER_CHAPTER["chapter_id"],
                    "chapter_title": TEACHER_CHAPTER["title"],
                    "chapter_order": TEACHER_CHAPTER["order"],
                }
            )
    return out


@router.get("/chapters")
def list_chapters(user: User = Depends(current_user)) -> list[dict]:
    """The practice screen, grouped: the curriculum, then sent tests.

    The curriculum is the same for everyone. The teacher's chapter exists only
    for a child who currently holds a test, so a child who was sent nothing sees
    exactly the built-in chapters and nothing else.
    """
    chapters = [dict(c) for c in registry.chapters()]

    if user.role == "child":
        tests = test_service.assigned_tests(user.user_id)
        if tests:
            chapters.append(
                {
                    "chapter_id": TEACHER_CHAPTER["chapter_id"],
                    "title": TEACHER_CHAPTER["title"],
                    "order": TEACHER_CHAPTER["order"],
                    "number": len(chapters) + 1,
                    "item_count": sum(t["total"] for t in tests),
                    "lessons": [
                        {
                            "lesson_id": t["lesson_id"],
                            "title": t["title"],
                            "skill": "test",
                            "item_count": t["total"],
                            "lesson_order": index,
                        }
                        for index, t in enumerate(tests)
                    ],
                }
            )
    return chapters


@router.get("/{lesson_id}/items/{index}")
def get_item(lesson_id: str, index: int, user: User = Depends(current_user)) -> dict:
    try:
        lesson = lesson_service.resolve(lesson_id, user.user_id)
    except lesson_service.LessonNotVisible:
        # a test the child was not sent must look like it does not exist
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown lesson {lesson_id!r}")
    if lesson is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown lesson {lesson_id!r}")
    if not 0 <= index < lesson.item_count:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"index {index} out of range 0..{lesson.item_count - 1}",
        )
    item = lesson.item(index)
    return {
        "lesson_id": lesson.lesson_id,
        "lesson_title": lesson.title,
        "chapter_id": getattr(lesson, "chapter_id", ""),
        "chapter_title": getattr(lesson, "chapter_title", ""),
        "index": index,
        "item_count": lesson.item_count,
        "item_id": item.item_id,
        "prompt": item.prompt,
        "audio": item.audio,
        # the stimulus the question is about: things to count, a picture, etc.
        "visual": item.visual,
        "choices": [
            {
                "value": c.value,
                "label": c.label,
                "glyph": c.glyph,
                "audio": c.audio,
                "image": c.image,
            }
            for c in item.choices
        ],
    }
