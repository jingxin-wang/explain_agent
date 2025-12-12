import argparse
import glob
import math
import os

import pandas as pd
from tqdm import tqdm

from call_llm_local import call_llm_no_image

cn_template = {
    "explain": """某推荐系统向某用户推荐了某物品，已知该用户的历史交互记录。结合用户的历史交互记录以及你学习过的物品特征，解释为什么向该用户推荐该物品，重点说明该物品与用户历史行为之间的关联，解释要简洁客观，不要有多余的句子。
推荐物品：{item_title}
用户历史交互记录：{history}
用中文回答我。"""
}

en_template = {
    "explain": """The recommendation system suggested this item to the user based on their historical interactions. Explain why this item was recommended by combining the user's past interaction records and the learned item features, focusing on the relevance between this item and the user's history. Keep the explanation concise and objective, avoiding unnecessary sentences.
Recommended item: "{item_title}"
User's historical interaction records: "{history}"
Answer me in English."""
}


def top_ids_by_pct(all_ids, pct):
    """按升序选前 pct% 的 ID，返回 set。"""
    all_sorted = sorted(all_ids)
    n = len(all_sorted)
    if pct >= 100:
        keep_n = n
    else:
        keep_n = math.ceil(n * max(0.0, pct) / 100.0)
    kept = set(all_sorted[:keep_n])
    print(f"[Top Filter] total={n}, keep_pct={pct}%, keep_count={keep_n}, "
          f"max_kept={(max(kept) if kept else None)}")
    return kept


def get_explain(args):
    # 目录 & 输出配置
    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)
    final_output_file = os.path.join(output_dir, "recommend_explain.csv")
    output_file_prefix = os.path.join(output_dir, "recommend_explain")
    output_file_extension = ".csv"
    batch_size = args.batch_size

    # 仅合并模式
    if args.combine:
        pattern = f"{output_dir}/recommend_explain*{output_file_extension}"
        temp_files = sorted(glob.glob(pattern))
        if not temp_files:
            print("No recommend explain files were found to combine.")
            return
        combined_df = pd.concat([pd.read_csv(f) for f in temp_files], ignore_index=True)
        combined_df.to_csv(final_output_file, index=False)
        print(f"Combined {len(temp_files)} files into {final_output_file}")
        for f in temp_files:
            os.remove(f)
        print("Temporary files deleted.")
        return

    # 基础文件
    meta_item_file = "data/meta_item.csv"
    history_file = "data/history.csv"
    # 形如：
    # 1\t391 191 1445 1443 107 3684 852 1924 1674 1483
    # 2\t347 2214 784 1224 3868 687 688 3915 3892 1179
    recommendation_file = "data/amazon_industrial_and_scientific_top10.txt"

    # 读取数据
    meta_item_df = pd.read_csv(meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].to_dict("index")
    all_item_ids = set(meta_items.keys())

    user_hist = {}
    with open(history_file, "r") as f:
        next(f)  # 跳过表头
        for line in f:
            user_id_str, items_str = line.split()
            items = [int(x) for x in items_str.split(",") if x]
            user_hist[int(user_id_str)] = items
    all_user_ids = set(user_hist.keys())

    user_recommend_items = {}
    with open(recommendation_file, "r") as f:
        for line in f:
            user_id_str, items_str = line.split("\t")
            items = [int(x) for x in items_str.split(" ") if x]
            user_recommend_items[int(user_id_str)] = items

    # Top 过滤
    print("[Top Filter] users:", end=" ")
    kept_user_ids = top_ids_by_pct(all_user_ids, args.user_top_pct)
    print("[Top Filter] items:", end=" ")
    kept_item_ids = top_ids_by_pct(all_item_ids, args.item_top_pct)

    # 生成解释：对每位“Top 用户”，对其推荐列表中的全部（最多 10 个）候选逐条生成
    explain_df = pd.DataFrame(columns=["user_id", "item_id", "have_review", "explain"])
    file_counter = 1
    processed = 0

    # 为更稳定的遍历顺序，对 kept_user_ids 升序
    kept_users_sorted = sorted(kept_user_ids)

    pbar = tqdm(kept_users_sorted, total=len(kept_users_sorted))
    for user_id in pbar:
        items = user_hist.get(user_id, [])
        if not items:
            continue

        # 历史：去掉最后一次交互
        user_hist_no_last = items[:-1]
        last_item_id = items[-1] if items else None

        # 历史标题（仅保留存在于 meta 且在 Top 物品集合中的）
        user_hist_no_last_titles = [
            meta_items[x]["title"]
            for x in user_hist_no_last
            if (x in meta_items) and (x in kept_item_ids)
        ]

        # 推荐列表（最多 10 个），仅保留 Top 物品集合中的，并要求存在元数据
        rec_list = user_recommend_items.get(user_id, [])[:10]
        candidates = [it for it in rec_list if (it in kept_item_ids and it in meta_items)]
        if not candidates:
            continue

        # 逐条候选生成解释
        for item_id in candidates:
            item_title = meta_items[item_id]["title"]
            prompt = en_template["explain"].format(
                item_title=item_title,
                history=str(user_hist_no_last_titles)
            )
            explain = call_llm_no_image(prompt)

            have_review = (last_item_id is not None) and (item_id == last_item_id)
            explain_df.loc[len(explain_df)] = [user_id, item_id, have_review, explain]
            processed += 1

            # 分批落盘
            if (processed % batch_size) == 0:
                file_path = f"{output_file_prefix}{file_counter}{output_file_extension}"
                explain_df.to_csv(file_path, index=False)
                print(f"Saved {len(explain_df)} explanations to {file_path}")
                explain_df = pd.DataFrame(columns=["user_id", "item_id", "have_review", "explain"])
                file_counter += 1

    # 收尾写盘
    if not explain_df.empty:
        file_path = f"{output_file_prefix}{file_counter}{output_file_extension}"
        explain_df.to_csv(file_path, index=False)
        print(f"Saved remaining {len(explain_df)} explanations to {file_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    # Top 过滤（按升序 ID 取前 X%）
    parser.add_argument("--user_top_pct", type=float, default=100.0,
                        help="仅保留用户 ID 升序前 X%% 的用户（默认 100 表示不过滤）")
    parser.add_argument("--item_top_pct", type=float, default=100.0,
                        help="仅保留物品 ID 升序前 X%% 的物品（默认 100 表示不过滤）")

    # 生成与合并
    parser.add_argument("--batch_size", type=int, default=200)
    parser.add_argument("--combine", action="store_true", default=False)

    args = parser.parse_args()
    get_explain(args)
