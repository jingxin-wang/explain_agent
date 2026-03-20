#!/usr/bin/env bash

multi_run_value_length() {
  local value="${1-}"
  local -a parts=()
  IFS='/' read -r -a parts <<< "$value"
  if [[ "${#parts[@]}" -eq 0 ]]; then
    echo 1
    return 0
  fi
  echo "${#parts[@]}"
}


multi_run_value_at() {
  local value="${1-}"
  local index="$2"
  local -a parts=()
  IFS='/' read -r -a parts <<< "$value"

  if [[ "${#parts[@]}" -eq 0 ]]; then
    printf ''
    return 0
  fi

  if [[ "${#parts[@]}" -eq 1 ]]; then
    printf '%s' "${parts[0]}"
    return 0
  fi

  printf '%s' "${parts[$index]}"
}


multi_run_maybe_expand() {
  local script_path="$1"
  local script_display="$2"
  shift 2
  local -a var_names=("$@")

  if [[ "${MULTI_RUN_ACTIVE:-0}" == "1" ]]; then
    return 1
  fi

  local has_multi=0
  local max_len=1
  local var value len

  for var in "${var_names[@]}"; do
    value="${!var-}"
    if [[ "$value" == *"/"* ]]; then
      has_multi=1
    fi
    len="$(multi_run_value_length "$value")"
    if (( len > max_len )); then
      max_len="$len"
    fi
  done

  if (( has_multi == 0 || max_len == 1 )); then
    return 1
  fi

  for var in "${var_names[@]}"; do
    value="${!var-}"
    len="$(multi_run_value_length "$value")"
    if (( len != 1 && len != max_len )); then
      echo "[Multi-Run] $script_display: $var has $len values, expected 1 or $max_len." >&2
      echo "[Multi-Run] $var=$value" >&2
      exit 1
    fi
  done

  echo "[Multi-Run] expanding $script_display into $max_len runs"

  local idx run_no selected
  local -a env_args=()
  for ((idx=0; idx<max_len; idx++)); do
    run_no=$((idx + 1))
    env_args=()

    for var in "${var_names[@]}"; do
      value="${!var-}"
      selected="$(multi_run_value_at "$value" "$idx")"
      env_args+=("$var=$selected")
    done

    echo
    echo "==================== multi-run ${run_no}/${max_len} ===================="
    printf '[Multi-Run] command:'
    printf ' %q' env MULTI_RUN_ACTIVE=1 MULTI_RUN_INDEX="$run_no" MULTI_RUN_TOTAL="$max_len" "${env_args[@]}" bash "$script_path"
    printf '\n'

    env MULTI_RUN_ACTIVE=1 MULTI_RUN_INDEX="$run_no" MULTI_RUN_TOTAL="$max_len" "${env_args[@]}" bash "$script_path"
  done

  return 0
}
