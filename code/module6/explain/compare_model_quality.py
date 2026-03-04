import argparse
import csv
import glob
import math
import os
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt


GEN_PREFIX = "recommend_explain_gen"


def _to_float(x: str) -> float:
    if x is None:
        return math.nan
    s = str(x).strip()
    if s == "":
        return math.nan
    try:
        return float(s)
    except Exception:
        return math.nan


def _is_valid_gen_row(name: str) -> bool:
    return str(name).startswith(GEN_PREFIX)


def _mean(values: List[float]) -> float:
    vals = [v for v in values if not math.isnan(v)]
    if not vals:
        return math.nan
    return sum(vals) / len(vals)


def _discover_summary_files(eval_root: str) -> List[str]:
    pattern = os.path.join(eval_root, "**", "summary_metrics.csv")
    return sorted(glob.glob(pattern, recursive=True))


def _model_key_from_path(path: str, eval_root: str) -> str:
    rel = os.path.relpath(path, eval_root)
    rel = rel.replace("\\", "/")
    # e.g. base-llama/10+10/full-metrics/summary_metrics.csv
    return os.path.dirname(rel)


def _aggregate_one_summary(path: str, eval_root: str) -> Tuple[Dict[str, float], int]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if _is_valid_gen_row(r.get("name", ""))]

    if not rows:
        return {}, 0

    numeric_cols = [c for c in rows[0].keys() if c != "name"]
    out: Dict[str, float] = {}
    out["source_dir"] = _model_key_from_path(path, eval_root)
    out["num_generations"] = float(len(rows))

    for col in numeric_cols:
        values = [_to_float(r.get(col, "")) for r in rows]
        out[col] = _mean(values)

    return out, len(rows)


def _sort_key(row: Dict[str, float]) -> Tuple[float, float, float]:
    # 优先按 Overall, 其次 BLEURT, BERTScore-F1
    overall = row.get("Overall", math.nan)
    bleurt = row.get("BLEURT", math.nan)
    bsf1 = row.get("BERTScore-F1", math.nan)
    return (
        -9999.0 if math.isnan(overall) else overall,
        -9999.0 if math.isnan(bleurt) else bleurt,
        -9999.0 if math.isnan(bsf1) else bsf1,
    )


def _fmt(v) -> str:
    if isinstance(v, float):
        if math.isnan(v):
            return ""
        return f"{v:.4f}"
    return str(v)


