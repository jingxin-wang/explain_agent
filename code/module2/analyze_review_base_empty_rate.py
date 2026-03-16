import ast
import csv
import glob
import os
import statistics
import sys
from collections import Counter, defaultdict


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
                "users",
                "base_empty_users",
                "vision_empty_users",
                "both_empty_users",
                "base_empty_rate",
                "vision_empty_rate",
                "both_empty_rate",
            ]
        )
        for bucket in ordered_buckets:
            items = groups.get(bucket, [])
            if not items:
                continue
            users = len(items)
            base_empty = sum(r["base_empty"] for r in items)
            vision_empty = sum(r["vision_empty"] for r in items)
            both_empty = sum(r["both_empty"] for r in items)
            w.writerow(
                [
                    bucket,
                    users,
                    base_empty,
                    vision_empty,
                    both_empty,
                    f"{base_empty / users:.4%}",
                    f"{vision_empty / users:.4%}",
                    f"{both_empty / users:.4%}",
                ]
            )
            summary_rows.append(
                {
                    "bucket": bucket,
                    "users": users,
                    "base_empty_rate": base_empty / users,
                    "vision_empty_rate": vision_empty / users,
                    "both_empty_rate": both_empty / users,
                }
            )
    return summary_rows


def write_rate_png(rows, title, output_path):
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
    tick_labels = [f"{label}\n(n={row['users']})" for label, row in zip(labels, rows)]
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


