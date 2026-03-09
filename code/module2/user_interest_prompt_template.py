
cn_prompt_template = {
    "good_review_judge": [
        "请严格判断以下用户评论是否属于高质量评论。仅允许返回一个布尔值：True 或 False。\n评论：'{review}'",
        "扮演一位电商平台的首席评论审核员。你的任务是识别出那些具有高参考价值、能帮助其他消费者做出购买决策的优质评论。请仅根据以下评论的内容做出判断。如果是优质评论，回复True；否则回复False。\n评论：'{review}'",
        "请判断以下评论是否为高质量评论。评估应基于其内容的信息量、细节和实用性，而不应受其语言流畅度或语法正确性的过度影响。结果请仅为 True 或 False。\n评论：'{review}'",
        "请执行一项文本质量评估任务。判断标准如下：高质量评论需同时具备“高信息密度”、“高实用性”。请基于此标准对下方评论进行二元分类。\n输出要求：仅返回一个布尔值（True 或 False）。\n待评估文本：'{review}'",
        "判断评论质量。输出格式：严格为 True 或 False。\n评论文本：'{review}'",
    ],
    "review_interest": [
        "请根据以下用户评论样本，总结该用户在评论中表现出的稳定兴趣偏好。\n评论样本：\n{reviews}\n请输出一整句自然、流畅的英文句子，不要只写几个词或短语。最终只保留一行，格式必须是 review_interest: ...",
        "你是一名用户兴趣分析师。基于下面多条评论，提炼该用户从评论中显露出的核心偏好。\n{reviews}\n输出必须是一句完整的英文句子，不能只是关键词罗列。最终只保留一行，格式必须是 review_interest: ...",
        "根据用户对多个物品的评论，总结其评论层面的长期兴趣点。\n评论集合：\n{reviews}\n请用一句完整的英文句子表达，不要写成若干概括词。只输出 review_interest: ...",
    ],
    "history_interest": [
        "请根据以下历史交互物品列表，总结该用户长期的历史交互兴趣。\n历史物品：{hist_items}\n请输出一整句自然、流畅的英文句子，不要只写几个词或短语。最终只保留一行：history_interest: ...",
        "你是一名推荐系统分析师。请从该用户的历史交互物品中推断其稳定兴趣。\n{hist_items}\n输出必须是一句完整的英文句子，不能只是关键词罗列。格式严格为 history_interest: ...",
        "根据用户历史交互过的物品，概括其长期兴趣偏好。\n历史物品列表：{hist_items}\n请用一句完整的英文句子表达，不要写成若干概括词。只输出 history_interest: ...",
    ],
}

