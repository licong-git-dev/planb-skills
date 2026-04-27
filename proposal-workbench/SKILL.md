---
name: proposal-workbench
description: 工作台提案流水线 skill —— 创建/列表/状态转换/评论 ChiefPatchApplication / WorkbenchProposal。复用 PlanA proposal_workbench_service。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: proposal
    emoji: "📋"
---

# proposal-workbench · 工作台提案 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `create` | `workbench_id` + `revision` | POST /api/workbench/{id}/proposal |
| `list` | `status?` | GET /api/workbench/proposals |
| `transition` | `proposal_id` + `target_status` | POST /api/workbench/proposals/{id}/transition |
| `comment` | `proposal_id` + `comment` | POST /api/workbench/proposals/{id}/comments |
| `get-history` | `proposal_id` | GET /api/workbench/proposals/{id}/history |

## 行为契约

- transition 严格按状态机（draft→review→approved/rejected）
- 复用 PlanA WorkbenchSession schema
