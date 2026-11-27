#!/usr/bin/env bash
# VPS Optimizer 2.0 - one-command detect -> snapshot -> optimize -> verify -> report
set -Eeuo pipefail
IFS=$'\n\t'
APP_VERSION='2.0.1'
BASE='/var/lib/vps-optimizer'
RUN_ID="$(date +%Y%m%d-%H%M%S)"
RUN_DIR="$BASE/runs/$RUN_ID"
CONF='/etc/sysctl.d/90-vps-optimizer.conf'
LOG="$RUN_DIR/run.log"
REBOOT_REQUIRED=0
BBR_READY=0
OS_ID=unknown
OS_VERSION=unknown
RAM_MB=0
CPU_CORES=1
NIC=''
PROFILE=small
QDISC=''

log(){ printf '[%s] %s\n' "$(date '+%F %T')" "$*" | tee -a "$LOG"; }
warn(){ log "WARNING: $*"; }
die(){ log "ERROR: $*"; exit 1; }
have(){ command -v "$1" >/dev/null 2>&1; }
require_root(){ [[ $EUID -eq 0 ]] || die '请使用 root 执行：bash vps-optimizer.sh run'; }

system_info(){
  . /etc/os-release
  OS_ID="${ID:-unknown}"; OS_VERSION="${VERSION_ID:-unknown}"
  CPU_CORES="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)"
  RAM_MB="$(awk '/MemTotal:/ {print int($2/1024)}' /proc/meminfo)"
  if (( RAM_MB <= 1024 )); then PROFILE=small; elif (( RAM_MB <= 4096 )); then PROFILE=medium; else PROFILE=large; fi
  NIC="$(ip -o route show default 2>/dev/null | awk 'NR==1 {for(i=1;i<=NF;i++) if($i=="dev"){print $(i+1);exit}}')"
  [[ -n "$NIC" ]] || NIC="$(ip -o link show 2>/dev/null | awk -F': ' '$2 !~ /^(lo|docker|br-|veth|virbr)/ {gsub(/@.*/,"",$2);print $2;exit}')"
  if [[ -d /sys/module/sch_fq ]] || { have modinfo && modinfo -n sch_fq >/dev/null 2>&1; }; then QDISC=fq
  elif [[ -d /sys/module/sch_fq_codel ]] || { have modinfo && modinfo -n sch_fq_codel >/dev/null 2>&1; }; then QDISC=fq_codel
  else QDISC=''; fi
}

capture(){
  local out="$1"
  {
    echo "===== timestamp ====="; date -Is
    echo "===== os-release ====="; cat /etc/os-release 2>/dev/null || true
    echo "===== kernel ====="; uname -a; cat /proc/cmdline 2>/dev/null || true
    echo "===== virtualization ====="; systemd-detect-virt 2>&1 || true
    echo "===== cpu ====="; lscpu 2>&1 || cat /proc/cpuinfo
    echo "===== memory ====="; free -h 2>&1 || true; cat /proc/meminfo
    echo "===== disk ====="; df -hT 2>&1 || true; lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS 2>&1 || true
    echo "===== interfaces ====="; ip -details addr 2>&1 || true; ip -s link 2>&1 || true
    echo "===== routes ====="; ip route show table all 2>&1 || true; ip -6 route show table all 2>&1 || true
    echo "===== dns ====="; cat /etc/resolv.conf 2>/dev/null || true
    echo "===== tcp sysctl ====="; sysctl -a 2>/dev/null | grep -E '^(net\.(core|ipv4|ipv6)\.|vm\.)' || true
    echo "===== congestion controls ====="; cat /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null || true
    echo "===== kernel config bbr ====="; grep -E 'CONFIG_TCP_CONG_BBR|CONFIG_MODULES' "/boot/config-$(uname -r)" 2>/dev/null || true
    echo "===== module info ====="; modinfo tcp_bbr 2>&1 || true
    echo "===== softnet ====="; cat /proc/net/softnet_stat 2>/dev/null || true
    echo "===== netstat counters ====="; nstat -az 2>&1 || true
    echo "===== sockets summary ====="; ss -s 2>&1 || true
    echo "===== listening sockets ====="; ss -lntup 2>&1 || true
    echo "===== processes ====="; ps auxww 2>&1 || true
    echo "===== services ====="; systemctl --no-pager --type=service --state=running 2>&1 || true
    echo "===== load ====="; uptime 2>&1 || true; cat /proc/loadavg 2>/dev/null || true
    echo "===== cpu stat ====="; cat /proc/stat 2>/dev/null || true
    echo "===== limits ====="; ulimit -a 2>&1 || true; cat /proc/sys/fs/file-nr 2>/dev/null || true
    echo "===== kernel packages ====="; dpkg-query -W 'linux-image*' 'linux-modules*' 2>/dev/null || true
  } > "$out"
}

