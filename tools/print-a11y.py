# -*- coding: utf-8 -*-
"""Print the measured accessibility numbers in a compact form.

Labels can contain emoji, which the Windows console cannot encode, so anything
non-ASCII is replaced before printing.
"""
import json

PATH = "ppdk-platform/evidence/a11y-measured.json"


def safe(text: str) -> str:
    return text.encode("ascii", "replace").decode("ascii")


with open(PATH, encoding="utf-8") as fh:
    data = json.load(fh)

for screen, info in data.items():
    print(f"-- {screen} --")
    print("   smallest target:", info["smallestTarget"], "px")
    buttons = info["buttons"]
    for label, key, count in (
        ("largest", lambda b: -(b["w"] * b["h"]), 2),
        ("smallest", lambda b: min(b["w"], b["h"]), 3),
    ):
        for b in sorted(buttons, key=key)[:count]:
            print(f"   {label:8s} {b['w']}x{b['h']}  {safe(b['label'][:22])!r}")
    ratios = [t["ratio"] for t in info["texts"]]
    if ratios:
        print(f"   contrast : {min(ratios)} : 1 .. {max(ratios)} : 1")
    print()
