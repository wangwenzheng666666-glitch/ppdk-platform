"""Activity registry.

A lesson becomes available to the API simply by existing: the registry
discovers every sub-package of ``core.lessons`` at import time, and each of
them registers its class through the ``@register`` decorator.

Consequence (this is the extensibility evidence): adding a new activity means
adding one folder under ``core/lessons``.  No existing file is edited.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import Iterator

from ..contracts import Lesson

_REGISTRY: dict[str, Lesson] = {}
_discovered = False


def register(cls: type[Lesson]) -> type[Lesson]:
    """Class decorator that instantiates a lesson and stores it by id."""
    for attr in ("lesson_id", "title", "skill"):
        if not getattr(cls, attr, None):
            raise ValueError(f"{cls.__name__} is missing required attribute '{attr}'")
    if cls.lesson_id in _REGISTRY:
        raise ValueError(f"duplicate lesson_id: {cls.lesson_id!r}")
    _REGISTRY[cls.lesson_id] = cls()
    return cls


def discover(package_name: str = "backend.core.lessons") -> None:
    """Import every sub-package of ``core.lessons`` so its decorator runs."""
    global _discovered
    if _discovered:
        return
    pkg = importlib.import_module(package_name)
    for mod in pkgutil.iter_modules(pkg.__path__):
        if mod.ispkg:
            importlib.import_module(f"{package_name}.{mod.name}")
    _discovered = True


def all_lessons() -> list[Lesson]:
    discover()
    return list(_REGISTRY.values())


def chapters() -> list[dict]:
    """Activities grouped into the curriculum chapters a teacher sees.

    Ordering is explicit (``chapter_order``), so the practice screen never
    depends on import order or on the directory name of a lesson package.
    """
    grouped: dict[str, dict] = {}
    for lesson in all_lessons():
        if getattr(lesson, "hidden", False):
            continue
        chapter = grouped.setdefault(
            lesson.chapter_id,
            {
                "chapter_id": lesson.chapter_id,
                "title": lesson.chapter_title,
                "order": lesson.chapter_order,
                "lessons": [],
            },
        )
        chapter["lessons"].append(
            {
                "lesson_id": lesson.lesson_id,
                "title": lesson.title,
                "skill": lesson.skill,
                "item_count": lesson.item_count,
                "lesson_order": lesson.lesson_order,
            }
        )

    ordered = sorted(grouped.values(), key=lambda c: (c["order"], c["chapter_id"]))
    visible = []
    for chapter in ordered:
        chapter["item_count"] = sum(l["item_count"] for l in chapter["lessons"])
        chapter["lessons"].sort(key=lambda l: l["lesson_order"])
        # a chapter with nothing in it is not offered to anyone; this is how the
        # teacher's own chapter disappears again when their last question goes
        if chapter["item_count"] == 0:
            continue
        visible.append(chapter)

    for number, chapter in enumerate(visible, start=1):
        chapter["number"] = number
    return visible


def get(lesson_id: str) -> Lesson | None:
    discover()
    return _REGISTRY.get(lesson_id)


def ids() -> Iterator[str]:
    discover()
    return iter(_REGISTRY)


def reset_for_tests() -> None:
    """Test helper: forget discovery state so a new activity can be picked up.

    Cached submodules are dropped from ``sys.modules`` as well, otherwise a
    re-import would return the cached module and its ``@register`` decorator
    would never run again.
    """
    global _discovered
    import sys

    _REGISTRY.clear()
    _discovered = False
    prefix = "backend.core.lessons."
    for name in [n for n in list(sys.modules) if n.startswith(prefix)]:
        del sys.modules[name]
