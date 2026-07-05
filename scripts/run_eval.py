"""
批量评测：对 test_cases.jsonl 跑各 scene 的 v1/v2 Prompt，导出 CSV 供人工打分。

用法:
  python scripts/run_eval.py
  python scripts/run_eval.py --version v1
  python scripts/run_eval.py --scene summary
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import PROMPTS_DIR, RESULTS_DIR, get_llm_settings
from lib.llm_client import chat


def load_test_cases(path: Path) -> list[dict]:
    cases = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    return cases


def load_prompt(scene: str, version: str) -> str:
    path = PROMPTS_DIR / f"{scene}_{version}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt 不存在: {path}")
    return path.read_text(encoding="utf-8")


def available_versions(scene: str) -> list[str]:
    versions = []
    for p in PROMPTS_DIR.glob(f"{scene}_v*.txt"):
        versions.append(p.stem.split("_", 1)[1])
    return sorted(versions)


def run_batch(cases: list[dict], version: str) -> list[dict]:
    results = []
    for i, case in enumerate(cases, 1):
        scene = case["scene"]
        prompt_path = PROMPTS_DIR / f"{scene}_{version}.txt"
        if not prompt_path.exists():
            continue

        system_prompt = load_prompt(scene, version)
        print(f"[{i}/{len(cases)}] {case['id']} ({scene}/{version}) ...")

        try:
            output = chat(system_prompt, case["input"])
            error = ""
        except Exception as e:
            output = ""
            error = str(e)

        results.append(
            {
                "id": case["id"],
                "scene": scene,
                "version": version,
                "input": case["input"],
                "key_points": "|".join(case.get("key_points", [])),
                "output": output,
                "error": error,
            }
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Prompt 批量评测")
    parser.add_argument("--version", choices=["v1", "v2", "all"], default="all")
    parser.add_argument("--scene", help="只跑某场景，如 summary")
    args = parser.parse_args()

    settings = get_llm_settings()
    print(f"Provider: {settings['provider']} | Model: {settings['model']}")

    cases_path = ROOT / "eval" / "test_cases.jsonl"
    cases = load_test_cases(cases_path)

    if args.scene:
        cases = [c for c in cases if c["scene"] == args.scene]

    if not cases:
        print("没有匹配的测试用例。")
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    versions = ["v1", "v2"] if args.version == "all" else [args.version]

    all_rows = []
    for version in versions:
        rows = run_batch(cases, version)
        if not rows:
            print(f"跳过 {version}（无对应 prompt 文件）")
            continue

        out_jsonl = RESULTS_DIR / f"{timestamp}_{version}.jsonl"
        with out_jsonl.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"已保存: {out_jsonl}")
        all_rows.extend(rows)

    if not all_rows:
        return

    # 宽表：同一 id 的 v1/v2 并排，方便 Excel 打分
    df = pd.DataFrame(all_rows)
    pivot_rows = []
    for case_id in df["id"].unique():
        subset = df[df["id"] == case_id]
        row = {
            "id": case_id,
            "scene": subset.iloc[0]["scene"],
            "input_preview": subset.iloc[0]["input"][:80] + "..."
            if len(subset.iloc[0]["input"]) > 80
            else subset.iloc[0]["input"],
            "key_points": subset.iloc[0]["key_points"],
        }
        for _, r in subset.iterrows():
            row[f"output_{r['version']}"] = r["output"]
            if r["error"]:
                row[f"error_{r['version']}"] = r["error"]
        pivot_rows.append(row)

    csv_path = RESULTS_DIR / f"{timestamp}_compare.csv"
    pd.DataFrame(pivot_rows).to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"对比表: {csv_path}")
    print("\n下一步: 打开 CSV，按 key_points 人工打分（1 / 0.5 / 0），填入 score_sheet。")


if __name__ == "__main__":
    main()
