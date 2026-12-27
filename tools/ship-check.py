# -*- coding: utf-8 -*-
"""Exercise the running app the way a person would: child answers, teacher sees."""
import json
import urllib.error
import urllib.request

B = "http://127.0.0.1:8000"


def call(path, token=None, payload=None, method=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(B + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
        return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        return exc.code, None


ok = 0
fail = []

# 1. avatars
status, avatars = call("/api/login/avatars")
if status == 200 and len(avatars) == 6:
    ok += 1
    print(f"  avatars            : 6 children, first = {avatars[0]['name']}")
else:
    fail.append(f"avatars -> {status} {avatars}")

# 2. child signs in and sees three chapters
status, child_login = call("/api/login/child", payload={"user_id": "child-1"})
child = child_login["token"]
status, chapters = call("/api/lessons/chapters", child)
if status == 200 and len(chapters) == 3:
    ok += 1
    total = sum(len(c["lessons"]) for c in chapters)
    print(f"  chapters           : 3, activities = {total}")
else:
    fail.append(f"chapters -> {status}")

# 3. answer one question correctly
status, item = call("/api/lessons/counting/items/0", child)
right = None
for choice in item["choices"]:
    st, res = call("/api/attempts", child, {
        "lesson_id": "counting", "item_id": item["item_id"],
        "answer": choice["value"],
    })
    if res and res["correct"]:
        right = res
        break
if right and right["points_awarded"] == 10:
    ok += 1
    print(f"  answer a question  : correct, +{right['points_awarded']} points")
else:
    fail.append(f"attempt -> {right}")

# 4. the child sees the points
status, me = call("/api/me", child)
if status == 200 and me["points"] >= 10:
    ok += 1
    print(f"  child's points     : {me['points']}")
else:
    fail.append(f"me -> {me}")

# 5. teacher signs in, sees the child's progress
status, teacher_login = call("/api/login/teacher",
                             payload={"username": "admin", "password": "admin123"})
if status == 200:
    teacher = teacher_login["token"]
    status, report = call("/api/dashboard/reports", token=teacher)
    solved = sum(r["solved_items"] for r in report["children"])
    if status == 200 and solved >= 1:
        ok += 1
        print(f"  teacher sees it    : {solved} answered item(s) across "
              f"{report['totals']['children']} children")
    else:
        fail.append(f"reports -> {status}")
else:
    fail.append(f"teacher login -> {status}")

# 6. teacher sends a test; the child sees it
status, created = call("/api/dashboard/tests", teacher, {
    "title": "Ship check", "question_ids": ["b-1", "b-4"], "child_ids": ["child-2"],
})
if status == 201:
    ok += 1
    print(f"  send a test        : '{created['title']}' "
          f"{created['question_count']} questions -> {len(created['recipients'])} child")
else:
    fail.append(f"create test -> {status}")

# 7. the bank is still not reachable by a child
status, _ = call("/api/lessons/bank/items/0", child)
if status == 404:
    ok += 1
    print("  bank hidden        : 404 for a child")
else:
    fail.append(f"bank -> {status}")

print()
print(f"passed {ok}/7")
if fail:
    print("FAILED:")
    for f in fail:
        print(f"  - {f}")
