"""Extensibility evidence.

The assignment asks for a structure where a developer can add a new learning
exercise "without changing or breaking the existing code".  This test proves
it mechanically: a brand new activity package is written to disk at run time,
the registry picks it up, and it is graded through exactly the same contract
as the shipped activities -- not one existing file was touched.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from backend.core import registry

PROBE_SOURCE = '''
"""Throw-away activity injected by the extensibility test."""

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class ProbeLesson(Lesson):
    lesson_id = "probe"
    title = "Probe activity"
    skill = "social"

    _ITEMS = (("p-1", "Wave hello", "wave"), ("p-2", "Say thank you", "thanks"))

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, _ = self._ITEMS[index]
        return Item(
            item_id=iid,
            prompt=prompt,
            choices=(
                Choice(value="wave", label="Wave"),
                Choice(value="thanks", label="Thank you"),
            ),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = dict((i, a) for i, _, a in self._ITEMS)[item.item_id]
        ok = answer.strip().lower() == expected
        return GradeResult(correct=ok, hint=None if ok else "Try again", points=10 if ok else 0)
'''


def test_new_activity_needs_no_change_to_existing_code():
    lessons_dir = Path(sys.modules["backend.core.lessons"].__path__[0])
    probe_pkg = lessons_dir / "lesson_probe"

    before = {l.lesson_id for l in registry.all_lessons()}
    assert "probe" not in before, "probe must not exist before the test"

    try:
        # 1. the only action a developer takes: add a folder with a class
        probe_pkg.mkdir()
        (probe_pkg / "__init__.py").write_text(PROBE_SOURCE, encoding="utf-8")

        # 2. the registry discovers it without any edit elsewhere
        registry.reset_for_tests()
        after = {l.lesson_id for l in registry.all_lessons()}
        assert "probe" in after, "new activity was not discovered"
        assert before <= after, "existing activities must keep working"

        # 3. it is usable through the same contract the API already calls
        lesson = registry.get("probe")
        assert lesson is not None
        assert lesson.item_count == 2
        item = lesson.item(0)
        assert lesson.grade(item, "wave").correct is True
        assert lesson.grade(item, "thanks").correct is False
        assert lesson.grade(item, "thanks").hint
    finally:
        shutil.rmtree(probe_pkg, ignore_errors=True)
        sys.modules.pop("backend.core.lessons.lesson_probe", None)
        registry.reset_for_tests()


def test_registry_reports_duplicate_ids():
    """A second class reusing an id must fail loudly, not silently override."""
    from backend.core.contracts import GradeResult, Item, Lesson
    from backend.core.registry import register

    @register
    class _Temp(Lesson):
        lesson_id = "temp-dup"
        title = "temp"
        skill = "x"

        @property
        def item_count(self) -> int:
            return 1

        def item(self, index: int) -> Item:
            return Item(item_id="t", prompt="t")

        def grade(self, item: Item, answer: str) -> GradeResult:
            return GradeResult(correct=True)

    import pytest

    with pytest.raises(ValueError, match="duplicate lesson_id"):
        @register
        class _Temp2(Lesson):
            lesson_id = "temp-dup"
            title = "temp2"
            skill = "x"

            @property
            def item_count(self) -> int:
                return 1

            def item(self, index: int) -> Item:
                return Item(item_id="t", prompt="t")

            def grade(self, item: Item, answer: str) -> GradeResult:
                return GradeResult(correct=True)

    registry._REGISTRY.pop("temp-dup", None)