save_rollback(){
  mkdir -p "$BASE/backup"; chmod 700 "$BASE" "$BASE/backup"
  if [[ ! -f "$BASE/backup/original-sysctl.conf.existed" && ! -f "$BASE/backup/original-sysctl.conf.absent" ]]; then
    if [[ -e "$CONF" ]]; then cp -a "$CONF" "$BASE/backup/original-sysctl.conf"; touch "$BASE/backup/original-sysctl.conf.existed"; else touch "$BASE/backup/original-sysctl.conf.absent"; fi
  fi
  local keys=(net.ipv4.tcp_congestion_control net.core.default_qdisc net.core.rmem_max net.core.wmem_max net.ipv4.tcp_rmem net.ipv4.tcp_wmem net.core.netdev_max_backlog net.core.somaxconn net.ipv4.tcp_max_syn_backlog)
  if [[ ! -f "$BASE/backup/sysctl-before.tsv" ]]; then
    : > "$BASE/backup/sysctl-before.tsv"
    local k v; for k in "${keys[@]}"; do v="$(sysctl -n "$k" 2>/dev/null || true)"; printf '%s\t%s\n' "$k" "$v" >> "$BASE/backup/sysctl-before.tsv"; done
  fi
}

try_bbr(){
  log '检查 BBR 内核支持...'
  if grep -qw bbr /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null; then BBR_READY=1; log 'BBR 已在可用算法列表中。'; return; fi
  if have modprobe && modprobe tcp_bbr 2>>"$LOG"; then
    if grep -qw bbr /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null; then BBR_READY=1; log '已加载当前内核自带的 tcp_bbr 模块。'; return; fi
  fi
  if have modinfo && modinfo tcp_bbr >/dev/null 2>&1; then
    warn '找到 tcp_bbr 模块但加载失败；保留现状，不强制替换内核。'; return
  fi
  log '当前运行内核未提供可加载的 tcp_bbr 模块。'
  if [[ "$OS_ID" == debian ]] && have apt-get; then
    log 'Debian：通过官方 APT 源安装发行版标准内核元包 linux-image-amd64（不会自动重启）。'
    export DEBIAN_FRONTEND=noninteractive
    apt-get update 2>&1 | tee -a "$LOG"
    apt-get install -y linux-image-amd64 2>&1 | tee -a "$LOG"
    REBOOT_REQUIRED=1
    log '标准内核已安装/更新；新内核通常需重启后才能加载 BBR。当前运行内核不会被热替换。'
  else
    warn '未自动替换当前内核：此系统的安全内核包策略需要单独适配。BBR 保持未启用。'
  fi
}

