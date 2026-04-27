---
name: chief-context
description: 首席智寻官的上下文 / 记忆 / 角色管理 skill —— recall / save memory + 取 persona。复用 PlanA memory_palace_store + chief_persona。v0.6 单龙虾架构下专用。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: context
    emoji: "🧠"
---

# chief-context · 首席智寻官上下文 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `recall-memory` | `category` + `query?` | POST /api/chief/memory/recall |
| `save-memory` | `category` + `key` + `content` + `tags[]?` | POST /api/chief/memory |
| `list-memory` | `category` | GET /api/chief/memory?category={} |
| `get-persona` | — | GET /api/chief/persona |

## 行为契约

- save-memory 必须带 category（user / feedback / project / reference）
- get-persona 在每个 LLM 调用前注入 prompt（保证口吻一致）
