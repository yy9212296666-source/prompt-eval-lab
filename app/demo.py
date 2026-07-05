"""
Prompt Eval Lab 可视化 Demo

启动:
  cd prompt-eval-lab
  .venv\\Scripts\\activate
  pip install streamlit
  streamlit run app/demo.py
"""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import PROMPTS_DIR, get_llm_settings
from lib.llm_client import chat

st.set_page_config(
    page_title="Prompt Eval Lab Demo",
    page_icon="📊",
    layout="wide",
)

SCENE_LABELS = {
    "summary": "文档摘要",
    "classify": "工单分类",
    "reply": "客服回复",
    "refuse": "无依据拒答",
}


@st.cache_data
def load_summary() -> dict:
    path = ROOT / "eval" / "accuracy_summary.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data
def load_scores() -> pd.DataFrame:
    path = ROOT / "eval" / "score_sheet_full.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def latest_compare_csv() -> Path | None:
    files = sorted(
        (ROOT / "eval" / "results").glob("*_compare.csv"),
        key=lambda p: p.stat().st_mtime,
    )
    return files[-1] if files else None


@st.cache_data
def load_compare() -> pd.DataFrame:
    path = latest_compare_csv()
    if not path:
        return pd.DataFrame()
    return pd.read_csv(path)


def load_test_cases() -> list[dict]:
    cases = []
    path = ROOT / "eval" / "test_cases.jsonl"
    if not path.exists():
        return cases
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                cases.append(json.loads(line))
    return cases


def load_prompt(scene: str, version: str) -> str:
    return (PROMPTS_DIR / f"{scene}_{version}.txt").read_text(encoding="utf-8")


def check_api() -> tuple[bool, str]:
    try:
        get_llm_settings()
        reply = chat("你是助手，一句话回答。", "说：API 正常")
        return True, reply[:80]
    except Exception as e:
        return False, str(e)


st.sidebar.title("Prompt Eval Lab")
st.sidebar.markdown("企业内部 LLM Prompt 评测 Demo")

page = st.sidebar.radio(
    "页面",
    ["📊 评测总览", "📋 测试集详情", "🧪 在线试跑", "✅ 环境自检"],
)

summary = load_summary()
scores_df = load_scores()
compare_df = load_compare()

if page == "📊 评测总览":
    st.title("📊 Prompt 评测总览")
    st.caption("45 条测试集 · 4 类业务场景 · v1/v2 Prompt 对比")

    if not summary:
        st.warning("暂无评测数据。请先运行：`python scripts/run_eval.py`")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("测试题总数", summary.get("total_cases", "—"))
    c2.metric("v1 整体准确率", f"{summary.get('accuracy_v1_pct', 0)}%")
    c3.metric("v2 整体准确率", f"{summary.get('accuracy_v2_pct', 0)}%")
    c4.metric("最新批次", summary.get("run_id", "—"))

    st.divider()

    by_scene = summary.get("by_scene", {})
    if by_scene:
        chart_rows = []
        for scene, data in by_scene.items():
            label = SCENE_LABELS.get(scene, scene)
            chart_rows.append({"场景": label, "版本": "v1", "准确率%": data["v1"]})
            if data.get("v2") is not None:
                chart_rows.append({"场景": label, "版本": "v2", "准确率%": data["v2"]})
        chart_df = pd.DataFrame(chart_rows)
        st.subheader("分场景准确率")
        st.bar_chart(chart_df, x="场景", y="准确率%", color="版本")

    if not scores_df.empty:
        st.subheader("各场景平均得分")
        v2_numeric = pd.to_numeric(scores_df["score_v2"].replace("—", None), errors="coerce")
        tmp = scores_df.copy()
        tmp["score_v2_num"] = v2_numeric
        scene_stats = (
            tmp.groupby("scene")
            .agg(题数=("id", "count"), v1均分=("score_v1", "mean"), v2均分=("score_v2_num", "mean"))
            .round(2)
        )
        scene_stats.index = scene_stats.index.map(lambda x: SCENE_LABELS.get(x, x))
        st.dataframe(scene_stats, use_container_width=True)

    st.info(
        "**Demo 话术：** 分类场景 Prompt 迭代后准确率 100%；"
        "整体约 79%。可切到「测试集详情」展示单题 v1/v2 对比。"
    )