current_int(){ sysctl -n "$1" 2>/dev/null | awk '{print $1}' | grep -E '^[0-9]+

apply_plan(){
  make_plan
  if (("${#PLAN[@]}" == 0)); then
    log '没有发现需要修改的安全参数；保留当前内核设置。'
    return
  fi
  {
    echo '# Managed by VPS Optimizer; review before manual edits.'
    echo "# Version=$APP_VERSION Profile=$PROFILE Generated=$(date -Is)"
    local p; for p in "${PLAN[@]}"; do printf '%s = %s\n' "${p%%=*}" "${p#*=}"; done
  } > "$CONF"
  sysctl -p "$CONF" 2>&1 | tee -a "$LOG"
  log '已写入并加载保守优化配置。'
}

verify(){
  local out="$RUN_DIR/after.txt"
  capture "$out"
  {
    echo "VPS Optimizer $APP_VERSION"
    echo "Run ID: $RUN_ID"
    echo "OS: $OS_ID $OS_VERSION"
    echo "Kernel: $(uname -r)"
    echo "CPU: $CPU_CORES cores; RAM: $RAM_MB MiB; profile: $PROFILE"
    echo "NIC: ${NIC:-unknown}; qdisc candidate: ${QDISC:-none}"
    echo "BBR active: $(grep -qw bbr /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null && echo yes || echo no)"
    echo "TCP congestion: $(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null || echo unknown)"
    echo "Default qdisc: $(sysctl -n net.core.default_qdisc 2>/dev/null || echo unknown)"
    echo "Reboot required for newly installed kernel: $REBOOT_REQUIRED"
    echo "Baseline: $RUN_DIR/before.txt"
    echo "After: $RUN_DIR/after.txt"
    echo "Log: $LOG"
    echo
    echo '===== Before/after selected sysctl ====='
    for k in net.ipv4.tcp_congestion_control net.core.default_qdisc net.core.rmem_max net.core.wmem_max net.core.netdev_max_backlog net.core.somaxconn net.ipv4.tcp_max_syn_backlog; do
      printf '%-40s before=%-20s after=%s\n' "$k" "$(awk -F '\t' -v k="$k" '$1==k{print $2}' "$BASE/backup/sysctl-before.tsv" 2>/dev/null || true)" "$(sysctl -n "$k" 2>/dev/null || echo unavailable)"
    done
  } | tee "$RUN_DIR/summary.txt"
}

run_all(){
  require_root
  mkdir -p "$RUN_DIR"; chmod 700 "$BASE" "$BASE/runs" "$RUN_DIR"
  touch "$LOG"
  system_info
  log "VPS Optimizer $APP_VERSION started; OS=$OS_ID $OS_VERSION kernel=$(uname -r) CPU=$CPU_CORES RAM=${RAM_MB}MiB profile=$PROFILE"
  log '第 1/6 步：采集优化前完整基线并保存。'
  capture "$RUN_DIR/before.txt"
  save_rollback
  log '第 2/6 步：检查/补齐 BBR。'
  try_bbr
  log '第 3/6 步：生成资源自适应方案。'
  make_plan
  printf '检测结果：%s / %s核 / %sMiB / 档位=%s / BBR=%s / qdisc=%s\n' "$OS_ID $OS_VERSION" "$CPU_CORES" "$RAM_MB" "$PROFILE" "$BBR_READY" "${QDISC:-none}" | tee -a "$LOG"
  log '第 4/6 步：应用优化参数。'
  apply_plan
  log '第 5/6 步：复测并保存优化后完整状态。'
  verify
  log '第 6/6 步：生成报告。'
  echo
  echo "完成。所有数据保存在：$RUN_DIR"
  echo "报告：$RUN_DIR/summary.txt"
  echo "完整基线：$RUN_DIR/before.txt"
  echo "优化后数据：$RUN_DIR/after.txt"
  echo "运行日志：$LOG"
  echo "回滚命令：bash vps-optimizer.sh rollback"
  if (( REBOOT_REQUIRED )); then warn '已安装发行版标准内核，但需要维护窗口手动重启后，BBR 才可能可用。未自动重启。'; fi
  if (( ! BBR_READY )); then warn '当前运行内核仍未启用 BBR；请在确认新内核可正常启动后安排重启，再运行本工具复测。'; fi
}

rollback(){
  require_root
  local state="$BASE/backup/sysctl-before.tsv"
  [[ -f "$state" ]] || die '没有回滚快照。'
  mkdir -p "$RUN_DIR"; touch "$LOG"
  if [[ -f "$BASE/backup/original-sysctl.conf.existed" ]]; then
    cp -a "$BASE/backup/original-sysctl.conf" "$CONF"
  elif [[ -f "$BASE/backup/original-sysctl.conf.absent" ]]; then
    rm -f "$CONF"
  else
    warn '未找到原始配置文件状态标记；不会擅自删除现有配置。'
  fi
  while IFS=

case "${1:-run}" in
  run|start) run_all ;;
  detect) require_root; mkdir -p "$RUN_DIR"; touch "$LOG"; capture "$RUN_DIR/detect.txt"; echo "检测结果：$RUN_DIR/detect.txt" ;;
  rollback) rollback ;;
  help|-h|--help) echo '用法：sudo bash vps-optimizer.sh [run|detect|rollback]；默认 run：检测→保存基线→处理BBR→优化→复测→报告。' ;;
  *) echo '未知命令。使用 help 查看用法。' >&2; exit 2 ;;
