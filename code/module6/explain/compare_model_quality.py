import argparse
import csv
import glob
import math
import os
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors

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
    "all": "detail_recommend_explain_gen*.csv",
    "lexical": "lexical_detail_recommend_explain_gen*.csv",
    "llm": "llm_detail_recommend_explain_gen*.csv",
    "semantic": "semantic_detail_recommend_explain_gen*.csv",
    "other": "other_detail_recommend_explain_gen*.csv",
    "mismatch": "mismatch_detail_recommend_explain_gen*.csv",
}
METRIC_DIR_NAMES = {"lexical", "llm", "semantic", "other", "gptscore", "mismatch"}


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


def _resolve_models(models_arg: str) -> List[str]:
    return [m.strip() for m in str(models_arg or "").split(",") if m.strip()]


def _filter_model_dirs_by_subset(model_dirs: List[str], eval_root: str, subset_tag: str) -> List[str]:
    tag = str(subset_tag or "").strip()
    if not tag:
        return model_dirs
    keep: List[str] = []
    for model_dir in model_dirs:
        rel = os.path.relpath(model_dir, eval_root).replace("\\", "/")
        parts = rel.split("/")
        if tag in parts:
            keep.append(model_dir)
    return keep


def _rel_model_dir(model_dir: str, eval_root: str) -> str:
    return os.path.relpath(model_dir, eval_root).replace("\\", "/")


def _strip_metric_parts(parts: List[str]) -> List[str]:
    return [part for part in parts if part and part not in METRIC_DIR_NAMES]


def _strip_subset_prefix(parts: List[str]) -> List[str]:
    if parts and parts[0].startswith("top") and len(parts) >= 2:
        return parts[1:]
    return parts


def _normalized_model_parts_from_dir(model_dir: str, eval_root: str) -> List[str]:
    rel = _rel_model_dir(model_dir, eval_root)
    parts = _strip_metric_parts(rel.split("/"))
    return _strip_subset_prefix(parts)


def _model_name_from_dir(model_dir: str, eval_root: str) -> str:
    parts = _normalized_model_parts_from_dir(model_dir, eval_root)
    if not parts:
        return ""
    return "/".join(parts)


def _model_keys_from_dir(model_dir: str, eval_root: str) -> List[str]:
    parts = _normalized_model_parts_from_dir(model_dir, eval_root)
    if not parts:
        return []

    keys = []
    full = "/".join(parts)
    if full:
        keys.append(full)
    keys.append(parts[-1])

    deduped: List[str] = []
    seen = set()
    for key in keys:
        if key and key not in seen:
            seen.add(key)
            deduped.append(key)
    return deduped


def _filter_model_dirs_by_models(model_dirs: List[str], eval_root: str, models: List[str]) -> List[str]:
    if not models:
        return model_dirs
    wanted = {name.strip() for name in models if name.strip()}
    keep: List[str] = []
    for model_dir in model_dirs:
        keys = _model_keys_from_dir(model_dir, eval_root)
        if any(key in wanted for key in keys):
            keep.append(model_dir)
    return keep


