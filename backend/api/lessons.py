"""Lesson listing and item delivery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import current_user
from ..core import registry
from ..models.entities import User

router = APIRouter(prefix="/api/lessons", tags=["lessons"])


@router.get("")
def list_lessons(user: User = Depends(current_user)) -> list[dict]:
    """Every discovered activity that actually has questions, with its chapter."""
    return [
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
        # an activity with no items cannot be started, so it is not listed.
        # This is how the teacher's own chapter appears once they write a
        # question and disappears again when the last one is deleted.
        if lesson.item_count > 0
    ]


@router.get("/chapters")
def list_chapters(user: User = Depends(current_user)) -> list[dict]:
    """The curriculum grouping the practice screen shows.

    Returned separately from the flat list so a client can render either a
    chapter view or a flat picker without reassembling the structure itself.
    """
    return registry.chapters()


@router.get("/{lesson_id}/items/{index}")
def get_item(lesson_id: str, index: int, user: User = Depends(current_user)) -> dict:
    lesson = registry.get(lesson_id)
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
        "chapter_id": lesson.chapter_id,
        "chapter_title": lesson.chapter_title,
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
