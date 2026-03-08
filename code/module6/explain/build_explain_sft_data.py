import argparse
import json
import math
import os
from collections import Counter
from typing import Dict, List

import pandas as pd

from summary_utils import format_item_feature_summary, format_user_preference_summary


DEFAULT_DATASET = "Video_Games"


def _dataset_slug(dataset: str) -> str:
    return str(dataset or "").strip().lower()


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
            return f"{root}{dataset}/{tail}"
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


def _apply_dataset_paths(args):
    for key in ["review_file", "meta_item_file", "history_file", "output_dir"]:
        setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))
    args.user_cot_file = _resolve_external_output_path(args.user_cot_file, args.dataset)
    args.item_feature_files = [
        _resolve_external_output_path(path, args.dataset)
        for path in (args.item_feature_files or [])
    ]


def _clip_text(text: str, max_chars: int) -> str:
    text = str(text or "").strip()
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + " ..."


def _read_user_history(path: str) -> Dict[int, List[int]]:
    user_hist = {}
    with open(path, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            user_id = int(parts[0])
            items_str = parts[1]
            item_ids = [int(item_id) for item_id in items_str.split(",") if item_id]
            user_hist[user_id] = item_ids
    return user_hist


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


def _select_ids(all_ids, keep_n, activity_map, strategy):
    sorted_ids = sorted(all_ids)
    if keep_n >= len(sorted_ids):
        return set(sorted_ids)
    if strategy == "range":
        return set(sorted_ids[:keep_n])
    if strategy == "spread":
        return set(_spread_select(sorted_ids, keep_n))
    coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
    kept = set(_spread_select(sorted_ids, coverage_n))
    ranked_remaining = sorted(
        (cur_id for cur_id in sorted_ids if cur_id not in kept),
        key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id)
    )
    for cur_id in ranked_remaining[:keep_n - len(kept)]:
        kept.add(cur_id)
    return kept


def _compute_top_ids(user_hist, item_ids, user_top_pct: float, item_top_pct: float, strategy: str):
    user_ids = sorted(user_hist.keys())
    item_ids = sorted(item_ids)
    keep_users = len(user_ids) if user_top_pct >= 100 else math.ceil(len(user_ids) * max(0.0, user_top_pct) / 100.0)
    keep_items = len(item_ids) if item_top_pct >= 100 else math.ceil(len(item_ids) * max(0.0, item_top_pct) / 100.0)
    user_activity = {user_id: len(items) for user_id, items in user_hist.items()}
    item_activity = Counter()
    for items in user_hist.values():
        item_activity.update(items)
    return (
        _select_ids(user_ids, keep_users, user_activity, strategy),
        _select_ids(item_ids, keep_items, item_activity, strategy),
    )


def _load_user_cot_map(path: str, max_chars: int) -> Dict[int, str]:
    if (not path) or (not os.path.exists(path)):
        return {}
    df = pd.read_csv(path)
    if "user_id" not in df.columns:
        return {}
    value_cols = [c for c in ["answer", "cot", "user_cot", "review", "explain"] if c in df.columns]
    out: Dict[int, str] = {}
    for _, row in df.iterrows():
        try:
            user_id = int(row["user_id"])
        except Exception:
            continue
        for col in value_cols:
            val = str(row.get(col, "")).strip()
            if val and val.lower() != "nan":
                out[user_id] = _clip_text(format_user_preference_summary(val), max_chars)
                break
    return out


def _load_single_item_feature_map(path: str, max_chars: int) -> Dict[int, str]:
    if (not path) or (not os.path.exists(path)):
        return {}
    df = pd.read_csv(path)
    if "item_id" not in df.columns:
        return {}
    value_cols = [c for c in ["feature", "text_feature", "item_feature", "summary", "explain"] if c in df.columns]
    out: Dict[int, str] = {}
    for _, row in df.iterrows():
        try:
            item_id = int(row["item_id"])
        except Exception:
            continue
        for col in value_cols:
            val = str(row.get(col, "")).strip()
            if val and val.lower() != "nan":
                out[item_id] = _clip_text(format_item_feature_summary(val), max_chars)
                break
    return out


def _feature_source_name(path: str) -> str:
    name = os.path.splitext(os.path.basename(str(path or "")))[0].lower()
    if "review" in name:
        return "review"
    if "image" in name:
        return "image"
    if "text_attribute" in name or "text_feature" in name or "attribute" in name:
        return "text_attribute"
    return name or "feature"


def _merge_item_feature_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, List[str]] = {}
    for path in paths:
        source = _feature_source_name(path)
        single = _load_single_item_feature_map(path, max_chars)
        for item_id, text in single.items():
            merged.setdefault(item_id, [])
            merged[item_id].append(f"{source}: {text}")
    return {item_id: "\n".join(parts) for item_id, parts in merged.items() if parts}


