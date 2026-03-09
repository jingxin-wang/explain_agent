import argparse
import csv
import glob
import math
import os
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt

DEFAULT_DATASET = "amazon_industrial_and_scientific"


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("evaluate-result/",):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            return f"{root}{dataset}/{tail}"
    return p


GEN_PREFIX = "recommend_explain_gen"
DETAIL_FILE_PATTERNS = {
    "all": {
        "total": "detail_recommend_explain_gen*.csv",
        "with_ref": "detail_with_ref_recommend_explain_gen*.csv",
        "no_ref": "detail_no_ref_recommend_explain_gen*.csv",
    },
    "lexical": {
        "total": "lexical_detail_recommend_explain_gen*.csv",
        "with_ref": "lexical_detail_with_ref_recommend_explain_gen*.csv",
        "no_ref": "lexical_detail_no_ref_recommend_explain_gen*.csv",
    },
    "llm": {
        "total": "llm_detail_recommend_explain_gen*.csv",
        "with_ref": "llm_detail_with_ref_recommend_explain_gen*.csv",
        "no_ref": "llm_detail_no_ref_recommend_explain_gen*.csv",
    },
    "semantic": {
        "total": "semantic_detail_recommend_explain_gen*.csv",
        "with_ref": "semantic_detail_with_ref_recommend_explain_gen*.csv",
        "no_ref": "semantic_detail_no_ref_recommend_explain_gen*.csv",
    },
}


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


def _discover_model_dirs(eval_root: str, detail_pattern: str) -> List[str]:
    pattern = os.path.join(eval_root, "**", detail_pattern)
    files = sorted(glob.glob(pattern, recursive=True))
    return sorted(set(os.path.dirname(p) for p in files))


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