esac
 || echo 0; }
max_int(){ local a="$1" b="$2"; (( a > b )) && echo "$a" || echo "$b"; }

make_plan(){
  PLAN=()
  # Only change congestion control when the running kernel confirms BBR is available.
  if (( BBR_READY )); then
    PLAN+=("net.ipv4.tcp_congestion_control=bbr")
    [[ -n "$QDISC" && "$QDISC" == fq ]] && PLAN+=("net.core.default_qdisc=fq")
  fi

  # Preserve the kernel's TCP autotuning triplets. Raise global socket caps only
  # when they are below the existing TCP autotuning maxima; never shrink them.
  local tcp_rmem_max tcp_wmem_max rmem_now wmem_now
  tcp_rmem_max="$(sysctl -n net.ipv4.tcp_rmem 2>/dev/null | awk '{print $3}')"
  tcp_wmem_max="$(sysctl -n net.ipv4.tcp_wmem 2>/dev/null | awk '{print $3}')"
  rmem_now="$(current_int net.core.rmem_max)"
  wmem_now="$(current_int net.core.wmem_max)"
  [[ "$tcp_rmem_max" =~ ^[0-9]+$ ]] || tcp_rmem_max=0
  [[ "$tcp_wmem_max" =~ ^[0-9]+$ ]] || tcp_wmem_max=0
  local rmem_target wmem_target
  rmem_target="$(max_int "$rmem_now" "$tcp_rmem_max")"
  wmem_target="$(max_int "$wmem_now" "$tcp_wmem_max")"
  (( rmem_target > rmem_now )) && PLAN+=("net.core.rmem_max=$rmem_target")
  (( wmem_target > wmem_now )) && PLAN+=("net.core.wmem_max=$wmem_target")
  # Queue limits, tcp_rmem/tcp_wmem, MTU, IPv6, firewall and routes are
  # intentionally left unchanged unless measured evidence justifies a change.
}

apply_plan(){
  make_plan
  {
    echo '# Managed by VPS Optimizer; review before manual edits.'
    echo "# Version=$APP_VERSION Profile=$PROFILE Generated=$(date -Is)"
    local p; for p in "${PLAN[@]}"; do printf '%s = %s\n' "${p%%=*}" "${p#*=}"; done
  } > "$CONF"
  sysctl -p "$CONF" 2>&1 | tee -a "$LOG"
  log '已写入并加载 sysctl 优化配置。'
}

