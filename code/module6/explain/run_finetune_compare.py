import argparse
import importlib.util
import os
from types import ModuleType, SimpleNamespace

from call_llm_local import (
    close_local_vllm,
    configure_local_vllm,
    is_local_vllm_enabled,
    warmup_local_vllm,
)


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATASET = "amazon_industrial_and_scientific"


def _load_module(file_name: str, module_name: str) -> ModuleType:
    path = os.path.join(SCRIPT_DIR, file_name)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _parse_model_specs(values):
    specs = []
    for raw in values or []:
        text = str(raw or "").strip()
        if not text or "=" not in text:
            raise ValueError(f"Invalid --model_spec: {raw}. Expected label=/abs/model/path")
        label, path = text.split("=", 1)
        label = label.strip()
        path = path.strip()
        if not label or not path:
            raise ValueError(f"Invalid --model_spec: {raw}. Expected label=/abs/model/path")
        specs.append((label, path))
    if not specs:
        raise ValueError("At least one --model_spec is required.")
    return specs


def _build_args(cli_args, output_dir: str, model_path: str):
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
        vllm_model_path=model_path,
        vllm_tensor_parallel_size=cli_args.vllm_tensor_parallel_size,
        vllm_gpu_memory_utilization=cli_args.vllm_gpu_memory_utilization,
        vllm_max_model_len=cli_args.vllm_max_model_len,
        vllm_max_num_seqs=cli_args.vllm_max_num_seqs,
        vllm_dtype=cli_args.vllm_dtype,
        vllm_max_new_tokens=cli_args.vllm_max_new_tokens,
        vllm_batch_size=cli_args.vllm_batch_size,
        num_workers=cli_args.num_workers,
        max_history_items=cli_args.max_history_items,
        meta_item_file=cli_args.meta_item_file,
        history_file=cli_args.history_file,
        recommendation_file=cli_args.recommendation_file,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--out_root", type=str, required=True)
    parser.add_argument("--group_dir", type=str, default="finetune")
    parser.add_argument("--subset_tag", type=str, default="1+1")
    parser.add_argument("--model_spec", action="append", default=[], help="label=/abs/model/path")
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--recommended_item_topk", type=int, default=10)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--batch_size", type=int, default=200)
    parser.add_argument("--num_generations", type=int, default=1)
    parser.add_argument("--api_port", type=int, default=6013)
    parser.add_argument("--api_model_name", type=str, default="review_summary_agent")
    parser.add_argument("--text_infer_backend", type=str, default="vllm", choices=["api", "vllm"])
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=128)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=1024)
    parser.add_argument("--vllm_batch_size", type=int, default=64)
    parser.add_argument("--num_workers", type=int, default=32)
    parser.add_argument("--max_history_items", type=int, default=16)
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--recommendation_file", type=str, default="data/amazon_industrial_and_scientific_top10.txt")
    cli_args = parser.parse_args()

    model_specs = _parse_model_specs(cli_args.model_spec)
    module = _load_module("main_history-only.py", "history_only_compare_module")

    for label, model_path in model_specs:
        output_dir = os.path.join(cli_args.out_root, cli_args.group_dir, label, cli_args.subset_tag)
        print(f"\n========== Running history-only: {label} ==========")
        print(f"[Model Path] {model_path}")
        print(f"[Output Dir] {output_dir}")

        args = _build_args(cli_args, output_dir, model_path)
        module._apply_dataset_paths(args)

        configure_local_vllm(
            enabled=is_local_vllm_enabled(cli_args.text_infer_backend),
            model_path=model_path,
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
            module.get_explain(args)
        finally:
            close_local_vllm()


if __name__ == "__main__":
    main()
