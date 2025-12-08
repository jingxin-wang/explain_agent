
cn_prompt_template = {
    "item_relevance": [
        "基于物品名称和评论，判断评论是否涉及物品特征。\n物品名称：'{item_title}' \n评论：'{review}' \n输出True或False，仅此。",
        "任务：评估给定评论与物品特性的相关性。\n输入：\n物品名称：'{item_title}' \n评论：'{review}' \n相关则True，否则False。仅返回布尔值，无额外内容。",
        "物品：'{item_title}' \n评论：'{review}' \n该评论是否与物品特征相关？回答True或False，不要其他输出。",
        "判断评论是否与物品特征相关：\n物品名称：'{item_title}' \n评论：'{review}' \n输出必须仅为True或False，其中True表示相关，False表示不想管，禁止其他文本。",
        "给定物品名称和对应评论，分析评论是否针对物品特性。\n物品名称：'{item_title}' \n评论：'{review}' \n如果相关，返回True；不相关，返回False，只输出这两个值中的一个。",
    ],
    "image_relevance": [
        "给定某物品的评论文本及评论图片，判断两者是否相关。\n评论：'{review}'\n相关返回True，否则返回False。你只能回答这两个值中的一个，禁止其他文本！"
        "判断评论文本与对应图片是否相关。\n评论：'{review}' \n相关则True，否则False。仅返回布尔值。",
        "问题：以下评论的文本内容与配图是否一致？\n评论：'{review}' \n回答True或False，禁止其他输出。",
        "任务：验证评论文本和图片的相关性。\n评论：'{review}' \n输出必须仅为True或False，其中True表示相关，False表示无关，不要有其他的任何附加文本。",
        "若评论文本描述内容在图片中有体现，返回True；否则返回False。\n评论：'{review}' \n 输出限制：仅True或False。",
    ],
    "single_review_no_image": [
        "分析以下物品评论，从评论提取物品的特征。输出要求：只包含特征描述，用一段连贯的中文概括，禁止分点、禁止总结性语句。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "你的任务：阅读单条物品的评论，识别并提取该物品的特征。只输出特征本身，使用一段连贯的中文概括。切勿分点、切勿添加任何评价或总结。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "唯一任务： 从给出的物品的评论中提炼物品特征。输出内容严格限定为物品特征，用一段流畅的中文表述。要求：不分点、不总结、只讲特征。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "请解析该物品的评论，纯粹提取物品的特征信息。用一段自然的中文概括这些特征。注意：输出应只包含特征描述本身，不包含任何其他元素（如分点、总结句）。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "基于以下物品的评论，概括物品的特征。输出必须满足：\n内容： 纯物品特征\n格式： 一段连贯的中文文本\n禁止： 分点、总结、任何非特征内容\n物品：'{item_title}'\n评论：'{single_item_review}'",
    ],
    "single_review_with_image": [
        "分析以下物品的评论（包含文本描述和图片），仅提取物品的特征。输出要求：只包含特征描述，用一段连贯的中文概括，禁止分点、禁止总结性语句。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "你的任务：阅读单条物品的评论（包含文本描述和图片），识别并提取该物品的特征。只输出特征本身，使用一段连贯的中文概括。切勿分点、切勿添加任何评价或总结。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "唯一任务： 从给出的物品的评论中提炼物品特征（评论包含文本描述和图片）。输出内容严格限定为物品特征，用一段流畅的中文表述。要求：不分点、不总结、只讲特征。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "请解析该物品的评论（包含文本描述和图片），纯粹提取物品的特征信息。用一段自然的中文概括这些特征。注意：输出应只包含特征描述本身，不包含任何其他元素（如分点、总结句）。\n物品：'{item_title}'\n评论：'{single_item_review}'",
        "基于以下物品的评论（包含文本描述和图片），仅概括物品的特征。输出必须满足：\n内容： 纯物品特征\n格式： 一段连贯的中文文本\n禁止： 分点、总结、任何非特征内容\n物品：'{item_title}'\n评论：'{single_item_review}'",
    ],
    "multiple_review": [], # 待定
    "review_summary": [
        "请将以下从评论中提取的物品特征汇总成一段流畅的中文描述：'{review_features}'\n要求：一段流畅中文，不分点。",
        "任务：整合以下物品特征为一段连贯的中文总结。\n特征来源：用户评论。\n特征内容：'{review_features}'\n输出要求：一段流畅中文，不分点。",
        "基于提供的评论特征数据 ：\n'{review_features}'\n请生成一段凝练、流畅的中文概述，综合描述该物品的关键特性。\n要求：单段中文，逻辑连贯。",
        "输入：物品评论特征\n'{review_features}'\n请输出：一段流畅的中文总结，综合描述这些特征。\n重要：输出必须为单一、连贯的中文段落，不可分点。",
        "处理以下物品特征：'{review_features}'\n目标是生成一段流畅、自然的中文总结。请确保最终输出是一个不分点的、连贯的中文段落。",
    ],
    "image_unerstanding": [
        "分析这张图片中 '{item_title}' 的功能或作用。描述必须完全基于图片视觉信息，且足够详细，用中文回答。",
        "根据提供的图片，详细描述 '{item_title}' 在图片场景中扮演的角色或起到的作用。描述应仅依据图片中可见的元素和情境，请用流利中文回答。",
        "任务：基于所给图片，识别并详细说明物品 '{item_title}' 在图片中所实现的功能或起到的作用。\n要求：\n描述必须来源于且仅限图片内容。\n描述需详细具体。\n回答使用流利中文。",
        "请根据提供的视觉资料（图片），分析并阐述物品 '{item_title}' 在图片所呈现的语境中承担的功能角色。描述需详细、客观，并严格基于图片中的视觉证据。请以流利中文作答。",
        "请详细描述图片中 '{item_title}' 的作用。注意：描述必须完全且仅基于图片中可观察到的内容（如位置、状态、与其他元素的互动等），不得添加图片外的信息或推测。使用流利中文。",
    ],
    "image_summary": [
        "我有一堆关于 '{item_title}' 的分条描述：'{descriptions}'。目标是汇总这些信息。请将关键点融合，用自然流畅的一段中文写出来，不要只是简单拼接，不要分点。",
        "请根据提供的物品标题 '{item_title}' 及其对应的分条描述信息 '{descriptions}'，进行内容汇总。汇总结果需为一个逻辑清晰、语言流畅的中文段落，不要分点。",
        "物品 '{item_title}' 有以下分条描述：'{descriptions}'。请基于这些信息，提取关键点并整合成一段流畅的中文总结，确保不遗漏重要内容，不要分点。",
        "现有关于物品 '{item_title}' 的若干条描述信息：'{descriptions}'。请将这些分散的要点整合、梳理，形成一段连贯、流畅的中文段落进行描述，不要分点。",
        "任务：汇总物品描述。物品名称：'{item_title}'。分条描述信息：'{descriptions}'。要求：输出为一段流畅的中文文本，不要分点。",
    ]
}

