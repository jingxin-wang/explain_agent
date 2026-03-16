#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_SCRIPT="$ROOT_DIR/code/module3/scripts-all.sh"

if [[ ! -f "$TARGET_SCRIPT" ]]; then
  echo "module3 script not found: $TARGET_SCRIPT" >&2
  exit 1
fi

cd "$ROOT_DIR"
exec bash "$TARGET_SCRIPT"
