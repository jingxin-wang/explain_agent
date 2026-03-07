import argparse
import pandas as pd
from tqdm import tqdm
from cot import extract_cot
from api_module2 import configure_local_vllm, close_local_vllm
import os
import shutil
import random
import json

DEFAULT_DATASET = "amazon_industrial_and_scientific"


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("data/", "output/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return p
            return candidate
    return p


def _apply_dataset_paths(args):
    keys = [
        "review_path",
        "meta_item_path",
        "history_path",
        "cot_save_path_prefix",
        "cot_finetune_data_save_path",
    ]
    for key in keys:
        if hasattr(args, key):
            setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))

finetune_cn_template = {
    "instruction": [  # 补齐 instruction & system 内容【Task1】
        "给定用户评论及历史交互，推理用户决策过程。",
        "基于提供的用户评论和历史交互记录，逐步分析并阐释用户的决策逻辑与动机。",
        "请根据用户的当前评论与其历史行为数据，推断其做出特定选择或评价背后的原因和思考路径。",
        "解构用户行为：结合即时反馈（评论）和长期模式（历史交互），还原用户的决策推导过程。",
        "扮演用户决策分析师。这份用户评论和历史交互数据揭示了用户哪些深层的需求、偏好和决策驱动因素？请详细推理。",
    ],
    "system": [
        "用户决策推理任务，用一段清晰流畅的用中文回答我，要求准确自然。",
        "请用中文直接回答下述决策问题。推理过程应清晰、准确，语言表达力求自然流畅，避免冗余。",
        "请用流畅的中文为我提供决策推理。我希望你的思考是准确的，但表达方式是自然、易于理解和执行的。",
        "用中文处理这个决策任务。你的回答应言简意赅、切中要害，同时保证推理的准确性和语言的自然度。",
        "你是一个决策助手。请根据提供的数据和指令，用中文进行严谨的推理，最终给出一个流畅、准确且易于理解的回答。",
    ],
}

finetune_en_template = {
    "instruction": [
        "Given the user review and historical interactions, reason about the user's decision-making process.",
        "Based on the provided user review and historical interaction records, conduct a step-by-step analysis and interpretation of the user's decision-making logic and motivations.",
        "Please infer the reasons and thought process behind the user's specific choices or evaluations based on their current review and historical behavior data.",
        "Deconstructing user behavior: By integrating immediate feedback (review) and long-term patterns (historical interactions), reconstruct the user's decision-making derivation process.",
        "Act as a user decision analyst. What underlying needs, preferences, and decision-making drivers does this user review and historical interaction data reveal? Please provide detailed reasoning."
    ],
    "system": [
        "Please respond in clear and fluent English, ensuring accuracy and naturalness.",
        "Please respond directly in English to the following decision-making problem. The reasoning process should be clear and accurate, with natural and fluent language expression, avoiding redundancy.",
        "Please provide decision-making reasoning in fluent English. I expect your thinking to be accurate, yet the expression should be natural, easy to understand, and actionable.",
        "Handle this decision-making task in English. Your response should be concise and to the point, while ensuring accuracy in reasoning and naturalness in language.",
        "You are a decision-making assistant. Please use the data and instructions to conduct rigorous reasoning in English, and ultimately provide a response that is fluent, accurate, and easy to understand."
    ],
}

def read_item_title(path):
    df = pd.read_csv(path)
    item_titles = df.set_index('item_id')[['title']].fillna('').to_dict('index')
    return item_titles

def read_review_info(path):
    df = pd.read_csv(path)
    review_info_df = df[['user_id', 'item_id', 'reviewText']].copy().to_numpy()
    return review_info_df

def read_user_inters(path):
    user_interactions = dict()
    with open(path, 'r') as f:
        next(f)  # 跳过第一行
        for line in f:
            parts = line.strip().split(' ')
            user_id = int(parts[0])
            item_ids = [int(item_id) for item_id in parts[1].split(',')]
            user_interactions[user_id] = item_ids
    return user_interactions

