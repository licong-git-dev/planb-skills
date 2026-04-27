#!/usr/bin/env python3
"""challenge-orchestrator skill 入口。"""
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
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_detail": e.read().decode("utf-8", errors="replace")}
    except urllib.error.URLError as e:
        return {"_http_error": -1, "_detail": str(e.reason)}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--action", required=True,
                   choices=["launch", "evaluate", "list", "get", "freeze", "evolve-scripts"])
    p.add_argument("--experiment_id")
    p.add_argument("--champion_boss_account_id")
    p.add_argument("--position_id")
    p.add_argument("--innovation_account_ids", help="JSON list")
    p.add_argument("--job_intent_hints")
    p.add_argument("--observation_window_days", type=int, default=7)
    p.add_argument("--evaluation_end_date")
    p.add_argument("--reason")
    p.add_argument("--status")
    p.add_argument("--population_size", type=int)
    p.add_argument("--top_k", type=int)
    p.add_argument("--generations", type=int)
    p.add_argument("--seed_script")
    args = p.parse_args()

    if args.action == "launch":
        ids = json.loads(args.innovation_account_ids or "[]")
        if len(ids) > 3:
            print("错误：innovation_account_ids 长度 > 3（违反 risk-gate）", file=sys.stderr); sys.exit(1)
        out = _http("POST", "/api/chief/challenges/launch", {
            "champion_boss_account_id": args.champion_boss_account_id,
            "position_id": args.position_id,
            "innovation_account_ids": ids,
            "job_intent_hints": args.job_intent_hints,
            "observation_window_days": args.observation_window_days,
        })
    elif args.action == "evaluate":
        body = {}
        if args.evaluation_end_date:
            body["evaluation_end_date"] = args.evaluation_end_date
        out = _http("POST", f"/api/chief/challenges/{args.experiment_id}/evaluate", body)
    elif args.action == "list":
        path = "/api/chief/challenges"
        if args.status:
            path += f"?status={args.status}"
        out = _http("GET", path)
    elif args.action == "get":
        out = _http("GET", f"/api/chief/challenges/{args.experiment_id}")
    elif args.action == "freeze":
        out = _http("POST", f"/api/chief/challenges/{args.experiment_id}/freeze",
                    {"reason": args.reason})
    else:  # evolve-scripts
        if args.top_k and args.population_size and args.top_k > args.population_size:
            print("错误：top_k > population_size（违反 evolve-scripts 状态机 027）", file=sys.stderr); sys.exit(1)
        body = {"position_id": args.position_id, "job_intent_hints": args.job_intent_hints}
        for k in ("population_size", "top_k", "generations", "seed_script"):
            v = getattr(args, k)
            if v is not None:
                body[k] = v
        out = _http("POST", f"/api/chief/challenges/{args.experiment_id}/evolve-greeting-scripts", body)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
