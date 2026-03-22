import ast
import csv
import glob
import os
import statistics
import sys
from collections import defaultdict


def bucketize_count(n):
    if n <= 5:
        return "<=5"
    if n <= 10:
        return "6-10"
    if n <= 20:
        return "11-20"
    if n <= 50:
        return "21-50"
    if n <= 100:
        return "51-100"
    return ">100"


def bucketize_len(x):
    if x < 20:
        return "<20"
    if x < 40:
        return "20-39"
    if x < 80:
        return "40-79"
    if x < 160:
        return "80-159"
    return ">=160"


def bucketize_image_count(n):
    if n == 0:
        return "0"
    if n == 1:
        return "1"
    if n <= 3:
        return "2-3"
    if n <= 10:
        return "4-10"
    return ">10"


def summarize(rows, analysis_dir, key_fn, ordered_buckets, output_name):
    groups = defaultdict(list)
    summary_rows = []
    for row in rows:
        groups[key_fn(row)].append(row)
    with open(os.path.join(analysis_dir, output_name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "bucket",
                "items",
                "base_empty_items",
                "vision_empty_items",
                "image_feature_empty_items",
                "both_empty_items",
                "base_empty_rate",
                "vision_empty_rate",
                "image_feature_empty_rate",
                "both_empty_rate",
            ]
        )
        for bucket in ordered_buckets:
            items = groups.get(bucket, [])
            if not items:
                continue
            total = len(items)
            base_empty = sum(r["base_empty"] for r in items)
            vision_empty = sum(r["vision_empty"] for r in items)
            image_feature_empty = sum(r["image_feature_empty"] for r in items)
            both_empty = sum(r["both_empty"] for r in items)
            w.writerow(
                [
                    bucket,
                    total,
                    base_empty,
                    vision_empty,
                    image_feature_empty,
                    both_empty,
                    f"{base_empty / total:.4%}",
                    f"{vision_empty / total:.4%}",
                    f"{image_feature_empty / total:.4%}",
                    f"{both_empty / total:.4%}",
                ]
            )
            summary_rows.append(
                {
                    "bucket": bucket,
                    "items": total,
                    "base_empty_rate": base_empty / total,
                    "vision_empty_rate": vision_empty / total,
                    "image_feature_empty_rate": image_feature_empty / total,
                    "both_empty_rate": both_empty / total,
                }
            )
    return summary_rows


