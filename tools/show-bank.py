# -*- coding: utf-8 -*-
"""Print the question bank with its pictures, ASCII-safe for the console."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core import registry  # noqa: E402


def safe(text: str | None) -> str:
    if text is None:
        return "-"
    return text.encode("ascii", "backslashreplace").decode("ascii")


bank = registry.get("bank")
assert bank is not None
print(f"items: {bank.item_count}")
for index in range(bank.item_count):
    item = bank.item(index)
    print(f"  {item.item_id:5s} {item.prompt}")
    print(f"        visual={safe(item.visual)}")
    for choice in item.choices:
        print(f"        {choice.value:10s} glyph={safe(choice.glyph)}")