verify(){
  local out="$RUN_DIR/after.txt"
  capture "$out"
  {
    echo "VPS Optimizer $APP_VERSION"
    echo "Run ID: $RUN_ID"
    echo "OS: $OS_ID $OS_VERSION"
    echo "Kernel: $(uname -r)"
    echo "CPU: $CPU_CORES cores; RAM: $RAM_MB MiB; profile: $PROFILE"
    echo "NIC: ${NIC:-unknown}; qdisc candidate: ${QDISC:-none}"
    echo "BBR active: $(grep -qw bbr /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null && echo yes || echo no)"
    echo "TCP congestion: $(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null || echo unknown)"
    echo "Default qdisc: $(sysctl -n net.core.default_qdisc 2>/dev/null || echo unknown)"
    echo "Reboot required for newly installed kernel: $REBOOT_REQUIRED"
    echo "Baseline: $RUN_DIR/before.txt"
    echo "After: $RUN_DIR/after.txt"
    echo "Log: $LOG"
    echo
    echo '===== Before/after selected sysctl ====='
    for k in net.ipv4.tcp_congestion_control net.core.default_qdisc net.core.rmem_max net.core.wmem_max net.core.netdev_max_backlog net.core.somaxconn net.ipv4.tcp_max_syn_backlog; do
      printf '%-40s before=%-20s after=%s\n' "$k" "$(awk -F '\t' -v k="$k" '$1==k{print $2}' "$BASE/backup/sysctl-before.tsv" 2>/dev/null || true)" "$(sysctl -n "$k" 2>/dev/null || echo unavailable)"
    done
  } | tee "$RUN_DIR/summary.txt"
}

run_all(){
  require_root
  mkdir -p "$RUN_DIR"; chmod 700 "$BASE" "$BASE/runs" "$RUN_DIR"
  touch "$LOG"
  system_info
  log "VPS Optimizer $APP_VERSION started; OS=$OS_ID $OS_VERSION kernel=$(uname -r) CPU=$CPU_CORES RAM=${RAM_MB}MiB profile=$PROFILE"
  log '第 1/6 步：采集优化前完整基线并保存。'
  capture "$RUN_DIR/before.txt"
  save_rollback
  log '第 2/6 步：检查/补齐 BBR。'
  try_bbr
  log '第 3/6 步：生成资源自适应方案。'
  make_plan
  printf '检测结果：%s / %s核 / %sMiB / 档位=%s / BBR=%s / qdisc=%s\n' "$OS_ID $OS_VERSION" "$CPU_CORES" "$RAM_MB" "$PROFILE" "$BBR_READY" "${QDISC:-none}" | tee -a "$LOG"
  log '第 4/6 步：应用优化参数。'
  apply_plan
  log '第 5/6 步：复测并保存优化后完整状态。'
  verify
  log '第 6/6 步：生成报告。'
  echo
  echo "完成。所有数据保存在：$RUN_DIR"
  echo "报告：$RUN_DIR/summary.txt"
  echo "完整基线：$RUN_DIR/before.txt"
  echo "优化后数据：$RUN_DIR/after.txt"
  echo "运行日志：$LOG"
  echo "回滚命令：bash vps-optimizer.sh rollback"
  if (( REBOOT_REQUIRED )); then warn '已安装发行版标准内核，但需要维护窗口手动重启后，BBR 才可能可用。未自动重启。'; fi
  if (( ! BBR_READY )); then warn '当前运行内核仍未启用 BBR；请在确认新内核可正常启动后安排重启，再运行本工具复测。'; fi
}

rollback(){
  require_root
  local state="$BASE/backup/sysctl-before.tsv"
  [[ -f "$state" ]] || die '没有回滚快照。'
  if [[ -f "$BASE/backup/original-sysctl.conf.existed" ]]; then cp -a "$BASE/backup/original-sysctl.conf" "$CONF"
  else rm -f "$CONF"; fi
  while IFS=$'\t' read -r key value; do [[ -n "$key" && -n "$value" ]] && sysctl -w "$key=$value" >/dev/null || true; done < "$state"
  log 'sysctl 参数和本工具配置文件已回滚。其他配置文件仍可能在下次 sysctl --system 时覆盖相同参数。'
}

case "${1:-run}" in
  run|start) run_all ;;
  detect) require_root; mkdir -p "$RUN_DIR"; touch "$LOG"; capture "$RUN_DIR/detect.txt"; echo "检测结果：$RUN_DIR/detect.txt" ;;
  rollback) rollback ;;
  help|-h|--help) echo '用法：sudo bash vps-optimizer.sh [run|detect|rollback]；默认 run：检测→保存基线→处理BBR→优化→复测→报告。' ;;
  *) echo '未知命令。使用 help 查看用法。' >&2; exit 2 ;;
