import argparse
import os

from common import (
    compute_item_popularity,
    data_partition_from_txt,
    generate_recommendations,
    load_sample_file,
    save_recommendations,
    save_scores_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate sampled top-k recommendations for non-personalized baselines.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--rec_model", required=True, choices=["random", "popularity"])
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--score_output_file", default="")
    parser.add_argument("--topk", type=int, default=10)
    parser.add_argument("--num_sampled_negatives", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset, observed_items = data_partition_from_txt(args.input_txt)
    sample_map = load_sample_file(args.sample_file)
    user_train, _, user_test, _, itemnum = dataset
    popularity = compute_item_popularity(user_train, itemnum)
    recommendations, scored_rows = generate_recommendations(
        rec_model=args.rec_model,
        user_train=user_train,
        holdout=user_test,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_sampled_negatives=args.num_sampled_negatives,
        popularity=popularity,
        topk=args.topk,
        seed=args.seed,
    )
    save_recommendations(args.output_file, recommendations)
    if args.score_output_file:
        save_scores_csv(args.score_output_file, scored_rows)
    print(f"[{args.rec_model}-recommend] recommendation results saved to {os.path.abspath(args.output_file)}")


if __name__ == "__main__":
    main()
