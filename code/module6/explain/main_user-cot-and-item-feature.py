import argparse
import glob
import os
import re

import pandas as pd
from tqdm import tqdm

from call_llm_local import call_llm_no_image

cn_template = {
    "explain": """某推荐系统向某用户推荐了某物品，已知该用户的历史交互记录。结合用户的历史交互记录以及你学习过的物品特征和用户的决策逻辑，解释为什么向该用户推荐该物品，重点说明该物品与用户历史行为之间的关联，解释要简洁客观，不要有多余的句子。
推荐物品：{item_title}
用户历史交互记录：{history}
用中文回答我。只返回一行，且以“answer: ”开头，不要输出任何推理过程或其他多余文本。"""
}

en_template = {
    "explain": """The recommendation system suggested this item to the user based on their historical interactions. Explain why this item was recommended by combining the user's past interaction records, the learned item features and their decision-making logic, focusing on the relevance between this item and the user's history. Keep the explanation concise and objective, avoiding unnecessary sentences.
Recommended item: "{item_title}"
User's historical interaction records: "{history}"
Return ONLY one line starting with 'answer: ' followed by the explanation. Do NOT include any chain-of-thought, analysis, or extra text."""
}

# -------------------------
# 解析传入的 sample_sizes
# -------------------------
def parse_sample_sizes(sample_sizes_str):
    if not sample_sizes_str:
        return None
    s = sample_sizes_str.strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    s = s.replace(" ", "")
    if not s:
        return None
    sizes = sorted({int(x) for x in s.split(",") if x})
    return sizes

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

    s = text.strip()

    # 常见前缀关键字集合（可按需扩展）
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
            # 去除可能的首尾引号
            if len(ans) >= 2 and ((ans[0] == ans[-1] == '"') or (ans[0] == ans[-1] == "'")):
                ans = ans[1:-1].strip()
            return ans

    # 回退：若模型未按规范输出，仅做轻量清理
    # 去掉开头可能的 "chain of thought:"、"analysis:" 段落
    s = re.sub(r'(?is)\b(chain\s*of\s*thought|analysis|reasoning)\s*:\s*.*?(?=\n|$)', '', s).strip()
    # 如果仍包含多行，取最后一段可能是结论的一行
    if '\n' in s:
        lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        s = lines[-1] if lines else s
    # 去首尾引号
    if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
        s = s[1:-1].strip()
    return s