elif page == "📋 测试集详情":
    st.title("📋 测试集详情")

    if compare_df.empty or scores_df.empty:
        st.warning("暂无数据，请先运行批跑与打分脚本。")
        st.code("python scripts/run_eval.py\npython scripts/generate_score_sheet.py")
        st.stop()

    merged = scores_df.merge(
        compare_df[["id", "output_v1", "output_v2"]],
        on="id",
        how="left",
    )

    scenes = ["全部"] + list(SCENE_LABELS.keys())
    sel_scene = st.selectbox(
        "筛选场景",
        scenes,
        format_func=lambda x: "全部" if x == "全部" else SCENE_LABELS.get(x, x),
    )
    if sel_scene != "全部":
        merged = merged[merged["scene"] == sel_scene]

    show = st.multiselect("得分筛选", [0.0, 0.5, 1.0], default=[0.0, 0.5, 1.0])
    merged = merged[merged["score_v1"].isin(show)]

    st.dataframe(
        merged[["id", "scene", "score_v1", "score_v2", "notes_v1"]],
        use_container_width=True,
        hide_index=True,
    )

    case_ids = merged["id"].tolist()
    if case_ids:
        picked = st.selectbox("查看单题详情", case_ids)
        row = merged[merged["id"] == picked].iloc[0]
        st.markdown(f"**场景：** {SCENE_LABELS.get(row['scene'], row['scene'])}")
        st.markdown(f"**标准要点：** {row['key_points']}")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**v1 输出**（得分 {row['score_v1']}）")
            st.text_area("v1", row.get("output_v1", ""), height=200, label_visibility="collapsed")
            st.caption(row.get("notes_v1", ""))
        with col2:
            v2 = row.get("output_v2", "")
            if pd.isna(v2) or str(v2).strip() == "":
                st.markdown("**v2 输出**（本场景无 v2）")
            else:
                st.markdown(f"**v2 输出**（得分 {row['score_v2']}）")
                st.text_area("v2", v2, height=200, label_visibility="collapsed")
                st.caption(row.get("notes_v2", ""))

elif page == "🧪 在线试跑":
    st.title("🧪 在线试跑")
    st.caption("选一道题实时调用 DeepSeek（会消耗 API 额度）")

    cases = load_test_cases()
    mode = st.radio("输入方式", ["从测试集选择", "自定义输入"])

    scene = st.selectbox(
        "场景",
        list(SCENE_LABELS.keys()),
        format_func=lambda x: SCENE_LABELS[x],
    )
    version = st.selectbox("Prompt 版本", ["v1", "v2"])

    if mode == "从测试集选择":
        scene_cases = [c for c in cases if c["scene"] == scene]
        if not scene_cases:
            st.warning("该场景无测试题")
            st.stop()
        labels = [f"{c['id']}: {c['input'][:40]}..." for c in scene_cases]
        idx = st.selectbox("选择题号", range(len(scene_cases)), format_func=lambda i: labels[i])
        user_input = scene_cases[idx]["input"]
        st.text_area("题目内容", user_input, height=120)
    else:
        user_input = st.text_area("输入内容", height=120, placeholder="粘贴制度/工单/用户问题…")

    if st.button("🚀 运行", type="primary"):
        if not user_input.strip():
            st.error("请输入内容")
        else:
            with st.spinner("调用 DeepSeek 中…"):
                try:
                    prompt = load_prompt(scene, version)
                    out = chat(prompt, user_input)
                    st.success("完成")
                    st.markdown("**模型输出：**")
                    st.write(out)
                except Exception as e:
                    st.error(f"调用失败：{e}")

else:
    st.title("✅ 环境自检")

    checks = []
    files_ok = all(
        (ROOT / p).exists()
        for p in [
            "eval/test_cases.jsonl",
            "eval/accuracy_summary.json",
            "eval/score_sheet_full.csv",
            "scripts/run_eval.py",
            "app/demo.py",
            ".env",
        ]
    )
    checks.append(("项目文件齐全", files_ok, "缺文件请对照 README"))

    n_cases = len(load_test_cases())
    checks.append(("测试集 ≥ 45 条", n_cases >= 45, f"当前 {n_cases} 条"))
    has_results = latest_compare_csv() is not None
    checks.append(("已有批跑结果", has_results, "运行 run_eval.py"))

    if st.button("测试 API 连接"):
        ok, msg = check_api()
        st.session_state["api_ok"] = ok
        st.session_state["api_msg"] = msg

    api_ok = st.session_state.get("api_ok")
    if api_ok is True:
        checks.append(("DeepSeek API", True, st.session_state.get("api_msg", "")))
    elif api_ok is False:
        checks.append(("DeepSeek API", False, st.session_state.get("api_msg", "")))
    else:
        st.info("点击上方按钮测试 API")

    st.divider()
    for name, ok, detail in checks:
        icon = "✅" if ok else "❌"
        st.markdown(f"{icon} **{name}** — {detail}")

    all_core = files_ok and n_cases >= 45 and has_results
    if all_core and api_ok:
        st.success("🎉 可以录 Demo 了！")

    st.code(
        """.venv\\Scripts\\activate
pip install streamlit
python scripts/verify_project.py
streamlit run app/demo.py""",
        language="powershell",
    )
