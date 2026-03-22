import argparse
import json
import math
import os
import time
from typing import Dict, List, Tuple

import numpy as np
from tqdm import tqdm

from common import batch_iterator, data_partition_from_txt, evaluate_holdout, sigmoid_neg


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def sample_pos_neg_batch(
    batch_users: np.ndarray,
    user_train: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    rng: np.random.Generator,
) -> Tuple[np.ndarray, np.ndarray]:
    pos_items = np.empty(batch_users.shape[0], dtype=np.int64)
    neg_items = np.empty(batch_users.shape[0], dtype=np.int64)
    for idx, user_id in enumerate(batch_users.tolist()):
        positives = user_train[user_id]
        pos_items[idx] = positives[int(rng.integers(0, len(positives)))]
        while True:
            neg_item = int(rng.integers(1, itemnum + 1))
            if neg_item not in observed_items[user_id]:
                neg_items[idx] = neg_item
                break
    return pos_items, neg_items


def write_args(output_dir: str, args: argparse.Namespace) -> None:
    path = os.path.join(output_dir, "args.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(vars(args), f, indent=2, sort_keys=True)


def save_checkpoint(
    path: str,
    user_factors: np.ndarray,
    item_factors: np.ndarray,
    item_bias: np.ndarray,
    meta: Dict[str, float],
) -> None:
    parent_dir = os.path.dirname(path)
    if parent_dir:
        ensure_dir(parent_dir)
    np.savez(
        path,
        user_factors=user_factors.astype(np.float32),
        item_factors=item_factors.astype(np.float32),
        item_bias=item_bias.astype(np.float32),
        meta=json.dumps(meta, sort_keys=True),
    )


def format_log_metric(value: float) -> str:
    if isinstance(value, float) and math.isnan(value):
        return ""
    return f"{value:.6f}"


def train(args: argparse.Namespace) -> None:
    ensure_dir(args.output_dir)
    write_args(args.output_dir, args)

    dataset, observed_items = data_partition_from_txt(args.input_txt)
    user_train, user_valid, user_test, usernum, itemnum = dataset
    train_users = np.asarray(
        [user_id for user_id in range(1, usernum + 1) if user_train.get(user_id)],
        dtype=np.int64,
    )
    if train_users.size == 0:
        raise ValueError(f"No trainable users found in {args.input_txt}")

    rng = np.random.default_rng(args.seed)
    user_factors = rng.normal(0.0, 0.05, size=(usernum + 1, args.hidden_units)).astype(np.float32)
    item_factors = rng.normal(0.0, 0.05, size=(itemnum + 1, args.hidden_units)).astype(np.float32)
    item_bias = np.zeros(itemnum + 1, dtype=np.float32)
    user_factors[0] = 0.0
    item_factors[0] = 0.0

    log_path = os.path.join(args.output_dir, "log.txt")
    best_valid_ndcg = -1.0
    best_checkpoint_path = args.checkpoint_path
    start_time = time.time()

    with open(log_path, "w", encoding="utf-8") as log_f:
        log_f.write("epoch\tloss\tvalid_ndcg\tvalid_hr\ttest_ndcg\ttest_hr\tvalid_users\n")
        for epoch in range(1, args.num_epochs + 1):
            rng.shuffle(train_users)
            epoch_loss = 0.0
            num_batches = max(1, math.ceil(train_users.shape[0] / args.batch_size))
            progress = tqdm(
                batch_iterator(train_users, args.batch_size),
                total=num_batches,
                desc=f"mf epoch {epoch}/{args.num_epochs}",
                unit="batch",
            )
            for batch_users in progress:
                pos_items, neg_items = sample_pos_neg_batch(
                    batch_users=batch_users,
                    user_train=user_train,
                    observed_items=observed_items,
                    itemnum=itemnum,
                    rng=rng,
                )
                user_vecs = user_factors[batch_users]
                pos_vecs = item_factors[pos_items]
                neg_vecs = item_factors[neg_items]

                x_uij = item_bias[pos_items] - item_bias[neg_items] + np.sum(
                    user_vecs * (pos_vecs - neg_vecs),
                    axis=1,
                )
                neg_sigmoid = sigmoid_neg(x_uij)
                batch_loss = np.logaddexp(0.0, -x_uij).mean()
                epoch_loss += float(batch_loss) * batch_users.shape[0]

                user_updates = args.lr * (neg_sigmoid[:, None] * (pos_vecs - neg_vecs) - args.l2_emb * user_vecs)
                pos_updates = args.lr * (neg_sigmoid[:, None] * user_vecs - args.l2_emb * pos_vecs)
                neg_updates = args.lr * (-neg_sigmoid[:, None] * user_vecs - args.l2_emb * neg_vecs)
                pos_bias_updates = args.lr * (neg_sigmoid - args.l2_emb * item_bias[pos_items])
                neg_bias_updates = args.lr * (-neg_sigmoid - args.l2_emb * item_bias[neg_items])

                np.add.at(user_factors, batch_users, user_updates)
                np.add.at(item_factors, pos_items, pos_updates)
                np.add.at(item_factors, neg_items, neg_updates)
                np.add.at(item_bias, pos_items, pos_bias_updates)
                np.add.at(item_bias, neg_items, neg_bias_updates)
                user_factors[0] = 0.0
                item_factors[0] = 0.0
                item_bias[0] = 0.0

                progress.set_postfix(loss=f"{batch_loss:.4f}")

            avg_epoch_loss = epoch_loss / max(1, train_users.shape[0])
            valid_ndcg = math.nan
            valid_hr = math.nan
            test_ndcg = math.nan
            test_hr = math.nan
            valid_users = 0
            should_eval = (epoch % args.eval_every == 0) or (epoch == args.num_epochs)
            if should_eval:
                valid_ndcg, valid_hr, valid_users = evaluate_holdout(
                    user_factors=user_factors,
                    item_factors=item_factors,
                    item_bias=item_bias,
                    user_train=user_train,
                    holdout=user_valid,
                    observed_items=observed_items,
                    itemnum=itemnum,
                    rng=np.random.default_rng(args.seed + epoch),
                    topk=args.eval_topk,
                    num_eval_negatives=args.num_eval_negatives,
                )
                test_ndcg, test_hr, _ = evaluate_holdout(
                    user_factors=user_factors,
                    item_factors=item_factors,
                    item_bias=item_bias,
                    user_train=user_train,
                    holdout=user_test,
                    observed_items=observed_items,
                    itemnum=itemnum,
                    rng=np.random.default_rng(args.seed + 10_000 + epoch),
                    topk=args.eval_topk,
                    num_eval_negatives=args.num_eval_negatives,
                )
                if valid_ndcg >= best_valid_ndcg:
                    best_valid_ndcg = valid_ndcg
                    save_checkpoint(
                        best_checkpoint_path,
                        user_factors,
                        item_factors,
                        item_bias,
                        meta={
                            "dataset": args.dataset,
                            "epoch": epoch,
                            "lr": args.lr,
                            "hidden_units": args.hidden_units,
                            "l2_emb": args.l2_emb,
                            "train_dir": args.train_dir,
                            "elapsed_seconds": time.time() - start_time,
                            "valid_ndcg": valid_ndcg,
                            "valid_hr": valid_hr,
                            "test_ndcg": test_ndcg,
                            "test_hr": test_hr,
                        },
                    )

            if should_eval:
                log_f.write(
                    f"{epoch}\t{avg_epoch_loss:.6f}\t{format_log_metric(valid_ndcg)}\t{format_log_metric(valid_hr)}\t"
                    f"{format_log_metric(test_ndcg)}\t{format_log_metric(test_hr)}\t{valid_users}\n"
                )
                log_f.flush()
                print(
                    "epoch=%d loss=%.6f valid_ndcg=%.4f valid_hr=%.4f test_ndcg=%.4f test_hr=%.4f"
                    % (epoch, avg_epoch_loss, valid_ndcg, valid_hr, test_ndcg, test_hr)
                )
            else:
                print(f"epoch={epoch} loss={avg_epoch_loss:.6f}")

    if not os.path.exists(best_checkpoint_path):
        save_checkpoint(
            best_checkpoint_path,
            user_factors,
            item_factors,
            item_bias,
            meta={
                "dataset": args.dataset,
                "epoch": args.num_epochs,
                "lr": args.lr,
                "hidden_units": args.hidden_units,
                "l2_emb": args.l2_emb,
                "train_dir": args.train_dir,
                "elapsed_seconds": time.time() - start_time,
            },
        )
    print(f"[mf-train] checkpoint saved to {best_checkpoint_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a lightweight BPR-MF recommender.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--checkpoint_path", required=True)
    parser.add_argument("--train_dir", default="lr0.0005")
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=0.0005)
    parser.add_argument("--hidden_units", type=int, default=64)
    parser.add_argument("--num_epochs", type=int, default=100)
    parser.add_argument("--l2_emb", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--eval_every", type=int, default=10)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    return parser.parse_args()


if __name__ == "__main__":
    train(parse_args())
