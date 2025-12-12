import matplotlib.pyplot as plt

# ===================== 公共数据 =====================

train_sizes = [10, 20, 50, 100]

# ------- 1) BLEU & ROUGE（基线三种方法） -------
# LLM 直接解释
bleu1_direct = [0.0156, 0.0342, 0.0195, 0.0349]
bleu2_direct = [0.0022, 0.0094, 0.0051, 0.0074]
bleu3_direct = [0.0012, 0.0032, 0.0022, 0.0030]
bleu4_direct = [0.0008, 0.0019, 0.0015, 0.0020]
rouge_direct = [0.0211, 0.0474, 0.0330, 0.0520]

# 物品特征微调
bleu1_item = [0.0237, 0.0404, 0.0209, 0.0404]
bleu2_item = [0.0038, 0.0050, 0.0030, 0.0071]
bleu3_item = [0.0022, 0.0026, 0.0016, 0.0028]
bleu4_item = [0.0017, 0.0019, 0.0012, 0.0018]
rouge_item = [0.0366, 0.0571, 0.0327, 0.0540]

# 决策思维链微调
bleu1_chain = [0.0253, 0.0421, 0.0229, 0.0358]
bleu2_chain = [0.0040, 0.0064, 0.0037, 0.0073]
bleu3_chain = [0.0022, 0.0035, 0.0021, 0.0034]
bleu4_chain = [0.0016, 0.0026, 0.0016, 0.0024]
rouge_chain = [0.0306, 0.0416, 0.0340, 0.0525]

# ====== 2) 综合微调（决策思维链 + 物品特征微调, 3 epochs） ======
# —— BLEU & ROUGE
bleu1_combo3  = [0.0116, 0.0297, 0.0192, 0.0449]
bleu2_combo3  = [0.0018, 0.0036, 0.0031, 0.0116]
bleu3_combo3  = [0.0010, 0.0018, 0.0018, 0.0045]
bleu4_combo3  = [0.0007, 0.0013, 0.0013, 0.0027]
rouge_combo3  = [0.0207, 0.0326, 0.0296, 0.0538]

# ====== 3) 综合微调（决策思维链 + 物品特征微调, 10 epochs） ======
# —— BLEU & ROUGE（来自你最新两张图）
bleu1_combo10 = [0.0147, 0.0335, 0.0198, 0.0340]
bleu2_combo10 = [0.0031, 0.0047, 0.0038, 0.0057]
bleu3_combo10 = [0.0019, 0.0026, 0.0020, 0.0030]
bleu4_combo10 = [0.0015, 0.0019, 0.0015, 0.0022]
rouge_combo10 = [0.0266, 0.0522, 0.0387, 0.0525]

# 将五路方法的 BLEU/ROUGE 组织到一起
bleu_metrics = [
    ("BLEU-1",  bleu1_direct, bleu1_item, bleu1_chain, bleu1_combo3, bleu1_combo10),
    ("BLEU-2",  bleu2_direct, bleu2_item, bleu2_chain, bleu2_combo3, bleu2_combo10),
    ("BLEU-3",  bleu3_direct, bleu3_item, bleu3_chain, bleu3_combo3, bleu3_combo10),
    ("BLEU-4",  bleu4_direct, bleu4_item, bleu4_chain, bleu4_combo3, bleu4_combo10),
    ("ROUGE-L", rouge_direct, rouge_item, rouge_chain, rouge_combo3, rouge_combo10),
]

# ------- 4) LLM 人工评分（Relevance 等） -------
# LLM 直接解释
rel_direct     = [2.0000, 3.0000, 3.0000, 3.2593]
coh_direct     = [8.2000, 8.2000, 8.2200, 8.1683]
faith_direct   = [1.5000, 2.4000, 1.7692, 2.3704]
plaus_direct   = [8.7500, 8.7333, 8.7838, 8.7568]
help_direct    = [7.6250, 7.5333, 7.5676, 7.5541]
overall_direct = [7.0000, 6.9000, 6.7800, 6.8416]

# 物品特征微调
rel_item      = [1.0000, 3.0000, 3.8462, 3.5926]
coh_item      = [8.7000, 8.7500, 8.7400, 8.5941]
faith_item    = [0.5000, 2.4000, 2.6154, 2.6296]
plaus_item    = [8.8750, 9.0000, 8.8919, 8.8649]
help_item     = [7.8750, 8.2000, 8.1081, 8.0811]
overall_item  = [6.7000, 7.1500, 7.1600, 7.0495]

