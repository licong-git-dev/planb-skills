#!/usr/bin/env python3
"""daily-meeting skill 入口（含 v0.5 §5.4 建议→落地链路 2 个 ⭐ action）。"""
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
                   choices=["create", "advance", "list-targets", "finalize",
                            "execute-action-plan", "generate-action-plan-from-suggestion",
                            "load-bitable-suggestion"])
    p.add_argument("--meeting_id")
    p.add_argument("--reviewer_id")
    p.add_argument("--meeting_date")
    p.add_argument("--step", choices=["invite", "recap_fill", "set_targets",
                                       "plan_action", "finalize", "execute_log_record"])
    p.add_argument("--payload", help="advance step 的 JSON payload")
    p.add_argument("--suggestion_text")
    p.add_argument("--bitable_app_token")
    p.add_argument("--record_id")
    args = p.parse_args()

    if args.action == "create":
        out = _http("POST", "/api/chief/meetings",
                    {"reviewer_id": args.reviewer_id, "meeting_date": args.meeting_date})
    elif args.action == "advance":
        body = {"step": args.step}
        if args.payload:
            body.update(json.loads(args.payload))
        out = _http("POST", f"/api/chief/meetings/{args.meeting_id}/advance", body)
    elif args.action == "list-targets":
        out = _http("GET", f"/api/chief/meetings/{args.meeting_id}/targets")
    elif args.action == "finalize":
        out = _http("POST", f"/api/chief/meetings/{args.meeting_id}/advance",
                    {"step": "finalize"})
    elif args.action == "execute-action-plan":
        out = _http("POST", f"/api/chief/meetings/{args.meeting_id}/execute")
    elif args.action == "generate-action-plan-from-suggestion":
        # ⭐ v0.5 §5.4 核心：NL 建议→结构化 action_plan
        if not args.suggestion_text:
            print("错误：generate-action-plan-from-suggestion 需要 --suggestion_text", file=sys.stderr); sys.exit(2)
        out = _http("POST", f"/api/chief/meetings/{args.meeting_id}/translate-suggestion",
                    {"suggestion_text": args.suggestion_text})
    else:  # load-bitable-suggestion
        if not args.bitable_app_token or not args.record_id:
            print("错误：load-bitable-suggestion 需要 --bitable_app_token + --record_id", file=sys.stderr); sys.exit(2)
        out = _http("POST", "/api/chief/meetings/load-bitable",
                    {"bitable_app_token": args.bitable_app_token, "record_id": args.record_id})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
