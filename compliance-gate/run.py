#!/usr/bin/env python3
"""compliance-gate skill 入口（透传 PlanA compliance_gate.py）。"""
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


def _backend() -> str:
    url = os.environ.get("PLANB_BACKEND_URL")
    if not url:
        print("错误：环境变量 PLANB_BACKEND_URL 未设置", file=sys.stderr)
        sys.exit(2)
    return url.rstrip("/")


def _http(method: str, path: str, body: dict | None = None) -> dict:
    url = f"{_backend()}{path}"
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
                   choices=["scan-text", "scan-patch", "list-rules", "list-violations"])
    p.add_argument("--text")
    p.add_argument("--require_entity_hint", default="true")
    p.add_argument("--patch", help="JSON dict")
    p.add_argument("--since")
    args = p.parse_args()

    if args.action == "scan-text":
        if not args.text:
            print("错误：scan-text 需要 --text", file=sys.stderr); sys.exit(2)
        out = _http("POST", "/api/chief/compliance/scan-text", {
            "text": args.text,
            "require_entity_hint": args.require_entity_hint.lower() == "true",
        })
    elif args.action == "scan-patch":
        if not args.patch:
            print("错误：scan-patch 需要 --patch JSON", file=sys.stderr); sys.exit(2)
        out = _http("POST", "/api/chief/compliance/scan-patch", {"patch": json.loads(args.patch)})
    elif args.action == "list-rules":
        out = _http("GET", "/api/chief/compliance/rules")
    else:  # list-violations
        path = "/api/chief/compliance/violations"
        if args.since:
            path += f"?since={args.since}"
        out = _http("GET", path)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