def write_review_rate_png(rows, title, output_path):
    mpl_config_dir = os.path.join(os.path.dirname(output_path), ".mplconfig")
    os.makedirs(mpl_config_dir, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", mpl_config_dir)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    labels = [row["bucket"] for row in rows]
    x = np.arange(len(labels))
    width = 0.24

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
    ax.bar(x - width, [row["base_empty_rate"] for row in rows], width, label="base empty", color="#d97706")
    ax.bar(x, [row["vision_empty_rate"] for row in rows], width, label="vision empty", color="#2563eb")
    ax.bar(x + width, [row["both_empty_rate"] for row in rows], width, label="both empty", color="#dc2626")

    ax.set_title(title)
    ax.set_xticks(x)
    tick_labels = [f"{label}\n(n={row['items']})" for label, row in zip(labels, rows)]
    ax.set_xticklabels(tick_labels)
    ax.set_ylim(0, 1.0)
    yticks = [i / 5 for i in range(6)]
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{v:.0%}" for v in yticks])
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def md_table(summary_rows):
    lines = [
        "| bucket | items | base empty rate | vision empty rate | both empty rate |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in summary_rows:
        lines.append(
            f"| {row['bucket']} | {row['items']} | {row['base_empty_rate']:.2%} | {row['vision_empty_rate']:.2%} | {row['both_empty_rate']:.2%} |"
        )
    return "\n".join(lines)


def _candidate_pct_tags(user_top_pct):
    pct_candidates = [str(user_top_pct)]
    try:
        pct_candidates.append(str(float(user_top_pct)))
    except Exception:
        pass
    return list(dict.fromkeys(pct_candidates))


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Video_Games")
    user_top_pct = os.environ.get("USER_TOP_PCT", "1")
    recommended_item_topk = os.environ.get("RECOMMENDED_ITEM_TOPK", "2")
    rec_model = os.environ.get("REC_MODEL", "sasrec")
    review_path = os.path.join(script_dir, "data", dataset, "review.csv")

    pct_tags = _candidate_pct_tags(user_top_pct)
    topk_tag = f"top{recommended_item_topk}"
    base_paths = []
    output_pct_tag = pct_tags[0]
    output_topk_tag = topk_tag
    path_candidates = [
        os.path.join(script_dir, "output", dataset, pct_tag, topk_tag, rec_model, "tmp", "review_base_mid_*.csv")
        for pct_tag in pct_tags
    ]
    path_candidates.extend(
        os.path.join(script_dir, "output", dataset, pct_tag, topk_tag, "tmp", "review_base_mid_*.csv")
        for pct_tag in pct_tags
    )
    path_candidates.extend(
        os.path.join(script_dir, "output", dataset, pct_tag, "tmp", "review_base_mid_*.csv")
        for pct_tag in pct_tags
    )
    path_candidates.append(os.path.join(script_dir, "output", dataset, "tmp", "review_base_mid_*.csv"))
    path_candidates.append(os.path.join(script_dir, "output", dataset, "review_base_mid_*.csv"))

    for cur_glob in path_candidates:
        cur_paths = sorted(glob.glob(cur_glob))
        if cur_paths:
            base_paths = cur_paths
            parts = cur_glob.split(os.sep)
            if parts[-2] == "tmp":
                if len(parts) >= 6 and parts[-3] == rec_model:
                    output_pct_tag = parts[-5]
                    output_topk_tag = parts[-4] if parts[-4] != dataset else ""
                elif len(parts) >= 5 and parts[-4] != dataset:
                    output_pct_tag = parts[-4]
                    output_topk_tag = parts[-3] if parts[-3] != dataset else ""
                else:
                    output_pct_tag = parts[-3] if parts[-3] != dataset else ""
                    output_topk_tag = ""
            else:
                output_pct_tag = parts[-2] if parts[-2] != dataset else ""
                output_topk_tag = ""
            break

    analysis_dir = os.path.join(script_dir, "output", dataset)
    if output_pct_tag:
        analysis_dir = os.path.join(analysis_dir, output_pct_tag)
    if output_topk_tag:
        analysis_dir = os.path.join(analysis_dir, output_topk_tag)
    if base_paths and rec_model:
        analysis_dir = os.path.join(analysis_dir, rec_model)
    analysis_dir = os.path.join(analysis_dir, "analysis")
    if not base_paths:
        searched = ", ".join(path_candidates)
        raise SystemExit(f"[post-analysis] no review_base_mid files found. searched: {searched}")

    os.makedirs(analysis_dir, exist_ok=True)
    csv.field_size_limit(sys.maxsize)

    obsolete_files = [
        "image_feature_bucket_by_image_review_count.csv",
        "image_feature_bucket_by_avg_review_len.csv",
        "image_feature_bucket_by_image_review_count.png",
        "image_feature_bucket_by_avg_review_len.png",
    ]
    for name in obsolete_files:
        path = os.path.join(analysis_dir, name)
        if os.path.exists(path):
            os.remove(path)

    image_feature_candidates = []
    if output_pct_tag and output_topk_tag:
        image_feature_candidates.extend(
            [
                os.path.join(script_dir, "output", dataset, output_pct_tag, output_topk_tag, "image_feature*.csv"),
                os.path.join(script_dir, "output", dataset, output_pct_tag, output_topk_tag, "image_feature.csv"),
            ]
        )
    image_feature_candidates.extend(
        [
            os.path.join(script_dir, "output", dataset, "image_feature*.csv"),
            os.path.join(script_dir, "output", dataset, "image_feature.csv"),
        ]
    )
    image_feature_paths = []
    for pattern in image_feature_candidates:
        for path in sorted(glob.glob(pattern)):
            if os.path.basename(path).startswith("image_feature"):
                image_feature_paths.append(path)
    image_feature_paths = list(dict.fromkeys(image_feature_paths))

    image_feature_item_ids = set()
    for path in image_feature_paths:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    item_id = int(row["item_id"])
                except Exception:
                    continue
                feature = str(row.get("feature", "") or "").strip()
                if feature and feature.lower() not in {"nan", "none", "null"}:
                    image_feature_item_ids.add(item_id)

    status = {}
    dropped_items = []
    for path in base_paths:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                item_id = int(row["item_id"])
                base = ast.literal_eval(row["base_features"]) if (row.get("base_features") or "").strip() else []
                vision_candidates = ast.literal_eval(row["vision_candidates"]) if (row.get("vision_candidates") or "").strip() else []
                item_title = str(row.get("item_title", "") or "").strip()
                status[item_id] = {
                    "item_title": item_title,
                    "base_empty": int(len(base) == 0),
                    "vision_empty": int(len(vision_candidates) == 0),
                    "both_empty": int(len(base) == 0 and len(vision_candidates) == 0),
                }
                if status[item_id]["both_empty"]:
                    dropped_items.append(item_id)

    item_stats = defaultdict(lambda: {"review_count": 0, "image_review_count": 0, "text_lens": []})
    review_examples = defaultdict(list)
    with open(review_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            item_id = int(row["item_id"])
            if item_id not in status:
                continue
            text = (row.get("reviewText") or "").strip()
            item_stats[item_id]["review_count"] += 1
            item_stats[item_id]["text_lens"].append(len(text))
            image_raw = str(row.get("image") or "").strip()
            has_image = False
            if image_raw and image_raw.lower() != "nan":
                try:
                    parsed = ast.literal_eval(image_raw)
                    has_image = isinstance(parsed, list) and len(parsed) > 0
                except Exception:
                    has_image = False
            if has_image:
                item_stats[item_id]["image_review_count"] += 1
            if text and len(review_examples[item_id]) < 3:
                review_examples[item_id].append(text.replace("\n", " "))

    records = []
    for item_id, st in status.items():
        lens = item_stats[item_id]["text_lens"]
        image_feature_empty = int(item_id not in image_feature_item_ids)
        records.append(
            {
                "item_id": item_id,
                "item_title": st["item_title"],
                "review_count": item_stats[item_id]["review_count"],
                "image_review_count": item_stats[item_id]["image_review_count"],
                "avg_review_len": sum(lens) / len(lens) if lens else 0.0,
                "median_review_len": statistics.median(lens) if lens else 0.0,
                "base_empty": st["base_empty"],
                "vision_empty": st["vision_empty"],
                "image_feature_empty": image_feature_empty,
                "both_empty": st["both_empty"],
            }
        )

    with open(os.path.join(analysis_dir, "both_empty_item_ids.txt"), "w", encoding="utf-8") as f:
        for item_id in dropped_items:
            f.write(f"{item_id}\n")

    with open(os.path.join(analysis_dir, "both_empty_item_ids.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id"])
        for item_id in dropped_items:
            w.writerow([item_id])

    with open(os.path.join(analysis_dir, "item_quality_stats.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "item_id",
                "item_title",
                "review_count",
                "image_review_count",
                "avg_review_len",
                "median_review_len",
                "base_empty",
                "vision_empty",
                "image_feature_empty",
                "both_empty",
            ]
        )
        for row in sorted(records, key=lambda x: x["item_id"]):
            w.writerow(
                [
                    row["item_id"],
                    row["item_title"],
                    row["review_count"],
                    row["image_review_count"],
                    f"{row['avg_review_len']:.2f}",
                    f"{row['median_review_len']:.2f}",
                    row["base_empty"],
                    row["vision_empty"],
                    row["image_feature_empty"],
                    row["both_empty"],
                ]
            )

    count_summary = summarize(records, analysis_dir, lambda r: bucketize_count(r["review_count"]), ["<=5", "6-10", "11-20", "21-50", "51-100", ">100"], "review_bucket_by_review_count.csv")
    avg_len_summary = summarize(records, analysis_dir, lambda r: bucketize_len(r["avg_review_len"]), ["<20", "20-39", "40-79", "80-159", ">=160"], "review_bucket_by_avg_review_len.csv")
    image_count_summary = summarize(records, analysis_dir, lambda r: bucketize_image_count(r["image_review_count"]), ["0", "1", "2-3", "4-10", ">10"], "review_bucket_by_image_review_count.csv")

    write_review_rate_png(count_summary, "Review-side Empty Rate by Review Count", os.path.join(analysis_dir, "review_bucket_by_review_count.png"))
    write_review_rate_png(avg_len_summary, "Review-side Empty Rate by Average Review Length", os.path.join(analysis_dir, "review_bucket_by_avg_review_len.png"))
    write_review_rate_png(image_count_summary, "Review-side Empty Rate by Image Review Count", os.path.join(analysis_dir, "review_bucket_by_image_review_count.png"))

    total = len(records)
    base_empty = sum(r["base_empty"] for r in records)
    vision_empty = sum(r["vision_empty"] for r in records)
    image_feature_empty = sum(r["image_feature_empty"] for r in records)
    both_empty = sum(r["both_empty"] for r in records)
    no_image_items = sum(1 for r in records if r["image_review_count"] == 0)
    dropped_records = [r for r in records if r["both_empty"] == 1]
    top_dropped_items = sorted(dropped_records, key=lambda r: (r["review_count"], r["avg_review_len"], r["item_id"]))[:10]

    report = f"""# Analysis Report

## Summary

- Dataset: `{dataset}`
- Experiment tag: `{output_pct_tag}`
- Items analyzed: `{total}`
- `base_features` empty rate: `{base_empty / total:.2%}`
- `vision_candidates` empty rate: `{vision_empty / total:.2%}`
- Final `image_feature` empty rate: `{image_feature_empty / total:.2%}`
- Both empty rate: `{both_empty / total:.2%}`
- Both-empty item count: `{len(dropped_items)}`
- Items with zero image reviews: `{no_image_items}`
- Items with final image feature: `{len(image_feature_item_ids)}`

## Files

- `both_empty_item_ids.txt`
- `both_empty_item_ids.csv`
- `item_quality_stats.csv`
- `review_bucket_by_review_count.csv`
- `review_bucket_by_avg_review_len.csv`
- `review_bucket_by_image_review_count.csv`
- `review_bucket_by_review_count.png`
- `review_bucket_by_avg_review_len.png`
- `review_bucket_by_image_review_count.png`

## Why Items Are Dropped

Items are treated as effectively dropped when both `base_features` and `vision_candidates` are empty in `review_base_mid`.

Main reasons:

1. The item has no image-backed reviews, so the review vision branch has no usable candidates.
2. The item has too few reviews, so the text branch does not get enough evidence to extract stable reusable features.
3. The available reviews are too short, too generic, or too repetitive, so they are filtered down to empty feature evidence.
4. Some items also fail to produce a final `image_feature`, so final image-feature coverage should be checked separately from review-side coverage.

## Review-side Missing Analysis

This section analyzes the review-side pipeline only, based on `review_base_mid`.

### Empty Rate by Review Count

![Review-side empty rate by review count](review_bucket_by_review_count.png)

{md_table(count_summary)}

### Empty Rate by Average Review Length

![Review-side empty rate by average review length](review_bucket_by_avg_review_len.png)

{md_table(avg_len_summary)}

### Empty Rate by Image Review Count

![Review-side empty rate by image review count](review_bucket_by_image_review_count.png)

{md_table(image_count_summary)}

## Final Image-feature Missing Analysis

The final `image_feature` empty rate is reported only as an overall coverage number:

- Final `image_feature` empty rate: `{image_feature_empty / total:.2%}`
- Items with final `image_feature`: `{len(image_feature_item_ids)} / {total}`

## Representative High-Risk Items

These items have very few reviews, short review text, or no image-backed reviews, which makes them easy to drop early.
"""

    high_risk_table = [
        "| item_id | item_title | review_count | image_review_count | avg_review_len | both_empty |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in top_dropped_items:
        title = str(row["item_title"] or "").replace("|", " ").strip()
        high_risk_table.append(
            f"| {row['item_id']} | {title[:80]} | {row['review_count']} | {row['image_review_count']} | {row['avg_review_len']:.2f} | {row['both_empty']} |"
        )
    report += "\n" + "\n".join(high_risk_table)

    report += "\n\n## Related Review Snippets for Dropped Items\n"
    report += "\nThese snippets come from representative dropped items and show why the review evidence is often too weak to support stable feature extraction.\n"
    report += "\nOnly the first 240 characters of each review are kept below.\n"
    for row in top_dropped_items:
        samples = review_examples.get(row["item_id"], [])
        report += f"\n\n### item_id={row['item_id']} | {row['item_title']}\n"
        report += f"\n- review_count: `{row['review_count']}`"
        report += f"\n- image_review_count: `{row['image_review_count']}`"
        report += f"\n- avg_review_len: `{row['avg_review_len']:.2f}`\n"
        if samples:
            for idx, sample in enumerate(samples, start=1):
                snippet = sample[:240].strip()
                if len(sample) > 240:
                    snippet += "..."
                report += f"\n{idx}. {snippet}"
        else:
            report += "\nNo non-empty review text captured."

    with open(os.path.join(analysis_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write(report + "\n")

    print(f"[post-analysis] items={total}")
    print(f"[post-analysis] base_empty_rate={base_empty / total:.4%}")
    print(f"[post-analysis] vision_empty_rate={vision_empty / total:.4%}")
    print(f"[post-analysis] image_feature_empty_rate={image_feature_empty / total:.4%}")
    print(f"[post-analysis] both_empty_rate={both_empty / total:.4%}")
    print(f"[post-analysis] analysis files saved to {analysis_dir}")


if __name__ == "__main__":
    main()
