# -*- coding: utf-8 -*-
"""Print how the activity registry groups lessons into chapters."""
from backend.core import registry

for chapter in registry.chapters():
    print(f"{chapter['number']}. {chapter['title']}  ({chapter['item_count']} questions)")
    for lesson in chapter["lessons"]:
        print(f"     - {lesson['title']}  [{lesson['lesson_id']}]  {lesson['item_count']}")
