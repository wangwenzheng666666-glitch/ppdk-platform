"""Lesson listing and item delivery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import current_user
from ..core import registry
from ..models.entities import User

router = APIRouter(prefix="/api/lessons", tags=["lessons"])


@router.get("")
def list_lessons(user: User = Depends(current_user)) -> list[dict]:
    """Every discovered activity, with its item count."""
    return [
        {
            "lesson_id": lesson.lesson_id,
            "title": lesson.title,
            "skill": lesson.skill,
            "item_count": lesson.item_count,
        }
        for lesson in registry.all_lessons()
    ]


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
