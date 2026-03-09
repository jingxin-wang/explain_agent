import argparse
import glob
import math
import os
import re
from collections import Counter
from typing import Dict, Iterable, List

import pandas as pd
from tqdm import tqdm

from call_llm_local import (
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    get_local_vllm_last_stats,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from summary_utils import format_item_feature_summary

DEFAULT_DATASET = "amazon_industrial_and_scientific"


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("data/", "outputs/", "output/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return p
            return candidate
    return p


def _resolve_external_output_path(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.exists(p):
        return p
    norm = p.replace("\\", "/")
    if f"/output/{dataset}/" in norm or norm.startswith(f"output/{dataset}/"):
        return p
    if "/output/" in norm:
        return p.replace("/output/", f"/output/{dataset}/", 1)
    if norm.startswith("output/"):
        return f"output/{dataset}/" + norm[len("output/"):]
    return p


def _resolve_recommendation_file(path: str, dataset: str) -> str:
    p = _with_dataset_subdir(path, dataset)
    if p and os.path.exists(p):
        return p

    candidates = [
        os.path.join("data", dataset, f"{dataset}_top10.txt"),
        os.path.join("data", dataset, f"{dataset.lower()}_top10.txt"),
        os.path.join("data", dataset, "top10.txt"),
        p,
    ]
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        norm = candidate.replace("\\", "/")
        if norm in seen:
            continue
        seen.add(norm)
        if os.path.exists(candidate):
            return candidate
    return p


def _pick_latest_csv(pattern: str) -> str:
    matches = [path for path in glob.glob(pattern) if os.path.isfile(path)]
    if not matches:
        return ""

    def sort_key(path: str):
        name = os.path.basename(path)
        nums = [int(x) for x in re.findall(r"(\d+)", name)]
        return (nums[-1] if nums else -1, name)

    matches.sort(key=sort_key)
    return matches[-1]


def _auto_fill_user_interest_files(args) -> None:
    if args.user_interest_file or args.user_interest_files:
        return

    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module2", "output", args.dataset)
    )
    candidates = [
        _pick_latest_csv(os.path.join(base_dir, "review_interest_*.csv")),
    ]
    args.user_interest_files = [path for path in candidates if path]


def _auto_fill_item_feature_files(args) -> None:
    if args.item_feature_file or args.item_feature_files:
        return

    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module3", "output", args.dataset)
    )
    candidates = [
        _pick_latest_csv(os.path.join(base_dir, "review_feature_*.csv")),
        _pick_latest_csv(os.path.join(base_dir, "image_feature_*.csv")),
        _pick_latest_csv(os.path.join(base_dir, "text_attribute_feature*.csv")),
    ]
    args.item_feature_files = [path for path in candidates if path]


def _apply_dataset_paths(args):
    keys = ["meta_item_file", "history_file", "output_dir"]
    for key in keys:
        if hasattr(args, key):
            setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))
    if hasattr(args, "recommendation_file"):
        args.recommendation_file = _resolve_recommendation_file(args.recommendation_file, args.dataset)
    if hasattr(args, "user_interest_file"):
        args.user_interest_file = _resolve_external_output_path(args.user_interest_file, args.dataset)
    if hasattr(args, "user_interest_files") and args.user_interest_files:
        args.user_interest_files = [
            _resolve_external_output_path(path, args.dataset) for path in args.user_interest_files
        ]
    if hasattr(args, "item_feature_file"):
        args.item_feature_file = _resolve_external_output_path(args.item_feature_file, args.dataset)
    if hasattr(args, "item_feature_files") and args.item_feature_files:
        args.item_feature_files = [
            _resolve_external_output_path(path, args.dataset) for path in args.item_feature_files
        ]


JOINT_BALANCED_PROMPT_TEMPLATE = """You are writing a high-quality recommendation explanation.
Use only the evidence provided below. Do not invent facts.

Recommended item: "{item_title}"
User's historical interaction records:
{history}
User preference evidence:
{user_interest}
Recommended item feature summary:
{item_feature}

Write one coherent English paragraph explaining why this item matches this user.
The explanation should be specific, faithful, and grounded in the user evidence and item evidence.
Prefer concrete wording over vague praise.
Use both the user-side evidence and the item-side evidence in a balanced way whenever a plausible match exists.
Mention at least one concrete user-side cue and at least one concrete item-side cue when they clearly support the same recommendation.
If the user-side evidence is too vague or does not match the item, do not force a connection; in that case, keep the explanation conservative and rely more on the clearly supported item-side evidence.
Reuse important product terms or evidence terms when they are clearly supported.
Avoid boilerplate openings, unsupported analogies, and unsupported traits.
Return ONLY one line starting with 'answer: ' followed by the explanation. Do NOT include any chain-of-thought, analysis, or extra text."""


