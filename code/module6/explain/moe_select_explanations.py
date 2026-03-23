import argparse
import csv
import hashlib
import os
import re
from typing import Dict, List, Tuple

from tqdm import tqdm

from call_llm_local import (
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    get_local_vllm_last_stats,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from explain_prompt_template import en_prompt_template


DEFAULT_KINDS = ["history-only", "item-feature", "user-interest-and-item-feature"]
DETAIL_KEYS = ["user_id", "item_id"]


def _read_csv(path: str) -> Tuple[List[str], List[Dict[str, str]]]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    return fieldnames, rows


def _sort_key(row: Dict[str, str]) -> Tuple[int, int]:
    try:
        user_id = int(row.get("user_id", "0"))
    except ValueError:
        user_id = 0
    try:
        item_id = int(row.get("item_id", "0"))
    except ValueError:
        item_id = 0
    return (user_id, item_id)


def _key(row: Dict[str, str]) -> Tuple[str, str]:
    return str(row.get("user_id", "")), str(row.get("item_id", ""))


def _build_llm_score_prompt(
    explanation: str,
    *,
    item_title: str = "",
    history: str = "",
    user_interest: str = "",
    item_feature: str = "",
) -> str:
    templates = en_prompt_template.get("eval_llm_score") or []
    if not templates:
        raise KeyError("Missing prompt templates for eval_llm_score")
    parts = [
        str(item_title or ""),
        str(explanation or ""),
        str(history or ""),
        str(user_interest or ""),
        str(item_feature or ""),
        "eval_llm_score",
    ]
    digest = hashlib.md5("||".join(parts).encode("utf-8")).hexdigest()
    template = templates[int(digest[:8], 16) % len(templates)]
    return template.format(
        item_title=str(item_title).strip() or "N/A",
        history=str(history).strip() or "N/A",
        user_interest=str(user_interest).strip() or "N/A",
        item_feature=str(item_feature).strip() or "N/A",
        review="N/A",
        explanation=str(explanation).strip(),
    )


def _parse_llm_score_response(text: str) -> Dict[str, float]:
    text = str(text).strip()
    if not text:
        return {}

    parsed: Dict[str, float] = {}
    metric_aliases = {
        "relevance": ["relevance"],
        "coherence": ["coherence"],
        "faithfulness": ["faithfulness"],
        "plausibility": ["plausibility"],
        "helpfulness": ["helpfulness", "helpful"],
        "overall": ["overall"],
    }
    for metric, aliases in metric_aliases.items():
        for alias in aliases:
            pattern = rf"(?im)^\s*{re.escape(alias)}\s*:\s*(-?\d+(?:\.\d+)?)\s*$"
            match = re.search(pattern, text)
            if match:
                try:
                    parsed[metric] = float(match.group(1))
                    break
                except Exception:
                    pass
    return parsed


def _candidate_rank_tuple(scores: Dict[str, float], preferred_kind_rank: int) -> Tuple[float, float, float, float, float, float, int]:
    return (
        float(scores.get("overall", float("-inf"))),
        float(scores.get("helpfulness", float("-inf"))),
        float(scores.get("faithfulness", float("-inf"))),
        float(scores.get("relevance", float("-inf"))),
        float(scores.get("plausibility", float("-inf"))),
        float(scores.get("coherence", float("-inf"))),
        -preferred_kind_rank,
    )


def _collect_generation_indices(tmp_root: str, candidate_kinds: List[str]) -> List[int]:
    found = set()
    for kind in candidate_kinds:
        kind_dir = os.path.join(tmp_root, kind)
        if not os.path.isdir(kind_dir):
            continue
        for name in os.listdir(kind_dir):
            if not name.startswith("recommend_explain_gen") or not name.endswith(".csv"):
                continue
            if name.endswith("_prompts.csv"):
                continue
            suffix = name.split("recommend_explain_gen", 1)[1].split(".csv", 1)[0]
            try:
                found.add(int(suffix))
            except ValueError:
                continue
    return sorted(found)


def _union_fieldnames(rows: List[Dict[str, str]]) -> List[str]:
    fieldnames: List[str] = []
    seen = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    return fieldnames


def _write_csv(path: str, rows: List[Dict[str, str]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = _union_fieldnames(rows)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, "") for name in fieldnames})


