---
name: exception-recovery
description: 异常恢复 skill —— 列异常单 / 单账号重试 / 升级 / 冻结账号 / alerts 认领。复用 PlanA recovery_controller + alerts_store + Server_new exception_monitor。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: recovery
    emoji: "🚑"
---

# exception-recovery · 异常恢复 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `list-incidents` | `since` + `severity?` | GET /api/chief/incidents |
| `retry-account` | `boss_account_id` | POST /api/chief/incidents/retry |
| `escalate` | `incident_id` | POST /api/chief/incidents/{id}/escalate |
| `freeze-account` | `boss_account_id` + `reason` | POST /api/chief/accounts/{id}/freeze |
| `list-alerts` | `level=critical|warn` | GET /api/chief/alerts |
| `acknowledge-alert` | `alert_id` + `reviewer_id` | POST /api/chief/alerts/{id}/acknowledge |

## 行为契约

- critical alert 必须主动推 licong（不能等查）
- escalate 后 retry 必须有 backoff（避免雪崩）
