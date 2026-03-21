#!/usr/bin/env bash

stage_efficiency_now_ms() {
  date +%s%3N
}


stage_efficiency_slug() {
  local value="$1"
  value="$(printf '%s' "$value" | tr '[:upper:]' '[:lower:]')"
  value="$(printf '%s' "$value" | sed 's/[^a-z0-9._-]/_/g')"
  value="$(printf '%s' "$value" | sed 's/__*/_/g; s/^_//; s/_$//')"
  printf '%s' "${value:-stage}"
}


stage_efficiency_format_hms() {
  local duration_ms="${1:-0}"
  local total_seconds=$((duration_ms / 1000))
  local millis=$((duration_ms % 1000))
  local hours=$((total_seconds / 3600))
  local minutes=$(((total_seconds % 3600) / 60))
  local seconds=$((total_seconds % 60))
  printf '%02d:%02d:%02d.%03d' "$hours" "$minutes" "$seconds" "$millis"
}


stage_efficiency_format_seconds() {
  local duration_ms="${1:-0}"
  awk -v duration_ms="$duration_ms" 'BEGIN { printf "%.3f", duration_ms / 1000.0 }'
}


stage_efficiency_percent() {
  local part_ms="${1:-0}"
  local total_ms="${2:-0}"
  awk -v part_ms="$part_ms" -v total_ms="$total_ms" 'BEGIN {
    if (total_ms <= 0) {
      printf "0.00%%"
    } else {
      printf "%.2f%%", part_ms * 100.0 / total_ms
    }
  }'
}


stage_efficiency_extract_throughput_note() {
  local log_file="$1"
  local note=""
  if [[ -f "$log_file" ]]; then
    note="$(grep -aoE 'tok/s in=[0-9.]+ out=[0-9.]+ total=[0-9.]+ cum=[0-9.]+' "$log_file" | tail -n 1 || true)"
  fi
  printf '%s' "${note:--}"
}


stage_efficiency_init() {
  local analysis_dir="$1"
  local pipeline_name="$2"

  STAGE_EFFICIENCY_ANALYSIS_DIR="$analysis_dir"
  STAGE_EFFICIENCY_PIPELINE_NAME="$pipeline_name"
  STAGE_EFFICIENCY_RUN_ID="$(date '+%Y%m%d_%H%M%S')"
  STAGE_EFFICIENCY_LOG_DIR="$STAGE_EFFICIENCY_ANALYSIS_DIR/$STAGE_EFFICIENCY_RUN_ID"
  STAGE_EFFICIENCY_TSV="$STAGE_EFFICIENCY_LOG_DIR/stage_efficiency.tsv"
  STAGE_EFFICIENCY_MD="$STAGE_EFFICIENCY_LOG_DIR/STAGE_EFFICIENCY.md"
  STAGE_EFFICIENCY_METADATA_TSV="$STAGE_EFFICIENCY_LOG_DIR/.stage_efficiency_metadata.tsv"
  STAGE_EFFICIENCY_RUN_TSV="$STAGE_EFFICIENCY_LOG_DIR/stage_efficiency.tsv"
  STAGE_EFFICIENCY_RUN_MD="$STAGE_EFFICIENCY_LOG_DIR/STAGE_EFFICIENCY.md"
  STAGE_EFFICIENCY_RUN_METADATA_TSV="$STAGE_EFFICIENCY_LOG_DIR/.stage_efficiency_metadata.tsv"
  STAGE_EFFICIENCY_PIPELINE_START_MS="$(stage_efficiency_now_ms)"
  STAGE_EFFICIENCY_PIPELINE_START_HUMAN="$(date '+%F %T')"
  STAGE_EFFICIENCY_STATUS="running"

  mkdir -p "$STAGE_EFFICIENCY_ANALYSIS_DIR" "$STAGE_EFFICIENCY_LOG_DIR"

  printf 'stage_name\tstatus\tstart_time\tend_time\tduration_ms\tduration_seconds\tduration_hms\tthroughput_note\tlog_file\n' > "$STAGE_EFFICIENCY_TSV"
  : > "$STAGE_EFFICIENCY_METADATA_TSV"
}


stage_efficiency_add_metadata() {
  local key="$1"
  local value="${2:-}"
  if [[ -z "${STAGE_EFFICIENCY_METADATA_TSV:-}" ]]; then
    return 0
  fi
  printf '%s\t%s\n' "$key" "$value" >> "$STAGE_EFFICIENCY_METADATA_TSV"
}


