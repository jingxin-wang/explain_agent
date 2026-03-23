import argparse
import json
import os
from typing import Dict


def dataset_slug(dataset: str) -> str:
    return str(dataset or "").strip().lower()


def percent_tag(user_top_pct: str) -> str:
    return str(user_top_pct or "").strip().replace(".", "p")


def target_dirname(target_kind: str) -> str:
    mapping = {
        "history_only": "history-only",
        "user_interest": "user-interest",
        "item_feature": "item-feature",
        "joint": "user-interest-and-item-feature",
    }
    if target_kind not in mapping:
        raise ValueError(f"Unsupported target kind: {target_kind}")
    return mapping[target_kind]


def target_prefix(target_kind: str) -> str:
    mapping = {
        "history_only": "explain_agent_history_only",
        "user_interest": "explain_agent_user_interest",
        "item_feature": "explain_agent_item_feature",
        "joint": "explain_agent",
    }
    if target_kind not in mapping:
        raise ValueError(f"Unsupported target kind: {target_kind}")
    return mapping[target_kind]


def dataset_info_name(target_kind: str, dataset: str, rec_model: str, user_top_pct: str, topk: str) -> str:
    slug = dataset_slug(dataset)
    pct_tag = percent_tag(user_top_pct)
    if target_kind == "joint":
        target_tag = "user_interest_and_item_feature"
    else:
        target_tag = target_kind
    return f"{slug}_{pct_tag}_top{topk}_{rec_model}_{target_tag}"


def data_file_name(target_kind: str, dataset: str) -> str:
    if target_kind == "joint":
        return "user-interest-and-item-feature.json"
    if target_kind == "history_only":
        return "history-only.json"
    if target_kind == "user_interest":
        return "user-interest.json"
    if target_kind == "item_feature":
        return "item-feature.json"
    raise ValueError(f"Unsupported target kind: {target_kind}")


def yaml_file_name(target_kind: str, dataset: str, rec_model: str, user_top_pct: str, topk: str) -> str:
    slug = dataset_slug(dataset)
    pct_tag = percent_tag(user_top_pct)
    if target_kind == "joint":
        target_tag = "user_interest_and_item_feature"
    else:
        target_tag = target_kind
    return f"{slug}_{pct_tag}_top{topk}_{rec_model}_{target_tag}.yaml"


def yaml_dataset_name(target_kind: str, dataset: str, rec_model: str, user_top_pct: str, topk: str) -> str:
    return dataset_info_name(target_kind, dataset, rec_model, user_top_pct, topk)


def yaml_output_dir(
    llama_factory_dir: str, target_kind: str, dataset: str, rec_model: str, user_top_pct: str, tag: str
) -> str:
    dirname = target_dirname(target_kind)
    return os.path.join(llama_factory_dir, "models", dataset, user_top_pct, tag, rec_model, dirname, "lora")


def ensure_dataset_info(args) -> Dict[str, str]:
    dataset_info_path = os.path.join(args.llama_factory_dir, "data", "dataset_info.json")
    with open(dataset_info_path, "r", encoding="utf-8") as f:
        dataset_info = json.load(f)

    ensured = {}
    changed = False
    for target_kind in args.target_kinds:
        entry_name = dataset_info_name(target_kind, args.dataset, args.rec_model, args.user_top_pct, args.recommended_item_topk)
        file_name = os.path.join(
            args.dataset, args.user_top_pct, args.tag, args.rec_model, data_file_name(target_kind, args.dataset)
        ).replace("\\", "/")
        ensured[target_kind] = entry_name
        if entry_name in dataset_info:
            print(f"[dataset_info] exists: {entry_name}")
            continue
        dataset_info[entry_name] = {"file_name": file_name}
        changed = True
        print(f"[dataset_info] added: {entry_name} -> {file_name}")

    if changed:
        with open(dataset_info_path, "w", encoding="utf-8") as f:
            json.dump(dataset_info, f, ensure_ascii=False, indent=2)
            f.write("\n")

    return ensured


def ensure_yaml(args, dataset_names: Dict[str, str]) -> None:
    examples_dir = os.path.join(args.llama_factory_dir, "examples", "train_lora")
    for target_kind in args.target_kinds:
        yaml_name = yaml_file_name(target_kind, args.dataset, args.rec_model, args.user_top_pct, args.recommended_item_topk)
        yaml_path = os.path.join(examples_dir, yaml_name)
        output_dir = yaml_output_dir(
            args.llama_factory_dir, target_kind, args.dataset, args.rec_model, args.user_top_pct, args.tag
        )
        if os.path.exists(yaml_path):
            with open(yaml_path, "r", encoding="utf-8") as f:
                content = f.read()

            expected_line = f"output_dir: {output_dir}"
            if "output_dir:" in content:
                lines = content.splitlines()
                updated_lines = []
                changed = False
                for line in lines:
                    if line.startswith("output_dir:"):
                        if line != expected_line:
                            line = expected_line
                            changed = True
                    updated_lines.append(line)
                if changed:
                    with open(yaml_path, "w", encoding="utf-8") as f:
                        f.write("\n".join(updated_lines) + "\n")
                    print(f"[train_yaml] updated output_dir: {yaml_path}")
                else:
                    print(f"[train_yaml] exists: {yaml_path}")
            else:
                with open(yaml_path, "a", encoding="utf-8") as f:
                    if content and not content.endswith("\n"):
                        f.write("\n")
                    f.write(expected_line + "\n")
                print(f"[train_yaml] appended output_dir: {yaml_path}")
            continue

        content = "\n".join(
            [
                f"model_name_or_path: {args.base_model_path}",
                "trust_remote_code: true",
                "",
                "stage: sft",
                "do_train: true",
                "finetuning_type: lora",
                "lora_rank: 8",
                "lora_target: all",
                "",
                f"dataset_dir: {os.path.join(args.llama_factory_dir, 'data')}",
                f"dataset: {dataset_names[target_kind]}",
                "template: llama3",
                "cutoff_len: 2048",
                "overwrite_cache: true",
                "preprocessing_num_workers: 16",
                "dataloader_num_workers: 8",
                "",
                f"output_dir: {output_dir}",
                "logging_steps: 10",
                "save_steps: 1000",
                "plot_loss: true",
                "overwrite_output_dir: true",
                "report_to: none",
                "",
                "per_device_train_batch_size: 1",
                "gradient_accumulation_steps: 8",
                "learning_rate: 1e-4",
                "num_train_epochs: 3",
                "lr_scheduler_type: cosine",
                "warmup_ratio: 0.1",
                "bf16: true",
                "",
                "packing: true",
                "",
            ]
        )
        with open(yaml_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[train_yaml] added: {yaml_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llama_factory_dir", required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--rec_model", required=True)
    parser.add_argument("--user_top_pct", required=True)
    parser.add_argument("--recommended_item_topk", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--base_model_path", required=True)
    parser.add_argument("--target_kinds", nargs="+", required=True)
    args = parser.parse_args()

    dataset_names = ensure_dataset_info(args)
    ensure_yaml(args, dataset_names)


if __name__ == "__main__":
    main()
