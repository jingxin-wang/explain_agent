
cn_prompt_template = {
    "good_review_judge": [
        "请严格判断以下用户评论是否属于高质量评论。仅允许返回一个布尔值：True 或 False。\n评论：'{review}'",
        "扮演一位电商平台的首席评论审核员。你的任务是识别出那些具有高参考价值、能帮助其他消费者做出购买决策的优质评论。请仅根据以下评论的内容做出判断。如果是优质评论，回复True；否则回复False。\n评论：'{review}'",
        "请判断以下评论是否为高质量评论。评估应基于其内容的信息量、细节和实用性，而不应受其语言流畅度或语法正确性的过度影响。结果请仅为 True 或 False。\n评论：'{review}'",
        "请执行一项文本质量评估任务。判断标准如下：高质量评论需同时具备“高信息密度”、“高实用性”。请基于此标准对下方评论进行二元分类。\n输出要求：仅返回一个布尔值（True 或 False）。\n待评估文本：'{review}'",
        "判断评论质量。输出格式：严格为 True 或 False。\n评论文本：'{review}'",
    ],
    "cot": [
        "给定某用户对某物品的评论以及该用户交互过的物品列表，推理用户购买该物品的原因。\n物品：{item_title}\n评论：{review}\n历史交互物品列表：{hist_items}\n请用简要的思考过程作答，避免展开过多细节。最终回答保持简短、连贯，不要分点。",
        "你是一位消费者行为分析师。请基于用户对'{item_title}'留下的评论'{review}'，并结合其历史交互物品列表（{hist_items}），推理其购买此产品的主要原因。请用简要的思考过程回答，不要写得太长，聚焦关键动机。",
        "基于以下信息推理用户购买特定物品的原因：\n物品标题：{item_title}\n用户评论：{review}\n用户历史交互物品列表：{hist_items}\n请综合分析并直接说明购买动机。思考过程和最终回答都要简洁，避免冗长描述。"
        "任务：根据评论和历史物品推理购买原因。\n输入：\n物品：{item_title}\n评论：{review}\n历史物品：{hist_items}\n要求：输出简短、连贯的中文推理，直接说明原因，不要展开过多。",
        "请根据用户对'{item_title}'的评论：'{review}'，并参考其过往的兴趣物品（{hist_items}），推理他/她选择此物的主要原因。请用简要、自然的中文回答，控制篇幅，不要写得太细。",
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
    "cot": [
        "Given a user's review of an item and the list of items the user has interacted with, infer why the user purchased the item.\nItem: {item_title}\nReview: {review}\nList of historically interacted items: {hist_items}\nUse a brief thinking process. Keep the final answer short, coherent, and without bullet points.",
        "You are a consumer behavior analyst. Based on the user's review '{review}' of '{item_title}' and their historical interaction item list ({hist_items}), infer the main reason for the purchase. Use a concise thinking process and keep the response brief, focusing only on the key motivation.",
        "Based on the following information, reason about the user's motivation for purchasing a specific item:\nItem Title: {item_title}\nUser Review: {review}\nList of User's Historical Interaction Items: {hist_items}\nPlease directly explain the purchasing motivation. Keep both the thinking process and the final answer concise, and avoid unnecessary detail.",
        "Task: Infer the reason for purchase based on reviews and historical items.\nInput:\nItem: {item_title}\nReview: {review}\nHistorical items: {hist_items}\nRequirement: Output a short and coherent reasoning in English, directly stating the main reason.",
        "Please infer the main reason behind the user's choice of '{item_title}' based on their review '{review}' and their past items of interest ({hist_items}). Use a concise and natural paragraph in English. Keep it brief and do not over-elaborate.",
    ],
}
