---
name: daily-meeting
description: 早会编排 skill ——含 v0.5 §5.4 "建议→落地" 链路核心 2 个 ⭐ action：generate-action-plan-from-suggestion + load-bitable-suggestion。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: meeting
    emoji: "📅"
---

# daily-meeting · 早会编排 skill

## actions

| action | 入参 | endpoint | 用途 |
|---|---|---|---|
| `create` | `reviewer_id` + `meeting_date` | POST /api/chief/meetings | 创建当日 meeting |
| `advance` | `meeting_id` + `step` + payload | POST /api/chief/meetings/{id}/advance | 推进状态机（invite/recap_fill/set_targets/plan_action/finalize）|
| `list-targets` | `meeting_id` | GET /api/chief/meetings/{id}/targets | 看目标 |
| `finalize` | `meeting_id` | POST /api/chief/meetings/{id}/advance(finalize) | 定稿 |
| `execute-action-plan` | `meeting_id` | POST /api/chief/meetings/{id}/execute | 执行结构化 action_plan |
| ⭐ `generate-action-plan-from-suggestion` | `meeting_id` + `suggestion_text` | POST /api/chief/meetings/{id}/translate-suggestion | NL 建议→action_plan |
| ⭐ `load-bitable-suggestion` | `bitable_app_token` + `record_id` | POST /api/chief/meetings/load-bitable | 从飞书表格拉建议 |

## 建议→落地链路（v0.5 §5.4）

⭐ 标记的 2 个 action 是核心：飞书 AI 给建议 → load-bitable-suggestion 拉到 meeting →
generate-action-plan-from-suggestion 翻译成结构化 → execute-action-plan 真落地。

后端 `generate-action-plan-from-suggestion` 复用 PlanA `nl_intent_interpreter`。
