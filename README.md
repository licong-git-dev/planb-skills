# planb-skills

OpenClaw skills for **首席智寻官 PlanB**（Feishu 龙虾军团版）。

17 个核心 skill，标准 OpenClaw `SKILL.md` 格式 + `run.py` HTTP 薄壳，由飞书云端龙虾通过 `npx skills add` / `git clone` 加载。

## 安装（云端龙虾）

```bash
cd ~/workspace
git clone https://github.com/licong-git-dev/planb-skills.git skills
ls skills/
```

## Skill 列表

| skill | 职责 |
|---|---|
| `account-pool` | RPA BOSS 账号池管理 |
| `bi-query` | BI 数据问数（冠军率 / 月报 / 迭代时间线） |
| `bitable-sync` | DB ↔ 飞书多维表格严格单向同步 |
| `challenge-orchestrator` | 挑战实验编排 |
| `chief-context` | 首席智寻官上下文/记忆 |
| `compliance-gate` | 合规网关 |
| `config-manager` | 配置治理（query/modify/backup/rollback/preview-impact） |
| `daily-meeting` | 每日早会 + 建议→落地链 |
| `exception-recovery` | 异常恢复 |
| `feature-borrow` | 跨子能力借鉴 |
| `metric-registry` | 指标注册表 |
| `promote-review` | 子能力晋升评审 |
| `proposal-workbench` | 提案工作台 |
| `release-pipeline` | 发布流水线 |
| `reviewer-feedback` | 评审反馈 |
| `risk-gate` | 风险网关（爆炸半径） |
| `rpa-task` | 8 种 RPA 任务调度（NURTURE/GREET/REPLY/RECHAT/REST/SYNC_POSITION/RIGHTS/SUPPLEMENT） |

## 后端

所有 skill 透传到 PlanB 后端 `:18084/planB/*`，再由 PlanB 透传 PlanA `:18083`。

## License

Internal use only.