en_prompt_template = {
    "item_relevance": [
        "Based on the item name and review, determine whether the review involves item features.\nItem name: '{item_title}'\nReview: '{review}'\nOutput True or False, and nothing else.",
        "Task: Evaluate the relevance of a given review to the item's characteristics.\nInput:\nItem name: '{item_title}'\nReview: '{review}'\nReturn True if relevant, otherwise False. Only return the boolean value, no additional content.",
        "Item: '{item_title}'\nReview: '{review}'\nIs this review relevant to the item's features? Answer True or False, with no additional output.",
        "Determine whether the review is related to the item's features:\nItem name: '{item_title}'\nReview: '{review}'\nOutput must only be True or False, where True indicates relevant and False indicates irrelevant. No other text is allowed.",
        "Given the item name and corresponding review, analyze whether the comment pertains to the item's characteristics.\nItem name: '{item_title}'\nReview: '{review}'\nIf relevant, return True; if irrelevant, return False. Output only these two values.",
    ],
    "image_relevance": [
        "Given the review text and related images of this review, determine whether they are relevant.\nItem: '{item_title}'\nReview: '{review}'\nReturn True if relevant, otherwise return False. You may only return these two values – nothing else!",
        "Determine whether the review text is relevant to the corresponding image.\nItem: '{item_title}'\nReview: '{review}'\nReturn True if relevant, otherwise False. Only return a boolean value.",
        "Question: Does the text content of the following review match the accompanying image?\nItem: '{item_title}'\nReview: '{review}'\nAnswer True or False, no other output.",
        "Task: Verify the relevance between review text and images.\nInput: \nItem: '{item_title}'\nReview: '{review}'\nOutput must be only True or False (True = relevant, False = irrelevant), with no other additional text.",
        "If the content described in the review text is depicted in the image, return True; otherwise return False.\nItem: '{item_title}'\nReview: '{review}'\nOutput restriction: Only True or False.",
    ],
    "single_review_no_image": [
        "Analyze the following product review and extract only the features of the item. Output requirements: Contain only feature descriptions, summarized in one coherent paragraph in English. No bullet points, no summary statements.\nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Your task: Read a single item review, identify and extract the features of the item. Output only the features themselves, summarized in one continuous English paragraph. Do not use bullet points, and do not add any evaluation or summary.\nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Sole task: Extract the product features from the given review. Output must strictly contain only the features, written in one fluent English paragraph. Requirements: No bullet points, no summaries, features only. \nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Please parse this product review and purely extract the item's feature information. Summarize these features in one natural English paragraph. Note: The output should contain only the feature descriptions themselves, without any other elements (such as bullet points, numbering, or concluding sentences).\nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Based on the following review, summarize only the characteristics of the item. The output must satisfy:\nContent: Purely the item's characteristics\nFormat: A single coherent paragraph of English text\nProhibited: Bullet points/numbered lists, summaries, any non-characteristic content\nItem: '{item_title}'\nReview: '{single_item_review}'",
    ],
    "single_review_with_image": [
        "Analyze the following product review, which includes both textual descriptions and images, and extract only the features of the item. Output requirements: Contain only feature descriptions, summarized in one coherent paragraph in English. No bullet points, no summary statements.\nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Your task: Read a single item review, which includes both textual descriptions and images, identify and extract the features of the item. Output only the features themselves, summarized in one continuous English paragraph. Do not use bullet points, and do not add any evaluation or summary.\nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Sole task: Extract the product features from the given review, which includes both textual descriptions and images. Output must strictly contain only the features, written in one fluent English paragraph. Requirements: No bullet points, no summaries, features only. \nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Please parse this product review, which includes both textual descriptions and images, and purely extract the item's feature information. Summarize these features in one natural English paragraph. Note: The output should contain only the feature descriptions themselves, without any other elements (such as bullet points, numbering, or concluding sentences).\nItem: '{item_title}'\nReview: '{single_item_review}'",
        "Based on the following review, which includes both textual descriptions and images, summarize only the characteristics of the item. The output must satisfy:\nContent: Purely the item's characteristics\nFormat: A single coherent paragraph of English text\nProhibited: Bullet points/numbered lists, summaries, any non-characteristic content\nItem: '{item_title}'\nReview: '{single_item_review}'",
    ],
    "multiple_review": [], # 待定
    "review_summary": [
        "Please summarize the product features extracted from the following reviews into a fluent English description: '{review_features}'\nrequirement: A fluent English paragraph without bullet points.",
        "Task: Summarize the following product features into a coherent English paragraph.\nSource of features: User reviews.\nFeature content: '{review_features}'\nOutput requirement: A fluent English paragraph without bullet points.",
        "Based on the provided review feature data:\n'{review_features}',\nplease generate a concise and coherent English overview summarizing the key features of this item.\nRequirements: Single paragraph in English, logically cohesive.",
        "Input: Item review features\n'{review_features}'\nOutput: A fluent English summary comprehensively describing these features.\nImportant: The output must be a single, coherent English paragraph – no bullet points or numbered lists.",
        "Process the following item features: '{review_features}'\nThe goal is to generate a fluent, natural English summary. Ensure the final output is a coherent English paragraph without bullet points.",
    ],
    "image_unerstanding": [
        "Analyze the function or role of '{item_title}' in this image. Descriptions must be solely based on visual information from the picture and be sufficiently detailed. Respond in English.",
        "Based on the provided image, provide a detailed description of the role or function that '{item_title}' plays within the depicted scene. The description should be based solely on the visible elements and context within the image. The answer should be provided in fluent English.",
        "Task: Based on the given image, identify and elaborate on the function or role of the item '{item_title}' as depicted within the image.\nRequirements:\nThe description must be derived from and solely based on the image content.\nThe description needs to be detailed and specific.\nRespond using fluent English.",
        "Please analyze and explain the functional role that the item '{item_title}' fulfills within the context presented in the provided visual material (image). The description must be detailed, objective, and based strictly on the visual evidence within the image. Please answer in fluent English.",
        "Please describe in detail the function of '{item_title}' in the image. Note: The description must be entirely and solely based on observable content within the image (such as location, state, interaction with other elements, etc.). Must not add information from outside the image or speculation. Use fluent English.",
    ],
    "image_summary": [
        "I have a set of bullet-point descriptions about '{item_title}': '{descriptions}'. Your goal is to summarize this information. Please blend the key points and write it out in a single, natural-sounding English paragraph, rather than just stitching them together. Do not use bullet points, numbered lists, or any form of point-by-point formatting in the output.",
        "Based on the provided item title '{item_title}' and its corresponding bullet-point descriptions '{descriptions}', summarize the content. The summary result must be a logically organized and fluently written English paragraph. Do not use bullet points, numbered lists, or any form of point-by-point formatting in the output.",
        "For the item '{item_title}', the following bullet-point descriptions are provided: '{descriptions}'. Please extract the key points based on this information and integrate them into a cohesive and fluent English summary, ensuring no essential information is omitted. Do not use bullet points, numbered lists, or any form of point-by-point formatting in the output.",
        "There are several pieces of description information about the item '{item_title}': '{descriptions}'. Please consolidate and organize these scattered points into a coherent and fluent paragraph in English. Do not use bullet points, numbered lists, or any form of point-by-point formatting in the output.",
        "Task: Summarize the item description. Item Name: {item_title}. Bullet-point description information: {descriptions}. Requirement: Output as a single, fluent English paragraph. Do not use bullet points, numbered lists, or any form of point-by-point formatting in the output."
    ],
}