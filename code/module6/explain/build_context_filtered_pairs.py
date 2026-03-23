import argparse
import csv
import os
from typing import Dict, List, Optional, Set, Tuple


def _normalize_filter_mode(value: str) -> str:
    text = str(value or "").strip().lower()
    aliases = {
        "": "all",
        "all": "all",
        "none": "all",
        "both": "has_full_context",
        "full": "has_full_context",
        "full_context": "has_full_context",
        "has_full_context": "has_full_context",
        "all_used": "has_full_context",
        "has_user_interest": "has_user_interest",
        "user_interest": "has_user_interest",
        "has_item_feature": "has_item_feature",
        "item_feature": "has_item_feature",
    }
    normalized = aliases.get(text, "")
    if not normalized:
        raise ValueError(
            f"unsupported filter_mode={value!r}; "
            "supported: all, has_user_interest, has_item_feature, has_full_context"
        )
    return normalized


def _truthy_flag(row: Dict[str, str], key: str) -> bool:
    value = str(row.get(key, "") or "").strip().lower()
    return value in {"1", "true", "yes", "y"}


def _has_usable_text(value: str) -> bool:
    text = str(value or "").strip()
    return bool(text) and text.upper() != "N/A"


def _read_base_pairs(path: str) -> Optional[Set[Tuple[int, int]]]:
    if not path:
        return None
    pairs: Set[Tuple[int, int]] = set()
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                pairs.add((int(row["user_id"]), int(row["item_id"])))
            except Exception:
                continue
    return pairs


def _match_filter(row: Dict[str, str], filter_mode: str) -> bool:
    if filter_mode == "all":
        return True
    if filter_mode not in row:
        has_user_interest = _has_usable_text(row.get("selected_user_interest", ""))
        has_item_feature = _has_usable_text(row.get("item_feature", ""))
        derived_flags = {
            "has_user_interest": has_user_interest,
            "has_item_feature": has_item_feature,
            "has_full_context": has_user_interest and has_item_feature,
        }
        return derived_flags[filter_mode]
    return _truthy_flag(row, filter_mode)


def _write_pairs(path: str, rows: List[Dict[str, int]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "item_id"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold_prompt_file", type=str, required=True)
    parser.add_argument("--output_pairs_file", type=str, required=True)
    parser.add_argument("--filter_mode", type=str, default="has_full_context")
    parser.add_argument("--base_pairs_file", type=str, default="")
    args = parser.parse_args()

    filter_mode = _normalize_filter_mode(args.filter_mode)
    base_pairs = _read_base_pairs(args.base_pairs_file)
    selected_rows: List[Dict[str, int]] = []
    seen: Set[Tuple[int, int]] = set()

    with open(args.gold_prompt_file, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not _match_filter(row, filter_mode):
                continue
            try:
                pair = (int(row["user_id"]), int(row["item_id"]))
            except Exception:
                continue
            if base_pairs is not None and pair not in base_pairs:
                continue
            if pair in seen:
                continue
            seen.add(pair)
            selected_rows.append({"user_id": pair[0], "item_id": pair[1]})

    _write_pairs(args.output_pairs_file, selected_rows)
    print(
        f"[context-filter] mode={filter_mode} rows={len(selected_rows)} "
        f"output={args.output_pairs_file}"
    )


if __name__ == "__main__":
    main()
