import argparse
import csv
import os
import sys

import numpy as np
import tensorflow.compat.v1 as tf
from tqdm import tqdm

from common import BERT4REC_ROOT, data_partition_from_txt, load_sample_map

tf.disable_v2_behavior()


class _CompatLayers:
    @staticmethod
    def dense(inputs, units, activation=None, kernel_initializer=None, name=None):
        layer = tf.keras.layers.Dense(
            units=units,
            activation=activation,
            kernel_initializer=kernel_initializer,
            name=name,
        )
        return layer(inputs)


if not hasattr(tf, "layers") or not hasattr(tf.layers, "dense"):
    tf.layers = _CompatLayers()

if str(BERT4REC_ROOT) not in sys.path:
    sys.path.insert(0, str(BERT4REC_ROOT))

import modeling  # noqa: E402
import pickle  # noqa: E402


def gather_indexes(sequence_tensor, positions):
    sequence_shape = modeling.get_shape_list(sequence_tensor, expected_rank=3)
    batch_size = sequence_shape[0]
    seq_length = sequence_shape[1]
    width = sequence_shape[2]

    flat_offsets = tf.reshape(tf.range(0, batch_size, dtype=tf.int32) * seq_length, [-1, 1])
    flat_positions = tf.reshape(positions + flat_offsets, [-1])
    flat_sequence_tensor = tf.reshape(sequence_tensor, [batch_size * seq_length, width])
    return tf.gather(flat_sequence_tensor, flat_positions)


def build_log_probs_graph(bert_config):
    input_ids = tf.placeholder(tf.int32, [None, bert_config.max_position_embeddings], name="input_ids")
    input_mask = tf.placeholder(tf.int32, [None, bert_config.max_position_embeddings], name="input_mask")
    masked_lm_positions = tf.placeholder(tf.int32, [None, 1], name="masked_lm_positions")

    model = modeling.BertModel(
        config=bert_config,
        is_training=False,
        input_ids=input_ids,
        input_mask=input_mask,
        token_type_ids=None,
        use_one_hot_embeddings=False,
    )

    masked_input = gather_indexes(model.get_sequence_output(), masked_lm_positions)
    with tf.variable_scope("cls/predictions"):
        with tf.variable_scope("transform"):
            masked_input = tf.layers.dense(
                masked_input,
                units=bert_config.hidden_size,
                activation=modeling.get_activation(bert_config.hidden_act),
                kernel_initializer=modeling.create_initializer(bert_config.initializer_range),
            )
            masked_input = modeling.layer_norm(masked_input)

        output_bias = tf.get_variable(
            "output_bias",
            shape=[model.get_embedding_table().shape[0]],
            initializer=tf.zeros_initializer(),
        )
        logits = tf.matmul(masked_input, model.get_embedding_table(), transpose_b=True)
        logits = tf.nn.bias_add(logits, output_bias)
        log_probs = tf.nn.log_softmax(logits, axis=-1)

    return {
        "input_ids": input_ids,
        "input_mask": input_mask,
        "masked_lm_positions": masked_lm_positions,
        "log_probs": log_probs,
    }


def build_user_batch(user_ids, dataset, vocab, max_seq_length):
    train, valid, test, _, _ = dataset
    mask_token_id = vocab.token_to_ids["[MASK]"]

    seq_batch = []
    mask_batch = []
    pos_batch = []
    effective_users = []

    for user_id in user_ids:
        if not train.get(user_id) or not test.get(user_id):
            continue

        seq = np.zeros([max_seq_length], dtype=np.int32)
        mask = np.zeros([max_seq_length], dtype=np.int32)
        mask_pos = max_seq_length - 1
        seq[mask_pos] = mask_token_id
        mask[mask_pos] = 1

        idx = mask_pos - 1
        if valid.get(user_id):
            token_id = vocab.token_to_ids.get(f"item_{valid[user_id][0]}")
            if token_id is not None and idx >= 0:
                seq[idx] = token_id
                mask[idx] = 1
                idx -= 1
        for item_id in reversed(train[user_id]):
            token_id = vocab.token_to_ids.get(f"item_{item_id}")
            if token_id is None or idx < 0:
                continue
            seq[idx] = token_id
            mask[idx] = 1
            idx -= 1
            if idx < 0:
                break

        seq_batch.append(seq)
        mask_batch.append(mask)
        pos_batch.append([mask_pos])
        effective_users.append(user_id)

    if not effective_users:
        return None

    return {
        "user_ids": effective_users,
        "input_ids": np.asarray(seq_batch, dtype=np.int32),
        "input_mask": np.asarray(mask_batch, dtype=np.int32),
        "masked_lm_positions": np.asarray(pos_batch, dtype=np.int32),
    }