# 决策思维链微调
rel_chain      = [2.0000, 3.0000, 3.0000, 3.2963]
coh_chain      = [8.1000, 8.0500, 8.1600, 8.1881]
faith_chain    = [1.0000, 2.0000, 2.1538, 2.4074]
plaus_chain    = [8.6250, 8.6667, 8.6486, 8.7027]
help_chain     = [7.6250, 7.5333, 7.5676, 7.5946]
overall_chain  = [7.1000, 6.9500, 6.8000, 6.8515]

# —— 综合微调（3e）
rel_combo3      = [2.0000, 3.4000, 3.4615, 2.9630]
coh_combo3      = [8.4000, 8.2500, 8.3800, 8.2772]
faith_combo3    = [1.0000, 2.4000, 2.3077, 2.0000]
plaus_combo3    = [8.7500, 8.6000, 8.7568, 8.8649]
help_combo3     = [7.7500, 7.5333, 7.6757, 7.7838]
overall_combo3  = [7.0000, 6.9000, 6.8800, 6.8218]

# —— 综合微调（10e，来自最新两张图）
rel_combo10      = [2.0000, 3.0000, 3.0000, 3.0370]
coh_combo10      = [8.3000, 8.1000, 8.1600, 8.0990]
faith_combo10    = [1.5000, 2.0000, 2.0769, 2.0370]
plaus_combo10    = [9.0000, 8.8000, 8.6486, 8.6351]
help_combo10     = [7.8750, 7.7333, 7.5405, 7.6081]
overall_combo10  = [7.0000, 6.9500, 6.7600, 6.6931]

human_metrics = [
    ("Relevance",    rel_direct,     rel_item,     rel_chain,     rel_combo3,     rel_combo10),
    ("coherence",    coh_direct,     coh_item,     coh_chain,     coh_combo3,     coh_combo10),
    ("Faithfulness", faith_direct,   faith_item,   faith_chain,   faith_combo3,   faith_combo10),
    ("plausibility", plaus_direct,   plaus_item,   plaus_chain,   plaus_combo3,   plaus_combo10),
    ("helpfulness",  help_direct,    help_item,    help_chain,    help_combo3,    help_combo10),
    ("Overall",      overall_direct, overall_item, overall_chain, overall_combo3, overall_combo10),
]

# ------- 5) LLM-based 指标（BERTScore / BartScore / BLEURT） -------
# LLM 直接解释
bert_p_direct  = [0.7708, 0.7759, 0.7784, 0.7888]
bert_r_direct  = [0.8429, 0.8304, 0.8465, 0.8375]
bert_f1_direct = [0.8052, 0.8021, 0.8109, 0.8120]
bart_direct    = [-5.5688, -5.0833, -5.5490, -5.3123]
bleurt_direct  = [0.4162, 0.4229, 0.4151, 0.4190]

# 物品特征微调
bert_p_item    = [0.7910, 0.7916, 0.7798, 0.7892]
bert_r_item    = [0.8545, 0.8389, 0.8502, 0.8395]
bert_f1_item   = [0.8215, 0.8145, 0.8132, 0.8131]
bart_item      = [-5.5805, -4.9846, -5.5182, -5.2549]
bleurt_item    = [0.4094, 0.4391, 0.4515, 0.4399]

# 决策思维链微调
bert_p_chain   = [0.8197, 0.8141, 0.8037, 0.8103]
bert_r_chain   = [0.8593, 0.8385, 0.8522, 0.8408]
bert_f1_chain  = [0.8390, 0.8261, 0.8270, 0.8248]
bart_chain     = [-5.4295, -4.8783, -5.5551, -5.2880]
bleurt_chain   = [0.3587, 0.3806, 0.4281, 0.4137]

# —— 综合微调（3e）
bert_p_combo3   = [0.7845, 0.7892, 0.7974, 0.7845]
bert_r_combo3   = [0.8472, 0.8341, 0.8398, 0.8490]
bert_f1_combo3  = [0.8146, 0.8109, 0.8176, 0.8153]
bart_combo3     = [-5.7507, -5.0316, -5.3068, -5.5124]  # 越接近 0 越好
bleurt_combo3   = [0.3675, 0.3596, 0.4042, 0.3923]

# —— 综合微调（10e；你给出的 10e 表与 3e 数值一致，这里仍单独绘制为一条线）
bert_p_combo10   = [0.7925, 0.7966, 0.7914, 0.8021]
bert_r_combo10   = [0.8513, 0.8362, 0.8518, 0.8400]
bert_f1_combo10  = [0.8208, 0.8158, 0.8202, 0.8202]
bart_combo10     = [-5.5788, -4.9383, -5.5459, -5.3644]
bleurt_combo10   = [0.4080, 0.4224, 0.4326, 0.4063]

