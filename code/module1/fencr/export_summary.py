import argparse
import json
import os
import re
import shutil
from pathlib import Path


METRIC_PAIR_RE = re.compile(r"([a-zA-Z0-9@]+)=\s*([0-9.]+)")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a module1-style training summary from FencrCode logs.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--rec_model", required=True, choices=["fencr", "bpr"])
    parser.add_argument("--model_name", required=True)
    parser.add_argument("--fencr_dataset", required=True)
    parser.add_argument("--model_root", required=True)
    parser.add_argument("--summary_file", required=True)
    parser.add_argument("--eval_results_file", required=True)
    parser.add_argument("--log_copy_file", default="")
    parser.add_argument("--metrics_copy_file", default="")
    parser.add_argument("--hparams_copy_file", default="")
    return parser.parse_args()


def ensure_parent(path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def dump_summary(path: str, payload: dict) -> None:
    ensure_parent(path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")


def parse_metric_pairs(text: str) -> dict:
    parsed = {}
    for key, value in METRIC_PAIR_RE.findall(text):
      parsed[key.lower()] = float(value)
    return parsed


def locate_latest_run_dir(model_root: str) -> Path:
    root = Path(model_root)
    if not root.exists():
        raise FileNotFoundError(f"model root not found: {root}")
    candidates = [p for p in root.iterdir() if p.is_dir() and (p / "log.txt").is_file()]
    if not candidates:
        raise FileNotFoundError(f"no FencrCode run directory with log.txt found under: {root}")
    candidates.sort(key=lambda p: (p / "log.txt").stat().st_mtime, reverse=True)
    return candidates[0]


def parse_log(log_path: Path) -> dict:
    summary_lines = {}
    last_test_metrics = {}
    mrr_value = 0.0

    with log_path.open("r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f]

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("[Test"):
            metrics = parse_metric_pairs(line.replace("*", ""))
            if metrics:
                last_test_metrics.update(metrics)
            if "mrr@10" in metrics:
                mrr_value = float(metrics["mrr@10"])
            continue
        for key in (
            "date",
            "time",
            "server",
            "model_name",
            "version",
            "num_para",
            "best_iter",
            "train_metrics",
            "val_metrics",
            "test_metrics",
        ):
            prefix = f"{key}:"
            if line.startswith(prefix):
                summary_lines[key] = line[len(prefix):].strip()
                break

    train_metrics_raw = parse_metric_pairs(summary_lines.get("train_metrics", ""))
    val_metrics_raw = parse_metric_pairs(summary_lines.get("val_metrics", ""))
    test_metrics_raw = parse_metric_pairs(summary_lines.get("test_metrics", ""))
    test_metrics_raw.update(last_test_metrics)
    if mrr_value > 0.0:
        test_metrics_raw["mrr@10"] = mrr_value

    return {
        "date": summary_lines.get("date", ""),
        "time": summary_lines.get("time", ""),
        "server": summary_lines.get("server", ""),
        "model_name": summary_lines.get("model_name", ""),
        "version": summary_lines.get("version", ""),
        "num_para": int(float(summary_lines["num_para"])) if "num_para" in summary_lines else 0,
        "best_iter": float(summary_lines["best_iter"]) if "best_iter" in summary_lines else 0.0,
        "train_metrics_raw": train_metrics_raw,
        "val_metrics_raw": val_metrics_raw,
        "test_metrics_raw": test_metrics_raw,
    }


def copy_if_exists(src: Path, dst: str) -> str:
    if not dst or not src.is_file():
        return ""
    ensure_parent(dst)
    shutil.copy2(src, dst)
    return os.path.abspath(dst)


def main() -> None:
    args = parse_args()
    run_dir = locate_latest_run_dir(args.model_root)
    log_path = run_dir / "log.txt"
    metrics_path = run_dir / "metrics.csv"
    hparams_path = run_dir / "hparams.yaml"
    checkpoint_path = run_dir / "checkpoints" / "best.ckpt"

    parsed = parse_log(log_path)
    ranking_metrics = dict(parsed["test_metrics_raw"])
    metrics = {
        "hr@1": float(ranking_metrics.get("hit@1", 0.0)),
        "hr@5": float(ranking_metrics.get("hit@5", 0.0)),
        "hr@10": float(ranking_metrics.get("hit@10", 0.0)),
        "ndcg@5": float(ranking_metrics.get("ndcg@5", 0.0)),
        "ndcg@10": float(ranking_metrics.get("ndcg@10", 0.0)),
        "mrr": float(ranking_metrics.get("mrr@10", 0.0)),
    }
    ranking_metrics["mrr"] = metrics["mrr"]

    eval_lines = [
        f"hr@1 = {metrics['hr@1']}",
        f"hr@5 = {metrics['hr@5']}",
        f"hr@10 = {metrics['hr@10']}",
        f"ndcg@5 = {metrics['ndcg@5']}",
        f"ndcg@10 = {metrics['ndcg@10']}",
        f"mrr = {metrics['mrr']}",
        f"best_iter = {parsed['best_iter']}",
    ]
    ensure_parent(args.eval_results_file)
    with open(args.eval_results_file, "w", encoding="utf-8") as f:
        f.write("\n".join(eval_lines) + "\n")

    copied_log = copy_if_exists(log_path, args.log_copy_file)
    copied_metrics = copy_if_exists(metrics_path, args.metrics_copy_file)
    copied_hparams = copy_if_exists(hparams_path, args.hparams_copy_file)

    summary = {
        "dataset": args.dataset,
        "rec_model": args.rec_model,
        "fencr_dataset": args.fencr_dataset,
        "internal_model_name": args.model_name,
        "run_dir": os.path.abspath(run_dir),
        "checkpoint_path": os.path.abspath(checkpoint_path) if checkpoint_path.exists() else "",
        "log_file": copied_log or os.path.abspath(log_path),
        "metrics_file": copied_metrics or (os.path.abspath(metrics_path) if metrics_path.exists() else ""),
        "hparams_file": copied_hparams or (os.path.abspath(hparams_path) if hparams_path.exists() else ""),
        "eval_results_file": os.path.abspath(args.eval_results_file),
        "date": parsed["date"],
        "time": parsed["time"],
        "server": parsed["server"],
        "version": parsed["version"],
        "num_para": parsed["num_para"],
        "best_iter": parsed["best_iter"],
        "train_metrics_raw": parsed["train_metrics_raw"],
        "val_metrics_raw": parsed["val_metrics_raw"],
        "ranking_metrics_raw": ranking_metrics,
        "test_metrics": metrics,
        "final_test_metrics": metrics,
    }
    dump_summary(args.summary_file, summary)
    print(f"[fencr-summary] summary saved to {os.path.abspath(args.summary_file)}")
    print(
        "[fencr-eval] "
        f"HR@1={metrics['hr@1']:.4f}, "
        f"HR@5={metrics['hr@5']:.4f}, "
        f"HR@10={metrics['hr@10']:.4f}, "
        f"NDCG@5={metrics['ndcg@5']:.4f}, "
        f"NDCG@10={metrics['ndcg@10']:.4f}, "
        f"MRR={metrics['mrr']:.4f}"
    )


if __name__ == "__main__":
    main()