def main():
    parser = argparse.ArgumentParser(
        description="Compare explanation quality across model directories by averaging gen1..genN rows from summary_metrics.csv."
    )
    parser.add_argument(
        "--eval_root",
        type=str,
        default="evaluate-result",
        help="Root directory containing model evaluation folders.",
    )
    parser.add_argument(
        "--output_csv",
        type=str,
        default="evaluate-result/model_quality_comparison.csv",
        help="Where to save the aggregated comparison CSV.",
    )
    parser.add_argument(
        "--output_plot",
        type=str,
        default="evaluate-result/model_quality_comparison.png",
        help="Legacy single-plot output path (kept for compatibility).",
    )
    parser.add_argument(
        "--output_plot_dir",
        type=str,
        default="evaluate-result/model_quality_plots",
        help="Directory to save per-metric line plots.",
    )
    args = parser.parse_args()

    eval_root = os.path.abspath(args.eval_root)
    files = _discover_summary_files(eval_root)
    if not files:
        print(f"[WARN] No summary_metrics.csv found under: {eval_root}")
        return

    rows: List[Dict[str, float]] = []
    for p in files:
        agg, n = _aggregate_one_summary(p, eval_root)
        if n == 0:
            print(f"[WARN] Skip (no gen rows): {p}")
            continue
        rows.append(agg)

    if not rows:
        print("[WARN] No valid aggregated rows.")
        return

    rows.sort(key=_sort_key, reverse=True)

    # Build header with stable order: first source info, then commonly used metrics, then rest.
    preferred = [
        "source_dir",
        "num_generations",
        "count_total",
        "count_with_review",
        "BLEU-1",
        "BLEU-2",
        "BLEU-3",
        "BLEU-4",
        "ROUGE-L",
        "BERTScore-P",
        "BERTScore-R",
        "BERTScore-F1",
        "BartScore",
        "BLEURT",
        "Relevance",
        "Coherence",
        "Faithfulness",
        "Plausibility",
        "Helpfulness",
        "Overall",
    ]
    all_cols = set()
    for r in rows:
        all_cols.update(r.keys())
    tail = [c for c in sorted(all_cols) if c not in preferred]
    header = [c for c in preferred if c in all_cols] + tail

    output_csv = os.path.abspath(args.output_csv)
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    with open(output_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: _fmt(r.get(k, "")) for k in header})

    # Per-metric line plots: one figure per metric.
    core_metrics = [
        "Overall",
        "Relevance",
        "Coherence",
        "Faithfulness",
        "Plausibility",
        "Helpfulness",
        "BERTScore-F1",
        "BERTScore-P",
        "BERTScore-R",
        "BLEURT",
        "BartScore",
        "ROUGE-L",
        "BLEU-1",
        "BLEU-2",
        "BLEU-3",
        "BLEU-4",
    ]
    core_metrics = [m for m in core_metrics if m in header]
    labels = [str(r.get("source_dir", "")) for r in rows]
    x = list(range(len(labels)))

    output_plot_dir = os.path.abspath(args.output_plot_dir)
    os.makedirs(output_plot_dir, exist_ok=True)
    saved_plots = 0

    # One combined figure with all metrics in one chart.
    if core_metrics:
        plt.figure(figsize=(max(12, len(core_metrics) * 0.8), max(6, len(rows) * 1.2)))
        mx = list(range(len(core_metrics)))
        for r in rows:
            vals = []
            for metric in core_metrics:
                v = r.get(metric, math.nan)
                vals.append(math.nan if (isinstance(v, float) and math.isnan(v)) else float(v))
            plt.plot(
                mx,
                vals,
                marker="o",
                linewidth=2,
                label=str(r.get("source_dir", "")),
            )
        plt.xticks(mx, core_metrics, rotation=30, ha="right")
        plt.ylabel("Metric Value")
        plt.title("All Metrics Comparison (Gen1-5 Mean)")
        plt.grid(alpha=0.3)
        plt.legend(loc="best", fontsize=9)
        plt.tight_layout()
        combined_path = os.path.join(output_plot_dir, "all_metrics_in_one.png")
        plt.savefig(combined_path, dpi=220)
        plt.close()

    for metric in core_metrics:
        vals = []
        for r in rows:
            v = r.get(metric, math.nan)
            vals.append(math.nan if (isinstance(v, float) and math.isnan(v)) else float(v))

        if all(math.isnan(v) for v in vals):
            continue

        plt.figure(figsize=(max(10, len(labels) * 2.4), 5))
        plt.plot(x, vals, marker="o", linewidth=2)
        plt.xticks(x, labels, rotation=20, ha="right")
        plt.ylabel(metric)
        plt.title(f"Model Comparison by {metric} (Gen1-5 Mean)")
        plt.grid(alpha=0.3)
        plt.tight_layout()

        safe_metric = metric.lower().replace("-", "_").replace(" ", "_")
        path = os.path.join(output_plot_dir, f"{safe_metric}.png")
        plt.savefig(path, dpi=220)
        plt.close()
        saved_plots += 1

    print(f"[OK] Compared model dirs: {len(rows)}")
    print(f"[OK] Saved: {output_csv}")
    print(f"[OK] Saved per-metric line plots: {saved_plots} -> {output_plot_dir}")
    print("")
    print("Top by Overall:")
    for i, r in enumerate(rows[:10], start=1):
        print(
            f"{i:>2}. {r.get('source_dir', '')} | "
            f"Overall={_fmt(r.get('Overall', math.nan))} | "
            f"BLEURT={_fmt(r.get('BLEURT', math.nan))} | "
            f"BERTScore-F1={_fmt(r.get('BERTScore-F1', math.nan))}"
        )


if __name__ == "__main__":
    main()