ITEM_ANCHORED_PROMPT_TEMPLATE = """You are writing a high-quality recommendation explanation.
Use only the evidence provided below. Do not invent facts.

Recommended item: "{item_title}"
User's historical interaction records:
{history}
User preference evidence:
{user_interest}
Recommended item feature summary:
{item_feature}

Write one coherent English paragraph explaining why this item matches this user.
The explanation should be specific, faithful, and grounded in the user evidence and item evidence.
Prefer concrete wording over vague praise.
Use the item-side evidence as the primary anchor. Mention a user-side cue only when the match is explicit.
Reuse important product terms or evidence terms when they are clearly supported.
Avoid boilerplate openings, unsupported analogies, and unsupported traits.
Return ONLY one line starting with 'answer: ' followed by the explanation. Do NOT include any chain-of-thought, analysis, or extra text."""


def _get_prompt_template(style: str) -> str:
    if style == "item_anchored":
        return ITEM_ANCHORED_PROMPT_TEMPLATE
    return JOINT_BALANCED_PROMPT_TEMPLATE


def extract_answer(text: str) -> str:
    if text is None:
        return ""
    s = str(text).strip()
    patterns = [
        r'(?is)\banswer\s*:\s*"(.*?)"\s*\Z',
        r'(?is)\banswer\s*:\s*(.+)\Z',
        r'(?is)\bfinal\s*answer\s*:\s*"(.*?)"\s*\Z',
        r'(?is)\bfinal\s*answer\s*:\s*(.+)\Z',
    ]
    for pat in patterns:
        m = re.search(pat, s)
        if m:
            ans = m.group(1).strip()
            if len(ans) >= 2 and ((ans[0] == ans[-1] == '"') or (ans[0] == ans[-1] == "'")):
                ans = ans[1:-1].strip()
            return ans
    s = re.sub(r"(?is)\b(chain\s*of\s*thought|analysis|reasoning)\s*:\s*.*?(?=\n|$)", "", s).strip()
    if "\n" in s:
        lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        s = lines[-1] if lines else s
    if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
        s = s[1:-1].strip()
    return s


def _spread_select(sorted_ids, keep_n):
    if keep_n <= 0:
        return []
    if keep_n >= len(sorted_ids):
        return list(sorted_ids)
    positions = [round(i * (len(sorted_ids) - 1) / max(1, keep_n - 1)) for i in range(keep_n)]
    out, seen = [], set()
    for pos in positions:
        cur_id = sorted_ids[pos]
        if cur_id not in seen:
            out.append(cur_id)
            seen.add(cur_id)
    if len(out) < keep_n:
        for cur_id in sorted_ids:
            if cur_id not in seen:
                out.append(cur_id)
                seen.add(cur_id)
                if len(out) == keep_n:
                    break
    return out


def top_ids_by_pct(all_ids, pct, activity_map=None, strategy="hybrid"):
    all_sorted = sorted(all_ids)
    n = len(all_sorted)
    keep_n = n if pct >= 100 else math.ceil(n * max(0.0, pct) / 100.0)
    activity_map = activity_map or {}
    if keep_n >= n:
        kept = set(all_sorted)
    elif strategy == "range":
        kept = set(all_sorted[:keep_n])
    elif strategy == "spread":
        kept = set(_spread_select(all_sorted, keep_n))
    else:
        coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
        kept = set(_spread_select(all_sorted, coverage_n))
        ranked_remaining = sorted(
            (cur_id for cur_id in all_sorted if cur_id not in kept),
            key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id),
        )
        for cur_id in ranked_remaining[: keep_n - len(kept)]:
            kept.add(cur_id)
    avg_activity = (sum(activity_map.get(cur_id, 0) for cur_id in kept) / len(kept)) if kept else 0.0
    print(f"[Top Filter] total={n}, keep_pct={pct}%, keep_count={keep_n}, strategy={strategy}, avg_activity={avg_activity:.2f}")
    return kept


