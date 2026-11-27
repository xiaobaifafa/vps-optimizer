#!/usr/bin/env bash
set -Eeuo pipefail
generate_report(){
  local host="$1" report="$2" diagnosis="$3" output="$4"
  python3 "$ROOT_DIR/tools/build_report.py" "$host" "$report" "$diagnosis" "$output"
}
interactive_run(){
  collect_host "$RUN_DIR/host.json"
  log '本机基线采集完成。'
  if ! nodequality_choose_report; then warn 'NodeQuality 报告未能获取；将继续本机诊断，报告来源标记为 unavailable。'; NQ_REPORT=''; fi
  local normalized="$RUN_DIR/nodequality-normalized.json"
  if [[ -n "${NQ_REPORT:-}" ]]; then
    python3 "$ROOT_DIR/tools/report_parser.py" "$NQ_REPORT" --output "$normalized" || { warn '报告解析失败；不使用该报告作为优化依据。'; NQ_REPORT=''; }
  fi
  [[ -s "$normalized" ]] || printf '{"source":"unavailable","warnings":["未提供可解析的 NodeQuality 结构化数据"]}\n' > "$normalized"
  identity_check "$RUN_DIR/host.json" "$normalized" | tee "$RUN_DIR/identity.txt" || true
  diagnose_host "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/diagnosis.json"
  python3 "$ROOT_DIR/tools/approve_plan.py" "$RUN_DIR/diagnosis.json" "$RUN_DIR/approved-plan.json"
  if [[ -s "$RUN_DIR/approved-plan.json" ]]; then
    apply_approved_plan "$RUN_DIR/approved-plan.json"
    collect_host "$RUN_DIR/host-after.json"
  fi
  generate_report "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/diagnosis.json" "$RUN_DIR/final-report.md"
  log "流程结束。报告：$RUN_DIR/final-report.md"
}
