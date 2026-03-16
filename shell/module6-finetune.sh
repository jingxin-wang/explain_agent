#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_SCRIPT="$ROOT_DIR/code/module6/explain/scripts-finetune.sh"

if [[ ! -f "$TARGET_SCRIPT" ]]; then
  echo "module6 finetune script not found: $TARGET_SCRIPT" >&2
  exit 1
fi

cd "$ROOT_DIR"
exec bash "$TARGET_SCRIPT"