esac
\t' read -r key value; do
    [[ -n "$key" && -n "$value" ]] && sysctl -w "$key=$value" >>"$LOG" 2>&1 || true
  done < "$state"
  log '已恢复首次运行前保存的 sysctl 值及本工具配置文件。'
  log 'BBR 内核模块可能仍保持加载，但当前拥塞控制算法已按快照恢复；无需卸载模块。'
}

case "${1:-run}" in
  run|start) run_all ;;
  detect) require_root; mkdir -p "$RUN_DIR"; touch "$LOG"; capture "$RUN_DIR/detect.txt"; echo "检测结果：$RUN_DIR/detect.txt" ;;
  rollback) rollback ;;
  help|-h|--help) echo '用法：sudo bash vps-optimizer.sh [run|detect|rollback]；默认 run：检测→保存基线→处理BBR→优化→复测→报告。' ;;
  *) echo '未知命令。使用 help 查看用法。' >&2; exit 2 ;;
esac
 || echo 0; }
max_int(){ local a="$1" b="$2"; (( a > b )) && echo "$a" || echo "$b"; }

make_plan(){
  PLAN=()
  # Only change congestion control when the running kernel confirms BBR is available.
  if (( BBR_READY )); then
    PLAN+=("net.ipv4.tcp_congestion_control=bbr")
    [[ -n "$QDISC" && "$QDISC" == fq ]] && PLAN+=("net.core.default_qdisc=fq")
  fi

  # Preserve the kernel's TCP autotuning triplets. Raise global socket caps only
  # when they are below the existing TCP autotuning maxima; never shrink them.
  local tcp_rmem_max tcp_wmem_max rmem_now wmem_now
  tcp_rmem_max="$(sysctl -n net.ipv4.tcp_rmem 2>/dev/null | awk '{print $3}')"
  tcp_wmem_max="$(sysctl -n net.ipv4.tcp_wmem 2>/dev/null | awk '{print $3}')"
  rmem_now="$(current_int net.core.rmem_max)"
  wmem_now="$(current_int net.core.wmem_max)"
  [[ "$tcp_rmem_max" =~ ^[0-9]+$ ]] || tcp_rmem_max=0
  [[ "$tcp_wmem_max" =~ ^[0-9]+$ ]] || tcp_wmem_max=0
  local rmem_target wmem_target
  rmem_target="$(max_int "$rmem_now" "$tcp_rmem_max")"
  wmem_target="$(max_int "$wmem_now" "$tcp_wmem_max")"
  (( rmem_target > rmem_now )) && PLAN+=("net.core.rmem_max=$rmem_target")
  (( wmem_target > wmem_now )) && PLAN+=("net.core.wmem_max=$wmem_target")
  # Queue limits, tcp_rmem/tcp_wmem, MTU, IPv6, firewall and routes are
  # intentionally left unchanged unless measured evidence justifies a change.
}

apply_plan(){
  make_plan
  {
    echo '# Managed by VPS Optimizer; review before manual edits.'
    echo "# Version=$APP_VERSION Profile=$PROFILE Generated=$(date -Is)"
    local p; for p in "${PLAN[@]}"; do printf '%s = %s\n' "${p%%=*}" "${p#*=}"; done
  } > "$CONF"
  sysctl -p "$CONF" 2>&1 | tee -a "$LOG"
  log '已写入并加载 sysctl 优化配置。'
}

