#!/usr/bin/env python3
"""proposal-workbench skill 入口。"""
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
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["create", "list", "transition", "comment", "get-history"])
    p.add_argument("--workbench_id")
    p.add_argument("--proposal_id")
    p.add_argument("--revision", help="JSON")
    p.add_argument("--status")
    p.add_argument("--target_status")
    p.add_argument("--comment")
    args = p.parse_args()

    if args.action == "create":
        if not args.workbench_id or not args.revision:
            print("错误：create 需要 --workbench_id + --revision JSON", file=sys.stderr); sys.exit(2)
        out = _http("POST", f"/api/workbench/{args.workbench_id}/proposal", {"revision": json.loads(args.revision)})
    elif args.action == "list":
        path = "/api/workbench/proposals"
        if args.status:
            path += f"?status={args.status}"
        out = _http("GET", path)
    elif args.action == "transition":
        out = _http("POST", f"/api/workbench/proposals/{args.proposal_id}/transition",
                    {"target_status": args.target_status})
    elif args.action == "comment":
        out = _http("POST", f"/api/workbench/proposals/{args.proposal_id}/comments",
                    {"comment": args.comment})
    else:  # get-history
        out = _http("GET", f"/api/workbench/proposals/{args.proposal_id}/history")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
