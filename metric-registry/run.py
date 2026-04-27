#!/usr/bin/env python3
"""metric-registry skill 入口。"""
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
                   choices=["list", "lookup", "create", "update", "link"])
    p.add_argument("--utterance")
    p.add_argument("--key")
    p.add_argument("--name")
    p.add_argument("--formula")
    p.add_argument("--synonyms", help="JSON list")
    p.add_argument("--metric_key")
    p.add_argument("--bi_metric_name")
    args = p.parse_args()

    if args.action == "list":
        out = _http("GET", "/api/chief/metrics")
    elif args.action == "lookup":
        out = _http("GET", f"/api/chief/metrics/lookup?utterance={urllib.parse.quote(args.utterance or '')}")
    elif args.action == "create":
        body = {"key": args.key, "name": args.name, "formula": args.formula,
                "synonyms": json.loads(args.synonyms or "[]")}
        out = _http("POST", "/api/chief/metrics", body)
    elif args.action == "update":
        body = {k: v for k, v in [
            ("name", args.name), ("formula", args.formula),
            ("synonyms", json.loads(args.synonyms) if args.synonyms else None),
        ] if v is not None}
        out = _http("POST", f"/api/chief/metrics/{args.key}", body)
    else:  # link
        out = _http("POST", f"/api/chief/metrics/{args.metric_key}/link",
                    {"bi_metric_name": args.bi_metric_name})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