verify(){
  local out="$RUN_DIR/after.txt"
  capture "$out"
  {
    echo "VPS Optimizer $APP_VERSION"
    echo "Run ID: $RUN_ID"
    echo "OS: $OS_ID $OS_VERSION"
    echo "Kernel: $(uname -r)"
    echo "CPU: $CPU_CORES cores; RAM: $RAM_MB MiB; profile: $PROFILE"
    echo "NIC: ${NIC:-unknown}; qdisc candidate: ${QDISC:-none}"
    echo "BBR active: $(grep -qw bbr /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null && echo yes || echo no)"
    echo "TCP congestion: $(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null || echo unknown)"
    echo "Default qdisc: $(sysctl -n net.core.default_qdisc 2>/dev/null || echo unknown)"
    echo "Reboot required for newly installed kernel: $REBOOT_REQUIRED"
    echo "Baseline: $RUN_DIR/before.txt"
    echo "After: $RUN_DIR/after.txt"
    echo "Log: $LOG"
    echo
    echo '===== Before/after selected sysctl ====='
    for k in net.ipv4.tcp_congestion_control net.core.default_qdisc net.core.rmem_max net.core.wmem_max net.core.netdev_max_backlog net.core.somaxconn net.ipv4.tcp_max_syn_backlog; do
      printf '%-40s before=%-20s after=%s\n' "$k" "$(awk -F '\t' -v k="$k" '$1==k{print $2}' "$BASE/backup/sysctl-before.tsv" 2>/dev/null || true)" "$(sysctl -n "$k" 2>/dev/null || echo unavailable)"
    done
  } | tee "$RUN_DIR/summary.txt"
}

run_all(){
  require_root
  mkdir -p "$RUN_DIR"; chmod 700 "$BASE" "$BASE/runs" "$RUN_DIR"
  touch "$LOG"
  system_info
  log "VPS Optimizer $APP_VERSION started; OS=$OS_ID $OS_VERSION kernel=$(uname -r) CPU=$CPU_CORES RAM=${RAM_MB}MiB profile=$PROFILE"
  log '第 1/6 步：采集优化前完整基线并保存。'
  capture "$RUN_DIR/before.txt"
  save_rollback
  log '第 2/6 步：检查/补齐 BBR。'
  try_bbr
  log '第 3/6 步：生成资源自适应方案。'
  make_plan
  printf '检测结果：%s / %s核 / %sMiB / 档位=%s / BBR=%s / qdisc=%s\n' "$OS_ID $OS_VERSION" "$CPU_CORES" "$RAM_MB" "$PROFILE" "$BBR_READY" "${QDISC:-none}" | tee -a "$LOG"
  log '第 4/6 步：应用优化参数。'
  apply_plan
  log '第 5/6 步：复测并保存优化后完整状态。'
  verify
  log '第 6/6 步：生成报告。'
  echo
  echo "完成。所有数据保存在：$RUN_DIR"
  echo "报告：$RUN_DIR/summary.txt"
  echo "完整基线：$RUN_DIR/before.txt"
  echo "优化后数据：$RUN_DIR/after.txt"
  echo "运行日志：$LOG"
  echo "回滚命令：bash vps-optimizer.sh rollback"
  if (( REBOOT_REQUIRED )); then warn '已安装发行版标准内核，但需要维护窗口手动重启后，BBR 才可能可用。未自动重启。'; fi
  if (( ! BBR_READY )); then warn '当前运行内核仍未启用 BBR；请在确认新内核可正常启动后安排重启，再运行本工具复测。'; fi
}

rollback(){
  require_root
  local state="$BASE/backup/sysctl-before.tsv"
  [[ -f "$state" ]] || die '没有回滚快照。'
  if [[ -f "$BASE/backup/original-sysctl.conf.existed" ]]; then cp -a "$BASE/backup/original-sysctl.conf" "$CONF"
  else rm -f "$CONF"; fi
  while IFS=$'\t' read -r key value; do [[ -n "$key" && -n "$value" ]] && sysctl -w "$key=$value" >/dev/null || true; done < "$state"
  log 'sysctl 参数和本工具配置文件已回滚。其他配置文件仍可能在下次 sysctl --system 时覆盖相同参数。'
}

case "${1:-run}" in
  run|start) run_all ;;
  detect) require_root; mkdir -p "$RUN_DIR"; touch "$LOG"; capture "$RUN_DIR/detect.txt"; echo "检测结果：$RUN_DIR/detect.txt" ;;
  rollback) rollback ;;
  help|-h|--help) echo '用法：sudo bash vps-optimizer.sh [run|detect|rollback]；默认 run：检测→保存基线→处理BBR→优化→复测→报告。' ;;
  *) echo '未知命令。使用 help 查看用法。' >&2; exit 2 ;;
esac
