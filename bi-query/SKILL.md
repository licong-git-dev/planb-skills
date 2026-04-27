---
name: bi-query
description: 数据问数 skill —— 查冠军获取率 / 月报 / 迭代时间线 / 候选人画像。包扎 Al_Report_Analysis NL2SQL + Plan A monthly_report / iteration_timeline endpoint。
version: 0.1.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env:
        - PLANB_BACKEND_URL
      bins:
        - python3
    skillKey: bi
    emoji: "📊"
---

# bi-query · 数据问数 skill

## 何时使用

审核员需要"看一下"任意业务数据时调本 skill：

- 这周 / 上周冠军获取率多少
- 上月 ROI 怎么样（每条有效联系方式成本）
- 4 月 chief 迭代了多少 borrow rules
- 某岗位的候选人 funnel 分布
- 自由问数（"昨天打招呼最少的账号是谁"）

## 操作类型

| action | 说明 | 必填参数 |
|---|---|---|
| `champion-rate` | 冠军获取率（按周 / 按月） | `--period`（week / month） |
| `monthly-report` | 月度成绩单 | `--year_month`（"2026-04"） |
| `iteration-timeline` | 月内 borrow rules + champion snapshots | `--year_month` |
| `roi` | ROI 摘要 | `--year_month` + `--contact_count`（可选） |
| `nl-query` | 自由 NL 问数（走 Al_Report_Analysis） | `--utterance` |

## 调用方式

```bash
python3 ${SKILL_DIR}/run.py --action <动作> [参数...]
```

## 行为契约

1. **数字带单位**：百分比写 "30.0%" 不写 "0.30"；CNY 带 ¥；样本数带 "N=..."。
2. **空数据降级**：BI 取数失败 / 数据为空 → 明确说"本月暂无数据"，不强行编。
3. **趋势附加 context**：环比涨跌 ≥10% 自动加一句"（环比上月 +12%，可能因 X 原因）"。
4. **NL 问数返回 SQL**：让审核员能复核 chief 是否问对问题。

## 失败兜底

- planB 后端 5xx → "后端不可达"
- NL 问数模糊 → 让审核员补充"具体看哪个指标？冠军组 / 挑战组 / 全部？"

## 示例对话

> 审核员：上月 ROI 怎么样
> Skill：monthly-report --year_month "2026-03" --contact_count 1500
> 输出：
>   "📅 2026-03 月度成绩单：NL 改配 12 次（已发布 8 / 部分 2 / 失败 2），
>    冠军快照 5 个岗位，借鉴规则新增 7 条。
>    💰 ROI：本月 1500 条有效联系方式 / 成本 ¥4500 → 每条 ¥3.00，环比 ↓12.5%"
