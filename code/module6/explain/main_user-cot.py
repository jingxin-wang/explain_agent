import argparse
import math
import os
import re
from typing import Dict, List

import pandas as pd
from tqdm import tqdm

from call_llm_local import call_llm_no_image

cn_template = {
    "explain": """某推荐系统向某用户推荐了某物品，已知该用户的历史交互记录。结合用户的历史交互记录以及你学习过的用户的决策逻辑，解释为什么向该用户推荐该物品，重点说明该物品与用户历史行为之间的关联，解释要简洁客观，不要有多余的句子。
推荐物品：{item_title}
用户历史交互记录：{history}
用中文回答我。只返回一行，且以“answer: ”开头，不要输出任何推理过程或其他多余文本。"""
}

en_template = {
    "explain": """The recommendation system suggested this item to the user based on their historical interactions. Explain why this item was recommended by combining the user's past interaction records and decision-making logic focusing on the relevance between this item and the user's history. Keep the explanation concise and objective, avoiding unnecessary sentences.
Recommended item: "{item_title}"
User's historical interaction records: "{history}"
Return ONLY one line starting with 'answer: ' followed by the explanation. Do NOT include any chain-of-thought, analysis, or extra text."""
}

# -------------------------
# 仅截取 answer 的工具函数
# -------------------------
def extract_answer(text: str) -> str:
    """
    从模型返回中提取 'answer: ...' 的内容。
    兼容大小写、可选空格、可选引号、跨行。
    若未检出，则返回清理后的原文本（去头尾空白与包裹引号）。
    """
    if text is None:
        return ""

    s = str(text).strip()

    patterns = [
        r'(?is)\banswer\s*:\s*"(.*?)"\s*\Z',   # answer: "xxxx"
        r'(?is)\banswer\s*:\s*(.+)\Z',         # answer: xxxx（直到文本结束）
        r'(?is)\bfinal\s*answer\s*:\s*"(.*?)"\s*\Z',
        r'(?is)\bfinal\s*answer\s*:\s*(.+)\Z',
    ]

    for pat in patterns:
        m = re.search(pat, s)
        if m:
            ans = m.group(1).strip()
            if len(ans) >= 2 and ((ans[0] == ans[-1] == '"') or (ans[0] == ans[-1] == "'")):
                ans = ans[1:-1].strip()
            return ans

    # 回退：去掉可能的推理前缀
    s = re.sub(r'(?is)\b(chain\s*of\s*thought|analysis|reasoning)\s*:\s*.*?(?=\n|$)', '', s).strip()
    if '\n' in s:
        lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        s = lines[-1] if lines else s
    if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
        s = s[1:-1].strip()
    return s


# -------------------------
# Top 过滤工具函数
# -------------------------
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


def _append_rows_to_csv(csv_path: str, rows: List[Dict], header_cols: List[str]):
    """
    追加写入 CSV：
    - 若文件不存在或为空 -> 写 header
    - 否则 -> 追加不写 header
    """
    if not rows:
        return
    df = pd.DataFrame(rows, columns=header_cols)
    need_header = (not os.path.exists(csv_path)) or (os.path.getsize(csv_path) == 0)
    df.to_csv(csv_path, index=False, mode="a", header=need_header, encoding="utf-8")