def _clip_text(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if max_chars > 0 and len(s) > max_chars:
        return s[:max_chars].rstrip() + " ..."
    return s


def _clean_user_profile_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").strip()
    if not text:
        return ""
    text = re.sub(r"(?im)^\s*(user_interest|review_interest|history_interest|answer|user_cot|cot|explain)\s*:\s*", "", text).strip()
    return re.sub(r"\s+", " ", text).strip()


def _format_user_profile_text(text: str, max_chars: int) -> str:
    cleaned = _clean_user_profile_text(text)
    if not cleaned:
        return ""
    return _clip_text(cleaned, max_chars)


def _load_user_interest_map(path: str, max_chars: int) -> Dict[int, str]:
    if not path:
        return {}
    if not os.path.exists(path):
        print(f"[WARN] user_interest_file not found, skip: {path}")
        return {}
    df = pd.read_csv(path)
    if "user_id" not in df.columns:
        print(f"[WARN] user_interest_file missing user_id, skip: {path}")
        return {}
    value_cols = [
        c for c in ["interest", "user_interest", "review_interest", "history_interest", "explain", "summary"]
        if c in df.columns
    ]
    if not value_cols and ("review_interest" not in df.columns and "history_interest" not in df.columns):
        print(f"[WARN] user_interest_file has no usable text column, skip: {path}")
        return {}
    out = {}
    for _, row in df.iterrows():
        try:
            uid = int(row["user_id"])
        except Exception:
            continue
        if "user_interest" in df.columns:
            formatted = _format_user_profile_text(row.get("user_interest", ""), max_chars)
            if formatted:
                out[uid] = formatted
                continue
        review_interest = _clean_user_profile_text(row.get("review_interest", ""))
        history_interest = _clean_user_profile_text(row.get("history_interest", ""))
        if review_interest or history_interest:
            merged = "\n".join(
                [
                    f"review_interest: {review_interest}" if review_interest else "",
                    f"history_interest: {history_interest}" if history_interest else "",
                ]
            ).strip()
            out[uid] = _clip_text(merged, max_chars)
            continue
        for col in value_cols:
            formatted = _format_user_profile_text(row.get(col, ""), max_chars)
            if formatted:
                out[uid] = formatted
                break
    return out


def _load_user_interest_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, str] = {}
    for path in paths:
        cur_map = _load_user_interest_map(path, max_chars)
        for uid, text in cur_map.items():
            prev = merged.get(uid, "")
            if not prev:
                merged[uid] = text
                continue
            if ("review_interest:" in prev and "history_interest:" in prev) and (
                "review_interest:" not in text and "history_interest:" not in text
            ):
                continue
            if ("review_interest:" in text or "history_interest:" in text) and (
                "review_interest:" not in prev and "history_interest:" not in prev
            ):
                merged[uid] = text
                continue
            if len(text) > len(prev):
                merged[uid] = text
    return merged


def _load_item_feature_map(path: str, max_chars: int) -> Dict[int, str]:
    if not path:
        return {}
    if not os.path.exists(path):
        print(f"[WARN] item_feature_file not found, skip: {path}")
        return {}
    df = pd.read_csv(path)
    if "item_id" not in df.columns:
        print(f"[WARN] item_feature_file missing item_id, skip: {path}")
        return {}
    value_cols = [c for c in ["feature", "text_feature", "item_feature", "summary", "explain"] if c in df.columns]
    if not value_cols:
        print(f"[WARN] item_feature_file has no usable text column, skip: {path}")
        return {}
    value_col = value_cols[0]
    out = {}
    for _, row in df.iterrows():
        try:
            iid = int(row["item_id"])
        except Exception:
            continue
        text = str(row.get(value_col, "")).strip()
        if text and text.lower() != "nan":
            out[iid] = _clip_text(format_item_feature_summary(text), max_chars)
    return out


def _merge_item_feature_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged = {}
    for path in paths:
        source = os.path.basename(path).split("_feature")[0]
        single_map = _load_item_feature_map(path, max_chars)
        for item_id, text in single_map.items():
            merged.setdefault(item_id, [])
            merged[item_id].append(f"{source}: {format_item_feature_summary(text)}")
    return {item_id: _clip_text("\n".join(parts), max_chars) for item_id, parts in merged.items()}


