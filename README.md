# Prompt Eval Lab

企业内部 LLM **Prompt 模板 + 批量评测工具**（Python）。  
对应实习方案 ①：Prompt 工程 / LLM 应用评测，支持 DeepSeek API + Cursor Vibe Coding 工作流。

## 项目状态

| 项目 | 状态 |
|------|------|
| 测试集 | **45 条**（4 场景） |
| Prompt 模板 | 7 个文件（v1/v2） |
| 批跑脚本 | `run_eval.py` |
| 辅助打分 | `generate_score_sheet.py` |
| 最新评测 | `20260705_105409` |

### 最新准确率（辅助判分，45 题）

| 版本 | 整体 | classify | reply | summary | refuse |
|------|------|----------|-------|---------|--------|
| **v1** | **78.9%** | 100% | 72.7% | 45.8% | 100% |
| **v2** | **72.9%** | 100% | 72.7% | 45.8% | — |

> 分类场景经 Prompt 迭代（易混规则：报表 vs 系统故障、权限 vs 流程）后达到 **100%**。  
> 详细数据见 `eval/accuracy_summary.json`、`eval/score_sheet_full.csv`。

## 快速开始

```powershell
cd d:\Cursortest\prompt-eval-lab
.venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
# 编辑 .env 填入 DEEPSEEK_API_KEY

python scripts/test_llm.py
python scripts/run_eval.py
python scripts/generate_score_sheet.py
```

## 目录结构

```
prompt-eval-lab/
├── prompts/              # 各场景 Prompt 模板
├── eval/
│   ├── test_cases.jsonl       # 45 条测试集
│   ├── score_sheet_full.csv   # 最新辅助打分表
│   ├── accuracy_summary.json  # 准确率摘要
│   └── results/               # 批跑原始输出（gitignore）
├── scripts/
│   ├── test_llm.py
│   ├── run_eval.py
│   └── generate_score_sheet.py
├── docs/usage_and_limits.md
├── lib/llm_client.py
└── config.py
```

## 场景说明

| 场景 | Prompt 文件 | 题数 |
|------|-------------|------|
| summary | summary_v1/v2.txt | 12 |
| classify | classify_v1/v2.txt | 12 |
| reply | reply_v1/v2.txt | 11 |
| refuse | refuse_v1.txt | 10 |

## 可视化 Demo（面试录屏用）

```powershell
pip install streamlit
streamlit run app/demo.py
```

浏览器打开 **http://localhost:8501**，包含 4 个页面：

| 页面 | 用途 |
|------|------|
| 📊 评测总览 | 准确率数字 + 分场景柱状图 |
| 📋 测试集详情 | 单题 v1/v2 输出对比 |
| 🧪 在线试跑 | 实时调 DeepSeek 看效果 |
| ✅ 环境自检 | 一键检查项目是否就绪 |

**CLI 快速自检（不打开浏览器）：**

```powershell
python scripts/verify_project.py
```

## 常用命令

```powershell
# 只跑某场景
python scripts/run_eval.py --scene classify

# 只跑 v1
python scripts/run_eval.py --version v1
```

## 迭代记录（面试可讲）

1. **初版** 11 题：`cls-002` 报表导出错分为「系统故障」
2. **改 Prompt** 增加「报表/导出 → 数据报表」易混规则
3. **扩测试集** 至 45 题，分类场景准确率 **100%**
4. **辅助打分脚本** 自动生成 `score_sheet_full.csv`

## Git / GitHub

```powershell
git add .
git commit -m "feat: complete 45-case prompt eval pipeline"
git remote add origin https://github.com/你的用户名/prompt-eval-lab.git
git push -u origin main
```

勿提交 `.env` 和 `eval/results/`。

## 相关文档

- [`docs/usage_and_limits.md`](docs/usage_and_limits.md) — 使用说明与限制
- [`eval/SCORING_超简指南.md`](eval/SCORING_超简指南.md) — 打分方法
- [`../alternative-internship-experiences.md`](../alternative-internship-experiences.md) — 方案 ① 说明
