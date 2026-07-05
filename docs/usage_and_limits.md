# 使用说明与已知限制

## 支持能力

| 项目 | 说明 |
|------|------|
| 业务场景 | 文档摘要、工单分类、客服回复、无依据拒答 |
| 测试集 | 45 条（`eval/test_cases.jsonl`） |
| LLM | DeepSeek API（OpenAI 兼容） |
| 输出 | v1/v2 Prompt 对比 CSV、打分表、准确率摘要 |

## 快速使用

```powershell
cd prompt-eval-lab
.venv\Scripts\Activate.ps1
python scripts/test_llm.py          # 测 API
python scripts/run_eval.py          # 全量批跑
python scripts/generate_score_sheet.py  # 生成打分表
```

单场景评测：

```powershell
python scripts/run_eval.py --scene classify
python scripts/run_eval.py --version v1
```

## 评测方法

1. `run_eval.py` 批量调用 LLM，结果写入 `eval/results/`
2. `generate_score_sheet.py` 按 `key_points` 做**辅助判分**（建议分）
3. 正式对外数据建议 **抽检 10 条** 人工确认（见 `eval/SCORING_超简指南.md`）

准确率公式：

```
(得1题数 + 0.5 × 得0.5题数) / 总题数
```

## 已知限制

- **Demo 级**：无 Web UI、无用户权限、无并发控制
- **辅助判分**：summary/reply 允许同义改写，可能与严格人工打分略有差异
- **refuse 场景** 仅 v1 Prompt，无 v2 对比
- **API 费用**：全量 45 条约 80 次调用，请注意 DeepSeek 余额
- **Key 安全**：`.env` 勿提交 Git；Key 泄露须立即在控制台撤销

## 迭代 Prompt 流程

1. 跑 `run_eval.py` → 看 `*_compare.csv`
2. 看 `score_sheet_full.csv` 找低分题
3. 改 `prompts/{scene}_v1.txt` 或 `_v2.txt`
4. 再跑评测，对比 `accuracy_summary.json` 前后变化

## 文件说明

| 文件 | 用途 |
|------|------|
| `eval/test_cases.jsonl` | 测试集 |
| `eval/score_sheet_full.csv` | 最新辅助打分表 |
| `eval/accuracy_summary.json` | 准确率摘要 |
| `eval/score_sheet_v1.csv` | 首批 11 题人工参考分 |
