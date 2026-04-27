---
name: rpa-task
description: RPA 任务编排 skill —— 把 8 种 TaskType 的执行顺序交给 AI 决定。薄壳 HTTP 调 PlanB :18084 → 透传到 PlanA :18083 → 入队按 boss_account_id 分桶 → 多台 RPA 云电脑各自 pull。Server_new 零改动。
version: 0.5.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env:
        - PLANB_BACKEND_URL
      bins:
        - python3
    skillKey: rpa
    emoji: "🕐"
---

# rpa-task · RPA 任务编排 skill

## 何时使用

需要让 RPA 客户端做事时调用：

- 安排今天先打招呼 30 个，再复聊 50 个，再休息 5 分钟
- 临时暂停所有任务（早会前先停）
- 看当前任务队列 + 执行进度
- 取消某个任务

## 8 种 TaskType（严格按 docs/TASKTYPE_DEEP_DIVE.md）

| value | name | 调 Agent? | 业务约束 |
|---|---|---|---|
| 1 | NURTURE 养号 | ✗ | 无 |
| 2 | GREET 打招呼 | ✓（个性化文案） | 必填 boss_job_id + greet_task_config_id |
| 3 | REPLY 自动回复 | ✓ | **不能被显式 dispatch**（反应式中断触发）|
| 4 | RECHAT 复聊 | ✓（is_apply_rechat=True） | 无 |
| 5 | REST 休息 | ~（嵌套 ReplyTask 时间接调） | 必填 task_duration |
| 6 | SYNC_POSITION | ✗ | 无 |
| 7 | RIGHTS 权益 | ✗ | 抓权益快照 + 截图 |
| 8 | SUPPLEMENT 补录 | ✗（修正 v0.4：纯 GUI 无 AI） | 无 |

## actions

| action | 入参（必填粗体） | 后端 endpoint（统一 PLANB_BACKEND_URL → 透传 PlanA :18083） |
|---|---|---|
| `dispatch` | **boss_account_id** + **tasks[]** | POST /api/recuritai/recruit-ai/server/task/arrange |
| `pause` | boss_account_id? | POST /api/chief/rpa-task/pause |
| `resume` | boss_account_id? | POST /api/chief/rpa-task/resume |
| `status` | boss_account_id? | GET /api/chief/rpa-task/status |
| `cancel` | **task_id** | POST /api/chief/rpa-task/{task_id}/cancel |
| `list-history` | since + limit? | GET /api/chief/rpa-history |

## tasks[] 单条 schema（按 TASKTYPE_DEEP_DIVE 的统一 payload）

```json
{
  "task_type": 2,
  "count": 30,
  "task_duration": 1800,
  "agent_start_time": "09:00:00",
  "agent_end_time": "11:00:00",
  "position_id": 462,
  "greet_task_config_id": 459,
  "boss_job_id": "bfcd83d1...",
  "filter_region": "武汉-硚口区",
  "extra_params": {"isReply": 1}
}
```

## 行为契约（强约束）

1. **REPLY 不可显式 dispatch**：检测到 `task_type=3` → 拒绝并提示"REPLY 由 task_scheduler 反应式中断自动触发"。
2. **连续 ≥3 个 GREET/RECHAT 后必须紧跟 REST**：避免触发 BOSS 反作弊。
3. **GREET 必填字段校验**：缺 boss_job_id / greet_task_config_id → 直接拒绝（不提交到 RPC）。
4. **REST 必填 task_duration**：缺则用默认 300 秒（5 分钟）。
5. **SUPPLEMENT 是纯 GUI 无 AI**（v0.4 修正）：调用方不要传 AI 相关参数。
6. **isReply 默认 1**：GREET / REPLY / REST 的 extra_params.isReply 缺失时填 1（保持反应式中断行为）。

## 失败兜底

- Server_new RPC 不可达（5xx / 连接拒绝）→ "RPA 服务不可达，检查 47.97.99.160 上 Server_new RPC 是否启动（:18085）"
- tasks 为空 → 反问"今天要做哪些任务？"
- 业务约束违反 → 列出具体规则名 + 修正建议

## 示例对话

> 审核员：今天打招呼 30 个，复聊 50 个，下午休息一会儿
> Skill 翻译：[GREET 30, REST 1, RECHAT 50, REST 1]（自动插 REST 防反作弊）
> dispatch → "已编排 4 任务，预计 2h 30m"
