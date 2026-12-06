# -*- coding: utf-8 -*-
"""Hit every endpoint with valid, unauthorised and malformed requests.

A 5xx is always a bug: it means the API was surprised by input it should have
rejected. Anything else is reported for review, not judged here.

    python tools/bug-sweep.py
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

B = "http://127.0.0.1:8000"
problems: list[str] = []
notes: list[str] = []


def call(method: str, path: str, token: str | None = None,
         body=None, raw: str | None = None):
    data = raw.encode() if raw is not None else (
        json.dumps(body).encode() if body is not None else None
    )
    req = urllib.request.Request(B + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            payload = r.read()
            return r.status, (json.loads(payload) if payload else None)
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception as exc:  # noqa: BLE001
        problems.append(f"TRANSPORT {method} {path}: {exc}")
        return -1, None


def expect(label: str, method: str, path: str, allowed: set[int], **kw):
    status, _ = call(method, path, **kw)
    if status not in allowed:
        problems.append(f"{label}: {method} {path} -> {status} (expected {sorted(allowed)})")
    return status


def main() -> None:
    # ---- identity ----------------------------------------------------
    _, teacher_login = call("POST", "/api/login/teacher",
                            body={"username": "admin", "password": "admin123"})
    teacher = teacher_login["token"] if teacher_login else None
    _, child_login = call("POST", "/api/login/child", body={"user_id": "child-1"})
    child = child_login["token"] if child_login else None
    if not teacher or not child:
        raise SystemExit("cannot sign in; is the server running?")

    # ---- public endpoints -------------------------------------------
    expect("health", "GET", "/api/health", {200})
    expect("avatars", "GET", "/api/login/avatars", {200})
    expect("unknown child profile", "POST", "/api/login/child",
           {404}, body={"user_id": "child-999"})
    expect("empty child id", "POST", "/api/login/child", {422}, body={"user_id": ""})
    expect("child id is a teacher", "POST", "/api/login/child",
           {404}, body={"user_id": "admin"})
    expect("teacher wrong password", "POST", "/api/login/teacher",
           {401}, body={"username": "admin", "password": "nope"})
    expect("teacher short body", "POST", "/api/login/teacher", {422}, body={"username": "x"})
    expect("sign out without token", "POST", "/api/login/sign-out", {204})
    expect("malformed json", "POST", "/api/login/child", {400, 422},
           raw="{not json")

    # ---- authentication boundaries -----------------------------------
    for path in ("/api/lessons", "/api/lessons/chapters", "/api/dashboard/me"):
        expect(f"no token {path}", "GET", path, {401})
        expect(f"bad token {path}", "GET", path, {401}, token="rubbish")
    expect("child hits teacher dashboard", "GET", "/api/dashboard/children",
           {403}, token=child)
    expect("teacher hits bank is fine", "GET", "/api/dashboard/bank", {200}, token=teacher)
    expect("child hits bank", "GET", "/api/dashboard/bank", {403}, token=child)
    expect("teacher submits an answer", "POST", "/api/attempts", {403}, token=teacher,
           body={"lesson_id": "counting", "item_id": "c-1", "answer": "2"})

    # ---- lesson items -------------------------------------------------
    expect("unknown lesson", "GET", "/api/lessons/nope/items/0", {404}, token=child)
    expect("index too high", "GET", "/api/lessons/counting/items/999", {404}, token=child)
    expect("negative index", "GET", "/api/lessons/counting/items/-1", {404}, token=child)
    expect("index not a number", "GET", "/api/lessons/counting/items/abc", {422}, token=child)
    expect("bank is not browsable", "GET", "/api/lessons/bank/items/0", {404}, token=child)

    # ---- attempts -----------------------------------------------------
    expect("unknown lesson", "POST", "/api/attempts", {404}, token=child,
           body={"lesson_id": "nope", "item_id": "c-1", "answer": "2"})
    expect("unknown item", "POST", "/api/attempts", {404}, token=child,
           body={"lesson_id": "counting", "item_id": "nope", "answer": "2"})
    expect("missing answer", "POST", "/api/attempts", {422}, token=child,
           body={"lesson_id": "counting", "item_id": "c-1"})
    expect("empty answer", "POST", "/api/attempts", {422}, token=child,
           body={"lesson_id": "counting", "item_id": "c-1", "answer": ""})

    # retry budget: wrong twice, then the third attempt must be refused
    wrong = None
    for _ in range(3):
        status, payload = call("POST", "/api/attempts", token=child,
                               body={"lesson_id": "counting", "item_id": "c-3",
                                     "answer": "zzz"})
        wrong = status
    if wrong != 409:
        notes.append(f"retry budget: third wrong answer returned {wrong}, expected 409")

    # answering a solved item again must not pay twice
    _, first = call("POST", "/api/attempts", token=child,
                    body={"lesson_id": "counting", "item_id": "c-1", "answer": "2"})
    _, again = call("POST", "/api/attempts", token=child,
                    body={"lesson_id": "counting", "item_id": "c-1", "answer": "2"})
    if first and again and again.get("points_awarded") not in (0, None):
        notes.append(f"solved item paid twice: {again.get('points_awarded')}")

    # ---- tests --------------------------------------------------------
    expect("create test with no questions", "POST", "/api/dashboard/tests", {422},
           token=teacher, body={"title": "x", "question_ids": [], "child_ids": ["child-1"]})
    expect("create test with no children", "POST", "/api/dashboard/tests", {422},
           token=teacher, body={"title": "x", "question_ids": ["b-1"], "child_ids": []})
    expect("create test with unknown question", "POST", "/api/dashboard/tests", {422},
           token=teacher, body={"title": "x", "question_ids": ["zzz"], "child_ids": ["child-1"]})
    expect("create test for unknown child", "POST", "/api/dashboard/tests", {201, 404},
           token=teacher, body={"title": "x", "question_ids": ["b-1"], "child_ids": ["child-999"]})

    status, created = call("POST", "/api/dashboard/tests", token=teacher,
                           body={"title": "Sweep", "question_ids": ["b-3", "b-4"],
                                 "child_ids": ["child-1"]})
    if status != 201 or not created:
        problems.append(f"could not create a test: {status}")
    else:
        tid = created["test_id"]
        expect("recall twice", "POST", f"/api/dashboard/tests/{tid}/recall", {200},
               token=teacher, body={"child_id": "child-1"})
        expect("recall again", "POST", f"/api/dashboard/tests/{tid}/recall", {404},
               token=teacher, body={"child_id": "child-1"})
        expect("delete test", "DELETE", f"/api/dashboard/tests/{tid}", {204}, token=teacher)
        expect("delete again", "DELETE", f"/api/dashboard/tests/{tid}", {404}, token=teacher)

    expect("recall unknown test", "POST", "/api/dashboard/tests/nope/recall", {404},
           token=teacher, body={"child_id": "child-1"})

    # a child cannot open a test that was never sent to them
    _, t2 = call("POST", "/api/dashboard/tests", token=teacher,
                 body={"title": "Only Mei", "question_ids": ["b-5"],
                       "child_ids": ["child-2"]})
    if t2:
        expect("other child opens it", "GET",
               f"/api/lessons/test-{t2['test_id']}/items/0", {404}, token=child)
        call("DELETE", f"/api/dashboard/tests/{t2['test_id']}", token=teacher)

    # ---- rewards ------------------------------------------------------
    expect("reward zero", "POST", "/api/dashboard/rewards", {422}, token=teacher,
           body={"child_id": "child-1", "points": 0, "reason": "x"})
    expect("reward negative", "POST", "/api/dashboard/rewards", {422}, token=teacher,
           body={"child_id": "child-1", "points": -5, "reason": "x"})
    expect("reward too large", "POST", "/api/dashboard/rewards", {422}, token=teacher,
           body={"child_id": "child-1", "points": 1000, "reason": "x"})
    expect("reward no reason", "POST", "/api/dashboard/rewards", {422}, token=teacher,
           body={"child_id": "child-1", "points": 5, "reason": ""})
    expect("reward unknown child", "POST", "/api/dashboard/rewards", {404}, token=teacher,
           body={"child_id": "child-999", "points": 5, "reason": "x"})

    # ---- reports and reset -------------------------------------------
    expect("report unknown child", "GET", "/api/dashboard/children/child-999/report",
           {404}, token=teacher)
    expect("reset without confirm", "POST", "/api/dashboard/reset", {400},
           token=teacher, body={"child_id": None})
    expect("reset unknown child", "POST", "/api/dashboard/reset", {404},
           token=teacher, body={"child_id": "child-999", "confirm": True})

    # ---- report -------------------------------------------------------
    print(f"checks run: ~50")
    if problems:
        print(f"\nPROBLEMS ({len(problems)}):")
        for p in problems:
            print(f"  - {p}")
    else:
        print("\nno status-code problems found")

    if notes:
        print(f"\nworth a look ({len(notes)}):")
        for n in notes:
            print(f"  - {n}")


if __name__ == "__main__":
    main()
