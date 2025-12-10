from bert_score import score

def main():
    # 1. 准备数据（candidates：模型生成解释；references：参考解释）
    references = [
        "This movie is recommended because you love romantic comedies.",
        "You may like this laptop due to its high performance."
    ]
    candidates = [
        "We recommend this movie since you enjoyed other romantic films.",
        "This notebook suits you because it is powerful."
    ]

    # 2. 计算 BERTScore（默认英文，可以指定 lang）
    P, R, F1 = score(candidates, references, lang="en")

    # 3. 输出平均分
    print("BERTScore Precision:", P.mean().item())
    print("BERTScore Recall:", R.mean().item())
    print("BERTScore F1:", F1.mean().item())

if __name__ == "__main__":
    main()