def _model_key_from_path(path: str, eval_root: str) -> str:
    rel_dir = os.path.dirname(os.path.relpath(path, eval_root)).replace("\\", "/")
    parts = _strip_subset_prefix(_strip_metric_parts(rel_dir.split("/")))
    return "/".join(parts)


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
    for fp in kept_files:
        with open(fp, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                total_rows += 1
                for src, dst in metric_map.items():
                    v = _to_float(row.get(src, ""))
                    if not math.isnan(v):
                        collected[dst].append(v)

    out["count_total"] = float(total_rows)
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
    2) full
    and within each group:
    only -> user-interest -> item-feature -> user-interest-and-item-feature
    """
    s = str(row.get("source_dir", "")).lower()
    if "/base-" in s or s.startswith("base-"):
        group_p = 0
    elif "/full-" in s or s.startswith("full-"):
        group_p = 1
    else:
        group_p = 9

    if "only" in s:
        model_p = 0
    elif "user-interest-and-item-feature" in s:
        model_p = 3
    elif "user-interest" in s:
        model_p = 1
    elif "item-feature" in s:
        model_p = 2
    else:
        model_p = 9
    return (group_p, model_p, s)


def _display_label(source_dir: str) -> str:
    parts = [p for p in str(source_dir or "").replace("\\", "/").split("/") if p]
    filtered = _strip_metric_parts(parts)
    if not filtered:
        return str(source_dir or "")
    if len(filtered) >= 3:
        return "/".join(filtered[-2:])
    if filtered:
        return "/".join(filtered)
    return str(source_dir or "")


def _generation_span_label(rows: List[Dict[str, float]]) -> str:
    vals = []
    for row in rows:
        v = row.get("num_generations", math.nan)
        if isinstance(v, float) and not math.isnan(v):
            vals.append(int(round(v)))
    if not vals:
        return "Gen Mean"
    lo = min(vals)
    hi = max(vals)
    if lo == hi:
        return f"Gen1-{lo} Mean" if lo > 1 else "Gen1 Mean"
    return f"Gen{lo}-{hi} Mean"


def _build_series_colors(rows: List[Dict[str, float]]) -> Dict[str, str]:
    palette = list(mcolors.TABLEAU_COLORS.values()) + [
        "#393b79",
        "#637939",
        "#8c6d31",
        "#843c39",
        "#7b4173",
        "#3182bd",
        "#e6550d",
        "#31a354",
        "#756bb1",
        "#636363",
    ]
    color_map: Dict[str, str] = {}
    for idx, row in enumerate(rows):
        source = str(row.get("source_dir", ""))
        color_map[source] = palette[idx % len(palette)]
    return color_map


def _fmt(v) -> str:
    if isinstance(v, float):
        if math.isnan(v):
            return ""
        return f"{v:.4f}"
    return str(v)


def _has_value(v) -> bool:
    if isinstance(v, float):
        return not math.isnan(v)
    return str(v).strip() != ""


def _plot_mismatch_overview(
    rows: List[Dict[str, float]],
    labels: List[str],
    series_colors: Dict[str, str],
    output_plot_dir: str,
    title_prefix: str,
    gen_span: str,
) -> int:
    rate_metrics = ["Mismatch Rate", "Match Rate"]
    length_metrics = ["Avg Explain Chars", "Avg Explain Words"]
    rate_metrics = [m for m in rate_metrics if any(_has_value(r.get(m, math.nan)) for r in rows)]
    length_metrics = [m for m in length_metrics if any(_has_value(r.get(m, math.nan)) for r in rows)]
    if not rate_metrics and not length_metrics:
        return 0

    fig, axes = plt.subplots(2, 1, figsize=(max(12, len(rows) * 2.8), 10))
    metric_groups = [
        ("Rate", rate_metrics, axes[0], "{:.3f}"),
        ("Length", length_metrics, axes[1], "{:.1f}"),
    ]

    for group_name, metrics, ax, value_fmt in metric_groups:
        if not metrics:
            ax.axis("off")
            continue

        mx = list(range(len(metrics)))
        for row in rows:
            vals = []
            for metric in metrics:
                v = row.get(metric, math.nan)
                vals.append(math.nan if (isinstance(v, float) and math.isnan(v)) else float(v))
            source = str(row.get("source_dir", ""))
            color = series_colors.get(source, "#1f77b4")
            ax.scatter(mx, vals, s=65, color=color, label=_display_label(source))
            for xi, yi in zip(mx, vals):
                if math.isnan(yi):
                    continue
                ax.annotate(
                    value_fmt.format(yi),
                    (xi, yi),
                    textcoords="offset points",
                    xytext=(0, 8),
                    ha="center",
                    fontsize=9,
                    color=color,
                )

        ax.set_xticks(mx, metrics, rotation=20, ha="right")
        ax.set_ylabel(group_name)
        ax.grid(alpha=0.3)
        if group_name == "Rate":
            ax.set_ylim(-0.03, 1.03)

    handles, legend_labels = axes[0].get_legend_handles_labels()
    if handles:
      axes[0].legend(loc="best", fontsize=9)
    fig.suptitle(f"Mismatch Overview | {title_prefix} | {gen_span}")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    combined_path = os.path.join(output_plot_dir, "all_metrics_in_one.png")
    fig.savefig(combined_path, dpi=220)
    plt.close(fig)
    return 1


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
        choices=["all", "lexical", "llm", "semantic", "other", "mismatch"],
        help="Which metric group/detail files to aggregate and plot.",
    )
    parser.add_argument(
        "--models",
        type=str,
        default="",
        help="Optional comma-separated model directory names to keep, for example ours,sasrec,mf.",
    )
    parser.add_argument(
        "--subset_tag",
        type=str,
        default="",
        help="Optional subset directory filter, for example 0.5+0.5 or 1+1.",
    )
    args = parser.parse_args()
    args.eval_root = _with_dataset_subdir(args.eval_root, args.dataset)
    args.output_csv = _with_dataset_subdir(args.output_csv, args.dataset)
    args.output_plot = _with_dataset_subdir(args.output_plot, args.dataset)
    args.output_plot_dir = _with_dataset_subdir(args.output_plot_dir, args.dataset)

    eval_root = os.path.abspath(args.eval_root)
    detail_pattern = DETAIL_FILE_PATTERNS[args.metric_group]
    model_dirs = _discover_model_dirs(eval_root, detail_pattern)
    model_dirs = _filter_model_dirs_by_subset(model_dirs, eval_root, args.subset_tag)
    model_dirs = _filter_model_dirs_by_models(model_dirs, eval_root, _resolve_models(args.models))
    if not model_dirs:
        print(f"[WARN] No {detail_pattern} found under: {eval_root}")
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
            "distinct1": "Distinct-1",
            "distinct2": "Distinct-2",
            "usr": "USR",
            "fmr": "FMR",
            "fcr": "FCR",
            "div": "DIV",
            "fp": "FP",
            "fr": "FR",
            "fhr": "FHR",
            "d_fhr": "D-FHR",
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
        "other": {
            "distinct1": "Distinct-1",
            "distinct2": "Distinct-2",
            "usr": "USR",
            "fmr": "FMR",
            "fcr": "FCR",
            "div": "DIV",
            "fp": "FP",
            "fr": "FR",
            "fhr": "FHR",
            "d_fhr": "D-FHR",
        },
        "mismatch": {
            "mismatch_flag": "Mismatch Rate",
            "match_flag": "Match Rate",
            "explain_char_len": "Avg Explain Chars",
            "explain_word_len": "Avg Explain Words",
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
            file_pattern=detail_pattern,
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
    series_colors = _build_series_colors(rows)

    # Build header with stable order: first source info, then commonly used metrics, then rest.
    preferred = [
        "source_dir",
        "num_generations",
        "count_total",
        "Mismatch Rate",
        "Match Rate",
        "Avg Explain Chars",
        "Avg Explain Words",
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
        "Distinct-1",
        "Distinct-2",
        "USR",
        "FMR",
        "FCR",
        "DIV",
        "FP",
        "FR",
        "FHR",
        "D-FHR",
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

    # Per-metric line plots.
    core_metrics_by_group = {
        "all": [
            "Overall", "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness",
            "BERTScore-F1", "BERTScore-P", "BERTScore-R", "BLEURT", "BartScore",
            "ROUGE-L", "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4",
            "Distinct-1", "Distinct-2", "USR", "FMR", "FCR", "DIV", "FP", "FR", "FHR", "D-FHR",
        ],
        "lexical": ["ROUGE-L", "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4"],
        "llm": ["Overall", "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness"],
        "semantic": [
            "BERTScore-F1", "BERTScore-P", "BERTScore-R", "BLEURT", "BartScore",
            "GPTScore-RefHypo", "GPTScore-HypoRef", "GPTScore-AvgF", "GPTScore-HarmF",
        ],
        "other": ["Distinct-1", "Distinct-2", "USR", "FMR", "FCR", "DIV", "FP", "FR", "FHR", "D-FHR"],
        "mismatch": ["Mismatch Rate", "Match Rate", "Avg Explain Chars", "Avg Explain Words"],
    }
    core_metrics = core_metrics_by_group[args.metric_group]
    core_metrics = [m for m in core_metrics if m in header]

    output_plot_dir = os.path.abspath(args.output_plot_dir)
    os.makedirs(output_plot_dir, exist_ok=True)
    saved_plots = 0

    labels = [_display_label(str(r.get("source_dir", ""))) for r in rows]
    x = list(range(len(labels)))
    title_prefix = f"{args.dataset} | {args.subset_tag} | {args.metric_group}"
    gen_span = _generation_span_label(rows)

    if args.metric_group == "mismatch":
        _plot_mismatch_overview(rows, labels, series_colors, output_plot_dir, title_prefix, gen_span)
    else:
        plt.figure(figsize=(max(12, len(core_metrics) * 0.8), max(6, len(rows) * 1.2)))
        mx = list(range(len(core_metrics)))
        for r in rows:
            vals = []
            for metric in core_metrics:
                v = r.get(metric, math.nan)
                vals.append(math.nan if (isinstance(v, float) and math.isnan(v)) else float(v))
            source = str(r.get("source_dir", ""))
            plt.scatter(
                mx,
                vals,
                s=55,
                label=_display_label(source),
                color=series_colors.get(source, "#1f77b4"),
            )
        plt.xticks(mx, core_metrics, rotation=30, ha="right")
        plt.ylabel("Metric Value")
        plt.title(f"All Metrics Comparison | {title_prefix} | {gen_span}")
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
        colors = [series_colors.get(label, "#1f77b4") for label in labels]
        colors = [series_colors.get(str(r.get("source_dir", "")), "#1f77b4") for r in rows]
        plt.scatter(x, vals, s=55, c=colors)
        plt.xticks(x, labels, rotation=20, ha="right")
        plt.ylabel(metric)
        plt.title(f"Model Comparison by {metric} | {title_prefix} | {gen_span}")
        plt.grid(alpha=0.3)
        plt.tight_layout()

        safe_metric = metric.lower().replace("-", "_").replace(" ", "_")
        path = os.path.join(output_plot_dir, f"{safe_metric}.png")
        plt.savefig(path, dpi=220)
        plt.close()
        saved_plots += 1

    print(f"[OK] Compared model dirs: {len(rows)}")
    print(f"[OK] Saved: {output_csv}")
    print(f"[OK] Saved grouped line plots ({args.metric_group}): {saved_plots} -> {output_plot_dir}")
    print("")
    display_rows = rows[:10]
    if any(_has_value(r.get("Overall", math.nan)) for r in display_rows):
        print("Top by Overall:")
    elif any(_has_value(r.get("Mismatch Rate", math.nan)) for r in display_rows):
        print("Mismatch comparison:")
    else:
        print("Top models:")
    for i, r in enumerate(display_rows, start=1):
        parts = [f"{i:>2}. {r.get('source_dir', '')}"]
        if _has_value(r.get("Overall", math.nan)):
            parts.append(f"Overall={_fmt(r.get('Overall', math.nan))}")
        if _has_value(r.get("Mismatch Rate", math.nan)):
            parts.append(f"Mismatch Rate={_fmt(r.get('Mismatch Rate', math.nan))}")
        if _has_value(r.get("Match Rate", math.nan)):
            parts.append(f"Match Rate={_fmt(r.get('Match Rate', math.nan))}")
        if _has_value(r.get("BLEURT", math.nan)):
            parts.append(f"BLEURT={_fmt(r.get('BLEURT', math.nan))}")
        if _has_value(r.get("BERTScore-F1", math.nan)):
            parts.append(f"BERTScore-F1={_fmt(r.get('BERTScore-F1', math.nan))}")
        print(" | ".join(parts))


if __name__ == "__main__":
    main()
