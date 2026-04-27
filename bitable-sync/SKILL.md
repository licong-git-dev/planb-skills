---
name: bitable-sync
description: 飞书多维表格同步 skill —— 把 SQLite 数据库快照导入 6 张主表 / 反向拉取多维表格变更。严格单向 db→bitable 离线快照（不做 1.5 向）。
version: 0.1.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env:
        - PLANB_BACKEND_URL
      bins:
        - python3
    skillKey: bitable
    emoji: "📋"
---

# bitable-sync · 多维表格同步 skill

## 何时使用

- 每天 / 每周想把 chief 工作流水汇总到飞书多维表格让团队都能看
- 月初做月报：先把上月数据 sync 到表格，再让别人在表格里 review
- 想给老板看一份"过去 N 天 chief 干了什么"的视图

## 6 张主表（在飞书多维表格里建）

| 表名 | 内容 | 来源表 |
|---|---|---|
| `champions` | 冠军快照 | ChampionConfigSnapshot |
| `challenges` | 挑战实验 + 评估结果 | （Plan A in-memory + 月报聚合） |
| `patches` | NL 改配申请 | ChiefPatchApplication |
| `borrow_rules` | 借鉴规则 | MemoryEntry where category=feature_borrow_rule |
| `monthly_reports` | 月报快照（按月一行） | services/monthly_report 输出 |
| `bi_metrics` | 30 个 BI 指标日聚合（喂飞书 AI insights） | services/bi_query 输出 |

## 操作类型

| action | 说明 | 必填参数 |
|---|---|---|
| `snapshot-db-to-bitable` | 一次性把 SQLite → 6 张表（覆盖已有行） | `--app_token` |
| `pull-from-bitable` | 反向拉表格变更（第二阶段，**目前不实现**——严格单向） | — |
| `init-tables` | 在空 bitable 里建好 6 张表的字段（一次性） | `--app_token` |
| `schedule-daily` | 配置每天 09:00 自动 snapshot（cron） | `--app_token` `--cron` |

## 调用方式

```bash
# 在飞书龙虾内部直接说：
"@首席智寻官 bitable-sync init-tables app_token=AAAxxx"
# 龙虾用飞书 CLI 直接调多维表格 API；本 skill 内部调 planB 后端
# 把 db 数据吐 JSON 给龙虾，龙虾再批量 create_records。
```

## 行为契约

1. **覆盖式快照**：每次 sync 清空目标表所有行再重写（先快后稳，不做 diff）。
2. **批次 1000 行**：飞书 bitable 单次 batch_create 上限，超了自动分批。
3. **field 不存在自动建**：第一次 sync 表头不齐时调 init-tables 顺便建。
4. **app_token 由龙虾保存**：放在 ~/workspace/agent/state/bitable_app_token.txt（v0.6 单龙虾架构下）。

## 失败兜底

- planB 后端取数失败 → 报具体表名 + 行数 + 缺哪段数据
- 飞书 API 限流 → 退避 30s 后重试 1 次

## 示例对话

> 审核员：把 4 月的数据同步到飞书表格里
> Skill 流程：
>   1. 调 planB 后端 GET /api/chief/db-export?tables=champions,patches,...&start=2026-04-01
>   2. 龙虾用飞书 CLI 调 base:record:create 批量写
>   3. 返回 "已同步 6 张表，共 N 行（champions 8，patches 23，borrow 7，挑战 3，月报 1，bi_metrics 30）"

## 阶段说明

- **本 skill 严格单向 db→bitable**：只读展示，不做 1.5 向
- 飞书多维表格里**禁止直接改数字** —— 下次 sync 会被覆盖
- 任何修改 / 发布 / 晋升 → 飞书 IM @ 首席智寻官，走 skill 链路真改
- `pull-from-bitable` action 保留 stub 但**不实现**，避免架构耦合飞书表格状态机
