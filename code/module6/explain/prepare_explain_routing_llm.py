import argparse
import csv
import json
import os
import re
from typing import Dict, List

from tqdm import tqdm

from call_llm_local import (
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from explain_prompt_renderer import render_llm_router_prompt


ORDER = ["history_only", "user_interest", "item_feature", "joint"]
MODE_ALIASES = {
    "history_only": "history_only",
    "history-only": "history_only",
    "user_interest": "user_interest",
    "user-interest": "user_interest",
    "item_feature": "item_feature",
    "item-feature": "item_feature",
    "joint": "joint",
    "user_interest_and_item_feature": "joint",
    "user-interest-and-item-feature": "joint",
}


def _normalize_mode(value: str) -> str:
    return MODE_ALIASES.get(str(value or "").strip().lower(), "")


def _read_rows(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _write_pairs(path: str, rows: List[Dict[str, str]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "item_id"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_csv(path: str, rows: List[Dict[str, str]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else ["user_id", "item_id"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _extract_json(text: str) -> Dict[str, object]:
    text = str(text or "").strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except Exception:
        pass
    match = re.search(r"\{.*\}", text, flags=re.S)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except Exception:
        return {}


def _heuristic_mode(row: Dict[str, str]) -> str:
    history = str(row.get("history", "") or "").strip()
    user_interest = str(row.get("selected_user_interest", "") or "").strip()
    item_feature = str(row.get("item_feature", "") or "").strip()
    has_history = bool(history) and history.upper() != "N/A"
    has_user_interest = bool(user_interest) and user_interest.upper() != "N/A"
    has_item_feature = bool(item_feature) and item_feature.upper() != "N/A"
    if has_user_interest and has_item_feature:
        return "joint"
    if has_item_feature:
        return "item_feature"
    if has_user_interest:
        return "user_interest"
    if has_history:
        return "history_only"
    return "item_feature"


def _parse_confidence(value: object) -> float:
    try:
        confidence = float(value)
    except Exception:
        return 0.0
    return min(1.0, max(0.0, confidence))


def _resolve_selected_topk(confidence: float, default_topk: int, threshold: float, high_conf_topk: int, low_conf_topk: int) -> int:
    if threshold < 0:
        return max(1, int(default_topk))
    if confidence >= threshold:
        return max(1, int(high_conf_topk))
    return max(1, int(low_conf_topk))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold_prompt_file", type=str, required=True)
    parser.add_argument("--routing_output_dir", type=str, required=True)
    parser.add_argument("--predictions_csv", type=str, default="")
    parser.add_argument("--llm_infer_backend", type=str, default="vllm", choices=["api", "vllm"])
    parser.add_argument("--llm_port", type=int, default=6009)
    parser.add_argument("--llm_model_name", type=str, default="review_summary_agent")
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=256)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=96)
    parser.add_argument("--vllm_batch_size", type=int, default=256)
    parser.add_argument("--topk", type=int, default=1)
    parser.add_argument("--confidence_threshold", type=float, default=-1.0)
    parser.add_argument("--high_conf_topk", type=int, default=1)
    parser.add_argument("--low_conf_topk", type=int, default=2)
    args = parser.parse_args()

    rows = _read_rows(args.gold_prompt_file)
    prompts = []
    valid_rows = []
    for row in rows:
        item_title = str(row.get("item_title", "") or "").strip()
        if not item_title:
            continue
        prompts.append(
            render_llm_router_prompt(
                item_title=item_title,
                history=row.get("history", ""),
                user_interest=row.get("selected_user_interest", "") or row.get("user_interest", ""),
                item_feature=row.get("item_feature", ""),
            )
        )
        valid_rows.append(row)

    configure_local_vllm(
        enabled=is_local_vllm_enabled(args.llm_infer_backend),
        model_path=args.vllm_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        max_new_tokens=args.vllm_max_new_tokens,
    )

    pair_rows: Dict[str, List[Dict[str, str]]] = {name: [] for name in ORDER}
    prediction_rows: List[Dict[str, str]] = []
    try:
        if prompts and is_local_vllm_enabled(args.llm_infer_backend):
            warmup_local_vllm()

        responses: List[str] = []
        for start in tqdm(
            range(0, len(prompts), max(1, int(args.vllm_batch_size))),
            total=(len(prompts) + max(1, int(args.vllm_batch_size)) - 1) // max(1, int(args.vllm_batch_size)),
            desc="llm-routing",
        ):
            batch = prompts[start:start + max(1, int(args.vllm_batch_size))]
            responses.extend(
                call_llm_no_image_batch(
                    batch,
                    args.llm_port,
                    args.llm_model_name,
                    infer_backend=args.llm_infer_backend,
                )
            )

        for row, raw in zip(valid_rows, responses):
            parsed = _extract_json(raw)
            best_mode = _normalize_mode(str(parsed.get("best_mode", "")))
            backup_mode = _normalize_mode(str(parsed.get("backup_mode", "")))
            confidence = _parse_confidence(parsed.get("confidence", 0.0))
            reason = str(parsed.get("reason", "") or "").strip()

            if not best_mode:
                best_mode = _heuristic_mode(row)
            if not backup_mode or backup_mode == best_mode:
                backup_mode = "item_feature" if best_mode != "item_feature" else "history_only"

            selected_topk = _resolve_selected_topk(
                confidence,
                int(args.topk),
                float(args.confidence_threshold),
                int(args.high_conf_topk),
                int(args.low_conf_topk),
            )
            chosen_modes = [best_mode]
            if selected_topk > 1 and backup_mode not in chosen_modes:
                chosen_modes.append(backup_mode)

            for mode in chosen_modes:
                pair_rows[mode].append({"user_id": row["user_id"], "item_id": row["item_id"]})

            prediction_rows.append(
                {
                    "user_id": row["user_id"],
                    "item_id": row["item_id"],
                    "item_title": row.get("item_title", ""),
                    "top1_kind": best_mode.replace("_", "-") if best_mode != "joint" else "user-interest-and-item-feature",
                    "top1_confidence": str(confidence),
                    "selected_topk": str(selected_topk),
                    "top2_kind": backup_mode.replace("_", "-") if backup_mode != "joint" else "user-interest-and-item-feature",
                    "top2_confidence": "",
                    "reason": reason,
                    "raw_response": str(raw),
                }
            )
    finally:
        close_local_vllm()

    os.makedirs(args.routing_output_dir, exist_ok=True)
    for mode in ORDER:
        out_path = os.path.join(args.routing_output_dir, f"{mode}_pairs.csv")
        _write_pairs(out_path, pair_rows[mode])
        print(f"[llm-routing] {mode}={len(pair_rows[mode])} file={out_path}")
    if args.predictions_csv:
        _write_csv(args.predictions_csv, prediction_rows)
        print(f"[llm-routing] predictions={args.predictions_csv}")


if __name__ == "__main__":
    main()
