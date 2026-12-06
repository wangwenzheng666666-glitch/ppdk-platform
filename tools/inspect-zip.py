# -*- coding: utf-8 -*-
"""List what is inside the distribution zip and check nothing unwanted slipped in."""
import collections
import sys
import zipfile

path = sys.argv[1] if len(sys.argv) > 1 else "PPDK-Group7.zip"
z = zipfile.ZipFile(path)
names = z.namelist()

print(f"files in zip : {len(names)}")
print(f"uncompressed : {sum(i.file_size for i in z.infolist()) / 1024 / 1024:.1f} MB")
print(f"on disk      : {z.fp.seek(0, 2) and 0:.0f}")  # placeholder, size printed below
print()

tops = collections.Counter(n.split("/")[0] for n in names)
print("top level:")
for name, count in tops.most_common():
    print(f"  {name:24s} {count:4d} files")

print()
bad = [
    n for n in names
    if "node_modules" in n or "__pycache__" in n or n.endswith(".db") or "/dist/" in n
]
print("unwanted files:", bad[:5] if bad else "none")

print()
print("key files:")
want = [
    "READ-ME-FIRST.txt",
    "ppdk-platform/README.md",
    "ppdk-platform/DEMO.md",
    "ppdk-platform/requirements.txt",
    "ppdk-platform/deploy/run-dev.ps1",
    "ppdk-platform/backend/main.py",
    "ppdk-platform/frontend/package.json",
    "ppdk-platform/frontend/src/App.tsx",
]
for item in want:
    mark = "OK     " if item in names else "MISSING"
    print(f"  {mark} {item}")

print()
print("documents:")
for name in names:
    if name.startswith("documents/"):
        print("  ", name)