def _safe_score(scores: Dict[str, float], name: str) -> str:
    value = scores.get(name)
    if value is None:
        return ""
    return str(value)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tmp_root", type=str, required=True)
    parser.add_argument("--output_dir", type=str, required=True)
    parser.add_argument(
        "--candidate_kinds",
        type=str,
        default=" ".join(DEFAULT_KINDS),
        help="Space separated tmp subdirectories, e.g. 'history-only item-feature user-interest-and-item-feature'",
    )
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
    parser.add_argument("--skip_single_candidate_judge", action="store_true", default=False)
    args = parser.parse_args()

    candidate_kinds = [part.strip() for part in str(args.candidate_kinds).split() if part.strip()]
    if not candidate_kinds:
        candidate_kinds = list(DEFAULT_KINDS)
    kind_rank = {kind: idx for idx, kind in enumerate(candidate_kinds)}

    generation_indices = _collect_generation_indices(args.tmp_root, candidate_kinds)
    if not generation_indices:
        print(f"[moe] no generation files found under {args.tmp_root}")
        return

    vllm_needed = False

    try:
        for gen_idx in generation_indices:
            explain_by_kind: Dict[str, Dict[Tuple[str, str], Dict[str, str]]] = {}
            prompt_by_kind: Dict[str, Dict[Tuple[str, str], Dict[str, str]]] = {}
            for kind in candidate_kinds:
                csv_path = os.path.join(args.tmp_root, kind, f"recommend_explain_gen{gen_idx}.csv")
                prompt_path = os.path.join(args.tmp_root, kind, f"recommend_explain_gen{gen_idx}_prompts.csv")
                if not os.path.exists(csv_path) or not os.path.exists(prompt_path):
                    continue
                _, explain_rows = _read_csv(csv_path)
                _, prompt_rows = _read_csv(prompt_path)
                explain_by_kind[kind] = {_key(row): row for row in explain_rows}
                prompt_by_kind[kind] = {_key(row): row for row in prompt_rows}

            all_keys = sorted(
                {key for rows in explain_by_kind.values() for key in rows.keys()},
                key=lambda pair: (int(pair[0]), int(pair[1])),
            )
            if not all_keys:
                continue

            jobs = []
            job_meta = []
            for pair in all_keys:
                available_count = 0
                for kind in candidate_kinds:
                    if explain_by_kind.get(kind, {}).get(pair) and prompt_by_kind.get(kind, {}).get(pair):
                        available_count += 1
                if args.skip_single_candidate_judge and available_count <= 1:
                    continue
                for kind in candidate_kinds:
                    explain_row = explain_by_kind.get(kind, {}).get(pair)
                    prompt_row = prompt_by_kind.get(kind, {}).get(pair)
                    if not explain_row or not prompt_row:
                        continue
                    prompt_text = _build_llm_score_prompt(
                        explain_row.get("explain", ""),
                        item_title=prompt_row.get("item_title", ""),
                        history=prompt_row.get("history", ""),
                        user_interest=prompt_row.get("user_interest", ""),
                        item_feature=prompt_row.get("item_feature", ""),
                    )
                    jobs.append(prompt_text)
                    job_meta.append((pair, kind))

            responses = []
            if jobs:
                if not vllm_needed:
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
                    if is_local_vllm_enabled(args.llm_infer_backend):
                        warmup_local_vllm()
                    vllm_needed = True

                for start in tqdm(
                    range(0, len(jobs), max(1, args.vllm_batch_size)),
                    total=(len(jobs) + max(1, args.vllm_batch_size) - 1) // max(1, args.vllm_batch_size),
                    desc=f"moe-select gen{gen_idx}",
                ):
                    batch = jobs[start:start + max(1, args.vllm_batch_size)]
                    responses.extend(
                        call_llm_no_image_batch(
                            batch,
                            args.llm_port,
                            args.llm_model_name,
                            infer_backend=args.llm_infer_backend,
                        )
                    )
                    stats = get_local_vllm_last_stats()
                    if stats:
                        pass

            score_map: Dict[Tuple[Tuple[str, str], str], Dict[str, float]] = {}
            raw_map: Dict[Tuple[Tuple[str, str], str], str] = {}
            for meta, resp in zip(job_meta, responses):
                parsed = _parse_llm_score_response(resp)
                score_map[meta] = parsed
                raw_map[meta] = str(resp)

            selected_rows = []
            selected_prompt_rows = []
            for pair in all_keys:
                candidates = []
                for kind in candidate_kinds:
                    explain_row = explain_by_kind.get(kind, {}).get(pair)
                    prompt_row = prompt_by_kind.get(kind, {}).get(pair)
                    if not explain_row or not prompt_row:
                        continue
                    scores = score_map.get((pair, kind), {})
                    candidates.append(
                        (
                            _candidate_rank_tuple(scores, kind_rank.get(kind, 0)),
                            kind,
                            explain_row,
                            prompt_row,
                            scores,
                            raw_map.get((pair, kind), ""),
                        )
                    )
                if not candidates:
                    continue
                if args.skip_single_candidate_judge and len(candidates) == 1:
                    _, selected_kind, selected_explain_row, selected_prompt_row, selected_scores, selected_raw = candidates[0]
                else:
                    _, selected_kind, selected_explain_row, selected_prompt_row, selected_scores, selected_raw = max(candidates, key=lambda item: item[0])
                out_row = dict(selected_explain_row)
                out_row["selected_kind"] = selected_kind
                out_row["moe_judge_overall"] = selected_scores.get("overall", "")
                out_row["moe_judge_helpfulness"] = selected_scores.get("helpfulness", "")
                out_row["moe_judge_faithfulness"] = selected_scores.get("faithfulness", "")
                selected_rows.append(out_row)

                out_prompt_row = dict(selected_prompt_row)
                out_prompt_row["selected_kind"] = selected_kind
                out_prompt_row["moe_judge_overall"] = selected_scores.get("overall", "")
                out_prompt_row["moe_judge_helpfulness"] = selected_scores.get("helpfulness", "")
                out_prompt_row["moe_judge_faithfulness"] = selected_scores.get("faithfulness", "")
                out_prompt_row["moe_judge_raw_response"] = selected_raw
                selected_prompt_rows.append(out_prompt_row)

            selected_rows.sort(key=_sort_key)
            selected_prompt_rows.sort(key=_sort_key)
            out_csv = os.path.join(args.output_dir, f"recommend_explain_gen{gen_idx}.csv")
            out_prompt_csv = os.path.join(args.output_dir, f"recommend_explain_gen{gen_idx}_prompts.csv")
            _write_csv(out_csv, selected_rows)
            _write_csv(out_prompt_csv, selected_prompt_rows)
            print(
                f"[moe] gen={gen_idx} rows={len(selected_rows)} "
                f"output_csv={out_csv}"
            )
    finally:
        close_local_vllm()


if __name__ == "__main__":
    main()
