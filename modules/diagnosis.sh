#!/usr/bin/env bash
set -Eeuo pipefail
diagnose_host(){
  local host="$1" report="$2" identity="$3" output="$4"
  local base="$RUN_DIR/diagnosis-base.json" resource="$RUN_DIR/resource-recommendations.json"
  python3 "$ROOT_DIR/tools/diagnose.py" "$host" "$report" "$identity" "$base"
  python3 "$ROOT_DIR/tools/analyze_resources.py" "$host" "$resource"
  python3 "$ROOT_DIR/tools/report_rules.py" "$report" "$identity" "$RUN_DIR/report-insights.json"
  python3 "$ROOT_DIR/tools/merge_diagnosis.py" "$base" "$resource" "$output" "$RUN_DIR/report-insights.json"
}
