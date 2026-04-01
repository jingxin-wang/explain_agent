import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import torch


REPO_ROOT = Path(__file__).resolve().parents[3]
S3REC_ROOT = REPO_ROOT / "comparison" / "recommendation_accuracy_baselines" / "traditional_recommendation" / "S3Rec"

if str(S3REC_ROOT) not in sys.path:
    sys.path.insert(0, str(S3REC_ROOT))

from utils import generate_rating_matrix_test, generate_rating_matrix_valid  # noqa: E402


def load_user_sequences(interaction_txt):
    user_histories = defaultdict(list)
    max_item = 0
    with open(interaction_txt, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            user_id = int(parts[0])
            item_id = int(parts[1])
            user_histories[user_id].append(item_id)
            if item_id > max_item:
                max_item = item_id

    if not user_histories:
        raise ValueError(f"no interactions found in {interaction_txt}")

    user_ids = sorted(user_histories)
    user_sequences = [user_histories[user_id] for user_id in user_ids]
    return user_ids, user_sequences, max_item


def load_sample_map(sample_file):
    sample_map = {}
    if not sample_file:
        return sample_map
    with open(sample_file, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            parts = line.split()
            user_id = int(parts[0])
            sample_map[user_id] = [int(item_id) for item_id in parts[1:]]
    return sample_map


def build_sample_seq(user_ids, sample_map):
    return [list(sample_map.get(user_id, [])) for user_id in user_ids]


def build_split_dicts(user_ids, user_sequences):
    train = {}
    valid = {}
    test = {}
    for user_id, items in zip(user_ids, user_sequences):
        if len(items) < 3:
            train[user_id] = list(items)
            valid[user_id] = []
            test[user_id] = []
        else:
            train[user_id] = list(items[:-2])
            valid[user_id] = [items[-2]]
            test[user_id] = [items[-1]]
    return train, valid, test


def parse_device(device):
    device = str(device).strip().lower()
    if device == "cpu":
        return {"no_cuda": True, "gpu_id": "0", "torch_device": torch.device("cpu")}

    if not torch.cuda.is_available():
        return {"no_cuda": True, "gpu_id": "0", "torch_device": torch.device("cpu")}

    if device.startswith("cuda:"):
        gpu_id = device.split(":", 1)[1]
    else:
        gpu_id = "0"
    return {"no_cuda": False, "gpu_id": gpu_id, "torch_device": torch.device(f"cuda:{gpu_id}")}


def build_runtime_args(cli_args, max_item, num_users, train_matrix, checkpoint_path):
    device_info = parse_device(cli_args.device)
    output_dir = os.path.abspath(cli_args.output_dir)
    checkpoint_path = os.path.abspath(checkpoint_path)
    log_file = os.path.join(output_dir, "train_log.txt")
    return SimpleNamespace(
        data_name=cli_args.dataset,
        model_name="Finetune_sample",
        hidden_size=cli_args.hidden_units,
        num_hidden_layers=cli_args.num_blocks,
        num_attention_heads=cli_args.num_heads,
        hidden_act="gelu",
        attention_probs_dropout_prob=cli_args.dropout_rate,
        hidden_dropout_prob=cli_args.dropout_rate,
        initializer_range=0.02,
        max_seq_length=cli_args.maxlen,
        lr=cli_args.lr,
        batch_size=cli_args.batch_size,
        epochs=cli_args.num_epochs,
        no_cuda=device_info["no_cuda"],
        log_freq=1,
        seed=cli_args.seed,
        weight_decay=cli_args.l2_emb,
        adam_beta1=0.9,
        adam_beta2=0.999,
        gpu_id=device_info["gpu_id"],
        torch_device=device_info["torch_device"],
        cuda_condition=(not device_info["no_cuda"]) and torch.cuda.is_available(),
        item_size=max_item + 2,
        mask_id=max_item + 1,
        attribute_size=1,
        item2attribute={},
        train_matrix=train_matrix,
        checkpoint_path=checkpoint_path,
        log_file=log_file,
        output_dir=output_dir,
        user_count=num_users,
    )


def load_state_dict_flex(path):
    state = torch.load(path, map_location="cpu")
    if isinstance(state, dict):
        if "state_dict" in state and isinstance(state["state_dict"], dict):
            return state["state_dict"]
        if "model" in state and isinstance(state["model"], dict):
            return state["model"]
    return state


def build_rating_matrices(user_sequences, max_item):
    num_users = len(user_sequences)
    num_items = max_item + 2
    valid_matrix = generate_rating_matrix_valid(user_sequences, num_users, num_items)
    test_matrix = generate_rating_matrix_test(user_sequences, num_users, num_items)
    return valid_matrix, test_matrix


def maybe_load_pretrained(model, pretrained_path):
    pretrained_path = str(pretrained_path or "").strip()
    if not pretrained_path:
        return ""
    if not os.path.exists(pretrained_path):
        return ""
    state_dict = load_state_dict_flex(pretrained_path)
    model.load_state_dict(state_dict, strict=False)
    return os.path.abspath(pretrained_path)


def dump_summary(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
