# -*- coding: utf-8 -*-
"""Print the per-chapter rollup the teacher dashboard receives."""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def post(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=10).read())


token = post("/api/login/teacher", {"username": "admin", "password": "admin123"})["token"]
req = urllib.request.Request(
    BASE + "/api/dashboard/children", headers={"Authorization": f"Bearer {token}"}
)
rows = json.loads(urllib.request.urlopen(req, timeout=10).read())

for row in rows:
    print(f"{row['name']}: {row['solved_items']}/{row['total_items']} ({row['percent']}%)")
    for chapter in row["per_chapter"]:
        print(
            f"  Ch{chapter['number']} {chapter['title']}"
            f"  {chapter['solved']}/{chapter['total']} ({chapter['percent']}%)"
        )
        for lesson in chapter["lessons"]:
            print(f"      {lesson['title']:28s} {lesson['solved']}/{lesson['total']}")
    print()
    if row["name"] == "Adi":
        break
