# -*- coding: utf-8 -*-
"""Check that every bank question's stated answer agrees with its picture."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core import registry  # noqa: E402

bank = registry.get("bank")
assert bank is not None

rows = bank.catalogue()
bad = []
for row in rows:
    if row["category"] == "counting":
        shown = len(row["visual"] or "")
        if str(shown) != row["answer"]:
            bad.append((row["question_id"], shown, row["answer"]))

print(f"questions: {len(rows)}")
print("counting mismatches:", bad or "none")
print()
for row in rows[:4]:
    shown = len(row["visual"] or "")
    values = [c["value"] for c in row["choices"]]
    print(
        f"  {row['question_id']}: shows {shown} -> answer {row['answer']}"
        f" of {values}"
    )
