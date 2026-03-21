import csv
import glob
import os
from typing import Dict, Iterable, List, Tuple


_KIND_ORDER = [
    "history-only",
    "user-interest",
    "item-feature",
    "user-interest-and-item-feature",
]


def _collect_generation_indices(tmp_root: str) -> List[int]:
    found = set()
    for kind in _KIND_ORDER:
        pattern = os.path.join(tmp_root, kind, "recommend_explain_gen*.csv")
        for path in glob.glob(pattern):
            name = os.path.basename(path)
            if name.endswith("_prompts.csv"):
                continue
            marker = "recommend_explain_gen"
            if marker not in name:
                continue
            suffix = name.split(marker, 1)[1].split(".csv", 1)[0]
            try:
                found.add(int(suffix))
            except ValueError:
                continue
    return sorted(found)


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


def _merge_one_filename(tmp_root: str, output_dir: str, filename: str) -> int:
    merged_rows: List[Dict[str, str]] = []
    fieldnames: List[str] = []
    seen_fields = set()

    for kind in _KIND_ORDER:
        path = os.path.join(tmp_root, kind, filename)
        if not os.path.exists(path):
            continue
        current_fieldnames, current_rows = _read_csv(path)
        for name in current_fieldnames:
            if name in seen_fields:
                continue
            seen_fields.add(name)
            fieldnames.append(name)
        merged_rows.extend(current_rows)

    if not fieldnames:
        return 0

    merged_rows.sort(key=_sort_key)
    out_path = os.path.join(output_dir, filename)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in merged_rows:
            normalized_row = {name: row.get(name, "") for name in fieldnames}
            writer.writerow(normalized_row)
    return len(merged_rows)


def main() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Video_Games")
    user_top_pct = os.environ.get("USER_TOP_PCT", "1")
    tag = os.environ.get("TAG", "top2")
    output_dir = os.environ.get(
        "EXPLAIN_OUTPUT_DIR",
        os.path.join(script_dir, "outputs", dataset, user_top_pct, tag, "ours"),
    )
    tmp_root = os.environ.get("EXPLAIN_TMP_ROOT", os.path.join(output_dir, "tmp"))

    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(tmp_root, exist_ok=True)

    generation_indices = _collect_generation_indices(tmp_root)
    if not generation_indices:
        print(f"[merge] no generation files found under {tmp_root}")
        return

    for gen_idx in generation_indices:
        csv_name = f"recommend_explain_gen{gen_idx}.csv"
        prompt_name = f"recommend_explain_gen{gen_idx}_prompts.csv"
        row_count = _merge_one_filename(tmp_root, output_dir, csv_name)
        prompt_count = _merge_one_filename(tmp_root, output_dir, prompt_name)
        print(
            f"[merge] gen={gen_idx} rows={row_count} prompts={prompt_count} "
            f"output_csv={os.path.join(output_dir, csv_name)}"
        )


if __name__ == "__main__":
    main()
