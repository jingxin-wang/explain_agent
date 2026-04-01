import argparse
import csv
import sys
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import dgl
import torch


CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parents[2]
TRAD_ROOT = ROOT_DIR / "comparison" / "traditional_explainable_recommendation"
GREFER_ROOT = ROOT_DIR / "comparison" / "llm_based_explainable_recommendation" / "G-Refer"
PATH_RETRIEVER_ROOT = GREFER_ROOT / "path_retriever"

for path in (TRAD_ROOT, PATH_RETRIEVER_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from module1_eval_utils import build_summary, load_non_personalized_common, write_eval_results, write_recommendations, write_scores_csv, write_summary  # noqa: E402
from model import HeteroLinkPredictionModel, HeteroRGCN  # noqa: E402
from utils import remove_all_edges_of_etype  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate G-Refer link predictor with module1 leave-one-out ranking.")
    parser.add_argument("--dataset", default="Industrial_and_Scientific")
    parser.add_argument("--model_path", required=True)
    parser.add_argument("--graph_dataset_dir", required=True)
    parser.add_argument("--grefer_data_dir", required=True)
    parser.add_argument("--grefer_dataset_name", default="amazon")
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    parser.add_argument("--emb_dim", type=int, default=128)
    parser.add_argument("--hidden_dim", type=int, default=128)
    parser.add_argument("--out_dim", type=int, default=128)
    parser.add_argument("--link_pred_op", default="dot")
    parser.add_argument("--limit_users", type=int, default=-1)
    parser.add_argument("--log_every", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="cuda")
    return parser.parse_args()


def load_graph(graph_dataset_dir: Path, dataset_name: str) -> dgl.DGLHeteroGraph:
    graph_path = graph_dataset_dir / f"{dataset_name}_trn.bin"
    graphs, _ = dgl.load_graphs(str(graph_path))
    graph = graphs[0]
    return remove_all_edges_of_etype(graph, "likes")


def load_id_maps(data_dir: Path) -> Tuple[Dict[int, int], Dict[int, int]]:
    total_trn_path = data_dir / "total_trn.csv"
    user_to_idx: Dict[int, int] = {}
    item_to_idx: Dict[int, int] = {}
    with total_trn_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_id = int(row["user"])
            item_id = int(row["item"])
            if user_id not in user_to_idx:
                user_to_idx[user_id] = len(user_to_idx)
            if item_id not in item_to_idx:
                item_to_idx[item_id] = len(item_to_idx)
    return user_to_idx, item_to_idx


def build_model(
    mp_g: dgl.DGLHeteroGraph,
    model_path: Path,
    device: torch.device,
    emb_dim: int,
    hidden_dim: int,
    out_dim: int,
    link_pred_op: str,
) -> HeteroLinkPredictionModel:
    encoder = HeteroRGCN(mp_g, emb_dim, hidden_dim, out_dim)
    model = HeteroLinkPredictionModel(encoder, "user", "item", link_pred_op=link_pred_op)
    state_dict = torch.load(model_path, map_location="cpu")
    model.load_state_dict(state_dict, strict=True)
    model.to(device)
    model.eval()
    return model


def score_candidates(
    model: HeteroLinkPredictionModel,
    mp_g: dgl.DGLHeteroGraph,
    user_idx: int,
    item_indices: Sequence[int],
    device: torch.device,
) -> List[float]:
    if not item_indices:
        return []
    src = torch.full((len(item_indices),), user_idx, dtype=torch.long, device=device)
    tgt = torch.tensor(item_indices, dtype=torch.long, device=device)
    with torch.no_grad():
        scores = model(src, tgt, mp_g)
    return scores.detach().cpu().to(torch.float64).tolist()


def evaluate_holdout_grefer(
    *,
    common,
    model: HeteroLinkPredictionModel,
    mp_g: dgl.DGLHeteroGraph,
    user_train: Dict[int, List[int]],
    holdout: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    sample_map: Dict[int, List[int]],
    num_eval_negatives: int,
    seed: int,
    topk: int,
    user_to_idx: Dict[int, int],
    item_to_idx: Dict[int, int],
    device: torch.device,
    limit_users: int,
    log_every: int,
    split_name: str,
) -> Tuple[Dict[str, float], Dict[int, List[int]], Dict[int, List[Tuple[int, float]]], Dict[str, int]]:
    hr_at_1 = 0.0
    hr_at_5 = 0.0
    hr_at_10 = 0.0
    ndcg_at_5 = 0.0
    ndcg_at_10 = 0.0
    mrr_at_10 = 0.0
    valid_users = 0
    filtered_negatives = 0
    skipped_unmapped_user = 0
    skipped_unmapped_positive = 0
    processed_users = 0
    recommendations: Dict[int, List[int]] = {}
    scored_rows: Dict[int, List[Tuple[int, float]]] = {}

    started_at = time.time()
    all_user_ids = list(range(1, len(observed_items) + 1))
    if limit_users > 0:
        all_user_ids = all_user_ids[:limit_users]

    for user_id in all_user_ids:
        if not user_train.get(user_id) or not holdout.get(user_id):
            continue
        if user_id not in user_to_idx:
            skipped_unmapped_user += 1
            continue

        pos_item = int(holdout[user_id][0])
        if pos_item not in item_to_idx:
            skipped_unmapped_positive += 1
            continue

        rng = __import__("random").Random(seed + user_id)
        candidates = common.build_candidates(
            user_id=user_id,
            holdout=holdout,
            observed_items=observed_items,
            itemnum=itemnum,
            sample_map=sample_map,
            num_eval_negatives=num_eval_negatives,
            rng=rng,
        )
        mapped_candidates = [item_id for item_id in candidates if item_id in item_to_idx]
        filtered_negatives += len(candidates) - len(mapped_candidates)
        if pos_item not in mapped_candidates:
            skipped_unmapped_positive += 1
            continue

        user_idx = user_to_idx[user_id]
        item_indices = [item_to_idx[item_id] for item_id in mapped_candidates]
        scores = score_candidates(model, mp_g, user_idx, item_indices, device)
        ranked_pairs = sorted(zip(mapped_candidates, scores), key=lambda x: x[1], reverse=True)
        recommendations[user_id] = [item_id for item_id, _ in ranked_pairs[:topk]]
        scored_rows[user_id] = ranked_pairs[:topk]

        ranked_items = recommendations[user_id]
        valid_users += 1
        processed_users += 1
        if pos_item in ranked_items:
            rank = ranked_items.index(pos_item)
            if rank < 1:
                hr_at_1 += 1.0
            if rank < 5:
                hr_at_5 += 1.0
                ndcg_at_5 += 1.0 / torch.log2(torch.tensor(rank + 2.0)).item()
            if rank < 10:
                hr_at_10 += 1.0
                ndcg_at_10 += 1.0 / torch.log2(torch.tensor(rank + 2.0)).item()
                mrr_at_10 += 1.0 / (rank + 1.0)

        if log_every > 0 and processed_users % log_every == 0:
            elapsed = time.time() - started_at
            rate = elapsed / processed_users if processed_users else 0.0
            remaining = max(len(all_user_ids) - processed_users, 0) * rate
            print(
                f"[grefer-eval] split={split_name} processed={processed_users} "
                f"valid={valid_users} skipped_user={skipped_unmapped_user} "
                f"skipped_pos={skipped_unmapped_positive} "
                f"eta_sec={remaining:.1f}",
                flush=True,
            )

    if valid_users == 0:
        metrics = {
            "users": 0,
            "hr@1": 0.0,
            "hr@5": 0.0,
            "hr@10": 0.0,
            "ndcg@5": 0.0,
            "ndcg@10": 0.0,
            "mrr@10": 0.0,
        }
    else:
        metrics = {
            "users": valid_users,
            "hr@1": hr_at_1 / valid_users,
            "hr@5": hr_at_5 / valid_users,
            "hr@10": hr_at_10 / valid_users,
            "ndcg@5": ndcg_at_5 / valid_users,
            "ndcg@10": ndcg_at_10 / valid_users,
            "mrr@10": mrr_at_10 / valid_users,
        }

    extra_stats = {
        "processed_candidate_users": processed_users,
        "skipped_unmapped_user": skipped_unmapped_user,
        "skipped_unmapped_positive": skipped_unmapped_positive,
        "filtered_unmapped_candidates": filtered_negatives,
    }
    print(
        f"[grefer-eval] split={split_name} users={metrics['users']} "
        f"hr@10={metrics['hr@10']:.4f} ndcg@10={metrics['ndcg@10']:.4f} "
        f"mrr@10={metrics['mrr@10']:.4f}",
        flush=True,
    )
    return metrics, recommendations, scored_rows, extra_stats


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = Path(args.model_path).resolve()
    graph_dataset_dir = Path(args.graph_dataset_dir).resolve()
    grefer_data_dir = Path(args.grefer_data_dir).resolve()

    device = torch.device("cpu")
    if args.device != "cpu" and torch.cuda.is_available():
        device = torch.device("cuda")

    common = load_non_personalized_common(ROOT_DIR)
    dataset, observed_items = common.data_partition_from_txt(args.input_txt)
    sample_map = common.load_sample_file(args.sample_file)
    user_train, user_valid, user_test, _, itemnum = dataset

    mp_g = load_graph(graph_dataset_dir, args.grefer_dataset_name).to(device)
    user_to_idx, item_to_idx = load_id_maps(grefer_data_dir)
    model = build_model(
        mp_g=mp_g,
        model_path=model_path,
        device=device,
        emb_dim=args.emb_dim,
        hidden_dim=args.hidden_dim,
        out_dim=args.out_dim,
        link_pred_op=args.link_pred_op,
    )

    valid_metrics, _, _, valid_extra = evaluate_holdout_grefer(
        common=common,
        model=model,
        mp_g=mp_g,
        user_train=user_train,
        holdout=user_valid,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        topk=args.eval_topk,
        user_to_idx=user_to_idx,
        item_to_idx=item_to_idx,
        device=device,
        limit_users=args.limit_users,
        log_every=args.log_every,
        split_name="valid",
    )
    test_metrics, recommendations, scored_rows, test_extra = evaluate_holdout_grefer(
        common=common,
        model=model,
        mp_g=mp_g,
        user_train=user_train,
        holdout=user_test,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        topk=args.eval_topk,
        user_to_idx=user_to_idx,
        item_to_idx=item_to_idx,
        device=device,
        limit_users=args.limit_users,
        log_every=args.log_every,
        split_name="test",
    )

    eval_results_file = output_dir / "eval_results.txt"
    summary_file = output_dir / "training_summary.json"
    topk_file = output_dir / f"top{args.eval_topk}.txt"
    score_file = output_dir / f"top{args.eval_topk}_scores.csv"

    write_eval_results(eval_results_file, valid_metrics, test_metrics)
    write_recommendations(topk_file, recommendations)
    write_scores_csv(score_file, scored_rows)

    summary = build_summary(
        dataset=args.dataset,
        rec_model="grefer",
        input_txt=Path(args.input_txt).resolve(),
        sample_file=Path(args.sample_file).resolve(),
        eval_results_file=eval_results_file,
        eval_topk=args.eval_topk,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        model_path=model_path,
        valid_metrics=valid_metrics,
        test_metrics=test_metrics,
    )
    summary["g_refer"] = {
        "graph_dataset_dir": str(graph_dataset_dir),
        "grefer_data_dir": str(grefer_data_dir),
        "grefer_dataset_name": args.grefer_dataset_name,
        "device": str(device),
        "user_count_in_mapping": len(user_to_idx),
        "item_count_in_mapping": len(item_to_idx),
        "valid_extra": valid_extra,
        "test_extra": test_extra,
        "limit_users": args.limit_users,
    }
    write_summary(summary_file, summary)
    print(f"[grefer-eval] summary saved to {summary_file}", flush=True)


if __name__ == "__main__":
    main()
