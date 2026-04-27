---
name: release-pipeline
description: 批量发布流水线 skill —— ConfigBundle 级别的整套话术批量发版（与 config-manager 单 application 级别区分）。
version: 0.4.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env:
        - PLANB_BACKEND_URL
      bins:
        - python3
    skillKey: release
    emoji: "🚀"
---

# release-pipeline · 批量发布流水线 skill

## 何时使用

- 一次性把整套话术 bundle 推送到所有账号
- 整批回滚某次发布
- 审计发布历史

## actions

| action | 入参 | 后端 endpoint |
|---|---|---|
| `plan` | `bundle_version_id` | POST /api/release/plan |
| `execute` | `release_id` | POST /api/release/{id}/execute |
| `verify` | `release_id` | GET /api/release/{id}/verify |
| `rollback` | `release_id` | POST /api/release/{id}/rollback |
| `list-snapshots` | — | GET /api/release/snapshots |

## 与 config-manager 区别

- config-manager.modify/publish：**单 application**（NL 改配 1 次提交）
- release-pipeline：**整 bundle**（一套话术 N 字段一起发）

## 行为契约

- execute 前 plan 必须存在
- rollback 仅限已 published 状态