def get_and_save_cot(user_inters, item_titles, review_arr, args):
    start_idx = getattr(args, 'cot_start_idx')
    end_idx = start_idx + getattr(args, 'cot_num')
    save_step = args.save_step
    for current_start_idx in range(start_idx, end_idx, save_step):
        current_end_idx = current_start_idx + save_step
        cot_df = pd.DataFrame(columns=['user_id', 'item_id', 'review', 'cot', 'answer'])
        for user_id, item_id, review_text in tqdm(review_arr[current_start_idx:current_end_idx]):
            item_title = item_titles[item_id]['title']
            user_inter = user_inters[user_id]
            user_hists = user_inter[:user_inter.index(item_id)]
            hist_items = [item_titles[cur_item_id]['title'] for cur_item_id in user_hists]
            is_good, cot, answer = extract_cot(item_title, hist_items, review_text, args.api_type)
            if is_good:
                cot_df.loc[len(cot_df)] = [user_id, item_id, review_text, cot, answer]
        cot_df['review'] = cot_df['review'].str.replace('\n', r'\n')  # 为了阅读方便 （一行一个记录，方便通过行号查看记录数量）
        cot_df['cot'] = cot_df['cot'].str.replace('\n', r'\n')
        cot_df['answer'] = cot_df['answer'].str.replace('\n', r'\n')
        save_path = f'{args.cot_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.cot_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        cot_df.to_csv(save_path, index=False)
        print(f'user decision-making cots have saved to {save_path}')

def combine_cot_file(args):
    save_path_prefix = args.cot_save_path_prefix
    save_path_suffix = args.cot_save_path_suffix
    good_review_prefix = args.good_review_save_path_prefix
    good_review_suffix = args.good_review_save_path_suffix
    start_idx = args.cot_start_idx
    end_idx = start_idx + args.cot_num
    save_path = f'{save_path_prefix}_{start_idx+1}_{end_idx}.{save_path_suffix}'
    save_step = args.save_step
    file_paths = list()
    good_review_file_paths = list()
    for current_start_idx in range(start_idx, end_idx, save_step):
        current_end_idx = current_start_idx + save_step
        file_path = f'{save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{save_path_suffix}'
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{file_path} doesn't exist.")
        file_paths.append(file_path)
        good_review_file_path = f'{good_review_prefix}_{current_start_idx+1}_{current_end_idx}.{good_review_suffix}'
        if os.path.exists(good_review_file_path):
            good_review_file_paths.append(good_review_file_path)
    dfs = [pd.read_csv(file_path, header=0, names=['user_id', 'item_id', 'review', 'cot', 'answer']) for file_path in file_paths]
    df = pd.concat(dfs, ignore_index=True)
    df = df.sort_values(by=['user_id', 'item_id'])
    df.to_csv(save_path, index=False)
    # 将 temp 文件保存到 output/tmp目录下
    tmp_path = f'output/{args.dataset}/tmp/'
    os.makedirs(tmp_path, exist_ok=True)
    for file_path in file_paths:
        dest_path = f'{tmp_path}{os.path.basename(file_path)}'
        shutil.move(file_path, dest_path)
    for file_path in good_review_file_paths:
        dest_path = f'{tmp_path}{os.path.basename(file_path)}'
        shutil.move(file_path, dest_path)
    print(
        f"The cot has been saved to {save_path}, and the temporary files involved are also saved to {tmp_path} "
        f"(good_review archived: {len(good_review_file_paths)})"
    )

