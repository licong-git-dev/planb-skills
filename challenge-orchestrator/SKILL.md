---
name: challenge-orchestrator
description: 挑战实验编排 skill —— launch / evaluate / list / get / freeze + evolve-scripts 演化式话术。复用 PlanA ChallengeOrchestrator + ExperimentEvaluator。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires: { env: [PLANB_BACKEND_URL], bins: [python3] }
    skillKey: challenge
    emoji: "🧪"
---

# challenge-orchestrator · 挑战实验 skill

## actions

| action | 入参 | endpoint |
|---|---|---|
| `launch` | `champion_boss_account_id` + `position_id` + `innovation_account_ids[]` (≤3) + `job_intent_hints` | POST /api/chief/challenges/launch |
| `evaluate` | `experiment_id` + `evaluation_end_date?` | POST /api/chief/challenges/{id}/evaluate |
| `list` | `status?` | GET /api/chief/challenges |
| `get` | `experiment_id` | GET /api/chief/challenges/{id} |
| `freeze` | `experiment_id` + `reason` | POST /api/chief/challenges/{id}/freeze |
| `evolve-scripts` | `experiment_id` + `population_size?` + `top_k?` + `generations?` | POST /api/chief/challenges/{id}/evolve-greeting-scripts |

## 行为契约

- innovation_account_ids 长度硬限 ≤ 3（见 risk-gate）
- launch 后必须等评估窗口（observation_window_days，默认 7）才能 evaluate
- evolve-scripts: top_k ≤ population_size（前端 chief 状态机 027）
