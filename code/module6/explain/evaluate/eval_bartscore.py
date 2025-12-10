import sys
sys.path.append("/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BARTScore")
from bart_score import BARTScorer

def main():
    # 1. 初始化打分器
    # device="cuda:0" 有 GPU 就用 GPU，没有就改成 "cpu"
    scorer = BARTScorer(device="cuda:0", checkpoint="facebook/bart-large-cnn")

    references = [
        "This movie is recommended because you love romantic comedies.",
        "You may like this laptop due to its high performance."
    ]
    candidates = [
        "We recommend this movie since you enjoyed other romantic films.",
        "This notebook suits you because it is powerful."
    ]

    # 2. 计算 BARTScore（候选→参考）
    scores = scorer.score(candidates, references)
    # 3. 输出平均分
    print("BARTScore (mean):", sum(scores) / len(scores))

if __name__ == "__main__":
    main()
