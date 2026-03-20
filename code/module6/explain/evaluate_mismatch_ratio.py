import argparse
import csv
import os
import re
from typing import Dict, Iterable, List, Sequence, Tuple


EXPLANATION_COLUMNS = ("explain", "answer", "output", "generated_explanation", "prediction")
SUMMARY_FIELDNAMES = [
    "name",
    "count_total",
    "count_mismatch",
    "count_match",
    "mismatch_rate",
    "match_rate",
    "avg_explain_chars",
    "avg_explain_words",
]

MISMATCH_PATTERNS: Sequence[Tuple[str, re.Pattern[str]]] = (
    ("not_a_strong_fit", re.compile(r"\bnot a strong (fit|match)\b")),
    ("does_not_align", re.compile(r"\bdoes not (?:directly )?align(?: well)?\b")),
    ("weak_support", re.compile(r"\bweak (fit|match|support)\b")),
    ("limited_support", re.compile(r"\blimited support\b")),
    ("partial_support", re.compile(r"\bpartial support\b")),
    ("user_support_limited", re.compile(r"\bsupport is limited\b")),
    ("not_a_good_fit", re.compile(r"\bnot a good fit\b")),
    ("loosely_related", re.compile(r"\bloosely related\b")),
    ("evidence_weak", re.compile(r"\bevidence (?:is|seems|remains) (?:weak|limited)\b")),
)


def _resolve_explain_text(row: Dict[str, str]) -> str:
    for key in EXPLANATION_COLUMNS:
        value = str(row.get(key, "") or "").strip()
        if value:
            return value
    return ""


def _classify_mismatch(text: str) -> Tuple[int, str]:
    normalized = str(text or "").strip().lower()
    for label, pattern in MISMATCH_PATTERNS:
        if pattern.search(normalized):
            return 1, label
    return 0, ""


def _word_count(text: str) -> int:
    return len([token for token in re.split(r"\s+", str(text or "").strip()) if token])


def _detail_path(save_dir: str, explain_file: str) -> str:
    base = os.path.splitext(os.path.basename(explain_file))[0]
    return os.path.join(save_dir, f"mismatch_detail_{base}.csv")


def evaluate_one_file(explain_file: str, save_dir: str, max_samples: int = 0) -> Tuple[str, Dict[str, float]]:
    os.makedirs(save_dir, exist_ok=True)
    detail_path = _detail_path(save_dir, explain_file)

    detail_rows: List[Dict[str, object]] = []
    count_total = 0
    count_mismatch = 0
    sum_chars = 0
    sum_words = 0

    with open(explain_file, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            if max_samples and idx >= max_samples:
                break
            explain_text = _resolve_explain_text(row)
            mismatch_flag, pattern_name = _classify_mismatch(explain_text)
            explain_char_len = len(explain_text)
            explain_word_len = _word_count(explain_text)
            count_total += 1
            count_mismatch += mismatch_flag
            sum_chars += explain_char_len
            sum_words += explain_word_len
            detail_rows.append(
                {
                    "user_id": row.get("user_id", ""),
                    "item_id": row.get("item_id", ""),
                    "item_title": row.get("item_title", ""),
                    "matched_pattern": pattern_name,
                    "mismatch_flag": mismatch_flag,
                    "match_flag": 1 - mismatch_flag,
                    "explain_char_len": explain_char_len,
                    "explain_word_len": explain_word_len,
                    "explain": explain_text,
                }
            )

    with open(detail_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "user_id",
                "item_id",
                "item_title",
                "matched_pattern",
                "mismatch_flag",
                "match_flag",
                "explain_char_len",
                "explain_word_len",
                "explain",
            ],
        )
        writer.writeheader()
        writer.writerows(detail_rows)

    count_match = count_total - count_mismatch
    mismatch_rate = (count_mismatch / count_total) if count_total else 0.0
    match_rate = (count_match / count_total) if count_total else 0.0
    avg_explain_chars = (sum_chars / count_total) if count_total else 0.0
    avg_explain_words = (sum_words / count_total) if count_total else 0.0
    summary = {
        "count_total": float(count_total),
        "count_mismatch": float(count_mismatch),
        "count_match": float(count_match),
        "mismatch_rate": float(mismatch_rate),
        "match_rate": float(match_rate),
        "avg_explain_chars": float(avg_explain_chars),
        "avg_explain_words": float(avg_explain_words),
    }
    return detail_path, summary


def write_summary_csv(path: str, rows: Iterable[Dict[str, float]]) -> None:
    parent_dir = os.path.dirname(path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in SUMMARY_FIELDNAMES})


def _print_summary(summary: Dict[str, float], explain_file: str, detail_path: str) -> None:
    print(
        "[mismatch] file=%s total=%d mismatch=%d mismatch_rate=%.4f match_rate=%.4f detail=%s"
        % (
            explain_file,
            int(summary["count_total"]),
            int(summary["count_mismatch"]),
            summary["mismatch_rate"],
            summary["match_rate"],
            detail_path,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate mismatch explanation ratio for one or more explain CSV files.")
    parser.add_argument("--explain_files", nargs="+", required=True)
    parser.add_argument("--save_dir", required=True)
    parser.add_argument("--summary_csv", default="")
    parser.add_argument("--max_samples", type=int, default=0)
    args = parser.parse_args()

    rows = []
    for explain_file in args.explain_files:
        detail_path, summary = evaluate_one_file(
            explain_file=explain_file,
            save_dir=args.save_dir,
            max_samples=args.max_samples,
        )
        row = {"name": os.path.splitext(os.path.basename(explain_file))[0]}
        row.update(summary)
        rows.append(row)
        _print_summary(summary, explain_file, detail_path)

    summary_csv = args.summary_csv or os.path.join(args.save_dir, "summary_metrics_mismatch.csv")
    write_summary_csv(summary_csv, rows)
    print(f"[mismatch] summary saved to {summary_csv}")


if __name__ == "__main__":
    main()
