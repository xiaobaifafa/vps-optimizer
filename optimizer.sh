#!/usr/bin/env bash
# VPS Optimizer v3.0 - modular, evidence-driven VPS diagnostics.
set -Eeuo pipefail
IFS=$'\n\t'
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_VERSION="3.0.0"
BASE_DIR="${VPS_OPTIMIZER_HOME:-/var/lib/vps-optimizer}"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$BASHPID"
RUN_DIR="$BASE_DIR/runs/$RUN_ID"
export ROOT_DIR BASE_DIR RUN_ID RUN_DIR APP_VERSION

die(){ printf '错误：%s\n' "$*" >&2; exit 1; }
need_root(){ [[ $EUID -eq 0 ]] || die '此操作需要 root：sudo bash optimizer.sh'; }
load_modules(){
  # shellcheck source=modules/common.sh
  source "$ROOT_DIR/modules/common.sh"
  source "$ROOT_DIR/modules/collector.sh"
  source "$ROOT_DIR/modules/nodequality.sh"
  source "$ROOT_DIR/modules/identity.sh"
  source "$ROOT_DIR/modules/diagnosis.sh"
  source "$ROOT_DIR/modules/executor.sh"
  source "$ROOT_DIR/modules/report.sh"
}
usage(){
cat <<'EOF'
VPS Optimizer 3.0
用法：
  sudo bash optimizer.sh                  交互式完整诊断与优化
  sudo bash optimizer.sh detect            只采集本机信息，不修改系统
  sudo bash optimizer.sh rollback          回滚最近一次优化事务
  sudo bash optimizer.sh parse REPORT      解析本地 NodeQuality JSON/ZIP/文本报告
  sudo bash optimizer.sh version
EOF
}
main(){
  case "${1:-run}" in
    help|-h|--help) usage; return 0 ;;
    version) echo "$APP_VERSION"; return 0 ;;
  esac
  load_modules
  case "${1:-run}" in
    detect) need_root; init_run; collect_host "$RUN_DIR/host.json"; printf '本机检测结果：%s\n' "$RUN_DIR/host.json" ;;
    rollback) need_root; rollback_latest ;;
    parse) [[ -n "${2:-}" ]] || die '请提供本地报告文件路径'; parse_report "$2" ;;
    run|start) need_root; init_run; interactive_run ;;
    *) usage >&2; exit 2 ;;
  esac
}
main "$@"
