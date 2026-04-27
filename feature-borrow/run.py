#!/usr/bin/env python3
"""feature-borrow skill 入口。"""
from __future__ import annotations

import argparse, json, os, sys, urllib.error, urllib.request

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
                   choices=["list-applicable", "list-all", "disable", "clear-all"])
    p.add_argument("--position_id")
    p.add_argument("--entry_id")
    p.add_argument("--reason")
    p.add_argument("--include_disabled", default="false")
    args = p.parse_args()

    if args.action == "list-applicable":
        if not args.position_id:
            print("错误：list-applicable 需要 --position_id", file=sys.stderr); sys.exit(2)
        out = _http("GET", f"/api/chief/feature-borrow-rules?position_id={args.position_id}")
    elif args.action == "list-all":
        path = "/api/chief/feature-borrow-rules"
        if args.include_disabled.lower() == "true":
            path += "?include_disabled=true"
        out = _http("GET", path)
    elif args.action == "disable":
        out = _http("POST", f"/api/chief/feature-borrow-rules/{args.entry_id}/disable",
                    {"reason": args.reason})
    else:  # clear-all
        out = _http("DELETE", "/api/chief/feature-borrow-rules")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
