"""Quick CLI verification without Streamlit."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    ok = True
    print("=== Prompt Eval Lab 自检 ===\n")

    required = [
        "eval/test_cases.jsonl",
        "eval/accuracy_summary.json",
        "eval/score_sheet_full.csv",
        "scripts/run_eval.py",
        "app/demo.py",
        ".env",
    ]
    for rel in required:
        exists = (ROOT / rel).exists()
        mark = "OK" if exists else "MISSING"
        print(f"  [{mark}] {rel}")
        ok &= exists

    cases = sum(1 for _ in open(ROOT / "eval/test_cases.jsonl", encoding="utf-8") if _.strip())
    print(f"\n  测试集: {cases} 条")
    ok &= cases >= 45

    summary_path = ROOT / "eval/accuracy_summary.json"
    if summary_path.exists():
        s = json.loads(summary_path.read_text(encoding="utf-8"))
        print(f"  v1 准确率: {s.get('accuracy_v1_pct')}%")
        print(f"  v2 准确率: {s.get('accuracy_v2_pct')}%")

    results = list((ROOT / "eval/results").glob("*_compare.csv"))
    print(f"  批跑结果: {len(results)} 次")
    ok &= len(results) > 0

    print("\n--- API 测试 ---")
    try:
        from lib.llm_client import chat

        r = chat("一句话回答。", "说：通过")
        print(f"  [OK] API: {r[:50]}")
    except Exception as e:
        print(f"  [FAIL] API: {e}")
        ok = False

    print("\n--- 可视化 Demo ---")
    print("  streamlit run app/demo.py")
    print("  浏览器打开 http://localhost:8501\n")

    if ok:
        print("结论: 可以 Demo [OK]")
    else:
        print("结论: 还有项未就绪")
        sys.exit(1)


if __name__ == "__main__":
    main()
