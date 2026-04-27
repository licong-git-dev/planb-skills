---
name: reviewer-feedback
description: 审核员反馈日志 skill —— 写反馈 / 列最近 / 判断是否换思路。让 chief 反复推同款被拒后能换 angle。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: feedback
    emoji: "💭"
---

# reviewer-feedback · 审核员反馈 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `log` | `subject_kind` + `subject_id` + `subject_signature` + `decision` + `reason?` | POST /api/chief/reviewer-feedback |
| `list-recent` | `limit?` + `subject_kind?` | GET /api/chief/reviewer-feedback |
| `should-change-angle` | `subject_signature` + `threshold=2` + `lookback_days=14` | GET /api/chief/reviewer-feedback/should-change-angle |

## 行为契约

- 首席智寻官在生成下一轮 modify_config 前**必须**先查 should-change-angle
- 命中时 prompt 注入"该换思路了"，避免反复推同款
- v0.5 §5.4 链路：每次 bitable_suggestion 执行结束都要 log
