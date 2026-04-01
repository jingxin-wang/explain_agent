import argparse
import json
import math
import os
import re
import sys
from typing import Dict, Iterable, List

import matplotlib.pyplot as plt


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(SCRIPT_DIR, "..", ".."))
SASREC_PYTHON_DIR = os.path.join(REPO_ROOT, "code", "module1", "SASRec", "SASRec.pytorch", "python")
MODULE2_DIR = os.path.join(REPO_ROOT, "code", "module2")

if SASREC_PYTHON_DIR not in sys.path:
    sys.path.append(SASREC_PYTHON_DIR)
if MODULE2_DIR not in sys.path:
    sys.path.append(MODULE2_DIR)


def _read_recommendation_map(path: str) -> Dict[int, List[int]]:
    rec_map: Dict[int, List[int]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            try:
                user_text, items_text = line.split("\t", 1)
                user_id = int(user_text)
            except Exception:
                continue
            item_ids = []
            for token in items_text.split():
                try:
                    item_ids.append(int(token))
                except Exception:
                    continue
            if item_ids:
                rec_map[user_id] = item_ids
    return rec_map


def _load_csv_rows(path: str) -> Iterable[dict]:
    import csv

    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def _filter_rec_map(rec_map: Dict[int, List[int]], allowed_users: set[int]) -> Dict[int, List[int]]:
    if not allowed_users:
        return dict(rec_map)
    return {user_id: items for user_id, items in rec_map.items() if user_id in allowed_users}


def _load_user_ids_from_recommendation(path: str) -> set[int]:
    return set(_read_recommendation_map(path).keys())


def _evaluate_rank_metrics(dataset_name: str, rec_map: Dict[int, List[int]], topk: int) -> dict:
    from utils import data_partition

    old_cwd = os.getcwd()
    try:
        os.chdir(SASREC_PYTHON_DIR)
        _, _, test, _, _ = data_partition(dataset_name)
    finally:
        os.chdir(old_cwd)

    total = 0
    hr = 0.0
    ndcg = 0.0
    mrr = 0.0
    for user_id, item_ids in rec_map.items():
        if user_id not in test or not test[user_id]:
            continue
        target_item = test[user_id][0]
        ranked = item_ids[:topk]
        total += 1
        if target_item not in ranked:
            continue
        pos = ranked.index(target_item)
        hr += 1.0
        ndcg += 1.0 / math.log2(pos + 2.0)
        mrr += 1.0 / (pos + 1.0)

    if total == 0:
        return {"users": 0, "hr": 0.0, "ndcg": 0.0, "mrr": 0.0}
    return {
        "users": total,
        "hr": hr / total,
        "ndcg": ndcg / total,
        "mrr": mrr / total,
    }


def _load_metric(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _infer_topks_from_metrics_path(metrics_path: str) -> tuple[int | None, int | None]:
    name = os.path.basename(metrics_path)
    match = re.search(r"_top(?P<recall>\d+)_to_(?P<final>\d+)_", name)
    if match:
        return int(match.group("recall")), int(match.group("final"))
    match = re.search(r"_top(?P<final>\d+)_metrics", name)
    if match:
        return None, int(match.group("final"))
    return None, None


def _default_direct_file(dataset: str, rec_model: str, final_topk: int) -> str:
    if rec_model == "mf":
        return os.path.join(
            REPO_ROOT,
            "code",
            "module1",
            "mf",
            "recommend",
            dataset,
            f"top{final_topk}.txt",
        )
    if rec_model == "bert4rec":
        return os.path.join(
            REPO_ROOT,
            "code",
            "module1",
            "bert4rec",
            "recommend",
            dataset,
            f"top{final_topk}.txt",
        )
    if rec_model == "gru4rec":
        return os.path.join(
            REPO_ROOT,
            "code",
            "module1",
            "gru4rec",
            "recommend",
            dataset,
            f"top{final_topk}.txt",
        )
    return os.path.join(
        REPO_ROOT,
        "code",
        "module1",
        "SASRec",
        "SASRec.pytorch",
        "python",
        "recommend",
        dataset,
        rec_model,
        f"top{final_topk}.txt",
    )


def _default_candidate_file(dataset: str, rec_model: str, recall_topk: int) -> str:
    if rec_model == "mf":
        return os.path.join(
            REPO_ROOT,
            "code",
            "module1",
            "mf",
            "recommend",
            dataset,
            f"top{recall_topk}.txt",
        )
    if rec_model == "bert4rec":
        return os.path.join(
            REPO_ROOT,
            "code",
            "module1",
            "bert4rec",
            "recommend",
            dataset,
            f"top{recall_topk}.txt",
        )
    if rec_model == "gru4rec":
        return os.path.join(
            REPO_ROOT,
            "code",
            "module1",
            "gru4rec",
            "recommend",
            dataset,
            f"top{recall_topk}.txt",
        )
    return os.path.join(
        REPO_ROOT,
        "code",
        "module1",
        "SASRec",
        "SASRec.pytorch",
        "python",
        "recommend",
        dataset,
        rec_model,
        f"top{recall_topk}.txt",
    )


def _resolve_rerank_metrics(payload: dict, requested_weight: str = "", best_by: str = "ndcg") -> tuple[dict, str]:
    if "after" in payload and "before" in payload:
        return payload["after"], ""

    weights = payload.get("weights", {})
    if not weights:
        raise ValueError("Unsupported rerank metrics format: expected 'before/after' or 'weights'.")

    if requested_weight == "best":
        ranked = sorted(
            weights.items(),
            key=lambda kv: (-float(kv[1]["after"].get(best_by, 0.0)), float(kv[0])),
        )
        key = ranked[0][0]
    elif requested_weight:
        key = str(requested_weight)
    else:
        key = str(payload.get("primary_llm_weight", next(iter(weights.keys()))))

    if key not in weights:
        available = ", ".join(sorted(weights.keys(), key=lambda x: float(x)))
        raise ValueError(f"Requested llm_weight={key} not found in metrics. Available: {available}")

    return weights[key]["after"], key


def _resolve_all_rerank_metrics(payload: dict) -> list[tuple[str, dict]]:
    if "after" in payload and "before" in payload:
        return [("", payload["after"])]
    weights = payload.get("weights", {})
    if not weights:
        raise ValueError("Unsupported rerank metrics format: expected 'before/after' or 'weights'.")
    return [(key, weights[key]["after"]) for key in sorted(weights.keys(), key=lambda x: float(x))]


def _weight_suffix(weight: str) -> str:
    if not weight:
        return ""
    suffix = weight.replace("-", "neg").replace(".", "p")
    if suffix.startswith("0p"):
        suffix = "p" + suffix[2:]
    return suffix


def _save_metric(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _append_topk_suffix(path: str, final_topk: int) -> str:
    base, ext = os.path.splitext(path)
    suffix = f"_top{final_topk}"
    if base.endswith(suffix):
        return path
    return f"{base}{suffix}{ext}"


def _default_analysis_dir_for_metrics(metrics_path: str) -> str:
    rerank_dir = os.path.dirname(os.path.abspath(metrics_path))
    return os.path.join(rerank_dir, "analysis")


def _default_direct_metrics_output(metrics_path: str, final_topk: int) -> str:
    return os.path.join(
        _default_analysis_dir_for_metrics(metrics_path),
        f"direct_top{final_topk}_metrics.json",
    )


def _default_plot_output(metrics_path: str) -> str:
    return os.path.join(
        _default_analysis_dir_for_metrics(metrics_path),
        "main_compare_direct_base_rerank.png",
    )


def _render_compare_figure(groups: list[tuple[str, dict]], title: str, output_path: str) -> None:
    labels = [name for name, _ in groups]
    metric_names = [("hr", "HR"), ("ndcg", "NDCG"), ("mrr", "MRR")]
    colors = ["#6C8EAD", "#E4B363", "#C75C5C", "#D98B5F", "#9B6AD6", "#4E9F8A", "#C06C84", "#7B8CDE", "#8FA45B", "#D65F5F", "#A17C5B", "#4F6D7A"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (metric_key, metric_label) in zip(axes, metric_names):
        values = [float(metrics[metric_key]) for _, metrics in groups]
        bar_colors = [colors[i % len(colors)] for i in range(len(labels))]
        bars = ax.bar(labels, values, color=bar_colors, width=0.62)
        ax.set_title(metric_label)
        ax.set_ylim(0, max(values) * 1.25 if values else 1)
        ax.grid(axis="y", linestyle="--", alpha=0.25)
        ax.tick_params(axis="x", rotation=18)
        for rect, value in zip(bars, values):
            ax.text(
                rect.get_x() + rect.get_width() / 2,
                value + 0.005,
                f"{value:.4f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )

    fig.suptitle(title, fontsize=14)
    fig.tight_layout()

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.savefig(output_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def _render_compare_grid(
    rows: list[tuple[str, list[tuple[str, dict]]]],
    title: str,
    output_path: str,
) -> None:
    metric_names = [("hr", "HR"), ("ndcg", "NDCG"), ("mrr", "MRR")]
    colors = ["#6C8EAD", "#E4B363", "#C75C5C"]
    nrows = max(1, len(rows))
    fig, axes = plt.subplots(nrows, 3, figsize=(15, 4.6 * nrows), squeeze=False)

    for row_idx, (row_label, groups) in enumerate(rows):
        labels = [name for name, _ in groups]
        for col_idx, (metric_key, metric_label) in enumerate(metric_names):
            ax = axes[row_idx][col_idx]
            values = [float(metrics[metric_key]) for _, metrics in groups]
            bars = ax.bar(labels, values, color=colors, width=0.62)
            header = metric_label if row_idx == 0 else f"{metric_label}"
            ax.set_title(header)
            ax.set_ylim(0, max(values) * 1.25 if values else 1)
            ax.grid(axis="y", linestyle="--", alpha=0.25)
            ax.tick_params(axis="x", rotation=18)
            for rect, value in zip(bars, values):
                ax.text(
                    rect.get_x() + rect.get_width() / 2,
                    value + 0.005,
                    f"{value:.4f}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )
            if col_idx == 0:
                ax.set_ylabel(row_label)

    fig.suptitle(title, fontsize=14)
    fig.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.savefig(output_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def _render_weight_line_chart(
    direct_metrics: dict,
    baseline_metrics: dict,
    weighted_metrics: list[tuple[str, dict]],
    final_topk: int,
    recall_topk: int,
    title: str,
    output_path: str,
    baseline_label: str = "Coarse",
) -> None:
    metric_specs = [("hr", "HR"), ("ndcg", "NDCG"), ("mrr", "MRR")]
    xs = [float(weight) for weight, _ in weighted_metrics]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (metric_key, metric_label) in zip(axes, metric_specs):
        ys = [float(metrics[metric_key]) for _, metrics in weighted_metrics]
        direct_y = float(direct_metrics[metric_key])
        base_y = float(baseline_metrics[metric_key])

        ax.plot(xs, ys, marker="o", linewidth=2.0, color="#C75C5C", label="EviXRec")
        ax.axhline(direct_y, linestyle="--", linewidth=1.5, color="#6C8EAD", label="Vanilla")
        ax.axhline(base_y, linestyle="-.", linewidth=1.5, color="#E4B363", label=baseline_label)
        ax.set_xlabel("LLM Weight")
        ax.set_ylabel(metric_label)
        ax.grid(True, linestyle="--", alpha=0.25)
        ax.set_xticks(xs)
        y_max = max([direct_y, base_y] + ys) if ys else max(direct_y, base_y)
        ax.set_ylim(0, y_max * 1.2 if y_max > 0 else 1)
        for x, y in zip(xs, ys):
            ax.text(x, y + 0.005, f"{y:.4f}", ha="center", va="bottom", fontsize=8)

    handles, labels = axes[0].get_legend_handles_labels()
    title_y = 0.965
    legend_y = 0.895
    axes_top = 0.825
    fig.suptitle(title, fontsize=14, y=title_y)
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, legend_y))
    fig.tight_layout(rect=(0, 0, 1, axes_top))
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.savefig(output_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot Vanilla / Coarse / EviXRec comparisons.")
    parser.add_argument("--dataset", default="Office_Products")
    parser.add_argument("--rec_model", default="sasrec")
    parser.add_argument("--user_top_pct", default="0.1")
    parser.add_argument("--final_topk", type=int, default=0)
    parser.add_argument(
        "--direct_file",
        default="",
        help="Direct top-k recommendation file. If omitted, infer from dataset/rec_model/final_topk.",
    )
    parser.add_argument(
        "--candidate_file",
        default="",
        help="Legacy Candidate-Cut recommendation file for old metrics. If omitted, infer from rerank_metrics_file.",
    )
    parser.add_argument(
        "--rerank_metrics_file",
        default="code/module1/output/Office_Products/rerank/Office_Products_evidence_top50_to_5_llm_scorefix_top5_metrics_good.json",
        help="Rerank metric json whose after-metrics represent EviXRec.",
    )
    parser.add_argument(
        "--direct_metrics_output",
        default="",
        help="Where to save computed Vanilla metrics. If omitted, save under the rerank file's analysis directory.",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Output image path. If omitted, save under the rerank file's analysis directory.",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Figure title. If omitted, infer from rerank_metrics_file.",
    )
    parser.add_argument(
        "--llm_weight",
        default="",
        help="When rerank_metrics_file stores multiple LLM weights in one file, choose which weight to plot. Use 'best' to auto-pick the best weight. Defaults to primary_llm_weight.",
    )
    parser.add_argument(
        "--best_by",
        default="ndcg",
        choices=["hr", "ndcg", "mrr"],
        help="Metric used when --llm_weight best is selected.",
    )
    parser.add_argument(
        "--limit_to_interest_users",
        action="store_true",
        default=True,
        help="Filter Vanilla and Coarse baselines to the same interested-user subset as rerank.",
    )
    args = parser.parse_args()

    rerank_metric = _load_metric(args.rerank_metrics_file)
    inferred_recall_topk, inferred_final_topk = _infer_topks_from_metrics_path(args.rerank_metrics_file)
    final_topk = args.final_topk if args.final_topk > 0 else (inferred_final_topk or int(rerank_metric.get("evaluation_topk", 5)))
    recall_topk = inferred_recall_topk or max(final_topk, 50)
    title = args.title or "Vanilla vs Coarse vs EviXRec"

    comparison_metrics = rerank_metric.get("comparison", {})
    selected_weight = ""
    if comparison_metrics:
        direct_metrics = comparison_metrics.get("vanilla", {})
        baseline_metrics = comparison_metrics.get("coarse", comparison_metrics.get("embedding_only", {}))
        recall50_rerank_metrics, selected_weight = _resolve_rerank_metrics(rerank_metric, args.llm_weight, args.best_by)
        direct_file = os.path.abspath(args.direct_file) if args.direct_file else rerank_metric.get("comparison_files", {}).get("vanilla", "")
        candidate_file = ""
    else:
        direct_file = os.path.abspath(args.direct_file) if args.direct_file else _default_direct_file(args.dataset, args.rec_model, final_topk)
        candidate_file = os.path.abspath(args.candidate_file) if args.candidate_file else _default_candidate_file(args.dataset, args.rec_model, recall_topk)

        direct_rec_map = _read_recommendation_map(direct_file)
        candidate_rec_map = _read_recommendation_map(candidate_file)
        recall50_rerank_metrics, selected_weight = _resolve_rerank_metrics(rerank_metric, args.llm_weight, args.best_by)

        rerank_txt_path = args.rerank_metrics_file.replace("_metrics", "").rsplit(".", 1)[0] + ".txt"
        allowed_users = _load_user_ids_from_recommendation(rerank_txt_path) if args.limit_to_interest_users else set()
        direct_rec_map = _filter_rec_map(direct_rec_map, allowed_users)
        candidate_rec_map = _filter_rec_map(candidate_rec_map, allowed_users)

        direct_metrics = _evaluate_rank_metrics(args.dataset, direct_rec_map, final_topk)
        baseline_metrics = _evaluate_rank_metrics(
            args.dataset,
            {user_id: items[:final_topk] for user_id, items in candidate_rec_map.items()},
            final_topk,
        )

    direct_metrics_output = os.path.abspath(args.direct_metrics_output) if args.direct_metrics_output else _default_direct_metrics_output(args.rerank_metrics_file, final_topk)
    direct_payload = {
        "dataset": args.dataset,
        "evaluation_topk": final_topk,
        "note": "Computed from the direct top-k recommendation file and filtered to the exact same user set as the rerank output."
        if args.limit_to_interest_users
        else "Computed from the direct top-k recommendation file.",
        "metrics": direct_metrics,
    }
    _save_metric(direct_metrics_output, direct_payload)

    raw_output_path = os.path.abspath(args.output) if args.output else _default_plot_output(args.rerank_metrics_file)
    output_path = _append_topk_suffix(raw_output_path, final_topk)
    if args.llm_weight:
        base, ext = os.path.splitext(output_path)
        weight_tag = f"_w{_weight_suffix(str(args.llm_weight))}"
        if not base.endswith(weight_tag):
            output_path = f"{base}{weight_tag}{ext}"
    base_groups = [
        ("Vanilla", direct_metrics),
        ("Coarse", baseline_metrics),
    ]

    if args.llm_weight:
        if args.llm_weight == "best" and selected_weight:
            title = f"{title} (best {args.best_by} @ w={selected_weight})"
        groups = base_groups + [("EviXRec", recall50_rerank_metrics)]
        _render_compare_figure(groups, title, output_path)
        print(f"[Output] saved plot to {output_path}")
    else:
        all_rerank_metrics = _resolve_all_rerank_metrics(rerank_metric)
        if len(all_rerank_metrics) == 1:
            groups = base_groups + [("EviXRec", all_rerank_metrics[0][1])]
            _render_compare_figure(groups, title, output_path)
            print(f"[Output] saved plot to {output_path}")
        else:
            _render_weight_line_chart(
                direct_metrics=direct_metrics,
                baseline_metrics=baseline_metrics,
                weighted_metrics=all_rerank_metrics,
                final_topk=final_topk,
                recall_topk=recall_topk,
                title=f"{title} (LLM Weight Sweep)",
                output_path=output_path,
                baseline_label="Coarse",
            )
            print(f"[Output] saved plot to {output_path}")

    print(f"[Output] saved direct metrics to {direct_metrics_output}")
    print(f"[Config] direct_file={direct_file or 'from metrics payload'}")
    if candidate_file:
        print(f"[Config] candidate_file={candidate_file}")
    if selected_weight:
        print(f"[Config] plotted rerank metrics for llm_weight={selected_weight}")
        if args.llm_weight == "best":
            print(f"[Config] best weight selected by {args.best_by}")


if __name__ == "__main__":
    main()
