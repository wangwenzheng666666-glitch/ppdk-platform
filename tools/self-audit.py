# -*- coding: utf-8 -*-
"""Quick self-audit: which routes does the client actually call?"""
import re
from pathlib import Path

root = Path(".").resolve()
backend = root / "backend"
frontend = root / "frontend" / "src"

route_re = re.compile(r'@router\.(get|post|delete)\("([^"]*)"')
prefix_re = re.compile(r'APIRouter\(prefix="([^"]*)"')

defined = []
for path in sorted((backend / "api").glob("*.py")):
    text = path.read_text(encoding="utf-8")
    prefix_match = prefix_re.search(text)
    prefix = prefix_match.group(1) if prefix_match else ""
    for match in route_re.finditer(text):
        defined.append((match.group(1).upper(), prefix + match.group(2), path.name))

client = (frontend / "api" / "client.ts").read_text(encoding="utf-8")
unused = []
for method, route, fname in defined:
    probe = route.rstrip("/") or route
    # templated ids differ, so compare on the stable head
    head = re.split(r"\{|/:", probe)[0]
    if head and head in client:
        mark = "called"
    else:
        mark = "UNUSED"
        unused.append(f"{method} {route}")

print(f"routes defined: {len(defined)}")
print(f"routes the client never calls: {len(unused)}")
for item in unused:
    print(f"  {item}")

print()
core_text = "\n".join(p.read_text(encoding="utf-8") for p in (backend / "core").rglob("*.py"))
print(f"items announcing an audio path: {core_text.count('audio=f')}")
public = root / "frontend" / "public"
print(f"audio files shipped in public/: {len(list(public.rglob('*.mp3'))) + len(list(public.rglob('*.wav')))}")
print(f"frontend reads item.audio: {'yes' if 'item.audio' in client or 'audio' in (frontend / 'pages' / 'LessonRunnerPage.tsx').read_text(encoding='utf-8') else 'no'}")