def _build_history_titles(user_hist: Dict[int, List[int]], user_id: int, item_id: int, meta_items: Dict[int, Dict], kept_items: set, max_history_items: int) -> str:
    inters = user_hist.get(user_id, [])
    try:
        cut_pos = inters.index(item_id)
    except ValueError:
        cut_pos = len(inters)
    hist_items = [
        meta_items[cur_item_id]["title"]
        for cur_item_id in inters[:cut_pos]
        if (cur_item_id in meta_items) and (cur_item_id in kept_items)
    ]
    if max_history_items > 0:
        hist_items = hist_items[-max_history_items:]
    return str(hist_items)


def _append_example(container: List[Dict], instruction: str, system: str, input_text: str, output_text: str):
    container.append({
        "instruction": instruction,
        "input": input_text,
        "output": output_text,
        "system": system,
    })


def build_datasets(args):
    review_df = pd.read_csv(args.review_file)
    meta_item_df = pd.read_csv(args.meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].fillna("").to_dict("index")
    user_hist = _read_user_history(args.history_file)

    kept_users, kept_items = _compute_top_ids(
        user_hist,
        meta_items.keys(),
        args.user_top_pct,
        args.item_top_pct,
        args.subset_strategy,
    )

    user_cot_map = _load_user_cot_map(args.user_cot_file, args.max_user_cot_chars)
    item_feature_map = _merge_item_feature_maps(args.item_feature_files, args.max_item_feature_chars)

    user_cot_examples = []
    item_feature_examples = []
    joint_examples = []

    for _, row in review_df.iterrows():
        try:
            user_id = int(row["user_id"])
            item_id = int(row["item_id"])
        except Exception:
            continue
        if user_id not in kept_users or item_id not in kept_items:
            continue
        if item_id not in meta_items:
            continue
        review_text = str(row.get("reviewText", "")).strip()
        if (not review_text) or (review_text.lower() == "nan"):
            continue

        item_title = meta_items[item_id]["title"]
        history_str = _build_history_titles(
            user_hist, user_id, item_id, meta_items, kept_items, args.max_history_items
        )
        target = f"answer: {review_text}"

        user_cot = user_cot_map.get(user_id, "")
        item_feature = item_feature_map.get(item_id, "")

        if user_cot:
            input_text = (
                f"Recommended item: {item_title}\n"
                f"User's historical interaction records: {history_str}\n"
                f"Structured user preference summary:\n{user_cot}"
            )
            _append_example(
                user_cot_examples,
                "Write a concise recommendation explanation grounded in the user's preference summary.",
                "Use the user preference summary as the main evidence. Return one short explanation sentence in English.",
                input_text,
                target,
            )

        if item_feature:
            input_text = (
                f"Recommended item: {item_title}\n"
                f"User's historical interaction records: {history_str}\n"
                f"Recommended item feature summary:\n{item_feature}"
            )
            _append_example(
                item_feature_examples,
                "Write a concise recommendation explanation grounded in the item's key features.",
                "Use the item feature summary as the main evidence. Return one short explanation sentence in English.",
                input_text,
                target,
            )

        if user_cot and item_feature:
            input_text = (
                f"Recommended item: {item_title}\n"
                f"User's historical interaction records: {history_str}\n"
                f"Structured user preference summary:\n{user_cot}\n"
                f"Recommended item feature summary:\n{item_feature}"
            )
            _append_example(
                joint_examples,
                "Write a concise recommendation explanation by combining user preference cues and item feature cues.",
                "Use both the user preference summary and the item feature summary. The explanation must link the user's preference to the item's matching traits in one short English sentence.",
                input_text,
                target,
            )

    os.makedirs(args.output_dir, exist_ok=True)
    slug = _dataset_slug(args.dataset)
    paths = {
        "user_cot": os.path.join(args.output_dir, f"explain_user_cot_{slug}.json"),
        "item_feature": os.path.join(args.output_dir, f"explain_item_feature_{slug}.json"),
        "joint": os.path.join(args.output_dir, f"explain_user_cot_and_item_feature_{slug}.json"),
    }
    with open(paths["user_cot"], "w", encoding="utf-8") as f:
        json.dump(user_cot_examples, f, ensure_ascii=False, indent=2)
    with open(paths["item_feature"], "w", encoding="utf-8") as f:
        json.dump(item_feature_examples, f, ensure_ascii=False, indent=2)
    with open(paths["joint"], "w", encoding="utf-8") as f:
        json.dump(joint_examples, f, ensure_ascii=False, indent=2)

    print(f"[Saved] user_cot={len(user_cot_examples)} -> {paths['user_cot']}")
    print(f"[Saved] item_feature={len(item_feature_examples)} -> {paths['item_feature']}")
    print(f"[Saved] joint={len(joint_examples)} -> {paths['joint']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--item_top_pct", type=float, default=100.0)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--review_file", type=str, default="data/review.csv")
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--user_cot_file", type=str, required=True)
    parser.add_argument("--item_feature_files", nargs="*", default=[])
    parser.add_argument(
        "--output_dir",
        type=str,
        default="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/data",
    )
    parser.add_argument("--max_history_items", type=int, default=30)
    parser.add_argument("--max_user_cot_chars", type=int, default=600)
    parser.add_argument("--max_item_feature_chars", type=int, default=600)
    args = parser.parse_args()
    _apply_dataset_paths(args)
    build_datasets(args)
