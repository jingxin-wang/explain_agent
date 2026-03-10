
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
        "You are given extracted review-interest signals for one user. Group the recurring preference themes already present in these signals. Output as many stable preferences as are clearly supported, and place each preference on its own line using the format interest_1: ..., interest_2: ..., and so on. Prefer recurring themes over one-off details. Ignore isolated product names, rare brands, character names, or narrow item-specific facts unless they are clearly repeated. Do not introduce any new topic, scenario, hobby, or category that is not explicitly supported by the provided signals.\nSignals:\n{reviews}\nOutput only the final lines.",
        "Please merge the following extracted review-based preference signals into stable review-interest lines. Stay strictly grounded in the provided signals and do not invent any new subject beyond them. Output every clearly supported stable preference as a separate line in the format interest_1: ..., interest_2: ..., and so on. Drop outlier details that appear only once or do not reflect a stable preference.\nSignals:\n{reviews}\nOutput only the final lines.",
        "Read the following review-derived preference signals and produce a conservative multi-line summary of the user's review_interest. Keep every stable preference that is directly repeated or clearly supported by multiple signals, and write each one on its own line as interest_1: ..., interest_2: ..., etc. Ignore isolated named products, one-off use cases, and speculative interpretations.\nSignals:\n{reviews}\nOutput only the final lines.",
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
}
