#!/usr/bin/env python3
"""bi-query skill 入口。"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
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
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def cmd_champion_rate(args):
    out = _http("GET", f"/api/chief/champion-rate?period={args.period or 'week'}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_monthly_report(args):
    if not args.year_month:
        print("错误：monthly-report 需要 --year_month", file=sys.stderr)
        sys.exit(2)
    qs = urllib.parse.urlencode({
        "year_month": args.year_month,
        **({"contact_count": args.contact_count} if args.contact_count else {}),
    })
    out = _http("GET", f"/api/chief/monthly-report?{qs}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_iteration_timeline(args):
    if not args.year_month:
        print("错误：iteration-timeline 需要 --year_month", file=sys.stderr)
        sys.exit(2)
    out = _http("GET", f"/api/chief/iteration-timeline?year_month={args.year_month}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_roi(args):
    if not args.year_month:
        print("错误：roi 需要 --year_month", file=sys.stderr)
        sys.exit(2)
    qs = {"year_month": args.year_month}
    if args.contact_count:
        qs["contact_count"] = args.contact_count
    out = _http("GET", "/api/chief/monthly-report?" + urllib.parse.urlencode(qs))
    if "roi_summary" in out:
        print(out.get("roi_summary") or "本月暂无 ROI 数据")
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_nl_query(args):
    if not args.utterance:
        print("错误：nl-query 需要 --utterance", file=sys.stderr)
        sys.exit(2)
    out = _http("POST", "/api/chief/nl-query", {"utterance": args.utterance})
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_metric(args):
    """30 个 BI 预定义指标统一入口（v0.6 §3.4.1）。"""
    if not args.metric_name:
        print("错误：metric 需要 --metric_name（30 指标之一）", file=sys.stderr)
        sys.exit(2)
    qs = {"metric": args.metric_name}
    if args.period:
        qs["period"] = args.period
    if args.dimension:
        qs["dim"] = args.dimension
    out = _http("GET", "/api/chief/bi-query?" + urllib.parse.urlencode(qs))
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_funnel(args):
    """推送→到面→入职 漏斗分布。"""
    qs = {}
    if args.position_id:
        qs["position_id"] = args.position_id
    if args.date_range:
        qs["date_range"] = args.date_range
    out = _http("GET", "/api/chief/funnel?" + urllib.parse.urlencode(qs))
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_today_top_three(_args):
    out = _http("GET", "/api/chief/today-top-three")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_onboarding_briefing(args):
    qs = f"?period_days={args.period_days or 30}"
    out = _http("GET", f"/api/chief/onboarding-briefing{qs}")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_candidate_reply_stats(args):
    """v0.5 新增：Agent 项目调用统计（失败率 / 响应延迟）。"""
    qs = {}
    if args.since:
        qs["since"] = args.since
    if args.account_id:
        qs["account_id"] = args.account_id
    out = _http("GET", "/api/chief/candidate-reply-stats?" + urllib.parse.urlencode(qs))
    print(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["champion-rate", "monthly-report", "iteration-timeline",
                            "roi", "nl-query", "metric", "funnel",
                            "today-top-three", "onboarding-briefing", "candidate-reply-stats"])
    p.add_argument("--period", choices=["week", "month"])
    p.add_argument("--year_month")
    p.add_argument("--contact_count")
    p.add_argument("--utterance")
    # metric
    p.add_argument("--metric_name", help="BI 30 指标之一（推送人数 / 招呼线索录入率 等）")
    p.add_argument("--dimension", help="维度（岗位/账号/团队）")
    # funnel
    p.add_argument("--position_id")
    p.add_argument("--date_range", help="形如 2026-04-01,2026-04-30")
    # onboarding
    p.add_argument("--period_days", type=int)
    # candidate-reply-stats
    p.add_argument("--since")
    p.add_argument("--account_id")
    args = p.parse_args()

    handlers = {
        "champion-rate": cmd_champion_rate,
        "monthly-report": cmd_monthly_report,
        "iteration-timeline": cmd_iteration_timeline,
        "roi": cmd_roi,
        "nl-query": cmd_nl_query,
        "metric": cmd_metric,
        "funnel": cmd_funnel,
        "today-top-three": cmd_today_top_three,
        "onboarding-briefing": cmd_onboarding_briefing,
        "candidate-reply-stats": cmd_candidate_reply_stats,
    }
    handlers[args.action](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
