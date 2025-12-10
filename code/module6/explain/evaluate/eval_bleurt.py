import os
os.environ["CUDA_VISIBLE_DEVICES"] = "-1" 
from bleurt import score as bleurt_score

def main():
    # 当前文件所在目录
    here = os.path.dirname(os.path.abspath(__file__))

    # 假设你把 BLEURT-20 解压在和 eval_bleurt.py 同一目录
    checkpoint = os.path.join(here, "BLEURT-20")

    scorer = bleurt_score.BleurtScorer(checkpoint)

    references = [
        "This movie is recommended because you love romantic comedies.",
        "You may like this laptop due to its high performance.",
    ]
    candidates = [
        "We recommend this movie since you enjoyed other romantic films.",
        "This notebook suits you because it is powerful.",
    ]

    scores = scorer.score(references=references, candidates=candidates)
    print("BLEURT (mean):", sum(scores) / len(scores))

if __name__ == "__main__":
    main()
