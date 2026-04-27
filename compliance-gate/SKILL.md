---
name: compliance-gate
description: 合规底线 skill —— 4 类硬规则（过度承诺/歧视/未成年/未明示主体）+ 2 类软规则（深夜/复聊频率）。透传 PlanA compliance_gate.py（§8.1）。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env: [PLANB_BACKEND_URL]
      bins: [python3]
    skillKey: compliance
    emoji: "🛡"
---

# compliance-gate · 合规底线 skill

## actions

| action | 入参 | 后端 endpoint |
|---|---|---|
| `scan-text` | `text` + `require_entity_hint?` | POST /api/chief/compliance/scan-text |
| `scan-patch` | `patch` (dict) | POST /api/chief/compliance/scan-patch |
| `list-rules` | — | GET /api/chief/compliance/rules |
| `list-violations` | `since?` | GET /api/chief/compliance/violations |

## 行为契约

- verdict ∈ {pass / warn / block}
- block 必须直接拒绝调用方（不可降级）
- warn 落 release_notes 留痕但允许继续

## 复用透传（v0.6 §8.1）

后端 PlanA `services/compliance_gate.py::ComplianceGateAgent.review()` 真实执行。
PlanB 不重写，HTTP 透传到 :18083。
