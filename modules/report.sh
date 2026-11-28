#!/usr/bin/env bash
set -Eeuo pipefail
ask_yes_no(){
  local prompt="$1" answer
  while true; do
    if ! IFS= read -e -r -p "$prompt" answer; then return 1; fi
    case "${answer,,}" in
      yes|y) return 0 ;;
      no|n|"") return 1 ;;
      *) printf '无法识别输入，请输入 yes/y 或 no/n；可用退格键修改。\n' ;;
    esac
  done
}
generate_report(){
  local host="$1" report="$2" diagnosis="$3" identity="$4" output="$5"
  local before_probe="" after_host="" after_probe=""
  [[ -f "$RUN_DIR/network-probe.json" ]] && before_probe="$RUN_DIR/network-probe.json"
  [[ -f "$RUN_DIR/host-after.json" ]] && after_host="$RUN_DIR/host-after.json"
  [[ -f "$RUN_DIR/network-probe-after.json" ]] && after_probe="$RUN_DIR/network-probe-after.json"
  local journal="$BASE_DIR/transactions/$RUN_ID/journal.json"
  python3 "$ROOT_DIR/tools/build_report.py" "$host" "$report" "$diagnosis" "$identity" "$output" "$before_probe" "$after_host" "$after_probe" "$journal" "$RUN_DIR/approved-plan.json" "$RUN_DIR/apply.log"
}
interactive_run(){
  collect_host "$RUN_DIR/host.json"
  log '本机基线采集完成。'
  if ask_yes_no '是否执行额外网络探测（3 个公共目标 ICMP/TCP、2 个 HTTPS 目标及路由追踪，约 30-85 秒）？[yes/no]：'; then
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
  if (( identity_rc != 0 )); then warn '报告身份或测试时效核验未通过；报告数据不会作为优化依据。'; fi
  diagnose_host "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/identity.json" "$RUN_DIR/diagnosis.json"
  python3 "$ROOT_DIR/tools/approve_plan.py" "$RUN_DIR/diagnosis.json" "$RUN_DIR/approved-plan.json"
  local approved_count
  approved_count="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1])).get("approved",[])))' "$RUN_DIR/approved-plan.json")"
  if (( approved_count > 0 )); then
    if ! apply_approved_plan "$RUN_DIR/approved-plan.json" >"$RUN_DIR/apply.log" 2>&1; then
      cat "$RUN_DIR/apply.log"
      warn '优化执行失败；执行器已尝试恢复原值，正在采集当前状态并生成失败报告。'
      collect_host "$RUN_DIR/host-after.json" || warn '失败后的本机状态采集也未完成'
      generate_report "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/diagnosis.json" "$RUN_DIR/identity.json" "$RUN_DIR/final-report.md"
      log "优化未完成。失败报告：$RUN_DIR/final-report.md"
      return 1
    fi
    cat "$RUN_DIR/apply.log"
    collect_host "$RUN_DIR/host-after.json"
    if [[ -f "$RUN_DIR/network-probe.json" ]] && ask_yes_no '已执行配置调整，是否进行相同目标的优化后 ICMP 复测？[yes/no]：'; then
      python3 "$ROOT_DIR/tools/network_probe.py" --output "$RUN_DIR/network-probe-after.json" || warn '优化后 ICMP 复测失败'
    fi
  fi
  generate_report "$RUN_DIR/host.json" "$normalized" "$RUN_DIR/diagnosis.json" "$RUN_DIR/identity.json" "$RUN_DIR/final-report.md"
  log "流程结束。报告：$RUN_DIR/final-report.md"
}
