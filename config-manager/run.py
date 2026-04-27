#!/usr/bin/env python3
"""config-manager skill 入口脚本。

通过 HTTP 调用 planB 后端的 chief patches / preview-impact / rollback endpoint，
不直接访问 db。失败信息以人读中文返回，便于龙虾把信息直接转给审核员。
"""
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
        body_text = e.read().decode("utf-8", errors="replace")
        try:
            return {"_http_error": e.code, "_detail": json.loads(body_text)}
        except json.JSONDecodeError:
            return {"_http_error": e.code, "_detail": body_text}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": f"连接失败: {e.reason}"}


def cmd_query(args):
    if args.account_id:
        out = _http("GET", f"/api/chief/accounts/{args.account_id}")
    elif args.bi_cid:
        out = _http("GET", f"/api/chief/accounts/by-cid/{args.bi_cid}")
    else:
        print("错误：query 需要 --account_id 或 --bi_cid", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_modify(args):
    payload = {
        "patch": json.loads(args.patch) if args.patch else {},
        "utterance": args.utterance,
        "accounts": json.loads(args.accounts) if args.accounts else [],
        "reviewer_id": args.reviewer_id or "chief-intel-seeker",
    }
    out = _http("POST", "/api/chief/patches", payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_preview(args):
    out = _http("GET", f"/api/chief/patches/{args.application_id}/preview-impact")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_publish(args):
    out = _http("POST", f"/api/chief/patches/{args.application_id}/publish")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_rollback(args):
    out = _http("POST", f"/api/chief/patches/{args.application_id}/rollback")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_backup(args):
    payload = {"position_id": args.position_id}
    if args.year:
        payload["year"] = int(args.year)
    if args.month:
        payload["month"] = int(args.month)
    out = _http("POST", "/api/chief/champion-configs/snapshot", payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_query_by_position(args):
    if not args.position_id:
        print("错误：query-by-position 需要 --position_id", file=sys.stderr)
        sys.exit(2)
    out = _http("GET", f"/api/chief/positions/{args.position_id}/config")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_script_config_query(args):
    """v0.5 新增：按 company/position/account 维度查话术配置（回应 licong 反馈一）。"""
    import urllib.parse
    qs = {}
    if args.company_id:
        qs["company_id"] = args.company_id
    if args.position_id:
        qs["position_id"] = args.position_id
    if args.account_id:
        qs["account_id"] = args.account_id
    if not qs:
        print("错误：script-config-query 至少传 company_id/position_id/account_id 之一", file=sys.stderr)
        sys.exit(2)
    out = _http("GET", "/api/chief/script-config?" + urllib.parse.urlencode(qs))
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_list_recent(args):
    out = _http("GET", f"/api/chief/patches?limit={args.limit or 20}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_work_time(args):
    """工作时段批量更新（按状态机 work-time-modal 约束）。"""
    if not args.account_id or not args.ranges:
        print("错误：work-time 需要 --account_id + --ranges JSON", file=sys.stderr)
        sys.exit(2)
    payload = {"account_id": args.account_id, "ranges": json.loads(args.ranges)}
    out = _http("PATCH", "/api/chief/agent-config/work-time", payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> int:
    p = argparse.ArgumentParser(prog="config-manager", add_help=True)
    p.add_argument("--action", required=True,
                   choices=["query", "query-by-position", "script-config-query",
                            "modify", "preview", "publish", "rollback", "backup",
                            "list-recent", "work-time"])
    # query
    p.add_argument("--account_id")
    p.add_argument("--bi_cid")
    p.add_argument("--company_id")
    # modify
    p.add_argument("--patch", help="patch JSON 字符串")
    p.add_argument("--utterance", help="中文意图")
    p.add_argument("--accounts", help="账号 JSON list")
    p.add_argument("--reviewer_id")
    # preview / publish / rollback
    p.add_argument("--application_id")
    # backup
    p.add_argument("--position_id")
    p.add_argument("--year")
    p.add_argument("--month")
    # list-recent
    p.add_argument("--limit", type=int)
    # work-time
    p.add_argument("--ranges", help="ranges JSON list")
    args = p.parse_args()

    handlers = {
        "query": cmd_query,
        "query-by-position": cmd_query_by_position,
        "script-config-query": cmd_script_config_query,
        "modify": cmd_modify,
        "preview": cmd_preview,
        "publish": cmd_publish,
        "rollback": cmd_rollback,
        "backup": cmd_backup,
        "list-recent": cmd_list_recent,
        "work-time": cmd_work_time,
    }
    handlers[args.action](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