def _aggregate_from_detail_files(
    summary_path: str,
    eval_root: str,
    file_pattern: str,
    metric_map: Dict[str, str],
    require_complete_generations: bool = True,
    min_generation_ratio: float = 0.95,
) -> Tuple[Dict[str, float], int]:
    model_dir = os.path.dirname(summary_path)
    files = sorted(glob.glob(os.path.join(model_dir, file_pattern)))
    if not files:
        return {}, 0

    row_counts: Dict[str, int] = {}
    for fp in files:
        with open(fp, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            row_counts[fp] = sum(1 for _ in reader)

    kept_files = files
    if require_complete_generations and row_counts:
        max_rows = max(row_counts.values())
        threshold = max_rows * max(0.0, min(1.0, min_generation_ratio))
        kept_files = [fp for fp in files if row_counts.get(fp, 0) >= threshold]
        skipped = [fp for fp in files if fp not in kept_files]
        if skipped:
            print(
                f"[WARN] Skip incomplete generations under {model_dir}: "
                f"{len(skipped)} skipped, threshold={threshold:.1f}, max_rows={max_rows}"
            )
            for p in skipped:
                print(f"       - {os.path.basename(p)} rows={row_counts.get(p, 0)}")

    if not kept_files:
        return {}, 0

    out: Dict[str, float] = {"source_dir": _model_key_from_path(summary_path, eval_root)}
    out["num_generations"] = float(len(kept_files))

    # Gather all values for each metric across all generation files.
    collected: Dict[str, List[float]] = {dst: [] for dst in metric_map.values()}
    total_rows = 0
    count_with_review = 0
    for fp in kept_files:
        with open(fp, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                total_rows += 1
                review_text = str(row.get("reviewText", "")).strip()
                if review_text:
                    count_with_review += 1
                for src, dst in metric_map.items():
                    v = _to_float(row.get(src, ""))
                    if not math.isnan(v):
                        collected[dst].append(v)

    out["count_total"] = float(total_rows)
    out["count_with_review"] = float(count_with_review)
    for dst, vals in collected.items():
        out[dst] = _mean(vals)
    return out, len(kept_files)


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


def _plot_order_key(row: Dict[str, float]) -> Tuple[int, str]:
    """Fixed order for plotting:
    1) base
    2) only user-interest
    3) only item-feature
    4) user-interest-and-item-feature
    """
    s = str(row.get("source_dir", "")).lower()
    if "base" in s:
        p = 0
    elif "user-interest-and-item-feature" in s:
        p = 3
    elif "user-interest" in s:
        p = 1
    elif "item-feature" in s:
        p = 2
    else:
        p = 9
    return (p, s)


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
        "--dataset",
        type=str,
        default=DEFAULT_DATASET,
        help="Dataset name used in evaluate-result/<dataset>/...",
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
    parser.add_argument(
        "--allow_incomplete_generations",
        action="store_true",
        default=False,
        help="Keep incomplete generation files (default: skip them).",
    )
    parser.add_argument(
        "--min_generation_ratio",
        type=float,
        default=0.95,
        help="When skipping incomplete generations, keep files with rows >= max_rows * ratio.",
    )
    parser.add_argument(
        "--metric_group",
        type=str,
        default="all",
        choices=["all", "lexical", "llm", "semantic"],
        help="Which metric group/detail files to aggregate and plot.",
    )
    args = parser.parse_args()
    args.eval_root = _with_dataset_subdir(args.eval_root, args.dataset)
    args.output_csv = _with_dataset_subdir(args.output_csv, args.dataset)
    args.output_plot = _with_dataset_subdir(args.output_plot, args.dataset)
    args.output_plot_dir = _with_dataset_subdir(args.output_plot_dir, args.dataset)

    eval_root = os.path.abspath(args.eval_root)
    group_patterns = DETAIL_FILE_PATTERNS[args.metric_group]
    model_dirs = _discover_model_dirs(eval_root, group_patterns["total"])
    if not model_dirs:
        print(f"[WARN] No {group_patterns['total']} found under: {eval_root}")
        return

    detail_metric_maps = {
        "all": {
            "bleu1": "BLEU-1",
            "bleu2": "BLEU-2",
            "bleu3": "BLEU-3",
            "bleu4": "BLEU-4",
            "rougeL": "ROUGE-L",
            "bertscore_p": "BERTScore-P",
            "bertscore_r": "BERTScore-R",
            "bertscore_f1": "BERTScore-F1",
            "bartscore": "BartScore",
            "bleurt": "BLEURT",
            "llm_relevance": "Relevance",
            "llm_coherence": "Coherence",
            "llm_faithfulness": "Faithfulness",
            "llm_plausibility": "Plausibility",
            "llm_helpfulness": "Helpfulness",
            "llm_overall": "Overall",
        },
        "lexical": {
            "bleu1": "BLEU-1",
            "bleu2": "BLEU-2",
            "bleu3": "BLEU-3",
            "bleu4": "BLEU-4",
            "rougeL": "ROUGE-L",
        },
        "llm": {
            "llm_relevance": "Relevance",
            "llm_coherence": "Coherence",
            "llm_faithfulness": "Faithfulness",
            "llm_plausibility": "Plausibility",
            "llm_helpfulness": "Helpfulness",
            "llm_overall": "Overall",
        },
        "semantic": {
            "bertscore_p": "BERTScore-P",
            "bertscore_r": "BERTScore-R",
            "bertscore_f1": "BERTScore-F1",
            "bartscore": "BartScore",
            "bleurt": "BLEURT",
            "gptscore_ref_hypo": "GPTScore-RefHypo",
            "gptscore_hypo_ref": "GPTScore-HypoRef",
            "gptscore_avg_f": "GPTScore-AvgF",
            "gptscore_harm_f": "GPTScore-HarmF",
        },
    }
    detail_metric_map = detail_metric_maps[args.metric_group]

    rows: List[Dict[str, float]] = []
    for d in model_dirs:
        # Build a fake summary path only for stable source_dir naming.
        fake_summary = os.path.join(d, "summary_metrics.csv")
        agg, n = _aggregate_from_detail_files(
            summary_path=fake_summary,
            eval_root=eval_root,
            file_pattern=group_patterns["total"],
            metric_map=detail_metric_map,
            require_complete_generations=(not args.allow_incomplete_generations),
            min_generation_ratio=args.min_generation_ratio,
        )
        if n == 0:
            continue
        rows.append(agg)

    if not rows:
        print("[WARN] No valid aggregated rows.")
        return

    rows.sort(key=_plot_order_key)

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
        "GPTScore-RefHypo",
        "GPTScore-HypoRef",
        "GPTScore-AvgF",
        "GPTScore-HarmF",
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

    # Build three plot groups: total / with_ref / no_ref.
    groups = group_patterns

    grouped_rows: Dict[str, List[Dict[str, float]]] = {}
    for group_name, pattern in groups.items():
        g_rows: List[Dict[str, float]] = []
        for d in model_dirs:
            p = os.path.join(d, "summary_metrics.csv")  # just for source_dir path normalization
            agg, n = _aggregate_from_detail_files(
                summary_path=p,
                eval_root=eval_root,
                file_pattern=pattern,
                metric_map=detail_metric_map,
                require_complete_generations=(not args.allow_incomplete_generations),
                min_generation_ratio=args.min_generation_ratio,
            )
            if n == 0:
                continue
            g_rows.append(agg)
        g_rows.sort(key=_plot_order_key)
        grouped_rows[group_name] = g_rows

    # Per-metric line plots: one figure per metric for each group.
    core_metrics_by_group = {
        "all": [
            "Overall", "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness",
            "BERTScore-F1", "BERTScore-P", "BERTScore-R", "BLEURT", "BartScore",
            "ROUGE-L", "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4",
        ],
        "lexical": ["ROUGE-L", "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4"],
        "llm": ["Overall", "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness"],
        "semantic": [
            "BERTScore-F1", "BERTScore-P", "BERTScore-R", "BLEURT", "BartScore",
            "GPTScore-RefHypo", "GPTScore-HypoRef", "GPTScore-AvgF", "GPTScore-HarmF",
        ],
    }
    core_metrics = core_metrics_by_group[args.metric_group]
    core_metrics = [m for m in core_metrics if m in header]

    output_plot_dir = os.path.abspath(args.output_plot_dir)
    os.makedirs(output_plot_dir, exist_ok=True)
    saved_plots = 0

    for group_name, g_rows in grouped_rows.items():
        if not g_rows:
            continue
        group_dir = os.path.join(output_plot_dir, group_name)
        os.makedirs(group_dir, exist_ok=True)
        labels = [str(r.get("source_dir", "")) for r in g_rows]
        x = list(range(len(labels)))

        # One combined figure with all metrics in one chart (per group).
        plt.figure(figsize=(max(12, len(core_metrics) * 0.8), max(6, len(g_rows) * 1.2)))
        mx = list(range(len(core_metrics)))
        for r in g_rows:
            vals = []
            for metric in core_metrics:
                v = r.get(metric, math.nan)
                vals.append(math.nan if (isinstance(v, float) and math.isnan(v)) else float(v))
            plt.scatter(mx, vals, s=55, label=str(r.get("source_dir", "")))
        plt.xticks(mx, core_metrics, rotation=30, ha="right")
        plt.ylabel("Metric Value")
        plt.title(f"All Metrics Comparison ({group_name}, Gen1-5 Mean)")
        plt.grid(alpha=0.3)
        plt.legend(loc="best", fontsize=9)
        plt.tight_layout()
        combined_path = os.path.join(group_dir, "all_metrics_in_one.png")
        plt.savefig(combined_path, dpi=220)
        plt.close()

        for metric in core_metrics:
            vals = []
            for r in g_rows:
                v = r.get(metric, math.nan)
                vals.append(math.nan if (isinstance(v, float) and math.isnan(v)) else float(v))

            if all(math.isnan(v) for v in vals):
                continue

            plt.figure(figsize=(max(10, len(labels) * 2.4), 5))
            plt.scatter(x, vals, s=55)
            plt.xticks(x, labels, rotation=20, ha="right")
            plt.ylabel(metric)
            plt.title(f"Model Comparison by {metric} ({group_name}, Gen1-5 Mean)")
            plt.grid(alpha=0.3)
            plt.tight_layout()

            safe_metric = metric.lower().replace("-", "_").replace(" ", "_")
            path = os.path.join(group_dir, f"{safe_metric}.png")
            plt.savefig(path, dpi=220)
            plt.close()
            saved_plots += 1

    print(f"[OK] Compared model dirs: {len(rows)}")
    print(f"[OK] Saved: {output_csv}")
    print(f"[OK] Saved grouped line plots ({args.metric_group}): {saved_plots} -> {output_plot_dir}")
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
