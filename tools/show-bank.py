# -*- coding: utf-8 -*-
"""How varied is the bank? Print the distinct question stems and categories."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core import registry  # noqa: E402


def safe(text: str | None) -> str:
    if text is None:
        return "-"
    return text.encode("ascii", "backslashreplace").decode("ascii")


bank = registry.get("bank")
assert bank is not None
rows = bank.catalogue()

stems = Counter(row["prompt"] for row in rows)
categories = Counter(row["category"] for row in rows)

print(f"questions      : {len(rows)}")
print(f"distinct stems : {len(stems)}")
print(f"categories     : {dict(categories)}")
print()
print("every stem:")
for stem, count in stems.most_common():
    print(f"  {count:2d} x  {stem}")
print()
print("a sample, with its picture:")
for row in rows[:3] + rows[3:5] + rows[7:8]:
    shown = safe(row["visual"])
    print(f"  [{row['category']}] {row['prompt']}")
    print(f"      picture: {shown}")
    print(f"      answer : {row['answer']}")
