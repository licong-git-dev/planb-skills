---
name: risk-gate
description: 风险门 skill —— 4 硬阈值数值检查（chatIntensity≤80 / candidateRechatLimit≤10 / candidateRechatInterval≥30 / innovation_account_ids≤3）。透传 PlanA risk_gate.py 纯函数。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: risk
    emoji: "⚠"
---

# risk-gate · 风险门 skill

## actions

| action | 入参 | 后端 endpoint |
|---|---|---|
| `validate` | `patch` | POST /api/chief/risk-gate/validate |
| `list-thresholds` | — | GET /api/chief/risk-gate/thresholds |
| `explain-violation` | `violation_id` | GET /api/chief/risk-gate/violations/{id} |

## 4 硬阈值

- MAX_CHAT_INTENSITY = 80
- MAX_CANDIDATE_RECHAT_LIMIT = 10
- MIN_CANDIDATE_RECHAT_INTERVAL_MIN = 30
- MAX_INNOVATION_ACCOUNT_COUNT = 3

## 行为契约

- block 必须直接拒绝（不可降级到 warn）
- 任何 challenge revision 产出后必须自动过 validate
