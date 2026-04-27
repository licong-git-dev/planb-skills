---
name: config-manager
description: 一站式配置管理 skill —— 查询 / 修改 / 发布 / 回滚 / preview / 话术配置查询。集成 PlanA compliance + risk + blast_radius 透传 + 47 条状态机硬约束。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env:
        - PLANB_BACKEND_URL
      bins:
        - python3
    skillKey: config
    emoji: "🛠"
---

# config-manager · 配置管理 skill（v0.4 扩展）

## 何时使用

- 查询某个账号 / 岗位的当前配置（话术 / 复聊 / 工作时段 ...）
- 用自然语言修改一组账号的配置
- 发布前 dry-run 看影响面 + 合规预检
- 误发布后回滚字段值
- 备份当前配置快照
- **新增**：审核员问"这个公司这个岗位用了什么话术？"

## actions

| action | 入参 | 后端 endpoint |
|---|---|---|
| `query` | `account_id` 或 `bi_cid` | GET /api/chief/accounts/{id} |
| `query-by-position` | `position_id` | GET /api/chief/positions/{id}/config |
| `script-config-query` | `company_id?` + `position_id?` + `account_id?` | GET /api/chief/script-config |
| `modify` | `utterance` + `accounts[]` | POST /api/chief/patches |
| `preview` | `application_id` | GET /api/chief/patches/{id}/preview-impact |
| `publish` | `application_id` | POST /api/chief/patches/{id}/publish |
| `rollback` | `application_id` | POST /api/chief/patches/{id}/rollback |
| `backup` | `position_id` | POST /api/chief/champion-configs/snapshot |
| `list-recent` | `limit=20` | GET /api/chief/patches |
| `work-time` | `account_id` + `ranges[]` | PATCH /api/chief/agent-config/work-time |

## 行为契约（按 docs/CONFIG_STATE_MACHINES.md 47 条状态机）

### 强制约束（违反直接拒绝）

1. **001 isRechat 联动**：若 patch 含 isRechat=false → 后端忽略 candidateRechatLimit/Interval 值（不覆盖历史配置）
2. **007 isReply 依赖链**：candidateRechatLimit ≠ 0 时强制 isReply=1（否则 AI 不会执行复聊）
3. **chatIntensity 范围**：1/2/3 三档枚举（不是 1-80！前端枚举显示）
4. **candidateRechatLimit**：1-5（前端约束）
5. **candidateRechatInterval**：0-24（小时单位，不是分钟）
6. **modify 后必须 preview 再 publish**：跳过 preview 直接 publish 是错误用法

### 复用透传契约（v0.6 §8.1）

修改链路自动包扎：
```
modify → preview → compliance_gate.review() → risk_gate.validate() →
blast_radius_preview() → publish (compliance verdict=block 时硬阻断)
```

不重写 PlanA gate，HTTP 透传即可。

### 失败兜底

- compliance block → 返回 reasons + fields_with_issues + "建议换 angle"
- publish 部分失败 → release_notes 留每账号成败
- rollback 仅限 published / partial_published 状态

## 示例对话

> 审核员：把岗位 pos-001 的复聊上限改到 5
> Skill：
>   1. modify utterance="把复聊上限改到 5" accounts=[{position_id:pos-001}]
>   2. preview application_id=<id>
>      → "影响 12 账号，verdict=warn（>8 不行；5≤8 OK），无 block"
>   3. （审核员确认）publish application_id=<id>
>      → "已发布到 12 账号，全部成功"

> 审核员：'XX 公司' 'YY 岗位' 用的什么话术？
> Skill：script-config-query company_id=XX position_id=YY
>   → 返回该范围所有账号的 greet_script / reply_script / FAQ / custom_context 模板
>   → 关联 bi-query.metric 拿成功率（"招呼线索录入率"等）→ 首席智寻官综合给出建议