llm_based_metrics = [
    ("BERTScore-P",  bert_p_direct,  bert_p_item,  bert_p_chain,  bert_p_combo3,  bert_p_combo10),
    ("BERTScore-R",  bert_r_direct,  bert_r_item,  bert_r_chain,  bert_r_combo3,  bert_r_combo10),
    ("BERTScore-F1", bert_f1_direct, bert_f1_item, bert_f1_chain, bert_f1_combo3, bert_f1_combo10),
    ("BartScore",    bart_direct,    bart_item,    bart_chain,    bart_combo3,    bart_combo10),
    ("BLEURT",       bleurt_direct,  bleurt_item,  bleurt_chain,  bleurt_combo3,  bleurt_combo10),
]

methods_labels = [
    "LLM Direct",
    "Item Feature Tuning",
    "Decision Chain Tuning",
    "Chain + Item (3e)",
    "Chain + Item (10e)"
]

# ===================== 图 1：BLEU & ROUGE 对比图 =====================
fig1, axes1 = plt.subplots(2, 3, figsize=(18, 8))
axes1 = list(axes1.flatten())

for idx, (name, m0, m1, m2, m3, m4) in enumerate(bleu_metrics):
    ax = axes1[idx]
    ax.plot(train_sizes, m0, marker="o", label=methods_labels[0])
    ax.plot(train_sizes, m1, marker="^", label=methods_labels[1])
    ax.plot(train_sizes, m2, marker="s", label=methods_labels[2])
    ax.plot(train_sizes, m3, marker="D", label=methods_labels[3])
    ax.plot(train_sizes, m4, marker="P", label=methods_labels[4])
    ax.set_title(name)
    ax.set_xlabel("Training Size")
    ax.set_ylabel(name)
    ax.grid(True)

# 删除多余子图（当前 5 个指标，用 2x3 容器，删 1 个空位）
fig1.delaxes(axes1[-1])
fig1.tight_layout(rect=[0, 0.12, 1, 1])
handles1, labels1 = axes1[0].get_legend_handles_labels()
fig1.legend(handles1, labels1, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.03))
fig1.suptitle("BLEU & ROUGE Comparison", y=1.02)
plt.show()

# ===================== 图 2：LLM 人工评分对比图 =====================
fig2, axes2 = plt.subplots(2, 3, figsize=(18, 8))
axes2 = list(axes2.flatten())

for idx, (name, m0, m1, m2, m3, m4) in enumerate(human_metrics):
    ax = axes2[idx]
    ax.plot(train_sizes, m0, marker="o", label=methods_labels[0])
    ax.plot(train_sizes, m1, marker="^", label=methods_labels[1])
    ax.plot(train_sizes, m2, marker="s", label=methods_labels[2])
    ax.plot(train_sizes, m3, marker="D", label=methods_labels[3])
    ax.plot(train_sizes, m4, marker="P", label=methods_labels[4])
    ax.set_title(name)
    ax.set_xlabel("Training Size")
    ax.set_ylabel(name)
    ax.grid(True)

fig2.tight_layout(rect=[0, 0.12, 1, 1])
handles2, labels2 = axes2[0].get_legend_handles_labels()
fig2.legend(handles2, labels2, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.03))
fig2.suptitle("LLM Human-rating Metrics Comparison", y=1.02)
plt.show()

# ===================== 图 3：LLM-based 指标对比图 =====================
fig3, axes3 = plt.subplots(2, 3, figsize=(18, 8))
axes3 = list(axes3.flatten())

for idx, (name, m0, m1, m2, m3, m4) in enumerate(llm_based_metrics):
    ax = axes3[idx]
    ax.plot(train_sizes, m0, marker="o", label=methods_labels[0])
    ax.plot(train_sizes, m1, marker="^", label=methods_labels[1])
    ax.plot(train_sizes, m2, marker="s", label=methods_labels[2])
    ax.plot(train_sizes, m3, marker="D", label=methods_labels[3])
    ax.plot(train_sizes, m4, marker="P", label=methods_labels[4])
    ax.set_title(name)
    ax.set_xlabel("Training Size")
    ylabel = f"{name} (closer to 0 is better)" if name == "BartScore" else name
    ax.set_ylabel(ylabel)
    ax.grid(True)

# 删除多余子图（当前 5 个指标，用 2x3 容器，删 1 个空位）
fig3.delaxes(axes3[-1])
fig3.tight_layout(rect=[0, 0.12, 1, 1])
handles3, labels3 = axes3[0].get_legend_handles_labels()
fig3.legend(handles3, labels3, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.03))
fig3.suptitle("LLM-based Metrics Comparison", y=1.02)
plt.show()
