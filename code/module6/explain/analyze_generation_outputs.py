import csv
import glob
import os
from typing import Dict, Iterable


_CANONICAL_ORDER = ["history_only", "user_interest", "item_feature", "joint"]
_MODE_ALIASES = {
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
_PREFIX_TO_KIND = {
    "history-only": "history_only",
    "user-interest": "user_interest",
    "item-feature": "item_feature",
    "user-interest-and-item-feature": "joint",
}


def _normalize_kind(value: str) -> str:
    key = str(value or "").strip().lower()
    return _MODE_ALIASES.get(key, key)


def _pct(part: int, total: int) -> str:
    if total <= 0:
        return "0.00%"
    return f"{part / total:.2%}"


def _format_user_top_pct(value: str) -> str:
    text = str(value or "").strip()
    if text.isdigit():
        return f"{text}.0"
    return text


def _count_csv_rows(path: str) -> int:
    if not os.path.exists(path):
        return 0
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        try:
            next(reader)
        except StopIteration:
            return 0
        return sum(1 for _ in reader)


def _iter_gold_modes(prompt_csv_path: str) -> Iterable[str]:
    if not os.path.exists(prompt_csv_path):
        return []
    modes = []
    with open(prompt_csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            mode = _normalize_kind(row.get("prompt_mode", ""))
            if mode in _CANONICAL_ORDER:
                modes.append(mode)
    return modes


def _analyze_gold(dataset: str, tag: str, output_dir: str) -> None:
    prompt_csv = os.path.join(output_dir, "pseudo_gold_joint_gen_prompts.csv")
    counts = {name: 0 for name in _CANONICAL_ORDER}
    for mode in _iter_gold_modes(prompt_csv):
        counts[mode] += 1
    total = sum(counts.values())

    analysis_dir = os.path.join(output_dir, "analysis")
    os.makedirs(analysis_dir, exist_ok=True)
    readme_path = os.path.join(analysis_dir, "README.md")

    lines = [
        "# Pseudo-Gold Analysis",
        "",
        f"- dataset: `{dataset}`",
        f"- tag: `{tag}`",
        f"- output_dir: `{output_dir}`",
        "",
        "## Count Summary",
        "",
        "| type | samples | ratio | source |",
        "| --- | ---: | ---: | --- |",
    ]
    for name in _CANONICAL_ORDER:
        lines.append(
            f"| {name} | {counts[name]} | {_pct(counts[name], total)} | `pseudo_gold_joint_gen_prompts.csv` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- Counts are derived from the pseudo-gold prompt file and reflect which prompt mode each sample actually used.",
            f"- Total pseudo-gold samples counted: {total}.",
            "",
            "## Relation To SFT Analysis",
            "",
            "- This table reports the exclusive prompt-mode distribution used during pseudo-gold generation.",
            "- Each sample is assigned to exactly one mode: `history_only`, `user_interest`, `item_feature`, or `joint`.",
            "- Therefore, these counts are not expected to match the SFT table row by row.",
            "- The SFT analysis reports inclusive training-set sizes for each target kind, so one sample may contribute to multiple SFT subsets.",
            "- Small count gaps may additionally come from downstream SFT-side filtering after pseudo-gold generation.",
        ]
    )
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[generation-analysis][gold] total={total} saved={readme_path}")


def _collect_explain_files(output_dir: str) -> Dict[str, str]:
    files = {}
    flat_files = glob.glob(os.path.join(output_dir, "*_recommend_explain_gen1.csv"))
    if flat_files:
        for path in flat_files:
            basename = os.path.basename(path)
            prefix = basename.split("_recommend_explain_gen", 1)[0]
            kind = _PREFIX_TO_KIND.get(prefix)
            if kind:
                files[kind] = path
    else:
        tmp_root = os.path.join(output_dir, "tmp")
        for dirname, kind in _PREFIX_TO_KIND.items():
            candidate = os.path.join(tmp_root, dirname, "recommend_explain_gen1.csv")
            if os.path.exists(candidate):
                files[kind] = candidate
        for dirname, kind in _PREFIX_TO_KIND.items():
            candidate = os.path.join(output_dir, dirname, "recommend_explain_gen1.csv")
            if os.path.exists(candidate):
                files[kind] = candidate
    return files


def _analyze_explain(dataset: str, tag: str, output_dir: str) -> None:
    file_map = _collect_explain_files(output_dir)
    counts = {name: _count_csv_rows(file_map.get(name, "")) for name in _CANONICAL_ORDER}
    total = sum(counts.values())

    analysis_dir = os.path.join(output_dir, "analysis")
    os.makedirs(analysis_dir, exist_ok=True)
    readme_path = os.path.join(analysis_dir, "README.md")

    lines = [
        "# Explain Output Analysis",
        "",
        f"- dataset: `{dataset}`",
        f"- tag: `{tag}`",
        f"- output_dir: `{output_dir}`",
        "",
        "## Count Summary",
        "",
        "| type | samples | ratio | file |",
        "| --- | ---: | ---: | --- |",
    ]
    for name in _CANONICAL_ORDER:
        file_path = file_map.get(name, "")
        rel = os.path.relpath(file_path, start=output_dir) if file_path else ""
        lines.append(
            f"| {name} | {counts[name]} | {_pct(counts[name], total)} | `{rel}` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- Counts are derived from the generated explain CSV files (gen1) for each evidence configuration.",
            f"- Total generated explanations counted: {total}.",
            "",
            "## Relation To SFT Analysis",
            "",
            "- This table reports generated explanation counts per evidence configuration.",
            "- These counts may differ from SFT training-set sizes because SFT counts are measured before explanation generation.",
            "- In addition, explain-side routing or stage-specific filtering can further change the final counts.",
        ]
    )
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[generation-analysis][explain] total={total} saved={readme_path}")


def main() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Video_Games")
    user_top_pct = _format_user_top_pct(os.environ.get("USER_TOP_PCT", "1"))
    recommended_item_topk = os.environ.get("RECOMMENDED_ITEM_TOPK", "2")
    tag = os.environ.get("TAG", f"top{recommended_item_topk}")
    mode = os.environ.get("ANALYZE_MODE", "gold").strip().lower()

    if mode == "gold":
        output_dir = os.environ.get(
            "GOLD_OUTPUT_DIR",
            os.path.join(script_dir, "outputs", dataset, user_top_pct, "pseudo-gold", tag),
        )
        _analyze_gold(dataset, tag, os.path.normpath(output_dir))
        return

    if mode == "explain":
        output_dir = os.environ.get(
            "EXPLAIN_OUTPUT_DIR",
            os.path.join(script_dir, "outputs", dataset, user_top_pct, tag, "ours"),
        )
        _analyze_explain(dataset, tag, os.path.normpath(output_dir))
        return

    raise ValueError(f"Unsupported ANALYZE_MODE: {mode}")


if __name__ == "__main__":
    main()
