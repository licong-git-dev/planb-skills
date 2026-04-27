#!/usr/bin/env python3
"""promote-review skill 入口。"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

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
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def cmd_evaluate(args):
    out = _http("POST", f"/api/chief/challenges/{args.experiment_id}/promote-review", {})
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_show_ceremony(args):
    out = _http("GET", f"/api/chief/promotion-ceremony/{args.experiment_id}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_approve(args):
    """approve 即调 promote-review 已有的 approve 路径。"""
    out = _http("POST", f"/api/chief/challenges/{args.experiment_id}/promote-review/approve", {})
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_reject(args):
    if not args.reason:
        print("错误：reject 必须提供 --reason", file=sys.stderr)
        sys.exit(2)
    out = _http("POST", "/api/chief/challenge-blacklist", {
        "revision_signature": f"experiment:{args.experiment_id}",
        "reason": args.reason,
        "source": "manual",
        "source_ref": args.experiment_id,
    })
    print(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["evaluate", "show-ceremony", "approve", "reject"])
    p.add_argument("--experiment_id", required=True)
    p.add_argument("--reason", help="reject 时的拒绝原因")
    args = p.parse_args()
    handlers = {
        "evaluate": cmd_evaluate,
        "show-ceremony": cmd_show_ceremony,
        "approve": cmd_approve,
        "reject": cmd_reject,
    }
    handlers[args.action](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
