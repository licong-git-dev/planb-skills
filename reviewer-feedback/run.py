#!/usr/bin/env python3
"""reviewer-feedback skill 入口。"""
from __future__ import annotations

import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request

# === PLANB_PROXY_AUTH 自动注入（v0.6.6 修复 urllib 不解析 inline BasicAuth）===
import urllib.request as _planb_ur
_planb_orig_request = _planb_ur.Request
def _planb_request(*a, **kw):
    _r = _planb_orig_request(*a, **kw)
    _auth = os.environ.get("PLANB_PROXY_AUTH")
    if _auth:
        _r.add_header("Authorization", _auth)
    return _r
_planb_ur.Request = _planb_request
# === end PLANB_PROXY_AUTH ===


def _http(method: str, path: str, body: dict | None = None) -> dict:
    url = (os.environ.get("PLANB_BACKEND_URL") or "").rstrip("/") + path
    if not url.startswith("http"):
        print("错误：PLANB_BACKEND_URL 未设置", file=sys.stderr); sys.exit(2)
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body else None
    req = urllib.request.Request(url, data=data, method=method,
                                  headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["log", "list-recent", "should-change-angle"])
    p.add_argument("--subject_kind", choices=["patch", "promote_review", "revision_proposal", "bitable_suggestion"])
    p.add_argument("--subject_id")
    p.add_argument("--subject_signature")
    p.add_argument("--decision", choices=["accept", "reject", "observe_longer", "failed"])
    p.add_argument("--reason")
    p.add_argument("--limit", type=int)
    p.add_argument("--threshold", type=int, default=2)
    p.add_argument("--lookback_days", type=int, default=14)
    p.add_argument("--reviewer_id")
    args = p.parse_args()

    if args.action == "log":
        body = {
            "subject_kind": args.subject_kind, "subject_id": args.subject_id,
            "subject_signature": args.subject_signature, "decision": args.decision,
            "reason": args.reason, "reviewer_id": args.reviewer_id,
        }
        out = _http("POST", "/api/chief/reviewer-feedback", body)
    elif args.action == "list-recent":
        qs = {k: v for k, v in [("limit", args.limit), ("subject_kind", args.subject_kind)] if v}
        path = "/api/chief/reviewer-feedback"
        if qs:
            path += "?" + urllib.parse.urlencode(qs)
        out = _http("GET", path)
    else:  # should-change-angle
        qs = urllib.parse.urlencode({
            "subject_signature": args.subject_signature,
            "threshold": args.threshold,
            "lookback_days": args.lookback_days,
        })
        out = _http("GET", f"/api/chief/reviewer-feedback/should-change-angle?{qs}")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
