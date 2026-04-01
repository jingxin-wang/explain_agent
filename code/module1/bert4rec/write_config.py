import argparse
import json
import os


def count_unique_items(path: str) -> int:
    item_ids = set()
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            _, item_text = line.split()
            item_ids.add(int(item_text))
    return len(item_ids)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Write a BERT4Rec config file for module1 integration.")
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--max_seq_length", type=int, required=True)
    parser.add_argument("--hidden_size", type=int, required=True)
    parser.add_argument("--num_hidden_layers", type=int, required=True)
    parser.add_argument("--num_attention_heads", type=int, required=True)
    parser.add_argument("--dropout_rate", type=float, default=0.2)
    parser.add_argument("--intermediate_size", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    item_count = count_unique_items(args.input_txt)
    intermediate_size = args.intermediate_size or args.hidden_size * 4
    payload = {
        "attention_probs_dropout_prob": args.dropout_rate,
        "hidden_act": "gelu",
        "hidden_dropout_prob": args.dropout_rate,
        "hidden_size": args.hidden_size,
        "initializer_range": 0.02,
        "intermediate_size": intermediate_size,
        "max_position_embeddings": args.max_seq_length,
        "num_attention_heads": args.num_attention_heads,
        "num_hidden_layers": args.num_hidden_layers,
        "type_vocab_size": 2,
        "vocab_size": item_count + 4,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output_file)), exist_ok=True)
    with open(args.output_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"[bert4rec-config] wrote config to {os.path.abspath(args.output_file)}")


if __name__ == "__main__":
    main()
