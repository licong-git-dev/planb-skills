#!/usr/bin/env python3
"""account-pool skill 入口。"""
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
                   choices=["list", "bind", "unbind", "get-quota", "set-quota"])
    p.add_argument("--boss_account_id")
    p.add_argument("--account_type")
    p.add_argument("--status")
    p.add_argument("--position_id")
    p.add_argument("--quota_type")
    p.add_argument("--value")
    args = p.parse_args()

    if args.action == "list":
        qs = {k: v for k, v in [("account_type", args.account_type), ("status", args.status)] if v}
        path = "/api/chief/accounts"
        if qs:
            path += "?" + urllib.parse.urlencode(qs)
        out = _http("GET", path)
    elif args.action in ("bind", "unbind"):
        out = _http("POST", f"/api/chief/accounts/{args.boss_account_id}/{args.action}",
                    {"position_id": args.position_id})
    elif args.action == "get-quota":
        out = _http("GET", f"/api/chief/accounts/{args.boss_account_id}/quota")
    else:  # set-quota
        out = _http("POST", f"/api/chief/accounts/{args.boss_account_id}/quota",
                    {"quota_type": args.quota_type, "value": args.value})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
