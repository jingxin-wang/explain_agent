import argparse
import glob
import os
from typing import Dict, List

import numpy as np

from eval import (
    SUMMARY_COLS,
    _active_metric_groups,
    _apply_metric_group_args,
    _build_summary_df,
    _group_detail_paths,
    _save_group_summary,
    _summarize_group_detail_file,
    _with_dataset_subdir,
    close_local_vllm,
    configure_local_vllm,
    ensure_parent_dir,
    evaluate_one_file as evaluate_metrics_one_file,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from evaluate_mismatch_ratio import (
    evaluate_one_file as evaluate_mismatch_one_file,
    write_summary_csv as write_mismatch_summary_csv,
)

DEFAULT_GPTSCORE_CHECKPOINT = "google/flan-t5-xl"


DEFAULT_MODELS = [
    "history-only",
    "user-interest",
    "item-feature",
    "user-interest-and-item-feature",
]
MERGED_MODEL_NAME = "ours"


def _resolve_models(models_arg: str) -> List[str]:
    models = [m.strip() for m in str(models_arg or "").split(",") if m.strip()]
    return models or DEFAULT_MODELS


def _pattern_for_model(out_root: str, model_name: str, subset_tag: str) -> str:
    if model_name == MERGED_MODEL_NAME:
        merged_pattern = os.path.join(out_root, subset_tag, "ours", "recommend_explain_gen*.csv")
        return merged_pattern
    nested_pattern = os.path.join(out_root, subset_tag, model_name, "recommend_explain_gen*.csv")
    flat_pattern = os.path.join(out_root, subset_tag, "ours", f"{model_name}_recommend_explain_gen*.csv")
    tmp_pattern = os.path.join(out_root, subset_tag, "ours", "tmp", model_name, "recommend_explain_gen*.csv")
    return f"{nested_pattern}||{flat_pattern}||{tmp_pattern}"


def _save_base_for_model(eval_root: str, model_name: str, subset_tag: str) -> str:
    return os.path.join(eval_root, subset_tag, model_name)


def _explain_files_for_model(out_root: str, model_name: str, subset_tag: str) -> List[str]:
    patterns = _pattern_for_model(out_root, model_name, subset_tag).split("||")
    files = []
    for pattern in patterns:
        files.extend(glob.glob(pattern))
    return sorted(
        path
        for path in set(files)
        if not str(path).endswith("_prompts.csv")
    )


def _metric_save_dir(save_base: str, metric_group: str) -> str:
    if metric_group in {"semantic_core", "bleurt", "gptscore"}:
        return os.path.join(save_base, "semantic" if metric_group != "gptscore" else "gptscore")
    if metric_group == "other":
        return os.path.join(save_base, "other")
    if metric_group == "mismatch":
        return os.path.join(save_base, "mismatch")
    return os.path.join(save_base, metric_group)


def _summaries_to_rows(name: str, summary: Dict[str, float]) -> Dict[str, float]:
    row = {"name": name}
    for key in SUMMARY_COLS:
        if key == "name":
            continue
        row[key] = summary.get(key, np.nan)
    return row


def _write_group_summaries(
    save_dir: str,
    group: str,
    rows_total: List[Dict[str, float]],
) -> None:
    if group == "mismatch":
        write_mismatch_summary_csv(os.path.join(save_dir, "summary_metrics_mismatch.csv"), rows_total)
        return
    summary_total_df = _build_summary_df(rows_total)

    ensure_parent_dir(os.path.join(save_dir, "summary_metrics.csv"))
    _save_group_summary(summary_total_df, os.path.join(save_dir, f"summary_metrics_{group}.csv"), group)


def _evaluate_metric_group(args, models: List[str]) -> None:
    class _Args:
        pass

    metric_args = _Args()
    metric_args.metric_group = args.metric_group
    metric_args.use_llm_score = False
    metric_args.enable_bartscore = args.enable_bartscore
    metric_args.enable_bertscore = args.enable_bertscore
    metric_args.enable_bleurt = args.enable_bleurt
    _apply_metric_group_args(metric_args)
    active_groups = _active_metric_groups(
        use_llm_score=metric_args.use_llm_score,
        enable_bartscore=metric_args.enable_bartscore,
        enable_bertscore=metric_args.enable_bertscore,
        enable_bleurt=metric_args.enable_bleurt,
        metric_group=metric_args.metric_group,
    )

    configure_local_vllm(
        enabled=metric_args.use_llm_score and is_local_vllm_enabled(args.llm_infer_backend),
        model_path=args.vllm_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        max_new_tokens=args.vllm_max_new_tokens,
    )
    try:
        if metric_args.use_llm_score and is_local_vllm_enabled(args.llm_infer_backend):
            warmup_local_vllm()

        for model_name in models:
            explain_files = _explain_files_for_model(args.out_root, model_name, args.subset_tag)
            if not explain_files:
                raise ValueError(f"No explain files found for model={model_name}")

            save_base = _save_base_for_model(args.eval_root, model_name, args.subset_tag)
            save_dir = _metric_save_dir(save_base, args.metric_group)
            rows_total: List[Dict[str, float]] = []

            for explain_file in explain_files:
                _, s_total = evaluate_metrics_one_file(
                    dataset=args.dataset,
                    review_file=args.reference_file,
                    explain_file=explain_file,
                    save_dir=save_dir,
                    max_samples=args.max_samples,
                    use_llm_score=metric_args.use_llm_score,
                    enable_bartscore=metric_args.enable_bartscore,
                    enable_bertscore=metric_args.enable_bertscore,
                    enable_bleurt=metric_args.enable_bleurt,
                    bart_repo_path=args.bart_repo_path.strip() or None,
                    bart_checkpoint=args.bart_checkpoint,
                    device=args.device,
                    bert_lang=args.bert_lang,
                    bleurt_checkpoint=args.bleurt_checkpoint,
                    bleurt_backend=args.bleurt_backend,
                    batch_size_bart=args.batch_size_bart,
                    batch_size_bert=args.batch_size_bert,
                    batch_size_bleurt=args.batch_size_bleurt,
                    llm_infer_backend=args.llm_infer_backend,
                    llm_batch_size=args.llm_batch_size,
                    active_groups=active_groups,
                    save_combined=False,
                    reference_col=args.reference_col,
                    user_interest_files=None,
                    item_feature_files=None,
                )
                base = os.path.splitext(os.path.basename(explain_file))[0]
                if len(active_groups) == 1:
                    group = active_groups[0]
                    paths = _group_detail_paths(save_dir, base, group)
                    s_total = _summarize_group_detail_file(paths["total"], group)
                rows_total.append(_summaries_to_rows(base, s_total))

            _write_group_summaries(save_dir, active_groups[0], rows_total)
    finally:
        close_local_vllm()


def _evaluate_gptscore(args, models: List[str]) -> None:
    from evaluate.GPTScore.recommend_gptscore import (
        FLANScorer,
        _refresh_semantic_summary,
        evaluate_one_file as evaluate_gptscore_one_file,
    )

    scorer = FLANScorer(device=args.device, checkpoint=args.gptscore_checkpoint)
    for model_name in models:
        explain_files = _explain_files_for_model(args.out_root, model_name, args.subset_tag)
        if not explain_files:
            raise ValueError(f"No explain files found for model={model_name}")

        save_base = _save_base_for_model(args.eval_root, model_name, args.subset_tag)
        semantic_dir = os.path.join(save_base, "semantic")
        for explain_file in explain_files:
            evaluate_gptscore_one_file(
                review_file=args.reference_file,
                explain_file=explain_file,
                scorer=scorer,
                semantic_dir=semantic_dir,
                aspect=args.gptscore_aspect,
                batch_size=args.gptscore_batch_size,
                max_samples=args.max_samples,
                output_dir="",
                write_separate_files=False,
                reference_col=args.reference_col,
            )
        _refresh_semantic_summary(semantic_dir)


def _evaluate_mismatch(args, models: List[str]) -> None:
    for model_name in models:
        explain_files = _explain_files_for_model(args.out_root, model_name, args.subset_tag)
        if not explain_files:
            raise ValueError(f"No explain files found for model={model_name}")

        save_base = _save_base_for_model(args.eval_root, model_name, args.subset_tag)
        save_dir = _metric_save_dir(save_base, "mismatch")
        rows_total: List[Dict[str, float]] = []

        for explain_file in explain_files:
            _, summary = evaluate_mismatch_one_file(
                explain_file=explain_file,
                save_dir=save_dir,
                max_samples=args.max_samples,
            )
            base = os.path.splitext(os.path.basename(explain_file))[0]
            row = {"name": base}
            row.update(summary)
            rows_total.append(row)

        _write_group_summaries(save_dir, "mismatch", rows_total)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--out_root", required=True)
    parser.add_argument("--eval_root", required=True)
    parser.add_argument("--subset_tag", required=True, help="Example: 1+1 or 10+10")
    parser.add_argument("--reference_file", default="")
    parser.add_argument("--reference_col", default="auto")
    parser.add_argument("--metric_group", required=True, choices=["lexical", "llm", "semantic_core", "bleurt", "gptscore", "other", "mismatch"])
    parser.add_argument("--models", default=",".join(DEFAULT_MODELS), help="Comma-separated model directory names.")
    parser.add_argument("--max_samples", type=int, default=0)

    parser.add_argument("--llm_infer_backend", type=str, default="vllm", choices=["api", "vllm"])
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=2048)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=128)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=64)
    parser.add_argument("--llm_batch_size", type=int, default=128)

    parser.add_argument("--device", type=str, default="cuda:0")
    parser.add_argument("--enable_bertscore", action="store_true", default=False)
    parser.add_argument("--enable_bartscore", action="store_true", default=False)
    parser.add_argument("--enable_bleurt", action="store_true", default=False)
    parser.add_argument("--bart_repo_path", type=str, default="")
    parser.add_argument("--bart_checkpoint", type=str, default="facebook/bart-large-cnn")
    parser.add_argument("--bert_lang", type=str, default="en")
    parser.add_argument("--bleurt_checkpoint", type=str, default="lucadiliello/BLEURT-20-D12")
    parser.add_argument("--bleurt_backend", type=str, default="pytorch", choices=["tensorflow", "pytorch"])
    parser.add_argument("--batch_size_bart", type=int, default=32)
    parser.add_argument("--batch_size_bert", type=int, default=32)
    parser.add_argument("--batch_size_bleurt", type=int, default=64)

    parser.add_argument("--gptscore_checkpoint", type=str, default=DEFAULT_GPTSCORE_CHECKPOINT)
    parser.add_argument("--gptscore_batch_size", type=int, default=4)
    parser.add_argument("--gptscore_aspect", type=str, default="quality")
    args = parser.parse_args()

    args.out_root = _with_dataset_subdir(args.out_root, args.dataset)
    args.eval_root = _with_dataset_subdir(args.eval_root, args.dataset)
    args.reference_file = _with_dataset_subdir(args.reference_file, args.dataset) if args.reference_file else ""
    if args.metric_group not in {"llm", "mismatch"} and not args.reference_file:
        raise ValueError("--reference_file is required unless --metric_group llm/mismatch is used")
    os.makedirs(args.eval_root, exist_ok=True)

    models = _resolve_models(args.models)

    if args.metric_group == "gptscore":
        _evaluate_gptscore(args, models)
    elif args.metric_group == "mismatch":
        _evaluate_mismatch(args, models)
    else:
        _evaluate_metric_group(args, models)


if __name__ == "__main__":
    main()
