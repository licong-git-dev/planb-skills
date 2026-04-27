---
name: account-pool
description: 账号池管理 skill —— 列表 / 绑定岗位 / 解绑 / 配额。复用 PlanA Server_new user_binder + 权益分配。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: account
    emoji: "👥"
---

# account-pool · 账号池 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `list` | `account_type?` + `status?` | GET /api/chief/accounts |
| `bind` | `boss_account_id` + `position_id` | POST /api/chief/accounts/{id}/bind |
| `unbind` | `boss_account_id` + `position_id` | POST /api/chief/accounts/{id}/unbind |
| `get-quota` | `boss_account_id` | GET /api/chief/accounts/{id}/quota |
| `set-quota` | `boss_account_id` + `quota_type` + `value` | POST /api/chief/accounts/{id}/quota |

## 行为契约

- 绑定前检查权益余额（max_agent_num - assigned_agent_count）
- 状态机 014：assignmentPolicyType 切换时清空 assignmentUserId
