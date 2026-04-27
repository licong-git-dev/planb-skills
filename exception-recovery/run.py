#!/usr/bin/env python3
"""exception-recovery skill 入口。"""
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
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["list-incidents", "retry-account", "escalate",
                            "freeze-account", "list-alerts", "acknowledge-alert"])
    p.add_argument("--since")
    p.add_argument("--severity")
    p.add_argument("--level", choices=["critical", "warn"])
    p.add_argument("--incident_id")
    p.add_argument("--alert_id")
    p.add_argument("--boss_account_id")
    p.add_argument("--reason")
    p.add_argument("--reviewer_id")
    args = p.parse_args()

    if args.action == "list-incidents":
        qs = {k: v for k, v in [("since", args.since), ("severity", args.severity)] if v}
        path = "/api/chief/incidents"
        if qs:
            path += "?" + urllib.parse.urlencode(qs)
        out = _http("GET", path)
    elif args.action == "retry-account":
        out = _http("POST", "/api/chief/incidents/retry",
                    {"boss_account_id": args.boss_account_id})
    elif args.action == "escalate":
        out = _http("POST", f"/api/chief/incidents/{args.incident_id}/escalate")
    elif args.action == "freeze-account":
        out = _http("POST", f"/api/chief/accounts/{args.boss_account_id}/freeze",
                    {"reason": args.reason})
    elif args.action == "list-alerts":
        path = "/api/chief/alerts"
        if args.level:
            path += f"?level={args.level}"
        out = _http("GET", path)
    else:  # acknowledge-alert
        out = _http("POST", f"/api/chief/alerts/{args.alert_id}/acknowledge",
                    {"reviewer_id": args.reviewer_id})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