en_prompt_template = {
    "good_review_judge": [
        "Please strictly determine whether the following user review belongs to a high-quality review. \nReview: '{review}'\nOnly return a boolean value: True or False, no others!",
        "Act as the chief review moderator of an e-commerce platform. Your task is to identify high-quality reviews that possess high reference value and can help other consumers make purchasing decisions. Please make your judgment solely based on the content of the following review. \nReview: '{review}'\n If it is a high-quality review, reply with True; otherwise, reply with False, no others!",
        "Please determine whether the following review is a high-quality review. The evaluation should be based on the informativeness, detail, and practicality of its content, and should not be overly influenced by its language fluency or grammatical correctness.\nReview: '{review}'\n The result should only be True or False, no others!",
        "Please perform a text quality assessment task. The evaluation criteria are as follows: high-quality reviews must simultaneously possess \"high information density\" and \"high practicality.\" Based on this standard, conduct a binary classification of the review below.\nText to be evaluated: '{review}'\nOutput requirement: Return only a Boolean value, True or False, no others!",
        "Judge the quality of the review. \nReview text: '{review}'\n Output format: strictly True or False, no others!",
    ],
    "review_interest": [
        "Summarize the stable interests expressed in the following review samples from one user. The output must contain only the interest description itself, written as a natural and coherent English description. Do not add lead-ins, explanations, bullet points, numbering, or concluding phrases such as 'Based on the reviews' or 'We can infer'.\nReview samples:\n{reviews}\nFormat: review_interest: ...",
        "Your task is to infer this user's review-based interests from the review samples below. Output only the interest content itself, written as a fluent and coherent English description. Do not use bullet points, and do not add any evaluation, summary statement, or meta commentary before the actual interest description.\n{reviews}\nFormat: review_interest: ...",
        "Please read these reviews written by the same user and describe the user's persistent interests in a natural and coherent English description. The output should contain only the interest description itself, without introductory wording, explanation, numbering, or any closing summary.\n{reviews}\nFormat: review_interest: ...",
    ],
    "review_interest_from_signals": [
        "You are given extracted review-interest signals for one user. Summarize only the recurring themes already present in these signals. Do not introduce any new topic, scenario, hobby, or category that is not explicitly supported by the provided signals. If the signals are narrow, keep the summary narrow. Output only the final interest description itself as a short, coherent English paragraph of 1-2 sentences.\nSignals:\n{reviews}\nFormat: review_interest: ...",
        "Please merge the following extracted review-based preference signals into one stable review_interest. Stay strictly grounded in the provided signals and do not invent any new subject beyond them. Do not generalize to unrelated domains. Output only the final interest description itself, written as a natural English paragraph of 1-2 sentences.\nSignals:\n{reviews}\nFormat: review_interest: ...",
        "Read the following review-derived preference signals and produce a conservative summary of the user's review_interest. Only keep themes that are directly repeated or clearly supported by the signals. Do not add new themes, analogies, or speculative interpretations. Output only a short English paragraph of 1-2 sentences.\nSignals:\n{reviews}\nFormat: review_interest: ...",
    ],
    "single_review_interest_no_image": [
        "Given one user review about item '{item_title}', extract the preference signal revealed by this review.\nReview: {review}\nOutput only the preference description itself, written as a natural and coherent English description without bullet points or extra explanation.",
        "Infer the user's interest signal from this single review on '{item_title}'.\nReview: {review}\nReturn only the interest description itself, written as a fluent and coherent English description without meta commentary.",
        "Read the review for '{item_title}' and state the user preference implied by it.\nReview: {review}\nOutput only the preference content itself as a natural English description.",
    ],
    "single_review_interest_with_image": [
        "Given the review and its attached images for item '{item_title}', extract the user preference signal reflected jointly by text and images.\nReview: {review}\nOutput only the preference description itself, written as a natural and coherent English description without bullet points or extra explanation.",
        "Use both the review text and the attached images for '{item_title}' to infer the user's interest signal.\nReview: {review}\nReturn only the interest description itself, written as a fluent and coherent English description without meta commentary.",
        "Understand the review and images for '{item_title}', then summarize the preference signal they reveal.\nReview: {review}\nOutput only the preference content itself as a natural English description.",
    ],
    "image_relevance": [
        "Determine whether the attached image is relevant to the following review about '{item_title}'.\nReview: {review}\nReturn only True or False.",
        "Judge whether the attached image matches the review content for item '{item_title}'.\nReview: {review}\nOutput strictly True or False.",
        "Is the attached image actually related to this review of '{item_title}'?\nReview: {review}\nReturn only a boolean value: True or False.",
    ],
    "history_interest": [
        "Summarize the user's long-term interaction interests from the following historical items. The output must contain only the interest description itself, written as a natural and coherent English description. Do not add lead-ins, explanations, bullet points, numbering, or concluding phrases.\nHistorical items: {hist_items}\nFormat: history_interest: ...",
        "Infer the user's long-term interests from this historical interaction list. Output only the interest content itself, written as a fluent and coherent English description. Do not use bullet points, and do not add any evaluation, summary statement, or meta commentary before the actual interest description.\n{hist_items}\nFormat: history_interest: ...",
        "Please read the user's historical interacted items and describe the user's stable history-based interests in a natural and coherent English description. The output should contain only the interest description itself, without introductory wording, explanation, numbering, or any closing summary.\nHistorical item list: {hist_items}\nFormat: history_interest: ...",
    ],
    "history_interest_summary": [
        "Merge the following chunk-level history-interest summaries into one stable long-term interaction interest. The output must contain only the final interest description itself, written as a natural and coherent English description. Do not add lead-ins, explanations, bullet points, numbering, or concluding phrases.\nChunk summaries:\n{hist_summaries}\nFormat: history_interest: ...",
        "Combine these partial history-interest summaries into one final history-based interest for the user. Output only the final interest content itself, written as a fluent and coherent English description. Do not use bullet points, and do not add any evaluation, summary statement, or meta commentary before the actual interest description.\n{hist_summaries}\nFormat: history_interest: ...",
        "Please read these segmented history signals and describe the user's stable interaction interest in a natural and coherent English description. The output should contain only the final interest description itself, without introductory wording, explanation, numbering, or any closing summary.\nSegment summaries:\n{hist_summaries}\nFormat: history_interest: ...",
    ],
    "user_interest_summary": [
        "Merge the following review-based and history-based interests into one stable user-interest summary. The output must contain only the final interest description itself, written as a natural and coherent English description. Do not add lead-ins, explanations, bullet points, numbering, or concluding phrases.\nreview_interest: {review_interest}\nhistory_interest: {history_interest}\nFormat: user_interest: ...",
        "Combine the following review-side and interaction-side interests into one final user interest. Output only the final interest content itself, written as a fluent and coherent English description. Do not use bullet points, and do not add any evaluation, summary statement, or meta commentary before the actual interest description.\nreview_interest: {review_interest}\nhistory_interest: {history_interest}\nFormat: user_interest: ...",
        "Please read the two signals below and describe the user's overall stable interest in a natural and coherent English description. The output should contain only the final interest description itself, without introductory wording, explanation, numbering, or any closing summary.\nreview_interest: {review_interest}\nhistory_interest: {history_interest}\nFormat: user_interest: ...",
    ],
}
