---
name: metric-registry
description: 指标登记 + 自然语言匹配 skill —— 列出 / lookup / create / link 指标。让龙虾把"获客成本"映射到 cost_per_contact 这种 key。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: metric
    emoji: "📐"
---

# metric-registry · 指标登记 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `list` | — | GET /api/chief/metrics |
| `lookup` | `utterance` | GET /api/chief/metrics/lookup?utterance={} |
| `create` | `key` + `name` + `formula` + `synonyms[]` | POST /api/chief/metrics |
| `update` | `key` + `name?` + `formula?` + `synonyms[]?` | POST /api/chief/metrics/{key} |
| `link` | `metric_key` + `bi_metric_name` | POST /api/chief/metrics/{key}/link |

## 行为契约

- lookup 出 verdict ∈ {exact_key / chinese_name / synonym / none}
- 命中歧义时返回 candidates 列表，让龙虾让审核员消歧义
- BI 30 指标命名空间是 link 的目标
