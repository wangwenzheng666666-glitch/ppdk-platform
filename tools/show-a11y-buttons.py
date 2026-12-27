# -*- coding: utf-8 -*-
"""List every visible button per measured screen, as numbers only (no Cyrillic)."""
import json
import sys

with open("evidence/a11y-measured.json", encoding="utf-8") as handle:
    data = json.load(handle)

for screen in ("activity", "withFeedback"):
    block = data.get(screen)
    if not block:
        continue
    print("==", screen)
    for button in block.get("buttons", []):
        if button.get("visible"):
            print("   %4d x %3d   %s" % (
                button["w"], button["h"],
                button["label"][:30].encode("ascii", "replace").decode(),
            ))
