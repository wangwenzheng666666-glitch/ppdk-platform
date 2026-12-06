# -*- coding: utf-8 -*-
"""Sign in, then sign out, and check the token stops working."""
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
            return r.status, None
    except urllib.error.HTTPError as exc:
        return exc.code, None


status, _ = call("/api/login/teacher",
                 payload={"username": "admin", "password": "admin123"})
body = json.loads(
    urllib.request.urlopen(
        urllib.request.Request(
            B + "/api/login/teacher",
            data=json.dumps({"username": "admin", "password": "admin123"}).encode(),
            headers={"Content-Type": "application/json"},
        )
    ).read()
)
token = body["token"]

print("token works           :", call("/api/dashboard/children", token)[0])
print("sign out              :", call("/api/login/sign-out", token, method="POST")[0])
print("same token afterwards :", call("/api/dashboard/children", token)[0], "<- must be 401")
