import argparse
import importlib.util
import os
from types import ModuleType, SimpleNamespace
from typing import Dict, List

from call_llm_local import (
    close_local_vllm,
    configure_local_vllm,
    is_local_vllm_enabled,
    warmup_local_vllm,
)


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATASET = "amazon_industrial_and_scientific"

MODE_SPECS = {
    "history-only": {
        "file": "main_history-only.py",
        "output_subdir": "history-only",
    },
    "item-feature": {
        "file": "main_item-feature.py",
        "output_subdir": "item-feature",
    },
    "user-interest": {
        "file": "main_user-interest.py",
        "output_subdir": "user-interest",
    },
    "user-interest-and-item-feature": {
        "file": "main_user-interest-and-item-feature.py",
        "output_subdir": "user-interest-and-item-feature",
    },
    "base-llama": {
        "file": "main_history-only.py",
        "output_subdir": "base-llama",
    },
    "context-only": {
        "file": "main_history-only.py",
        "output_subdir": "context-only",
    },
}


def _load_module(file_name: str, module_name: str) -> ModuleType:
    path = os.path.join(SCRIPT_DIR, file_name)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _build_common_args(cli_args, output_dir: str):
    return SimpleNamespace(
        dataset=cli_args.dataset,
        user_top_pct=cli_args.user_top_pct,
        recommended_item_topk=cli_args.recommended_item_topk,
        subset_strategy=cli_args.subset_strategy,
        batch_size=cli_args.batch_size,
        num_generations=cli_args.num_generations,
        output_dir=output_dir,
        api_port=cli_args.api_port,
        api_model_name=cli_args.api_model_name,
        text_infer_backend=cli_args.text_infer_backend,
        vllm_model_path=cli_args.vllm_model_path,
        vllm_tensor_parallel_size=cli_args.vllm_tensor_parallel_size,
        vllm_gpu_memory_utilization=cli_args.vllm_gpu_memory_utilization,
        vllm_max_model_len=cli_args.vllm_max_model_len,
        vllm_max_num_seqs=cli_args.vllm_max_num_seqs,
        vllm_dtype=cli_args.vllm_dtype,
        vllm_max_new_tokens=cli_args.vllm_max_new_tokens,
        vllm_batch_size=cli_args.vllm_batch_size,
        num_workers=cli_args.num_workers,
        prompt_type=cli_args.prompt_type,
        user_interest_file=cli_args.user_interest_file,
        user_interest_files=list(cli_args.user_interest_files or []),
        user_cot_file="",
        item_feature_file=cli_args.item_feature_file,
        item_feature_files=list(cli_args.item_feature_files or []),
        max_history_items=cli_args.max_history_items,
        max_user_interest_chars=cli_args.max_user_interest_chars,
        max_user_cot_chars=None,
        max_item_feature_chars=cli_args.max_item_feature_chars,
        meta_item_file=cli_args.meta_item_file,
        history_file=cli_args.history_file,
        recommendation_file=cli_args.recommendation_file,
    )


def _prepare_args(module: ModuleType, cli_args, output_dir: str):
    args = _build_common_args(cli_args, output_dir)
    if hasattr(module, "_apply_dataset_paths"):
        module._apply_dataset_paths(args)
    if hasattr(module, "_auto_fill_user_interest_files"):
        module._auto_fill_user_interest_files(args)
    if hasattr(module, "_auto_fill_item_feature_files"):
        module._auto_fill_item_feature_files(args)
    return args


def run_all(cli_args):
    modules: Dict[str, ModuleType] = {}
    for mode in cli_args.modes:
        spec = MODE_SPECS[mode]
        modules[mode] = _load_module(spec["file"], f"run_all_{mode.replace('-', '_')}")

    configure_local_vllm(
        enabled=is_local_vllm_enabled(cli_args.text_infer_backend),
        model_path=cli_args.vllm_model_path,
        tensor_parallel_size=cli_args.vllm_tensor_parallel_size,
        gpu_memory_utilization=cli_args.vllm_gpu_memory_utilization,
        max_model_len=cli_args.vllm_max_model_len,
        max_num_seqs=cli_args.vllm_max_num_seqs,
        dtype=cli_args.vllm_dtype,
        max_new_tokens=cli_args.vllm_max_new_tokens,
    )
    try:
        if is_local_vllm_enabled(cli_args.text_infer_backend):
            warmup_local_vllm()
        for mode in cli_args.modes:
            output_dir = os.path.join(
                cli_args.out_root,
                cli_args.group_dir,
                MODE_SPECS[mode]["output_subdir"],
                cli_args.subset_tag,
            )
            print(f"\n========== Running {mode} ==========")
            print(f"[Output Dir] {output_dir}")
            args = _prepare_args(modules[mode], cli_args, output_dir)
            modules[mode].get_explain(args)
    finally:
        close_local_vllm()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--out_root", type=str, required=True)
    parser.add_argument("--group_dir", type=str, default="context")
    parser.add_argument("--subset_tag", type=str, default="1+1")
    parser.add_argument(
        "--modes",
        nargs="*",
        default=[
            "history-only",
            "item-feature",
            "user-interest",
            "user-interest-and-item-feature",
        ],
        choices=list(MODE_SPECS.keys()),
    )
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--recommended_item_topk", type=int, default=10)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--batch_size", type=int, default=200)
    parser.add_argument("--num_generations", type=int, default=1)
    parser.add_argument("--api_port", type=int, default=6013)
    parser.add_argument("--api_model_name", type=str, default="review_summary_agent")
    parser.add_argument("--text_infer_backend", type=str, default="vllm", choices=["api", "vllm"])
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=128)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=1024)
    parser.add_argument("--vllm_batch_size", type=int, default=64)
    parser.add_argument("--num_workers", type=int, default=32)
    parser.add_argument("--prompt_type", type=str, default="specialized", choices=["specialized", "controlled"])
    parser.add_argument("--user_interest_file", type=str, default="")
    parser.add_argument("--user_interest_files", nargs="*", default=[])
    parser.add_argument("--item_feature_file", type=str, default="")
    parser.add_argument("--item_feature_files", nargs="*", default=[])
    parser.add_argument("--max_history_items", type=int, default=16)
    parser.add_argument("--max_user_interest_chars", type=int, default=1024)
    parser.add_argument("--max_item_feature_chars", type=int, default=1024)
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--recommendation_file", type=str, default="data/amazon_industrial_and_scientific_top10.txt")
    args = parser.parse_args()
    run_all(args)


if __name__ == "__main__":
    main()
