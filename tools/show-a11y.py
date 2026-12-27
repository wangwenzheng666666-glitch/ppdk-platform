# -*- coding: utf-8 -*-
"""Summarise evidence/a11y-measured.json the way the submission document quotes it."""
import json

with open("evidence/a11y-measured.json", encoding="utf-8") as handle:
    data = json.load(handle)

for screen, block in data.items():
    if not isinstance(block, dict) or "smallestTarget" not in block:
        continue
    visible = [b for b in block.get("buttons", []) if b.get("visible")]
    biggest = max(visible, key=lambda b: b["w"] * b["h"], default=None)
    print(f"{screen}: buttons={block.get('buttonCount')} "
          f"smallest={block['smallestTarget']}px")
    if biggest:
        print(f"   largest button: {biggest['w']}x{biggest['h']} "
              f"({biggest['label'][:40]})")
    ratios = [t["ratio"] for t in block.get("texts", []) if t.get("ratio")]
    if ratios:
        print(f"   contrast range: {min(ratios):.2f} .. {max(ratios):.2f}")
