#!/usr/bin/env bash
set -Eeuo pipefail
generate_report(){
  local host="$1" report="$2" diagnosis="$3" identity="$4" output="$5"
  if [[ -f "$RUN_DIR/network-probe.json" ]]; then\n    python3 "$ROOT_DIR/tools/build_report.py" "$host" "$report" "$diagnosis" "$identity" "$output" "$RUN_DIR/network-probe.json"\n  else\n    python3 "$ROOT_DIR/tools/build_report.py" "$host" "$report" "$diagnosis" "$identity" "$output"\n  fi
}
interactive_run(){
  collect_host "$RUN_DIR/host.json"
  log '本机基线采集完成。'
  printf '\n是否执行额外 ICMP 网络探测（3 个公共目标，每个 4 次，约 15-40 秒）？[YES/NO]：'
  read -r probe_answer
  if [[ "$probe_answer" == "YES" ]]; then
    python3 "$ROOT_DIR/tools/network_probe.py" --output "$RUN_DIR/network-probe.json" || warn 'ICMP 探测失败'
  fi
  if ! nodequality_choose_report; then warn 'NodeQuality 报告未能获取；将继续本机诊断，报告来源标记为 unavailable。'; NQ_REPORT=''; fi
  local normalized="$RUN_DIR/nodequality-normalized.json"
  if [[ -n "${NQ_REPORT:-}" ]]; then
    python3 "$ROOT_DIR/tools/report_parser.py" "$NQ_REPORT" --output "$normalized" || { warn '报告解析失败；不使用该报告作为优化依据。'; NQ_REPORT=''; }
  fi
  [[ -s "$normalized" ]] || printf '{"source":"unavailable","warnings":["未提供可解析的 NodeQuality 结构化数据"]}\n' > "$normalized"
  local identity_rc=0
  python3 "$ROOT_DIR/tools/identity_check.py" "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/identity.json" || identity_rc=$?
  if (( identity_rc != 0 )); then warn '报告身份无法确认或存在差异；报告数据不会作为优化依据。'; fi
  diagnose_host "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/identity.json" "$RUN_DIR/diagnosis.json"
  python3 "$ROOT_DIR/tools/approve_plan.py" "$RUN_DIR/diagnosis.json" "$RUN_DIR/approved-plan.json"
  if [[ -s "$RUN_DIR/approved-plan.json" ]]; then
    apply_approved_plan "$RUN_DIR/approved-plan.json"
    collect_host "$RUN_DIR/host-after.json"
  fi
  generate_report "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/diagnosis.json" "$RUN_DIR/identity.json" "$RUN_DIR/final-report.md"
  log "流程结束。报告：$RUN_DIR/final-report.md"
}