# ====================================================
#                     主逻辑（按上面代码对齐）
# ====================================================
def get_explain(args):
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)

    batch_size = args.batch_size
    num_generations = max(1, int(args.num_generations))

    meta_item_file = "data/meta_item.csv"
    history_file = "data/history.csv"
    recommendation_file = "data/amazon_industrial_and_scientific_top10.txt"

    # 读取元数据
    meta_item_df = pd.read_csv(meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].to_dict("index")
    all_item_ids = set(meta_items.keys())

    # 读取历史
    user_hist: Dict[int, List[int]] = {}
    with open(history_file, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            user_id_str, items_str = line.split()
            items = [int(x) for x in items_str.split(",") if x]
            user_hist[int(user_id_str)] = items
    all_user_ids = set(user_hist.keys())

    # 读取推荐列表（每行 user_id \t item1 item2 ...）
    user_recommend_items: Dict[int, List[int]] = {}
    with open(recommendation_file, "r", encoding="utf-8") as f:
        for line in f:
            user_id_str, items_str = line.split("\t")
            items = [int(x) for x in items_str.split(" ") if x]
            user_recommend_items[int(user_id_str)] = items

    # Top 过滤
    print("[Top Filter] users:", end=" ")
    kept_user_ids = top_ids_by_pct(all_user_ids, args.user_top_pct)
    print("[Top Filter] items:", end=" ")
    kept_item_ids = top_ids_by_pct(all_item_ids, args.item_top_pct)

    kept_users_sorted = sorted(kept_user_ids)

    # 输出列（与上面代码一致）
    cols = ["user_id", "item_id", "have_review", "explain", "history", "item_title"]

    total_rows_all = 0
    total_llm_calls_all = 0

    # ====== 关键：生成 num_generations 个独立文件 ======
    for gen_idx in range(1, num_generations + 1):
        out_file = os.path.join(output_dir, f"recommend_explain_gen{gen_idx}.csv")

        # 覆盖旧文件
        if os.path.exists(out_file):
            os.remove(out_file)

        rows_buffer: List[Dict] = []
        rows_this_gen = 0
        llm_calls_this_gen = 0

        pbar = tqdm(kept_users_sorted, total=len(kept_users_sorted),
                    desc=f"Gen {gen_idx}/{num_generations}")
        for user_id in pbar:
            items = user_hist.get(user_id, [])
            if not items:
                continue

            user_hist_no_last = items[:-1]
            last_item_id = items[-1] if items else None

            user_hist_no_last_titles = [
                meta_items[x]["title"]
                for x in user_hist_no_last
                if (x in meta_items) and (x in kept_item_ids)
            ]

            # 与上面代码一致：取 top10 候选并逐个生成
            rec_list = user_recommend_items.get(user_id, [])[:10]
            candidates = [it for it in rec_list if (it in kept_item_ids and it in meta_items)]
            if not candidates:
                continue

            history_str = str(user_hist_no_last_titles)

            for item_id in candidates:
                item_title = meta_items[item_id]["title"]
                prompt = en_template["explain"].format(
                    item_title=item_title,
                    history=history_str,
                )

                explain_raw = call_llm_no_image(prompt, 6012)
                llm_calls_this_gen += 1

                answer_text = extract_answer(explain_raw)
                have_review = (last_item_id is not None) and (item_id == last_item_id)

                rows_buffer.append({
                    "user_id": user_id,
                    "item_id": item_id,
                    "have_review": have_review,
                    "explain": str(answer_text).strip(),
                    "history": history_str,
                    "item_title": item_title,
                })
                rows_this_gen += 1

                # 分批落盘
                if len(rows_buffer) >= batch_size:
                    _append_rows_to_csv(out_file, rows_buffer, cols)
                    rows_buffer = []

        # flush remaining
        if rows_buffer:
            _append_rows_to_csv(out_file, rows_buffer, cols)
            rows_buffer = []

        total_rows_all += rows_this_gen
        total_llm_calls_all += llm_calls_this_gen

        print("\n========== Generation Done ==========")
        print(f"[Gen] {gen_idx}/{num_generations}")
        print(f"[Output File] {out_file}")
        print(f"[Stats] rows={rows_this_gen}, llm_calls={llm_calls_this_gen}")

    print("\n========== All Done ==========")
    print(f"[Output Dir] {os.path.abspath(output_dir)}")
    print(f"[Total Stats] rows_all={total_rows_all}, llm_calls_all={total_llm_calls_all}")
    print(f"[Note] Each generation has its own file: recommend_explain_gen1..gen{num_generations}.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("--user_top_pct", type=float, default=100.0,
                        help="仅保留用户 ID 升序前 X%% 的用户（默认 100 表示不过滤）")
    parser.add_argument("--item_top_pct", type=float, default=100.0,
                        help="仅保留物品 ID 升序前 X%% 的物品（默认 100 表示不过滤）")

    parser.add_argument("--batch_size", type=int, default=200,
                        help="多少行追加写入一次 CSV（避免内存过大）")

    parser.add_argument("--num_generations", type=int, default=1,
                        help="生成独立解释文件的次数（稳定性评估用）。num_generations=5 -> 5 个文件")

    parser.add_argument("--output_dir", type=str, default="outputs",
                        help="输出目录（默认 outputs）")

    args = parser.parse_args()
    get_explain(args)