stage_efficiency_render_markdown_to() {
  local md_path="$1"
  local tsv_path="$2"
  local metadata_tsv_path="$3"

  if [[ -z "$md_path" || -z "$tsv_path" ]]; then
    return 0
  fi

  local pipeline_end_ms
  pipeline_end_ms="$(stage_efficiency_now_ms)"
  local pipeline_elapsed_ms=$((pipeline_end_ms - STAGE_EFFICIENCY_PIPELINE_START_MS))
  local total_stage_ms=0

  local line
  while IFS=$'\t' read -r _ _ _ _ duration_ms _ _ _ _; do
    if [[ "$duration_ms" =~ ^[0-9]+$ ]]; then
      total_stage_ms=$((total_stage_ms + duration_ms))
    fi
  done < <(tail -n +2 "$tsv_path")

  {
    echo "# Stage Efficiency"
    echo
    echo "- pipeline: \`$STAGE_EFFICIENCY_PIPELINE_NAME\`"
    echo "- run_id: \`$STAGE_EFFICIENCY_RUN_ID\`"
    echo "- status: \`$STAGE_EFFICIENCY_STATUS\`"
    echo "- analysis_dir: \`$STAGE_EFFICIENCY_ANALYSIS_DIR\`"
    echo "- log_dir: \`$STAGE_EFFICIENCY_LOG_DIR\`"
    echo "- started_at: \`$STAGE_EFFICIENCY_PIPELINE_START_HUMAN\`"
    echo "- updated_at: \`$(date '+%F %T')\`"
    echo "- pipeline_elapsed_seconds: \`$(stage_efficiency_format_seconds "$pipeline_elapsed_ms")\`"
    echo "- pipeline_elapsed: \`$(stage_efficiency_format_hms "$pipeline_elapsed_ms")\`"
    echo "- summed_stage_seconds: \`$(stage_efficiency_format_seconds "$total_stage_ms")\`"
    echo "- summed_stage_time: \`$(stage_efficiency_format_hms "$total_stage_ms")\`"
    if [[ -s "$metadata_tsv_path" ]]; then
      while IFS=$'\t' read -r key value; do
        echo "- $key: \`$value\`"
      done < "$metadata_tsv_path"
    fi
    echo
    echo "## Stage Summary"
    echo
    echo "| stage | status | duration (s) | duration | share | observed throughput | log |"
    echo "| --- | --- | ---: | --- | ---: | --- | --- |"

    local row_count=0
    while IFS=$'\t' read -r stage_name status _ _ duration_ms duration_seconds duration_hms throughput_note log_file; do
      row_count=$((row_count + 1))
      echo "| \`$stage_name\` | \`$status\` | $duration_seconds | \`$duration_hms\` | $(stage_efficiency_percent "$duration_ms" "$total_stage_ms") | \`$throughput_note\` | \`$log_file\` |"
    done < <(tail -n +2 "$tsv_path")

    if [[ "$row_count" -eq 0 ]]; then
      echo
      echo "No stages were executed in this run."
    fi
  } > "$md_path"
}


stage_efficiency_render_markdown() {
  if [[ -z "${STAGE_EFFICIENCY_MD:-}" || -z "${STAGE_EFFICIENCY_TSV:-}" ]]; then
    return 0
  fi

  stage_efficiency_render_markdown_to \
    "$STAGE_EFFICIENCY_MD" \
    "$STAGE_EFFICIENCY_TSV" \
    "$STAGE_EFFICIENCY_METADATA_TSV"
}


stage_efficiency_run() {
  local stage_name="$1"
  shift

  local stage_slug
  stage_slug="$(stage_efficiency_slug "$stage_name")"
  local stage_log_file="$STAGE_EFFICIENCY_LOG_DIR/${stage_slug}.log"
  local stage_start_ms
  local stage_end_ms
  local stage_duration_ms
  local stage_duration_seconds
  local stage_duration_hms
  local stage_status="success"
  local stage_exit_code=0
  local throughput_note

  stage_start_ms="$(stage_efficiency_now_ms)"

  set +e
  "$@" 2>&1 | tee "$stage_log_file"
  stage_exit_code=${PIPESTATUS[0]}
  set -e

  stage_end_ms="$(stage_efficiency_now_ms)"
  stage_duration_ms=$((stage_end_ms - stage_start_ms))
  stage_duration_seconds="$(stage_efficiency_format_seconds "$stage_duration_ms")"
  stage_duration_hms="$(stage_efficiency_format_hms "$stage_duration_ms")"

  if [[ "$stage_exit_code" -ne 0 ]]; then
    stage_status="failed($stage_exit_code)"
    STAGE_EFFICIENCY_STATUS="failed"
  fi

  throughput_note="$(stage_efficiency_extract_throughput_note "$stage_log_file")"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$stage_name" \
    "$stage_status" \
    "$(date -d "@$((stage_start_ms / 1000))" '+%F %T')" \
    "$(date -d "@$((stage_end_ms / 1000))" '+%F %T')" \
    "$stage_duration_ms" \
    "$stage_duration_seconds" \
    "$stage_duration_hms" \
    "$throughput_note" \
    "$stage_log_file" >> "$STAGE_EFFICIENCY_TSV"

  stage_efficiency_render_markdown

  return "$stage_exit_code"
}


stage_efficiency_finish() {
  STAGE_EFFICIENCY_STATUS="${1:-completed}"
  stage_efficiency_render_markdown
}
