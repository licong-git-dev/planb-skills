#!/usr/bin/env python3
"""chief-context skill 入口（PlanA memory + persona 透传）。"""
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
                   choices=["recall-memory", "save-memory", "list-memory", "get-persona"])
    p.add_argument("--category")
    p.add_argument("--query")
    p.add_argument("--key")
    p.add_argument("--content")
    p.add_argument("--tags", help="JSON list")
    args = p.parse_args()

    if args.action == "recall-memory":
        out = _http("POST", "/api/chief/memory/recall",
                    {"category": args.category, "query": args.query})
    elif args.action == "save-memory":
        body = {"category": args.category, "key": args.key, "content": args.content,
                "tags": json.loads(args.tags) if args.tags else []}
        out = _http("POST", "/api/chief/memory", body)
    elif args.action == "list-memory":
        out = _http("GET", f"/api/chief/memory?category={args.category}")
    else:  # get-persona
        out = _http("GET", "/api/chief/persona")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
