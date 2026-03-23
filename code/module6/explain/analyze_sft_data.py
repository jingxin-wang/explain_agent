import json
import os
from typing import Dict, List


def _dataset_slug(dataset: str) -> str:
    return str(dataset or "").strip().lower()


def _format_user_top_pct(value: str) -> str:
    text = str(value or "").strip()
    if text.isdigit():
        return f"{text}.0"
    return text


def _load_json_rows(path: str) -> List[Dict]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def _read_count(path: str) -> int:
    return len(_load_json_rows(path))


def _pct(part: int, total: int) -> str:
    if total <= 0:
        return "0.00%"
    return f"{part / total:.2%}"


def _build_relationship_lines(counts: Dict[str, int]) -> List[str]:
    history_only = counts.get("history_only", 0)
    user_interest = counts.get("user_interest", 0)
    item_feature = counts.get("item_feature", 0)
    joint = counts.get("joint", 0)

    lines = [
        "",
        "## Relationship Notes",
        "",
    ]

    if item_feature == history_only:
        lines.append(
            f"- `item_feature` equals `history_only` ({item_feature}). This means every candidate sample has usable item-feature evidence, so the item side does not further filter the sample set."
        )
    else:
        missing_item_feature = history_only - item_feature
        lines.append(
            f"- `item_feature` is smaller than `history_only` by {missing_item_feature}. These samples are dropped from the item-feature track because usable item-feature evidence is missing."
        )

    if user_interest == history_only:
        lines.append(
            f"- `user_interest` equals `history_only` ({user_interest}). This means every candidate sample has usable user-interest evidence."
        )
    else:
        missing_user_interest = history_only - user_interest
        lines.append(
            f"- `user_interest` is smaller than `history_only` by {missing_user_interest}. These samples do not have usable user-interest evidence after preprocessing and selection."
        )

    if joint == user_interest == item_feature:
        lines.append(
            f"- `joint`, `user_interest`, and `item_feature` are all equal ({joint}). Both evidence sources fully cover the same candidate set."
        )
    elif joint == user_interest:
        lines.append(
            f"- `joint` equals `user_interest` ({joint}). In this run, item-feature coverage is not the bottleneck: once usable user-interest exists, usable item-feature is also available."
        )
    elif joint == item_feature:
        lines.append(
            f"- `joint` equals `item_feature` ({joint}). In this run, user-interest coverage is not the bottleneck: once usable item-feature exists, usable user-interest is also available."
        )
    else:
        user_interest_gap = user_interest - joint
        item_feature_gap = item_feature - joint
        lines.append(
            f"- `joint` is smaller than both single-source tracks. Relative to `user_interest`, it drops {user_interest_gap} samples; relative to `item_feature`, it drops {item_feature_gap} samples."
        )

    return lines


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Movies_and_TV")
    user_top_pct = _format_user_top_pct(os.environ.get("USER_TOP_PCT", "1"))
    recommended_item_topk = os.environ.get("RECOMMENDED_ITEM_TOPK", "2")
    output_root = os.environ.get(
        "SFT_OUTPUT_DIR",
        os.path.join(script_dir, "..", "LLaMA-Factory", "data", dataset),
    )

    exp_tag = f"top{recommended_item_topk}"
    output_dir = os.path.normpath(output_root)
    if exp_tag not in output_dir.replace("\\", "/").split("/"):
        output_dir = os.path.join(output_dir, exp_tag)

    file_map = {
        "history_only": os.path.join(output_dir, "history-only.json"),
        "user_interest": os.path.join(output_dir, "user-interest.json"),
        "item_feature": os.path.join(output_dir, "item-feature.json"),
        "joint": os.path.join(output_dir, "user-interest-and-item-feature.json"),
    }

    counts = {name: _read_count(path) for name, path in file_map.items()}
    total = counts["history_only"]
    analysis_dir = os.path.join(output_dir, "analysis")
    os.makedirs(analysis_dir, exist_ok=True)

    lines = [
        "# SFT Data Analysis",
        "",
        f"- dataset: `{dataset}`",
        f"- tag: `{exp_tag}`",
        f"- output_dir: `{output_dir}`",
        "",
        "## Count Summary",
        "",
        "| type | samples | ratio vs history_only | file |",
        "| --- | ---: | ---: | --- |",
    ]

    for name in ["history_only", "user_interest", "item_feature", "joint"]:
        lines.append(
            f"| {name} | {counts[name]} | {_pct(counts[name], total)} | `{os.path.relpath(file_map[name], start=output_dir)}` |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"- `history_only`: {counts['history_only']} samples. This is the full candidate set with no user-interest/item-feature filtering.",
            f"- `user_interest`: {counts['user_interest']} samples. These keep only cases with usable user-interest evidence.",
            f"- `item_feature`: {counts['item_feature']} samples. These keep only cases with usable item-feature evidence.",
            f"- `joint`: {counts['joint']} samples. These keep only cases where both user-interest and item-feature evidence are available.",
            "",
            "## Relation To Pseudo-Gold Analysis",
            "",
            "- This table reports inclusive training-set sizes for each target kind.",
            "- The four target kinds are not mutually exclusive.",
            "- A sample with both usable `user_interest` and `item_feature` may appear in multiple SFT subsets at the same time.",
            "- Therefore, these counts are not expected to match the pseudo-gold prompt-mode distribution row by row.",
            "- Small count gaps may also appear if some samples are filtered out during downstream SFT construction.",
        ]
    )
    lines.extend(_build_relationship_lines(counts))

    readme_path = os.path.join(analysis_dir, "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[sft-analysis] history_only={counts['history_only']}")
    print(f"[sft-analysis] user_interest={counts['user_interest']}")
    print(f"[sft-analysis] item_feature={counts['item_feature']}")
    print(f"[sft-analysis] joint={counts['joint']}")
    print(f"[sft-analysis] analysis saved to {readme_path}")


if __name__ == "__main__":
    main()