def _append_rows_to_csv(csv_path: str, rows: List[Dict], header_cols: List[str]):
    if not rows:
        return
    df = pd.DataFrame(rows, columns=header_cols)
    need_header = (not os.path.exists(csv_path)) or (os.path.getsize(csv_path) == 0)
    df.to_csv(csv_path, index=False, mode="a", header=need_header, encoding="utf-8")


def _build_jobs(
    kept_users_sorted: List[int],
    user_hist: Dict[int, List[int]],
    user_recommend_items: Dict[int, List[int]],
    meta_items: Dict[int, Dict],
    kept_item_ids: set,
    user_interest_map: Dict[int, str],
    item_feature_map: Dict[int, str],
    max_history_items: int,
    prompt_template: str,
) -> Iterable[Dict]:
    for user_id in kept_users_sorted:
        items = user_hist.get(user_id, [])
        if not items:
            continue
        user_hist_no_last = items[:-1]
        last_item_id = items[-1] if items else None
        user_hist_no_last_titles = [
            meta_items[x]["title"] for x in user_hist_no_last if (x in meta_items) and (x in kept_item_ids)
        ]
        rec_list = user_recommend_items.get(user_id, [])[:10]
        candidates = [it for it in rec_list if (it in kept_item_ids and it in meta_items)]
        if not candidates:
            continue
        history_titles = user_hist_no_last_titles[-max_history_items:] if max_history_items > 0 else user_hist_no_last_titles
        history_str = str(history_titles)
        for item_id in candidates:
            item_title = meta_items[item_id]["title"]
            user_interest = user_interest_map.get(user_id, "N/A")
            item_feature = item_feature_map.get(item_id, "N/A")
            yield {
                "user_id": user_id,
                "item_id": item_id,
                "have_review": (last_item_id is not None) and (item_id == last_item_id),
                "history": history_str,
                "item_title": item_title,
                "user_interest": user_interest,
                "item_feature": item_feature,
                "prompt": prompt_template.format(
                    item_title=item_title,
                    history=history_str,
                    user_interest=user_interest,
                    item_feature=item_feature,
                ),
            }


def _run_jobs_vllm(jobs: List[Dict], args, out_file: str, cols: List[str]):
    rows_buffer: List[Dict] = []
    pbar = tqdm(total=len(jobs), desc="Pseudo-Gold")
    try:
        for start in range(0, len(jobs), max(1, args.vllm_batch_size)):
            batch_jobs = jobs[start:start + max(1, args.vllm_batch_size)]
            prompts = [job["prompt"] for job in batch_jobs]
            outputs = call_llm_no_image_batch(
                prompts,
                args.api_port,
                args.api_model_name,
                infer_backend=args.text_infer_backend,
            )
            for job, output in zip(batch_jobs, outputs):
                rows_buffer.append(
                    {
                        "user_id": job["user_id"],
                        "item_id": job["item_id"],
                        "have_review": job["have_review"],
                        "pseudo_gold": extract_answer(output).strip(),
                        "history": job["history"],
                        "item_title": job["item_title"],
                        "user_interest": job["user_interest"],
                        "item_feature": job["item_feature"],
                    }
                )
            if len(rows_buffer) >= args.batch_size:
                _append_rows_to_csv(out_file, rows_buffer, cols)
                rows_buffer = []
            pbar.update(len(batch_jobs))
            stats = get_local_vllm_last_stats()
            if stats:
                pbar.set_postfix_str(
                    f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                    f"out={stats.get('output_tok_s', 0.0):.0f} "
                    f"total={stats.get('total_tok_s', 0.0):.0f} "
                    f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                )
    finally:
        pbar.close()
    if rows_buffer:
        _append_rows_to_csv(out_file, rows_buffer, cols)


