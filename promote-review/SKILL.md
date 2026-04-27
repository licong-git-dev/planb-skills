---
name: promote-review
description: 挑战晋升 skill —— 评估 / 渲染对比卡 / 一键替换 / reject。包扎 Plan A promote_review_service + promotion_ceremony endpoint。
version: 0.1.0
metadata:
  openclaw:
    primaryEnv: PLANB_BACKEND_URL
    requires:
      env:
        - PLANB_BACKEND_URL
      bins:
        - python3
    skillKey: promote
    emoji: "🎯"
---

# promote-review · 晋升审核 skill

## 何时使用

挑战实验跑了一段时间后审核员要决定"扶正"还是"放弃"时调本 skill：

- 跑独立 evaluator 看挑战 vs 冠军的 lift
- 看完整对比卡（fields_changed / metric_comparison / risks）
- 一键 approve（替换冠军）/ reject（标 below_threshold 进黑名单）
- 看历史晋升 ceremony 记录

## 操作类型

| action | 说明 | 必填参数 |
|---|---|---|
| `evaluate` | 跑 evaluator 出 verdict | `--experiment_id` |
| `show-ceremony` | 渲染晋升对比卡 | `--experiment_id` |
| `approve` | 同意晋升（替换冠军） | `--experiment_id` |
| `reject` | 拒绝晋升（落黑名单） | `--experiment_id` + `--reason` |

## 调用方式

```bash
python3 ${SKILL_DIR}/run.py --action <动作> [参数...]
```

## 行为契约

1. **顺序强制**：先 evaluate → show-ceremony → 审核员决定 → approve / reject。不允许跳过 ceremony 直接 approve。
2. **approve 走 Plan A 已有 endpoint**：POST /api/chief/challenges/{id}/promote-review，不在本 skill 重做。
3. **reject 写 ChallengeBlacklist**：reason 强制非空，避免黑名单有歧义。
4. **show-ceremony 必带 metric_comparison**：champion vs challenge 的 valid_contact_rate / sample_size / days，让审核员看完就能拍。

## 失败兜底

- experiment 不存在 → 提示"该 experiment_id 不在登记簿，请确认"
- evaluation 不达标 → ceremony 仍然渲染但标 ceremony_ready=false + blocker_reason

## 示例对话

> 审核员：exp-101 怎么样了？
> Skill：
>   1. evaluate --experiment_id exp-101 → "verdict=ready_for_promote_review，+6.7%"
>   2. show-ceremony --experiment_id exp-101 → "完整对比卡（diff / 指标 / 风险）"
>   3. （审核员：通过）approve --experiment_id exp-101 → "已替换冠军，新冠军快照 #snap-xxx"