# ====================================================
#                     主逻辑
# ====================================================
def get_explain(args):
    # ----------------------------
    # 创建 outputs/ 目录
    # ----------------------------
    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)

    sample_sizes = parse_sample_sizes(args.sample_sizes)
    if sample_sizes:
        print(f"Sample sizes to generate: {sample_sizes}")
        max_samples = max(sample_sizes)
    else:
        max_samples = None

    # 基础文件
    meta_item_file = 'data/meta_item.csv'
    history_file = 'data/history.csv'
    recommendation_file = 'data/amazon_industrial_and_scientific_top10.txt'

    final_output_file = os.path.join(output_dir, "recommend_explain.csv")
    output_file_prefix = os.path.join(output_dir, "recommend_explain")
    output_file_extension = '.csv'
    batch_size = args.batch_size

    # ----------------------------
    # 模式：仅合并
    # ----------------------------
    if args.combine:
        pattern = f"{output_dir}/recommend_explain*{output_file_extension}"
        temp_files = sorted(glob.glob(pattern))
        if not temp_files:
            print("No recommend explain files were found to combine.")
            return

        combined_df = pd.concat(
            [pd.read_csv(f) for f in temp_files],
            ignore_index=True
        )
        combined_df.to_csv(final_output_file, index=False)
        print(f"Combined {len(temp_files)} files into {final_output_file}")

        for f in temp_files:
            os.remove(f)
        print("Temporary files deleted.")
        return

    # ----------------------------
    # 读取数据
    # ----------------------------
    meta_item_df = pd.read_csv(meta_item_file)
    meta_items = meta_item_df.set_index('item_id')[["title"]].to_dict('index')

    user_hist = {}
    with open(history_file, 'r') as f:
        next(f)
        for line in f:
            user_id, items = line.split()
            items = [int(x) for x in items.split(',')]
            user_hist[int(user_id)] = items

    user_recommend_items = {}
    with open(recommendation_file, 'r') as f:
        for line in f:
            user_id, items = line.split('\t')
            items = [int(x) for x in items.split(' ')]
            user_recommend_items[int(user_id)] = items

    # ====================================================
    #       sample_sizes 模式（生成 10/20/50/100）
    # ====================================================
    if sample_sizes:
        rows = []
        total_users = len(user_hist)
        loop_total = min(max_samples, total_users)

        print(f"Will generate explanations for first {loop_total} users.")

        for idx, (user_id, items) in enumerate(
                tqdm(user_hist.items(), total=loop_total)):

            if idx >= loop_total:
                break

            user_hist_no_last = items[:-1]
            last_item_id = items[-1]

            user_hist_no_last_titles = [
                meta_items[x]['title'] for x in user_hist_no_last if x in meta_items
            ]

            if last_item_id in user_recommend_items.get(user_id, []):
                recommend_item = last_item_id
                have_review = True
            else:
                rec_list = user_recommend_items.get(user_id, [])
                if not rec_list:
                    continue
                recommend_item = rec_list[0]
                have_review = False

            if recommend_item not in meta_items:
                continue

            recommend_item_title = meta_items[recommend_item]['title']

            prompt = en_template["explain"].format(
                item_title=recommend_item_title,
                history=str(user_hist_no_last_titles),
            )

            explain_raw = call_llm_no_image(prompt, 6013)
            answer_text = extract_answer(explain_raw)

            print("user_id:", user_id)
            print("item_id:", recommend_item)
            print("explain_raw:", explain_raw)
            print("answer_text:", answer_text)
            print("--------------------------------")

            rows.append({
                "user_id": user_id,
                "item_id": recommend_item,
                "have_review": have_review,
                # 只保存截取后的 answer
                "explain": answer_text
            })

        full_df = pd.DataFrame(rows)
        full_df.to_csv(final_output_file, index=False)
        print(f"Saved {len(full_df)} explanations to {final_output_file}")

        # 输出 10/20/50/100 文件
        for n in sample_sizes:
            if n > len(full_df):
                print(f"Warning: sample size {n} > generated {len(full_df)}, skip.")
                continue
            sub_df = full_df.head(n)
            file_path = f"{output_file_prefix}_{n}{output_file_extension}"
            sub_df.to_csv(file_path, index=False)
            print(f"Saved first {n} explanations to {file_path}")

        return

    # ====================================================
    #     原始模式：分 batch 生成
    # ====================================================
    explain_df = pd.DataFrame(columns=["user_id", "item_id", "have_review", "explain"])
    file_counter = 1

    for idx, (user_id, items) in enumerate(tqdm(user_hist.items(), total=len(user_hist))):
        user_hist_no_last = items[:-1]
        last_item_id = items[-1]

        user_hist_no_last_titles = [
            meta_items[x]['title'] for x in user_hist_no_last if x in meta_items
        ]

        if last_item_id in user_recommend_items.get(user_id, []):
            recommend_item = last_item_id
            have_review = True
        else:
            rec_list = user_recommend_items.get(user_id, [])
            if not rec_list:
                continue
            recommend_item = rec_list[0]
            have_review = False

        if recommend_item not in meta_items:
            continue

        recommend_item_title = meta_items[recommend_item]['title']

        prompt = en_template["explain"].format(
            item_title=recommend_item_title,
            history=str(user_hist_no_last_titles),
        )

        explain_raw = call_llm_no_image(prompt, 6013)
        answer_text = extract_answer(explain_raw)

        explain_df.loc[len(explain_df)] = [
            user_id, recommend_item, have_review, answer_text
        ]

        if (idx + 1) % batch_size == 0:
            file_path = f"{output_file_prefix}{file_counter}{output_file_extension}"
            explain_df.to_csv(file_path, index=False)
            print(f"Saved {len(explain_df)} explanations to {file_path}")
            explain_df = pd.DataFrame(columns=["user_id", "item_id", "have_review", "explain"])
            file_counter += 1

    if not explain_df.empty:
        file_path = f"{output_file_prefix}{file_counter}{output_file_extension}"
        explain_df.to_csv(file_path, index=False)
        print(f"Saved remaining {len(explain_df)} explanations to {file_path}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch_size', type=int, default=200)
    parser.add_argument('--combine', action='store_true', default=False)
    parser.add_argument('--sample_sizes', type=str, default=None,
                        help="例如 '10,20,50,100' 或 '[10,20,50,100]'")
    args = parser.parse_args()
    get_explain(args)