def build_candidates(user_id, dataset, sample_map, itemnum, num_sampled_negatives, rng):
    train, valid, test, _, _ = dataset
    rated = set(train[user_id])
    rated.update(valid[user_id])
    rated.update(test[user_id])
    rated.add(0)

    candidates = []
    if test[user_id]:
        candidates.append(test[user_id][0])

    if user_id in sample_map:
        for item_id in sample_map[user_id]:
            if item_id not in rated:
                candidates.append(item_id)
    else:
        sampled = set()
        max_available = max(0, itemnum - len(rated) + (1 if test[user_id] else 0))
        target = min(num_sampled_negatives, max_available)
        max_attempts = max(1000, target * 20)
        attempts = 0
        while len(sampled) < target and attempts < max_attempts:
            item_id = int(rng.randint(1, itemnum + 1))
            if item_id not in rated and item_id not in sampled:
                sampled.add(item_id)
            attempts += 1
        candidates.extend(sorted(sampled))

    return candidates


def parse_args():
    parser = argparse.ArgumentParser(description="Generate sampled top-k recommendations from a trained BERT4Rec checkpoint.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--state_dict_path", required=True, help="BERT4Rec checkpoint directory.")
    parser.add_argument("--bert_config_file", required=True)
    parser.add_argument("--vocab_file", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--score_output_file", required=True)
    parser.add_argument("--sample_file", default="")
    parser.add_argument("--num_sampled_negatives", type=int, default=100)
    parser.add_argument("--topk", type=int, default=10)
    parser.add_argument("--batch_size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main():
    args = parse_args()
    dataset = data_partition_from_txt(args.input_txt)
    train, valid, test, usernum, itemnum = dataset
    sample_map = load_sample_map(args.sample_file)
    rng = np.random.RandomState(args.seed)

    with open(args.vocab_file, "rb") as f:
        vocab = pickle.load(f)

    bert_config = modeling.BertConfig.from_json_file(args.bert_config_file)
    max_seq_length = int(bert_config.max_position_embeddings)

    tf.reset_default_graph()
    graph_tensors = build_log_probs_graph(bert_config)
    saver = tf.train.Saver()
    latest_checkpoint = tf.train.latest_checkpoint(args.state_dict_path)
    if not latest_checkpoint:
        raise FileNotFoundError(f"no checkpoint found in {args.state_dict_path}")

    recommendations = {}
    recommendation_scores = {}

    session_config = tf.ConfigProto()
    session_config.gpu_options.allow_growth = True

    user_ids = list(range(1, usernum + 1))
    with tf.Session(config=session_config) as sess:
        saver.restore(sess, latest_checkpoint)

        for start_idx in tqdm(range(0, len(user_ids), args.batch_size), desc="bert4rec_recommend", unit="batch"):
            batch = build_user_batch(user_ids[start_idx : start_idx + args.batch_size], dataset, vocab, max_seq_length)
            if batch is None:
                continue

            log_probs = sess.run(
                graph_tensors["log_probs"],
                feed_dict={
                    graph_tensors["input_ids"]: batch["input_ids"],
                    graph_tensors["input_mask"]: batch["input_mask"],
                    graph_tensors["masked_lm_positions"]: batch["masked_lm_positions"],
                },
            )

            for row_idx, user_id in enumerate(batch["user_ids"]):
                candidates = build_candidates(user_id, dataset, sample_map, itemnum, args.num_sampled_negatives, rng)
                if not candidates:
                    continue

                scored_rows = []
                for item_id in candidates:
                    token_id = vocab.token_to_ids.get(f"item_{item_id}")
                    if token_id is None or token_id >= log_probs.shape[1]:
                        continue
                    scored_rows.append((item_id, float(log_probs[row_idx, 0, token_id])))

                if not scored_rows:
                    continue

                scored_rows.sort(key=lambda row: row[1], reverse=True)
                top_rows = scored_rows[: args.topk]
                recommendations[user_id] = [item_id for item_id, _ in top_rows]
                recommendation_scores[user_id] = top_rows

    os.makedirs(os.path.dirname(args.output_file) or ".", exist_ok=True)
    with open(args.output_file, "w", encoding="utf-8") as f:
        for user_id in sorted(recommendations):
            item_text = " ".join(str(item_id) for item_id in recommendations[user_id])
            f.write(f"{user_id}\t{item_text}\n")
    print(f"[bert4rec-recommend] recommendation results saved to {args.output_file}")

    os.makedirs(os.path.dirname(args.score_output_file) or ".", exist_ok=True)
    with open(args.score_output_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "item_id", "score", "rank"])
        for user_id in sorted(recommendation_scores):
            for rank, (item_id, score) in enumerate(recommendation_scores[user_id], start=1):
                writer.writerow([user_id, item_id, f"{score:.10f}", rank])
    print(f"[bert4rec-recommend] recommendation scores saved to {args.score_output_file}")


if __name__ == "__main__":
    main()
