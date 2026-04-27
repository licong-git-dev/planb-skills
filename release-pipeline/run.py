#!/usr/bin/env python3
"""release-pipeline skill 入口（v0.6 §3.1.2）。"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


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


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["plan", "execute", "verify", "rollback", "list-snapshots"])
    p.add_argument("--bundle_version_id")
    p.add_argument("--release_id")
    args = p.parse_args()

    if args.action == "plan":
        out = _http("POST", "/api/release/plan", {"bundle_version_id": args.bundle_version_id})
    elif args.action == "list-snapshots":
        out = _http("GET", "/api/release/snapshots")
    else:
        if not args.release_id:
            print(f"错误：{args.action} 需要 --release_id", file=sys.stderr)
            sys.exit(2)
        if args.action == "execute":
            out = _http("POST", f"/api/release/{args.release_id}/execute")
        elif args.action == "verify":
            out = _http("GET", f"/api/release/{args.release_id}/verify")
        else:  # rollback
            out = _http("POST", f"/api/release/{args.release_id}/rollback")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