def generate_finetune_data(user_inters, item_titles, args):
    cot_start_idx = args.cot_start_idx
    cot_end_idx = cot_start_idx + args.cot_num
    cot_path = f'{args.cot_save_path_prefix}_{cot_start_idx+1}_{cot_end_idx}.{args.cot_save_path_suffix}'
    df = pd.read_csv(cot_path)
    finetune_jsons = []
    for _, row in df.iterrows():
        user_id, item_id = row['user_id'], row['item_id']
        review_text = row['review']
        cot = "" if pd.isna(row['cot']) else str(row['cot']).strip()
        answer = "" if pd.isna(row['answer']) else str(row['answer']).strip()
        if (not cot) or (not answer) or (len(cot) <= len(answer)):
            continue
        item_title = item_titles[item_id]['title']
        user_inter = user_inters[user_id]
        user_hists = user_inter[:user_inter.index(item_id)]
        hist_items = [item_titles[cur_item_id]['title'] for cur_item_id in user_hists]
        input = f'item title: {item_title}\nreview: {review_text}\nhistorical interactions: {hist_items}'
        output = f'chain of thought: {cot}\nanswer: {answer}'
        finetune_jsons.append({
            'instruction': random.choice(finetune_en_template['instruction']),
            'input': input,
            'output': output,
            'system': random.choice(finetune_en_template['system'])
        })
    print(f'cot finetune data len: {len(finetune_jsons)}')
    random.shuffle(finetune_jsons)
    save_path = args.cot_finetune_data_save_path
    with open(save_path, 'w') as f:
        json.dump(finetune_jsons, f, indent=4)  # 正式场景中可以去掉 indent=4 以减少 文件大小
    print(f'{len(finetune_jsons)} cot records have saved to {save_path}')
    

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, default=DEFAULT_DATASET,
                        help='数据集名称，用于自动补全 data/<dataset>/ 与 output/<dataset>/ 路径')
    # 数据读取
    parser.add_argument('--get', action='store_true', default=False)
    parser.add_argument('--review_path', type=str, default='data/review.csv')        # 评论内容文件路径
    parser.add_argument('--meta_item_path', type=str, default='data/meta_item.csv')  # 物品元数据文件路径 -> 目的：读取物品标题
    parser.add_argument('--history_path', type=str, default='data/history.csv')      # 用户-物品历史交互数据文件路径
    # 思维链获取
    parser.add_argument('--api_type', type=str, default='local', choices=['local', 'qwen', 'deepseek'])
    parser.add_argument('--text_infer_backend', type=str, default='api', choices=['api', 'vllm'],
                        help='local 模式下使用 OpenAI 兼容 API 或直接使用本地 vLLM')
    parser.add_argument('--vllm_model_path', type=str, default='',
                        help='--text_infer_backend vllm 时使用的 base 模型路径')
    parser.add_argument('--vllm_reasoning_model_path', type=str, default='',
                        help='reasoning 模型路径；为空时复用 --vllm_model_path')
    parser.add_argument('--vllm_tensor_parallel_size', type=int, default=1)
    parser.add_argument('--vllm_gpu_memory_utilization', type=float, default=0.85)
    parser.add_argument('--vllm_max_model_len', type=int, default=4096)
    parser.add_argument('--vllm_max_num_seqs', type=int, default=256)
    parser.add_argument('--vllm_dtype', type=str, default='auto')
    parser.add_argument('--vllm_base_max_tokens', type=int, default=8)
    parser.add_argument('--vllm_reasoning_max_tokens', type=int, default=256)
    # 思维链保存
    parser.add_argument('--cot_save_path_prefix', type=str, default='output/cot')    # 分批获取思维链前缀
    parser.add_argument('--cot_save_path_suffix', type=str, default='csv')           # 后缀
    parser.add_argument('--cot_start_idx', type=int, default=0)
    parser.add_argument('--cot_num', type=int, default=1000)
    parser.add_argument('--save_step', type=int, default=25)
    # 思维链数据汇总
    parser.add_argument('--combine', action='store_true', default=False)
    # 微调数据生成
    parser.add_argument('--generate_finetune_data', action='store_true', default=False)
    parser.add_argument('--cot_finetune_data_save_path', type=str, default='output/cot.json')
    args = parser.parse_args()
    _apply_dataset_paths(args)
    configure_local_vllm(
        enabled=(args.api_type == 'local' and args.text_infer_backend == 'vllm'),
        base_model_path=args.vllm_model_path,
        reasoning_model_path=args.vllm_reasoning_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        base_max_tokens=args.vllm_base_max_tokens,
        reasoning_max_tokens=args.vllm_reasoning_max_tokens,
    )

    try:
        # 读取数据
        item_titles = read_item_title(args.meta_item_path)
        review_arr = read_review_info(args.review_path)
        user_inters = read_user_inters(args.history_path)
        if args.get:
            # 分批次从评论数据获取用户决策思维链
            get_and_save_cot(user_inters, item_titles, review_arr, args)
        # 汇总思维链数据
        if args.combine:
            combine_cot_file(args)
        # 生成微调数据
        if args.generate_finetune_data:
            generate_finetune_data(user_inters, item_titles, args)
    finally:
        close_local_vllm()
