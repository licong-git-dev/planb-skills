#!/usr/bin/env python3
"""rpa-task skill 入口（v0.5 修订：去 :18085，统一透传 PlanB 后端 :18084 → PlanA :18083）。

链路：飞书龙虾 @ skill → run.py → PlanB 后端 :18084 透传 →
PlanA :18083 POST /api/recuritai/recruit-ai/server/task/arrange 入队 →
按 boss_account_id 分桶 → 多台 RPA 云电脑各自 pull 自己的任务。

PlanB 同时维护 dispatch 历史（GET /api/chief/rpa-history）便于查回放。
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


_TASK_NAMES = {
    1: "NURTURE", 2: "GREET", 3: "REPLY", 4: "RECHAT",
    5: "REST", 6: "SYNC_POSITION", 7: "RIGHTS", 8: "SUPPLEMENT",
}


def _backend() -> str:
    url = os.environ.get("PLANB_BACKEND_URL", "http://127.0.0.1:18084")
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


def _validate_dispatch(payload: dict) -> tuple[bool, str]:
    """v0.6 §12 修订：dispatch 必须带 boss_account_id（队列分桶 key）。"""
    if not payload.get("boss_account_id"):
        return False, "dispatch 必须传 --boss_account_id（队列按账号分桶；缺则不知道路由给哪台 RPA）"
    tasks = payload.get("tasks") or []
    if not tasks:
        return False, "tasks 为空，至少需要 1 个任务"
    high_intensity_run = 0
    for i, t in enumerate(tasks):
        tt = t.get("task_type")
        if tt not in _TASK_NAMES:
            return False, f"第 {i+1} 任务 task_type={tt} 非法（应 1-8）"
        if tt == 3:
            return False, f"第 {i+1} 任务 REPLY 不能被显式 dispatch（由 task_scheduler 反应式中断自动触发）"
        if tt == 2:
            if not t.get("boss_job_id") or not t.get("greet_task_config_id"):
                return False, f"第 {i+1} 任务 GREET 缺 boss_job_id / greet_task_config_id"
        if tt == 5 and not t.get("task_duration"):
            t["task_duration"] = 300
        if tt in (2, 3, 5):
            t.setdefault("extra_params", {}).setdefault("isReply", 1)
        if tt in (2, 4):
            high_intensity_run += 1
            if high_intensity_run >= 3 and (i + 1 >= len(tasks) or tasks[i + 1].get("task_type") != 5):
                return False, f"第 {i+1} 任务起连续 3 个 GREET/RECHAT，必须紧跟 REST 防反作弊"
        else:
            high_intensity_run = 0
    return True, ""


def cmd_dispatch(args):
    if not args.tasks:
        print("错误：dispatch 需要 --tasks JSON list", file=sys.stderr); sys.exit(2)
    payload = {
        "boss_account_id": args.boss_account_id,
        "tasks": json.loads(args.tasks),
    }
    ok, msg = _validate_dispatch(payload)
    if not ok:
        print(json.dumps({"_validation_error": msg}, ensure_ascii=False, indent=2)); sys.exit(1)
    out = _http("POST", "/api/recuritai/recruit-ai/server/task/arrange", payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_simple(args, action: str):
    body = {"boss_account_id": args.boss_account_id} if args.boss_account_id else None
    out = _http("POST", f"/api/chief/rpa-task/{action}", body)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_status(args):
    path = "/api/chief/rpa-task/status"
    if args.boss_account_id:
        path += f"?boss_account_id={args.boss_account_id}"
    out = _http("GET", path)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_cancel(args):
    if not args.task_id:
        print("错误：cancel 需要 --task_id", file=sys.stderr); sys.exit(2)
    out = _http("POST", f"/api/chief/rpa-task/{args.task_id}/cancel")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_list_history(args):
    qs = ""
    if args.since:
        qs = f"?since={args.since}&limit={args.limit or 50}"
    out = _http("GET", f"/api/chief/rpa-history{qs}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["dispatch", "pause", "resume", "status", "cancel", "list-history"])
    p.add_argument("--boss_account_id", help="RPA 账号（队列分桶 key，dispatch 必填）")
    p.add_argument("--tasks", help="任务 JSON list")
    p.add_argument("--task_id")
    p.add_argument("--since")
    p.add_argument("--limit", type=int)
    args = p.parse_args()
    handlers = {
        "dispatch": cmd_dispatch,
        "pause": lambda a: cmd_simple(a, "pause"),
        "resume": lambda a: cmd_simple(a, "resume"),
        "status": cmd_status,
        "cancel": cmd_cancel,
        "list-history": cmd_list_history,
    }
    handlers[args.action](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
