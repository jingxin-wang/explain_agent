import argparse
import importlib
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import torch


CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parents[2]
FENCR_ROOT = ROOT_DIR / "comparison" / "traditional_explainable_recommendation" / "FencrCode"
TRAD_ROOT = ROOT_DIR / "comparison" / "traditional_explainable_recommendation"
if str(FENCR_ROOT) not in sys.path:
    sys.path.insert(0, str(FENCR_ROOT))
if str(TRAD_ROOT) not in sys.path:
    sys.path.insert(0, str(TRAD_ROOT))

from module1_eval_utils import build_summary, write_eval_results, write_recommendations, write_scores_csv, write_summary  # noqa: E402
from fencr.configs.constants import IID, LABEL, PREDICTION, TEST_PHASE, UID, VAL_PHASE  # noqa: E402


class _NullWriter:
    def add_histogram(self, *args, **kwargs) -> None:
        return


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export module1-style Top-K recommendations from a trained FENCR checkpoint.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--rec_model", required=True, choices=["fencr", "bpr"])
    parser.add_argument("--model_name", required=True)
    parser.add_argument("--fencr_dataset", required=True)
    parser.add_argument("--model_root", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    return parser.parse_args()


def locate_latest_run_dir(model_root: Path) -> Path:
    candidates = [path for path in model_root.iterdir() if path.is_dir() and (path / "log.txt").is_file()]
    if not candidates:
        raise FileNotFoundError(f"no FENCR run directory with log.txt found under: {model_root}")
    candidates.sort(key=lambda path: (path / "log.txt").stat().st_mtime, reverse=True)
    return candidates[0]


def resolve_device(name: str) -> torch.device:
    if name == "cpu" or not torch.cuda.is_available():
        return torch.device("cpu")
    return torch.device(name)


def move_batch_to_device(batch: dict, device: torch.device) -> dict:
    moved = {}
    for key, value in batch.items():
        if torch.is_tensor(value):
            moved[key] = value.to(device)
        else:
            moved[key] = value
    return moved


def load_model(args: argparse.Namespace, device: torch.device):
    model_root = Path(args.model_root).resolve()
    run_dir = locate_latest_run_dir(model_root)
    checkpoint_path = run_dir / "checkpoints" / "best.ckpt"
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    hyper_parameters = dict(checkpoint.get("hyper_parameters", {}))
    model_module = importlib.import_module(f"fencr.models.{args.model_name}")
    model_cls = getattr(model_module, args.model_name)
    model = model_cls(**hyper_parameters)
    model.read_data(dataset_dir=str((FENCR_ROOT / "dataset" / args.fencr_dataset).resolve()))
    model.init_modules()

    expected_state = model.state_dict()
    filtered_state_dict = {}
    for key, value in checkpoint["state_dict"].items():
        if key not in expected_state:
            continue
        if tuple(value.shape) != tuple(expected_state[key].shape):
            continue
        filtered_state_dict[key] = value
    model.load_state_dict(filtered_state_dict, strict=False)
    model.num_workers = 0
    model.train_step = 0
    model.TensorboardWriter = _NullWriter()
    model = model.to(device)
    model.eval()
    return model, run_dir, checkpoint_path


def evaluate_phase(model, phase: int, device: torch.device, topk: int):
    dataset = model.get_dataset(phase=phase)
    dataloader = model.dataset_get_dataloader(dataset)

    metrics = {
        "users": 0,
        "hr@1": 0.0,
        "hr@5": 0.0,
        "hr@10": 0.0,
        "ndcg@5": 0.0,
        "ndcg@10": 0.0,
        "mrr@10": 0.0,
    }
    recommendations: Dict[int, List[int]] = {}
    scored_rows: Dict[int, List[Tuple[int, float]]] = {}

    with torch.no_grad():
        for batch in dataloader:
            batch = move_batch_to_device(batch, device)
            out = model.forward(batch)
            user_ids = out[UID].detach().cpu()
            item_ids = out[IID].detach().cpu()
            labels = out[LABEL].detach().cpu()
            scores = out[PREDICTION].detach().cpu()

            for row_uid, row_iids, row_labels, row_scores in zip(user_ids, item_ids, labels, scores):
                user_id = int(row_uid.reshape(-1)[0].item())
                ranked = []
                for item_id, label, score in zip(row_iids.tolist(), row_labels.tolist(), row_scores.tolist()):
                    if int(item_id) <= 0:
                        continue
                    ranked.append((int(item_id), float(score), int(label)))
                if not ranked:
                    continue
                ranked.sort(key=lambda value: value[1], reverse=True)
                positive_rank = next((idx for idx, (_, _, label) in enumerate(ranked) if label > 0), None)
                if positive_rank is None:
                    continue

                metrics["users"] += 1
                if positive_rank < 1:
                    metrics["hr@1"] += 1.0
                if positive_rank < 5:
                    metrics["hr@5"] += 1.0
                    metrics["ndcg@5"] += 1.0 / torch.log2(torch.tensor(float(positive_rank + 2))).item()
                if positive_rank < 10:
                    metrics["hr@10"] += 1.0
                    metrics["ndcg@10"] += 1.0 / torch.log2(torch.tensor(float(positive_rank + 2))).item()
                    metrics["mrr@10"] += 1.0 / float(positive_rank + 1)

                top_pairs = ranked[:topk]
                recommendations[user_id] = [item_id for item_id, _, _ in top_pairs]
                scored_rows[user_id] = [(item_id, score) for item_id, score, _ in top_pairs]

    if metrics["users"] > 0:
        for key in ("hr@1", "hr@5", "hr@10", "ndcg@5", "ndcg@10", "mrr@10"):
            metrics[key] /= metrics["users"]
    return metrics, recommendations, scored_rows


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    device = resolve_device(args.device)

    model, run_dir, checkpoint_path = load_model(args, device)
    valid_metrics, _, _ = evaluate_phase(model, VAL_PHASE, device, args.eval_topk)
    test_metrics, test_recommendations, test_scored_rows = evaluate_phase(model, TEST_PHASE, device, args.eval_topk)

    eval_results_file = output_dir / "eval_results.txt"
    summary_file = output_dir / "training_summary.json"
    topk_file = output_dir / f"top{args.eval_topk}.txt"
    score_file = output_dir / f"top{args.eval_topk}_scores.csv"

    write_eval_results(eval_results_file, valid_metrics, test_metrics)
    write_recommendations(topk_file, test_recommendations)
    write_scores_csv(score_file, test_scored_rows)
    summary = build_summary(
        dataset=args.dataset,
        rec_model=args.rec_model,
        input_txt=Path(args.input_txt).resolve(),
        sample_file=Path(args.sample_file).resolve(),
        eval_results_file=eval_results_file,
        eval_topk=args.eval_topk,
        num_eval_negatives=args.num_eval_negatives,
        seed=42,
        model_path=checkpoint_path,
        valid_metrics=valid_metrics,
        test_metrics=test_metrics,
    )
    summary["run_dir"] = str(run_dir.resolve())
    summary["fencr_dataset"] = args.fencr_dataset
    summary["internal_model_name"] = args.model_name
    write_summary(summary_file, summary)
    print(
        f"[fencr-eval] HR@10={test_metrics['hr@10']:.4f} "
        f"NDCG@10={test_metrics['ndcg@10']:.4f} "
        f"MRR={test_metrics['mrr@10']:.4f}"
    )
    print(f"[fencr-eval] summary saved to {summary_file}")


if __name__ == "__main__":
    main()
