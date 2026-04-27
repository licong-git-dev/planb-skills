#!/usr/bin/env python3
"""bitable-sync skill 入口。

仅负责"把 db 数据导出为飞书 bitable 可吞的 JSON"——把 JSON 吐给龙虾，
让龙虾通过飞书 CLI（已内置 base:* 权限）批量调用 create_records。
本脚本不直接调飞书 API，避免维护两套凭证。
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


# v0.6.6: 6 张主表（加 bi_metrics 喂飞书 AI insights）
_TABLES = ["champions", "challenges", "patches", "borrow_rules", "monthly_reports", "bi_metrics"]

# v0.6.6: PlanA 各表对应的 GET endpoint（snapshot 时直接调这些，不依赖未实现的 db-export）
# monthly_reports 的 endpoint 在 cmd_snapshot 里动态拼当前月份（PlanA 要求 year_month query 参数）
_TABLE_ENDPOINTS = {
    "champions": "/api/chief/champion-configs",
    "challenges": "/api/chief/challenges",
    "patches": "/api/chief/patches?limit=200",
    "borrow_rules": "/api/chief/feature-borrow-rules",
    "monthly_reports": None,  # 动态拼接，见 _monthly_endpoint
    "bi_metrics": "/api/chief/metrics",
}


def _monthly_endpoint(year_month: str | None) -> str:
    """monthly-report 必须 year_month 参数。默认当前月。"""
    if not year_month:
        from datetime import datetime
        year_month = datetime.now().strftime("%Y-%m")
    return f"/api/chief/monthly-report?year_month={year_month}"


def _backend() -> str:
    url = os.environ.get("PLANB_BACKEND_URL")
    if not url:
        print("错误：环境变量 PLANB_BACKEND_URL 未设置", file=sys.stderr)
        sys.exit(2)
    return url.rstrip("/")


def _http_get(path: str) -> dict:
    req = urllib.request.Request(f"{_backend()}{path}")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def _http_post(path: str, body: dict) -> dict:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{_backend()}{path}", data=data, method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def cmd_init_tables(args):
    """输出一份"应建什么字段"的清单，让龙虾用飞书 CLI 建表。"""
    if not args.app_token:
        print("错误：init-tables 需要 --app_token", file=sys.stderr)
        sys.exit(2)
    schema = {
        "champions": [
            {"field_name": "snapshot_id", "type": "Text"},
            {"field_name": "position_id", "type": "Text"},
            {"field_name": "year", "type": "Number"},
            {"field_name": "month", "type": "Number"},
            {"field_name": "boss_account_id", "type": "Text"},
            {"field_name": "valid_contact_rate", "type": "Text"},
            {"field_name": "captured_at", "type": "DateTime"},
        ],
        "patches": [
            {"field_name": "application_id", "type": "Text"},
            {"field_name": "utterance", "type": "MultilineText"},
            {"field_name": "patch_json", "type": "MultilineText"},
            {"field_name": "status", "type": "SingleSelect"},
            {"field_name": "reviewer_id", "type": "Text"},
            {"field_name": "created_at", "type": "DateTime"},
        ],
        "borrow_rules": [
            {"field_name": "feature_key", "type": "Text"},
            {"field_name": "scope", "type": "SingleSelect"},
            {"field_name": "rationale", "type": "MultilineText"},
            {"field_name": "position_id", "type": "Text"},
            {"field_name": "is_disabled", "type": "Checkbox"},
            {"field_name": "created_at", "type": "DateTime"},
        ],
        "challenges": [
            {"field_name": "experiment_id", "type": "Text"},
            {"field_name": "champion_boss_account_id", "type": "Text"},
            {"field_name": "position_id", "type": "Text"},
            {"field_name": "status", "type": "SingleSelect"},
            {"field_name": "verdict", "type": "SingleSelect"},
            {"field_name": "delta_pct", "type": "Number"},
            {"field_name": "launched_at", "type": "DateTime"},
        ],
        "monthly_reports": [
            {"field_name": "year_month", "type": "Text"},
            {"field_name": "summary_markdown", "type": "MultilineText"},
            {"field_name": "patch_count", "type": "Number"},
            {"field_name": "borrow_rules_added", "type": "Number"},
            {"field_name": "champion_snapshot_count", "type": "Number"},
            {"field_name": "roi_summary", "type": "Text"},
        ],
        # v0.6.6: 第 6 张表 - bi 指标快照（喂飞书 AI insights）
        "bi_metrics": [
            {"field_name": "metric_key", "type": "Text"},
            {"field_name": "metric_name", "type": "Text"},
            {"field_name": "unit", "type": "Text"},
            {"field_name": "direction", "type": "SingleSelect"},
            {"field_name": "formula", "type": "MultilineText"},
            {"field_name": "synonyms", "type": "MultilineText"},
        ],
    }
    print(json.dumps({
        "app_token": args.app_token,
        "_instruction": (
            "请龙虾用飞书 CLI 在该 app_token 多维表格里建以下 5 张表，"
            "字段按下面 schema 创建。已存在的表跳过。"
        ),
        "tables": schema,
    }, ensure_ascii=False, indent=2))


def _normalize(table: str, raw):
    """把各 PlanA endpoint 的原始 response 扁平化成 [row, row, ...]。
    v0.6.6: 因为 PlanA 没有统一 db-export endpoint，这里按表分别处理。"""
    if isinstance(raw, dict):
        # 各 endpoint 返回结构不一致，依次尝试常见包装键
        for k in ("items", "rows", "patches", "champions", "challenges",
                 "snapshots", "rules", "entries", "experiments", "metrics",
                 "reports", "data"):
            if isinstance(raw.get(k), list):
                return raw[k]
        # 单条 dict（如 monthly-report 返回单期月报）
        return [raw]
    if isinstance(raw, list):
        return raw
    return []


def cmd_snapshot(args):
    """取 6 张表的 db 数据吐 JSON 给龙虾批量写飞书。
    v0.6.6: 不依赖 db-export，直接调 PlanA 各 endpoint。"""
    if not args.app_token:
        print("错误：snapshot 需要 --app_token", file=sys.stderr)
        sys.exit(2)
    out = {"app_token": args.app_token, "tables": {}, "_errors": [], "_summary": {}}
    for t in _TABLES:
        # monthly_reports 需要动态拼当前月（PlanA 强制 query 参数）
        if t == "monthly_reports":
            endpoint = _monthly_endpoint(getattr(args, "year_month", None))
        else:
            endpoint = _TABLE_ENDPOINTS.get(t)
        if not endpoint:
            out["_errors"].append({"table": t, "error": "no endpoint mapping"})
            out["_summary"][t] = 0
            continue
        resp = _http_get(endpoint)
        if isinstance(resp, dict) and "_http_error" in resp:
            out["_errors"].append({"table": t, "endpoint": endpoint, "error": resp})
            out["tables"][t] = []
            out["_summary"][t] = 0
            continue
        rows = _normalize(t, resp)
        out["tables"][t] = rows
        out["_summary"][t] = len(rows)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_schedule_daily(args):
    """配定时任务（v0.6 §3.5.2）。"""
    if not args.app_token or not args.cron:
        print("错误：schedule-daily 需要 --app_token + --cron（形如 '0 9 * * *'）", file=sys.stderr)
        sys.exit(2)
    payload = {"app_token": args.app_token, "cron": args.cron, "tables": _TABLES}
    out = _http_post("/api/chief/bitable-sync/schedule", payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["init-tables", "snapshot-db-to-bitable", "schedule-daily"])
    p.add_argument("--app_token", help="飞书多维表格 app_token")
    p.add_argument("--cron", help="定时表达式（如 '0 9 * * *'）")
    p.add_argument("--year_month", help="snapshot 的 monthly_reports 取哪一月（YYYY-MM，默认当月）")
    args = p.parse_args()

    if args.action == "init-tables":
        cmd_init_tables(args)
    elif args.action == "snapshot-db-to-bitable":
        cmd_snapshot(args)
    elif args.action == "schedule-daily":
        cmd_schedule_daily(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
