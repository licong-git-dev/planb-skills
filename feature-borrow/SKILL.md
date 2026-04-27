---
name: feature-borrow
description: 借鉴规则管理 skill —— PlanB 配置变更时主动套用 PlanA 已验证的 borrow rules，避免重复证伪同一假设。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: borrow
    emoji: "🌱"
---

# feature-borrow · 借鉴规则 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `list-applicable` | `position_id` | GET /api/chief/feature-borrow-rules?position_id={} |
| `list-all` | `include_disabled?` | GET /api/chief/feature-borrow-rules |
| `disable` | `entry_id` + `reason` | POST /api/chief/feature-borrow-rules/{id}/disable |
| `clear-all` | — | DELETE /api/chief/feature-borrow-rules |

## 行为契约

- PlanB 配置变更前必须 list-applicable（自动套用同岗位规则）
- disable 走软删（保留 audit trail）