def generate_pseudo_gold(args):
    os.makedirs(args.output_dir, exist_ok=True)
    meta_item_df = pd.read_csv(args.meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].to_dict("index")
    all_item_ids = set(meta_items.keys())

    user_hist: Dict[int, List[int]] = {}
    with open(args.history_file, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            user_id_str, items_str = line.split()
            user_hist[int(user_id_str)] = [int(x) for x in items_str.split(",") if x]
    all_user_ids = set(user_hist.keys())

    user_recommend_items: Dict[int, List[int]] = {}
    with open(args.recommendation_file, "r", encoding="utf-8") as f:
        for line in f:
            user_id_str, items_str = line.split("\t")
            user_recommend_items[int(user_id_str)] = [int(x) for x in items_str.split(" ") if x]

    interest_paths = list(args.user_interest_files or [])
    if args.user_interest_file:
        interest_paths.append(args.user_interest_file)
    interest_paths = [path for path in interest_paths if path]
    feature_paths = list(args.item_feature_files or [])
    if args.item_feature_file:
        feature_paths.append(args.item_feature_file)
    feature_paths = [path for path in feature_paths if path]

    user_interest_map = _load_user_interest_maps(interest_paths, args.max_user_interest_chars) if interest_paths else {}
    item_feature_map = _merge_item_feature_maps(feature_paths, args.max_item_feature_chars) if feature_paths else {}
    print(
        f"[Extra Input] user_interest_users={len(user_interest_map)}, user_interest_files={len(interest_paths)}, "
        f"item_feature_items={len(item_feature_map)}, item_feature_files={len(feature_paths)}"
    )

    user_activity = {user_id: len(items) for user_id, items in user_hist.items()}
    item_activity = Counter()
    for items in user_hist.values():
        item_activity.update(items)
    print("[Top Filter] users:", end=" ")
    kept_user_ids = top_ids_by_pct(all_user_ids, args.user_top_pct, activity_map=user_activity, strategy=args.subset_strategy)
    print("[Top Filter] items:", end=" ")
    kept_item_ids = top_ids_by_pct(all_item_ids, args.item_top_pct, activity_map=item_activity, strategy=args.subset_strategy)
    kept_users_sorted = sorted(kept_user_ids)

    prompt_template = _get_prompt_template(args.teacher_style)
    jobs = list(
        _build_jobs(
            kept_users_sorted,
            user_hist,
            user_recommend_items,
            meta_items,
            kept_item_ids,
            user_interest_map,
            item_feature_map,
            args.max_history_items,
            prompt_template,
        )
    )
    print(f"[vLLM] model_path={args.vllm_model_path}, batch_size={args.vllm_batch_size}, requests={len(jobs)}")

    out_file = os.path.join(args.output_dir, args.output_file)
    if os.path.exists(out_file):
        os.remove(out_file)
    cols = ["user_id", "item_id", "have_review", "pseudo_gold", "history", "item_title", "user_interest", "item_feature"]
    _run_jobs_vllm(jobs, args, out_file, cols)
    print(f"[Output File] {out_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--item_top_pct", type=float, default=100.0)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--batch_size", type=int, default=200)
    parser.add_argument("--output_dir", type=str, default="outputs")
    parser.add_argument("--output_file", type=str, default="pseudo_gold_joint_gen1.csv")
    parser.add_argument("--teacher_style", type=str, default="joint_balanced", choices=["joint_balanced", "item_anchored"])
    parser.add_argument("--api_port", type=int, default=6013)
    parser.add_argument("--api_model_name", type=str, default="pseudo_gold_teacher")
    parser.add_argument("--text_infer_backend", type=str, default="vllm", choices=["api", "vllm"])
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=256)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=160)
    parser.add_argument("--vllm_batch_size", type=int, default=64)
    parser.add_argument("--user_interest_file", type=str, default="")
    parser.add_argument("--user_interest_files", type=str, nargs="*", default=[])
    parser.add_argument("--item_feature_file", type=str, default="")
    parser.add_argument("--item_feature_files", type=str, nargs="*", default=[])
    parser.add_argument("--max_history_items", type=int, default=30)
    parser.add_argument("--max_user_interest_chars", type=int, default=600)
    parser.add_argument("--max_item_feature_chars", type=int, default=800)
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--recommendation_file", type=str, default="data/amazon_industrial_and_scientific_top10.txt")
    args = parser.parse_args()

    _apply_dataset_paths(args)
    _auto_fill_user_interest_files(args)
    _auto_fill_item_feature_files(args)
    configure_local_vllm(
        enabled=is_local_vllm_enabled(args.text_infer_backend),
        model_path=args.vllm_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        max_new_tokens=args.vllm_max_new_tokens,
    )
    try:
        if is_local_vllm_enabled(args.text_infer_backend):
            warmup_local_vllm()
        generate_pseudo_gold(args)
    finally:
        close_local_vllm()
