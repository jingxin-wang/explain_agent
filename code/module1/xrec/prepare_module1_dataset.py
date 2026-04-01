import argparse
import csv
import json
import pickle
from collections import defaultdict
from pathlib import Path


def load_histories(input_txt: Path):
    user_history = defaultdict(list)
    usernum = 0
    itemnum = 0
    with input_txt.open("r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            user_text, item_text = line.split()
            user_id = int(user_text)
            item_id = int(item_text)
            user_history[user_id].append(item_id)
            usernum = max(usernum, user_id)
            itemnum = max(itemnum, item_id)
    return user_history, usernum, itemnum


def split_histories(user_history, usernum):
    user_train = {}
    user_valid = {}
    user_test = {}
    for user_id in range(1, usernum + 1):
        items = list(user_history.get(user_id, []))
        if len(items) < 3:
            user_train[user_id] = items
            user_valid[user_id] = []
            user_test[user_id] = []
            continue
        user_train[user_id] = items[:-2]
        user_valid[user_id] = [items[-2]]
        user_test[user_id] = [items[-1]]
    return user_train, user_valid, user_test


def write_interactions(path: Path, rows) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user", "item"])
        for user_id, items in rows:
            for item_id in items:
                writer.writerow([user_id - 1, item_id - 1])
                count += 1
    return count


def build_neighbors(split_map, usernum, itemnum):
    user_nb = [[] for _ in range(usernum)]
    item_nb = [[] for _ in range(itemnum)]
    for user_id in range(1, usernum + 1):
        for item_id in split_map.get(user_id, []):
            user_idx = user_id - 1
            item_idx = item_id - 1
            user_nb[user_idx].append(item_idx)
            item_nb[item_idx].append(user_idx)
    return user_nb, item_nb


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare module1 leave-one-out data for XRec encoder training.")
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--output_dir", required=True)
    args = parser.parse_args()

    input_txt = Path(args.input_txt).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    user_history, usernum, itemnum = load_histories(input_txt)
    user_train, user_valid, user_test = split_histories(user_history, usernum)

    total_count = write_interactions(
        output_dir / "total.csv",
        ((user_id, user_history.get(user_id, [])) for user_id in range(1, usernum + 1)),
    )
    train_count = write_interactions(
        output_dir / "total_trn.csv",
        ((user_id, user_train.get(user_id, [])) for user_id in range(1, usernum + 1)),
    )
    valid_count = write_interactions(
        output_dir / "total_val.csv",
        ((user_id, user_valid.get(user_id, [])) for user_id in range(1, usernum + 1)),
    )
    test_count = write_interactions(
        output_dir / "total_tst.csv",
        ((user_id, user_test.get(user_id, [])) for user_id in range(1, usernum + 1)),
    )

    trn_user_nb, trn_item_nb = build_neighbors(user_train, usernum, itemnum)
    val_user_nb, val_item_nb = build_neighbors(user_valid, usernum, itemnum)
    tst_user_nb, tst_item_nb = build_neighbors(user_test, usernum, itemnum)
    para_dict = {
        "trn_user_nb": trn_user_nb,
        "trn_item_nb": trn_item_nb,
        "val_user_nb": val_user_nb,
        "val_item_nb": val_item_nb,
        "tst_user_nb": tst_user_nb,
        "tst_item_nb": tst_item_nb,
        "user_num": usernum,
        "item_num": itemnum,
    }
    with (output_dir / "para_dict.pickle").open("wb") as f:
        pickle.dump(para_dict, f)

    metadata = {
        "input_txt": str(input_txt),
        "user_num": usernum,
        "item_num": itemnum,
        "total_interactions": total_count,
        "train_interactions": train_count,
        "valid_interactions": valid_count,
        "test_interactions": test_count,
        "id_base": {
            "module1": 1,
            "xrec": 0,
        },
    }
    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"[xrec-prepare] users={usernum} items={itemnum} "
        f"train={train_count} valid={valid_count} test={test_count}"
    )
    print(f"[xrec-prepare] output_dir={output_dir}")


if __name__ == "__main__":
    main()