def write_interest_distribution_png(rows, title, output_path):
    mpl_config_dir = os.path.join(os.path.dirname(output_path), ".mplconfig")
    os.makedirs(mpl_config_dir, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", mpl_config_dir)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not rows:
        return

    x = [row["interest_points"] for row in rows]
    y = [row["users"] for row in rows]

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
    ax.plot(x, y, marker="o", linewidth=2.0, color="#2563eb")
    ax.set_title(title)
    ax.set_xlabel("Interest points per user")
    ax.set_ylabel("Users")
    ax.grid(axis="both", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def md_table(summary_rows):
    lines = [
        "| bucket | users | base empty rate | vision empty rate | both empty rate |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in summary_rows:
        lines.append(
            f"| {row['bucket']} | {row['users']} | {row['base_empty_rate']:.2%} | {row['vision_empty_rate']:.2%} | {row['both_empty_rate']:.2%} |"
        )
    return "\n".join(lines)


def summarize_interest_points(user_interest_counts, analysis_dir):
    counter = Counter(user_interest_counts.values())
    summary_rows = []
    output_name = os.path.join(analysis_dir, "interest_point_distribution.csv")
    total_users = max(1, len(user_interest_counts))
    with open(output_name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["interest_points", "users", "ratio"])
        for point_count in sorted(counter):
            users = counter[point_count]
            ratio = users / total_users
            w.writerow([point_count, users, f"{ratio:.4%}"])
            summary_rows.append(
                {
                    "interest_points": point_count,
                    "users": users,
                    "ratio": ratio,
                }
            )
    write_interest_distribution_png(
        summary_rows,
        "Interest Point Distribution per User",
        os.path.join(analysis_dir, "interest_point_distribution.png"),
    )
    return summary_rows


def md_interest_table(summary_rows):
    lines = [
        "| interest points | users | ratio |",
        "| --- | ---: | ---: |",
    ]
    for row in summary_rows:
        lines.append(
            f"| {row['interest_points']} | {row['users']} | {row['ratio']:.2%} |"
        )
    return "\n".join(lines)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Video_Games")
    user_top_pct = os.environ.get("USER_TOP_PCT", "1")
    review_path = os.path.join(script_dir, "data", dataset, "review.csv")
    pct_candidates = [user_top_pct]
    try:
        pct_value = float(user_top_pct)
        pct_candidates.append(str(pct_value))
    except Exception:
        pass
    pct_candidates = list(dict.fromkeys(pct_candidates))

    base_paths = []
    output_pct = user_top_pct
    for pct in pct_candidates:
        cur_glob = os.path.join(script_dir, "output", dataset, pct, "tmp", "review_base_mid_*.csv")
        cur_paths = sorted(glob.glob(cur_glob))
        if cur_paths:
            base_paths = cur_paths
            output_pct = pct
            break

    analysis_dir = os.path.join(script_dir, "output", dataset, output_pct, "analysis")
    interest_points_path = ""
    interest_glob = os.path.join(script_dir, "output", dataset, output_pct, "review_interest_*_points.csv")
    interest_matches = sorted(glob.glob(interest_glob))
    if interest_matches:
        interest_points_path = interest_matches[-1]

    if not base_paths:
        searched = ", ".join(
            os.path.join(script_dir, "output", dataset, pct, "tmp", "review_base_mid_*.csv")
            for pct in pct_candidates
        )
        raise SystemExit(f"[post-analysis] no review_base_mid files found. searched: {searched}")

    os.makedirs(analysis_dir, exist_ok=True)
    csv.field_size_limit(sys.maxsize)

    status = {}
    empty_users = []
    for path in base_paths:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                uid = int(row["user_id"])
                base = ast.literal_eval(row["base_interests"]) if (row.get("base_interests") or "").strip() else []
                vision = ast.literal_eval(row["vision_candidates"]) if (row.get("vision_candidates") or "").strip() else []
                status[uid] = {
                    "base_empty": int(len(base) == 0),
                    "vision_empty": int(len(vision) == 0),
                    "both_empty": int(len(base) == 0 and len(vision) == 0),
                }
                if status[uid]["both_empty"]:
                    empty_users.append(uid)

    review_stats = defaultdict(lambda: {"review_count": 0, "text_lens": []})
    review_examples = defaultdict(list)
    with open(review_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            uid = int(row["user_id"])
            if uid not in status:
                continue
            text = (row.get("reviewText") or "").strip()
            review_stats[uid]["review_count"] += 1
            review_stats[uid]["text_lens"].append(len(text))
            if text and len(review_examples[uid]) < 3:
                review_examples[uid].append(text.replace("\n", " "))

    records = []
    for uid, st in status.items():
        lens = review_stats[uid]["text_lens"]
        records.append(
            {
                "user_id": uid,
                "review_count": review_stats[uid]["review_count"],
                "avg_review_len": sum(lens) / len(lens) if lens else 0.0,
                "median_review_len": statistics.median(lens) if lens else 0.0,
                **st,
            }
        )

    with open(os.path.join(analysis_dir, "both_empty_user_ids.txt"), "w", encoding="utf-8") as f:
        for uid in empty_users:
            f.write(f"{uid}\n")

    with open(os.path.join(analysis_dir, "both_empty_user_ids.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id"])
        for uid in empty_users:
            w.writerow([uid])

    with open(os.path.join(analysis_dir, "user_quality_stats.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "review_count", "avg_review_len", "median_review_len", "base_empty", "vision_empty", "both_empty"])
        for row in sorted(records, key=lambda x: x["user_id"]):
            w.writerow([
                row["user_id"],
                row["review_count"],
                f"{row['avg_review_len']:.2f}",
                f"{row['median_review_len']:.2f}",
                row["base_empty"],
                row["vision_empty"],
                row["both_empty"],
            ])

    count_summary = summarize(records, analysis_dir, lambda r: bucketize_count(r["review_count"]), ["<=5", "6-10", "11-20", "21-50", "51-100", ">100"], "bucket_by_review_count.csv")
    avg_len_summary = summarize(records, analysis_dir, lambda r: bucketize_len(r["avg_review_len"]), ["<20", "20-39", "40-79", "80-159", ">=160"], "bucket_by_avg_review_len.csv")
    median_len_summary = summarize(records, analysis_dir, lambda r: bucketize_len(r["median_review_len"]), ["<20", "20-39", "40-79", "80-159", ">=160"], "bucket_by_median_review_len.csv")

    write_rate_png(count_summary, "Empty Rate by Review Count", os.path.join(analysis_dir, "bucket_by_review_count.png"))
    write_rate_png(avg_len_summary, "Empty Rate by Average Review Length", os.path.join(analysis_dir, "bucket_by_avg_review_len.png"))
    write_rate_png(median_len_summary, "Empty Rate by Median Review Length", os.path.join(analysis_dir, "bucket_by_median_review_len.png"))

    rows = len(records)
    base_empty = sum(r["base_empty"] for r in records)
    vision_empty = sum(r["vision_empty"] for r in records)
    both_empty = sum(r["both_empty"] for r in records)
    top_empty_users = sorted(records, key=lambda r: (r["review_count"], r["avg_review_len"], r["user_id"]))[:10]
    user_interest_counts = {}
    interest_summary = []
    users_with_interest_points = 0
    interest_point_coverage = 0.0
    avg_interest_points = 0.0
    max_interest_points = 0
    if interest_points_path:
        with open(interest_points_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    uid = int(row["user_id"])
                except Exception:
                    continue
                user_interest_counts[uid] = user_interest_counts.get(uid, 0) + 1
        users_with_interest_points = len(user_interest_counts)
        if rows > 0:
            interest_point_coverage = users_with_interest_points / rows
        if users_with_interest_points > 0:
            avg_interest_points = sum(user_interest_counts.values()) / users_with_interest_points
            max_interest_points = max(user_interest_counts.values())
            interest_summary = summarize_interest_points(user_interest_counts, analysis_dir)

    report = f"""# Analysis Report

## Summary

- Dataset: `{dataset}`
- User top pct: `{user_top_pct}`
- Users analyzed: `{rows}`
- `base_interests` empty rate: `{base_empty / rows:.2%}`
- `vision_candidates` empty rate: `{vision_empty / rows:.2%}`
- Both empty rate: `{both_empty / rows:.2%}`
- Both-empty user count: `{len(empty_users)}`
- Users with interest points: `{users_with_interest_points}`
- Interest-point coverage: `{interest_point_coverage:.2%}`
- Average interest points per covered user: `{avg_interest_points:.2f}`
- Max interest points for a single user: `{max_interest_points}`

## Files

- `both_empty_user_ids.txt`
- `both_empty_user_ids.csv`
- `user_quality_stats.csv`
- `bucket_by_review_count.csv`
- `bucket_by_avg_review_len.csv`
- `bucket_by_median_review_len.csv`
- `bucket_by_review_count.png`
- `bucket_by_avg_review_len.png`
- `bucket_by_median_review_len.png`
- `interest_point_distribution.csv`
- `interest_point_distribution.png`

## Why Users Are Dropped

Users are treated as effectively dropped when both `base_interests` and `vision_candidates` are empty.

Main reasons:

1. The user has no image reviews, so the vision branch has no usable input.
2. The user's reviews are too short, too generic, or too repetitive, so the text branch cannot extract stable interests.
3. The user has too few reviews overall, so the model does not get enough evidence to summarize preferences.

## Empty Rate by Review Count

![Empty rate by review count](bucket_by_review_count.png)

{md_table(count_summary)}

## Empty Rate by Average Review Length

![Empty rate by average review length](bucket_by_avg_review_len.png)

{md_table(avg_len_summary)}

## Empty Rate by Median Review Length

![Empty rate by median review length](bucket_by_median_review_len.png)

{md_table(median_len_summary)}

## Representative High-Risk Users

These are users with very few reviews and very short average text length, which makes them the most likely to be dropped:
"""

    high_risk_table = [
        "| user_id | review_count | avg_review_len | median_review_len | both_empty |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in top_empty_users:
        high_risk_table.append(
            f"| {row['user_id']} | {row['review_count']} | {row['avg_review_len']:.2f} | {row['median_review_len']:.2f} | {row['both_empty']} |"
        )
    report += "\n" + "\n".join(high_risk_table)

    report += "\n\n## Related Review Snippets for Dropped Users\n"
    report += "\nThese snippets come from representative dropped users and show why the evidence is often too short, generic, or repetitive.\n"
    report += "\nOnly the first 240 characters of each review are kept below.\n"

    for row in top_empty_users:
        samples = review_examples.get(row["user_id"], [])
        report += f"\n\n### user_id={row['user_id']}\n"
        report += f"\n- review_count: `{row['review_count']}`"
        report += f"\n- avg_review_len: `{row['avg_review_len']:.2f}`"
        report += f"\n- median_review_len: `{row['median_review_len']:.2f}`\n"
        if samples:
            for idx, sample in enumerate(samples, start=1):
                snippet = sample[:240].strip()
                if len(sample) > 240:
                    snippet += "..."
                report += f"\n{idx}. {snippet}"
        else:
            report += "\nNo non-empty review text captured."

    if interest_summary:
        report += "\n\n## Interest Point Distribution\n"
        report += "\n![Interest point distribution](interest_point_distribution.png)\n"
        report += "\n" + md_interest_table(interest_summary)

    with open(os.path.join(analysis_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write(report + "\n")

    print(f"[post-analysis] users={rows}")
    print(f"[post-analysis] base_empty_rate={base_empty / rows:.4%}")
    print(f"[post-analysis] vision_empty_rate={vision_empty / rows:.4%}")
    print(f"[post-analysis] both_empty_rate={both_empty / rows:.4%}")
    print(f"[post-analysis] analysis files saved to {analysis_dir}")


if __name__ == "__main__":
    main()
