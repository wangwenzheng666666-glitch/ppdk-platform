# -*- coding: utf-8 -*-
"""How varied is each activity? Print the distinct stems per activity."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core import registry  # noqa: E402

for lesson in registry.all_lessons():
    if getattr(lesson, "hidden", False):
        continue
    prompts = [lesson.item(i).prompt for i in range(lesson.item_count)]
    stems = Counter(prompts)
    print(f"{lesson.title}  [{lesson.lesson_id}]  {lesson.item_count} items")
    print(f"   distinct stems: {len(stems)}")
    for stem, count in stems.most_common():
        print(f"     {count:2d} x  {stem}")
    print()
