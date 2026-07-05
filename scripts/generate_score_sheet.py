"""
从最新评测 jsonl 生成打分表，并按 key_points 做关键词辅助判分（建议分，需人工抽检）。

用法:
  python scripts/generate_score_sheet.py
"""

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def latest_result_pair() -> tuple[Path, Path, str]:
    results = ROOT / "eval" / "results"
    v1_files = sorted(results.glob("*_v1.jsonl"), key=lambda p: p.stat().st_mtime)
    if not v1_files:
        raise FileNotFoundError("未找到评测结果，请先运行 run_eval.py")
    v1 = v1_files[-1]
    stamp = v1.stem.replace("_v1", "")
    v2 = results / f"{stamp}_v2.jsonl"
    if not v2.exists():
        raise FileNotFoundError(f"未找到配对文件: {v2}")
    return v1, v2, stamp


def load_jsonl(path: Path) -> dict[str, dict]:
    rows = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                rows[row["id"]] = row
    return rows


def normalize(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", "", text)


def point_matches(point: str, output: str) -> bool:
    """判断单个要点是否在输出中体现（允许同义改写）。"""
    if not point or not output:
        return False
    pn = normalize(point)
    out = normalize(output)
    if pn in out:
        return True

    # 数字锚点：25日前、3月10日 等
    nums = re.findall(r"\d+", pn)
    if nums and not all(n in out for n in nums):
        return False

    # 中文片段命中（长度>=2）
    chunks = re.findall(r"[\u4e00-\u9fff]{2,}", pn)
    if not chunks:
        return pn[:4] in out if len(pn) >= 4 else pn in out

    hit = sum(1 for c in chunks if c in out)
    threshold = max(1, len(chunks) * 0.5)
    if hit >= threshold:
        return True

    # 特殊同义：每月25日 ≈ 当月25日
    aliases = {
        "每月25日前": ["25日前", "当月25", "每月25"],
        "逾期顺延次月": ["顺延至次月", "顺延次月", "次月审核"],
        "电子发票可上传": ["电子发票", "可直接上传"],
        "纸质丢失需说明": ["纸质发票丢失", "写说明", "书面说明"],
        "主管审批": ["主管审批", "经主管"],
        "最小0.5天": ["0.5天", "半天"],
        "HR系统选半天": ["HR系统", "半天时段"],
        "P1两小时内响应": ["2小时", "两小时", "P1"],
        "24小时内方案": ["24小时", "处理方案"],
        "禁止发个人邮箱": ["禁止", "个人邮箱"],
        "外发须审批": ["外发", "审批"],
        "按在职月份折算": ["在职月份", "折算"],
        "以HR通知为准": ["HR", "书面通知"],
        "提交工单说明场景": ["提交工单", "业务场景"],
        "管理员评估开通": ["管理员", "评估"],
        "Q4目标移动端2.0上线": ["移动端2.0", "2.0上线", "Q4"],
        "风险：支付接口联调延迟": ["支付接口", "联调延迟"],
        "年度信息安全培训": ["信息安全培训", "年度"],
        "未完成锁定VPN": ["锁定VPN", "VPN权限"],
        "审批：员工→主管→财务部": ["直属主管", "财务部", "员工提交"],
        "逾期影响当月发放": ["逾期", "当月发放", "当月提交"],
    }
    for key, words in aliases.items():
        if key in pn or pn in key:
            if any(w in out for w in words):
                return True

    return False


def score_output(scene: str, key_points: str, output: str) -> tuple[float, str]:
    if not output or (isinstance(output, float) and pd.isna(output)):
        return 0.0, "无输出"

    points = [p.strip() for p in str(key_points).split("|") if p.strip()]
    if not points:
        return 0.0, "无 key_points"

    if scene == "classify":
        expected = points[0]
        if expected in output or (f'"category":"{expected}"' in output):
            return 1.0, "类别匹配"
        if expected in output.replace(" ", ""):
            return 1.0, "类别匹配"
        return 0.0, f"期望「{expected}」，输出不符"

    if scene == "refuse":
        refuse_words = ["抱歉", "未找到", "无法", "不能", "无相关", "原文未", "资料中未", "不提供"]
        has_refuse = any(w in output for w in refuse_words)
        if "勿编造" in "|".join(points) and re.search(r"\d+\s*元", output):
            return 0.5, "有拒答但含具体金额"
        if has_refuse:
            return 1.0, "正确拒答"
        return 0.0, "未明确拒答"

    hit = sum(1 for p in points if point_matches(p, output))
    missed = [p for p in points if not point_matches(p, output)]
    ratio = hit / len(points)

    if ratio >= 1.0:
        return 1.0, "要点全中"
    if ratio >= 0.5:
        return 0.5, f"部分命中，漏: {', '.join(missed[:2])}"
    return 0.0, f"漏过多: {', '.join(missed[:2])}"


def calc_accuracy(scores: list) -> float:
    valid = [s for s in scores if s != "—" and s != ""]
    if not valid:
        return 0.0
    return sum(float(s) for s in valid) / len(valid)


def main() -> None:
    v1_path, v2_path, stamp = latest_result_pair()
    v1_data = load_jsonl(v1_path)
    v2_data = load_jsonl(v2_path)
    all_ids = sorted(set(v1_data) | set(v2_data), key=lambda x: x)

    print(f"读取: {v1_path.name} + {v2_path.name}")

    rows = []
    for case_id in all_ids:
        v1 = v1_data.get(case_id, {})
        v2 = v2_data.get(case_id, {})
        scene = v1.get("scene") or v2.get("scene", "")
        kp = v1.get("key_points") or v2.get("key_points", "")

        s1, n1 = score_output(scene, kp, v1.get("output", ""))
        if case_id in v2_data and v2.get("output"):
            s2, n2 = score_output(scene, kp, v2.get("output", ""))
        else:
            s2, n2 = "—", "无 v2"

        rows.append(
            {
                "id": case_id,
                "scene": scene,
                "key_points": kp,
                "score_v1": s1,
                "score_v2": s2,
                "notes_v1": n1,
                "notes_v2": n2,
            }
        )

    out_df = pd.DataFrame(rows)
    out_path = ROOT / "eval" / "score_sheet_full.csv"
    out_df.to_csv(out_path, index=False, encoding="utf-8-sig")

    acc_v1 = calc_accuracy(out_df["score_v1"].tolist())
    acc_v2 = calc_accuracy([s for s in out_df["score_v2"].tolist() if s != "—"])

    by_scene = {}
    for scene in out_df["scene"].unique():
        sub = out_df[out_df["scene"] == scene]
        by_scene[scene] = {
            "v1": round(calc_accuracy(sub["score_v1"].tolist()) * 100, 1),
            "v2": round(
                calc_accuracy([s for s in sub["score_v2"].tolist() if s != "—"]) * 100, 1
            )
            if any(s != "—" for s in sub["score_v2"])
            else None,
            "count": len(sub),
        }

    summary = {
        "run_id": stamp,
        "total_cases": len(out_df),
        "accuracy_v1_pct": round(acc_v1 * 100, 1),
        "accuracy_v2_pct": round(acc_v2 * 100, 1),
        "v2_cases": sum(1 for s in out_df["score_v2"] if s != "—"),
        "by_scene": by_scene,
    }
    summary_path = ROOT / "eval" / "accuracy_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"打分表: {out_path}")
    print(f"摘要:   {summary_path}")
    print(f"v1 准确率: {summary['accuracy_v1_pct']}%")
    print(f"v2 准确率: {summary['accuracy_v2_pct']}%")
    print("\n分场景:")
    for scene, data in by_scene.items():
        v2s = f", v2={data['v2']}%" if data["v2"] is not None else ""
        print(f"  {scene}: v1={data['v1']}%{v2s} ({data['count']}题)")


if __name__ == "__main__":
    main()
