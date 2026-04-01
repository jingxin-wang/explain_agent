import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
from omegaconf import OmegaConf
from torch.utils.data import DataLoader


CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parents[2]
TRAD_ROOT = ROOT_DIR / "comparison" / "traditional_explainable_recommendation"
COLLM_ROOT = ROOT_DIR / "comparison" / "recommendation_accuracy_baselines" / "llm_based_recommendation" / "CoLLM"

if str(TRAD_ROOT) not in sys.path:
    sys.path.insert(0, str(TRAD_ROOT))

from module1_eval_utils import build_summary, write_eval_results, write_recommendations, write_scores_csv, write_summary  # noqa: E402


def parse_args():
    parser = argparse.ArgumentParser(description="Export CoLLM ranking outputs in module1 format.")
    parser.add_argument("--dataset", default="Industrial_and_Scientific")
    parser.add_argument("--config", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--stage1_checkpoint", default=None)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--log_every", type=int, default=200)
    parser.add_argument("--test_user_sample_ratio", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def _load_state_dict_flex(path):
    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    if isinstance(checkpoint, dict):
        if "model" in checkpoint and isinstance(checkpoint["model"], dict):
            return checkpoint["model"]
        if "state_dict" in checkpoint and isinstance(checkpoint["state_dict"], dict):
            return checkpoint["state_dict"]
    return checkpoint


def rank_to_metrics(rank):
    return {
        "hr@1": 1.0 if rank <= 1 else 0.0,
        "hr@5": 1.0 if rank <= 5 else 0.0,
        "hr@10": 1.0 if rank <= 10 else 0.0,
        "ndcg@5": (1.0 / math.log2(rank + 1)) if rank <= 5 else 0.0,
        "ndcg@10": (1.0 / math.log2(rank + 1)) if rank <= 10 else 0.0,
        "mrr@10": (1.0 / rank) if rank <= 10 else 0.0,
    }


def group_rows(users, items, scores, labels, topk):
    users = np.asarray(users)
    items = np.asarray(items)
    scores = np.asarray(scores)
    labels = np.asarray(labels)

    metric_totals = {
        "users": 0,
        "hr@1": 0.0,
        "hr@5": 0.0,
        "hr@10": 0.0,
        "ndcg@5": 0.0,
        "ndcg@10": 0.0,
        "mrr@10": 0.0,
    }
    recommendations = {}
    scored_rows = {}

    for user_id in np.unique(users):
        idx = np.where(users == user_id)[0]
        group_items = items[idx]
        group_scores = scores[idx]
        group_labels = labels[idx]
        order = np.argsort(-group_scores, kind="stable")
        ranked_items = group_items[order]
        ranked_scores = group_scores[order]
        ranked_labels = group_labels[order]
        positive_idx = np.where(ranked_labels == 1)[0]
        if len(positive_idx) != 1:
            raise ValueError(f"user {user_id} has {len(positive_idx)} positives")

        rank = int(positive_idx[0]) + 1
        metric_totals["users"] += 1
        for key, value in rank_to_metrics(rank).items():
            metric_totals[key] += value

        top_items = ranked_items[:topk].astype(int).tolist()
        top_scores = ranked_scores[:topk].astype(float).tolist()
        recommendations[int(user_id)] = top_items
        scored_rows[int(user_id)] = list(zip(top_items, top_scores))

    if metric_totals["users"] > 0:
        for key in ("hr@1", "hr@5", "hr@10", "ndcg@5", "ndcg@10", "mrr@10"):
            metric_totals[key] /= metric_totals["users"]
    return metric_totals, recommendations, scored_rows


def format_seconds(seconds):
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def sample_users_in_dataset(dataset, ratio, seed, split_name):
    if ratio >= 1.0:
        return None
    if ratio <= 0.0:
        raise ValueError(f"{split_name} sample ratio must be in (0, 1], got {ratio}")

    annotation = dataset.annotation
    unique_users = np.sort(annotation["UserID"].unique())
    sample_size = max(1, int(round(len(unique_users) * ratio)))
    rng = np.random.default_rng(seed)
    sampled_users = np.sort(rng.choice(unique_users, size=sample_size, replace=False))
    dataset.annotation = annotation[annotation["UserID"].isin(sampled_users)].reset_index(drop=True)

    print(
        f"[{split_name}] user sampling enabled: ratio={ratio:.4f}, "
        f"users={sample_size}/{len(unique_users)}, rows={len(dataset.annotation)}",
        flush=True,
    )
    return {
        "ratio": float(ratio),
        "sampled_users": int(sample_size),
        "total_users": int(len(unique_users)),
        "rows": int(len(dataset.annotation)),
    }


def evaluate_split(model, data_loader, device, topk, split_name, log_every):
    from minigpt4.datasets.data_utils import prepare_sample

    all_scores = []
    all_labels = []
    all_users = []
    all_items = []
    total_batches = len(data_loader)
    total_samples = len(data_loader.dataset)
    start_time = time.time()

    print(
        f"[{split_name}] start: total_samples={total_samples}, total_batches={total_batches}, "
        f"batch_size={data_loader.batch_size}, device={device}"
    , flush=True)

    with torch.no_grad():
        for batch_idx, samples in enumerate(data_loader, start=1):
            samples = prepare_sample(samples, cuda_enabled=device.type == "cuda")
            outputs = model.generate_for_samples(samples, compute_loss=False)
            all_scores.extend(outputs["logits"].detach().float().cpu().numpy().tolist())
            all_labels.extend(samples["label"].detach().cpu().numpy().tolist())
            all_users.extend(samples["UserID"].detach().cpu().numpy().tolist())
            all_items.extend(samples["TargetItemID"].detach().cpu().numpy().tolist())

            should_log = (
                batch_idx == 1
                or batch_idx == total_batches
                or (log_every > 0 and batch_idx % log_every == 0)
            )
            if should_log:
                elapsed = time.time() - start_time
                batches_per_sec = batch_idx / elapsed if elapsed > 0 else 0.0
                samples_done = len(all_scores)
                samples_per_sec = samples_done / elapsed if elapsed > 0 else 0.0
                remaining_batches = total_batches - batch_idx
                eta_seconds = (remaining_batches / batches_per_sec) if batches_per_sec > 0 else 0.0
                progress = (batch_idx / total_batches * 100.0) if total_batches > 0 else 100.0
                print(
                    f"[{split_name}] {batch_idx}/{total_batches} batches ({progress:.2f}%), "
                    f"samples={samples_done}/{total_samples}, elapsed={format_seconds(elapsed)}, "
                    f"eta={format_seconds(eta_seconds)}, batch/s={batches_per_sec:.2f}, "
                    f"sample/s={samples_per_sec:.2f}"
                , flush=True)

    return group_rows(all_users, all_items, all_scores, all_labels, topk)


def main():
    args = parse_args()
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_plot")
    os.chdir(COLLM_ROOT)

    if str(COLLM_ROOT) not in sys.path:
        sys.path.insert(0, str(COLLM_ROOT))

    from minigpt4.common.registry import registry
    from minigpt4.datasets.datasets.rec_datasets import AmazonOOData_sasrec
    import minigpt4.models  # noqa: F401

    cfg = OmegaConf.load(args.config)
    model_cfg = cfg.model
    if args.stage1_checkpoint:
        model_cfg.ckpt = str(Path(args.stage1_checkpoint).resolve())
    stage1_ckpt = model_cfg.get("ckpt")

    data_root = Path(cfg.datasets.amazon_ood_sasrec.path)
    valid_dataset = AmazonOOData_sasrec(ann_paths=[str(data_root / "valid_small")])
    test_dataset = AmazonOOData_sasrec(ann_paths=[str(data_root / "test")])
    test_sampling = sample_users_in_dataset(
        test_dataset, args.test_user_sample_ratio, seed=args.seed, split_name="test"
    )
    valid_loader = DataLoader(valid_dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)

    user_num = int(max(valid_dataset.annotation["UserID"].max(), test_dataset.annotation["UserID"].max())) + 1
    item_num = int(max(valid_dataset.annotation["TargetItemID"].max(), test_dataset.annotation["TargetItemID"].max())) + 1
    model_cfg.rec_config.user_num = user_num
    model_cfg.rec_config.item_num = item_num

    model_cls = registry.get_model_class(model_cfg.arch)
    model = model_cls.from_config(model_cfg)
    stage2_ckpt = Path(args.checkpoint).resolve()
    stage1_ckpt_resolved = Path(stage1_ckpt).resolve() if stage1_ckpt else None
    if stage1_ckpt_resolved is None or stage2_ckpt != stage1_ckpt_resolved:
        model.load_state_dict(_load_state_dict_flex(str(stage2_ckpt)), strict=False)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    model.set_mode(cfg.run.mode)
    model.eval()

    print(
        f"[setup] device={device}, valid_rows={len(valid_dataset)}, test_rows={len(test_dataset)}, "
        f"log_every={args.log_every}"
    , flush=True)

    valid_metrics, _, _ = evaluate_split(
        model, valid_loader, device, args.eval_topk, split_name="valid_small", log_every=args.log_every
    )
    test_metrics, recommendations, scored_rows = evaluate_split(
        model, test_loader, device, args.eval_topk, split_name="test", log_every=args.log_every
    )

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    eval_results_file = output_dir / "eval_results.txt"
    summary_file = output_dir / "training_summary.json"
    topk_file = output_dir / f"top{args.eval_topk}.txt"
    score_file = output_dir / f"top{args.eval_topk}_scores.csv"

    write_eval_results(eval_results_file, valid_metrics, test_metrics)
    write_recommendations(topk_file, recommendations)
    write_scores_csv(score_file, scored_rows)

    summary = build_summary(
        dataset=args.dataset,
        rec_model="collm",
        input_txt=Path(args.input_txt).resolve(),
        sample_file=Path(args.sample_file).resolve(),
        eval_results_file=eval_results_file,
        eval_topk=args.eval_topk,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        model_path=stage2_ckpt,
        valid_metrics=valid_metrics,
        test_metrics=test_metrics,
    )
    summary["config"] = str(Path(args.config).resolve())
    summary["collm_data_dir"] = str(data_root.resolve())
    summary["candidate_count"] = int(len(test_dataset.annotation) / max(test_metrics["users"], 1))
    summary["test_user_sample_ratio"] = float(args.test_user_sample_ratio)
    if test_sampling is not None:
        summary["test_user_sampling"] = test_sampling
    write_summary(summary_file, summary)

    print(
        json.dumps(
            {
                "dataset": args.dataset,
                "checkpoint": str(stage2_ckpt),
                "valid_metrics": valid_metrics,
                "test_metrics": test_metrics,
                "output_dir": str(output_dir),
            },
            indent=2,
        )
    , flush=True)


if __name__ == "__main__":
    main()
