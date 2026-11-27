#!/usr/bin/env bash
# VPS Optimizer - adaptive, conservative Linux VPS network tuning
# Supports Debian 11/12/13 and Ubuntu 20.04/22.04/24.04. Other systems: diagnostics only.
set -Eeuo pipefail
IFS=$'\n\t'

VERSION="1.0.0"
CONF="/etc/sysctl.d/90-vps-optimizer.conf"
STATE_DIR="/var/lib/vps-optimizer"
STATE_FILE="$STATE_DIR/runtime-before.env"
CONF_BACKUP="$STATE_DIR/original-sysctl.conf"
CONF_EXISTED="$STATE_DIR/conf-existed"
MARKER="$STATE_DIR/applied"
LOG_FILE="$STATE_DIR/last-run.log"

log(){ printf '[%s] %s\n' "$(date '+%F %T')" "$*" | tee -a "${LOG_FILE:-/dev/null}"; }
warn(){ log "警告：$*" >&2; }
die(){ log "错误：$*" >&2; exit 1; }
have(){ command -v "$1" >/dev/null 2>&1; }

OS_ID="unknown"; OS_VERSION="unknown"; OS_PRETTY="unknown"
VIRT="unknown"; CPU_CORES=1; RAM_MB=0; SWAP_MB=0; NIC="unknown"; NIC_SPEED="unknown"; MTU="unknown"
PROFILE="unknown"; BBR_AVAILABLE=0; FQ_AVAILABLE=0; FQ_CODEL_AVAILABLE=0; SUPPORTED_OS=0

read_system(){
  if [[ -r /etc/os-release ]]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    OS_ID="${ID:-unknown}"; OS_VERSION="${VERSION_ID:-unknown}"; OS_PRETTY="${PRETTY_NAME:-unknown}"
  fi
  CPU_CORES="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)"; [[ "$CPU_CORES" =~ ^[0-9]+$ ]] || CPU_CORES=1
  RAM_MB="$(awk '/MemTotal:/ {print int($2/1024)}' /proc/meminfo 2>/dev/null || echo 0)"
  SWAP_MB="$(awk '/SwapTotal:/ {print int($2/1024)}' /proc/meminfo 2>/dev/null || echo 0)"
  if have systemd-detect-virt; then VIRT="$(systemd-detect-virt 2>/dev/null || echo none)"; fi
  if have ip; then
    NIC="$(ip -o route show default 2>/dev/null | awk 'NR==1 {for(i=1;i<=NF;i++) if($i=="dev") {print $(i+1); exit}}')"
    [[ -n "$NIC" ]] || NIC="$(ip -o link show 2>/dev/null | awk -F': ' '$2 !~ /^(lo|docker|br-|veth|virbr)/ {print $2; exit}')"
    if [[ -n "$NIC" && -r "/sys/class/net/$NIC/mtu" ]]; then MTU="$(cat "/sys/class/net/$NIC/mtu")"; fi
    if [[ -n "$NIC" && -r "/sys/class/net/$NIC/speed" ]]; then NIC_SPEED="$(cat "/sys/class/net/$NIC/speed" 2>/dev/null || echo unknown)"; fi
  fi
  case "$OS_ID:$OS_VERSION" in
    debian:11|debian:12|debian:13|ubuntu:20.04|ubuntu:22.04|ubuntu:24.04) SUPPORTED_OS=1 ;;
  esac
  if [[ -r /proc/sys/net/ipv4/tcp_available_congestion_control ]] && grep -qw bbr /proc/sys/net/ipv4/tcp_available_congestion_control; then BBR_AVAILABLE=1; fi
  if [[ -d /sys/module/sch_fq ]] || grep -q '^sch_fq ' /proc/modules 2>/dev/null || { have modinfo && modinfo -n sch_fq >/dev/null 2>&1; }; then FQ_AVAILABLE=1; fi
  if [[ -d /sys/module/sch_fq_codel ]] || grep -q '^sch_fq_codel ' /proc/modules 2>/dev/null || { have modinfo && modinfo -n sch_fq_codel >/dev/null 2>&1; }; then FQ_CODEL_AVAILABLE=1; fi
  if (( RAM_MB <= 1024 )); then PROFILE="small"; elif (( RAM_MB <= 4096 )); then PROFILE="medium"; else PROFILE="large"; fi
}

print_report(){
  read_system
  echo "========== VPS Optimizer $VERSION：主机检测 =========="
  printf '%-20s %s\n' '系统' "$OS_PRETTY" '虚拟化' "$VIRT" 'CPU核心' "$CPU_CORES" '内存' "${RAM_MB} MB" 'Swap' "${SWAP_MB} MB" '自动资源档位' "$PROFILE" '默认网卡' "$NIC" '网卡MTU' "$MTU" '网卡速率(Mbit/s)' "$NIC_SPEED"
  printf '%-20s %s\n' 'BBR支持' "$([[ $BBR_AVAILABLE == 1 ]] && echo yes || echo no)" 'sch_fq支持' "$([[ $FQ_AVAILABLE == 1 ]] && echo yes || echo no)" 'fq_codel支持' "$([[ $FQ_CODEL_AVAILABLE == 1 ]] && echo yes || echo no)"
  echo; echo '--- 当前网络参数 ---'
  for key in net.ipv4.tcp_congestion_control net.core.default_qdisc net.ipv4.tcp_mtu_probing net.core.netdev_max_backlog net.core.somaxconn net.ipv4.tcp_max_syn_backlog net.ipv4.tcp_rmem net.ipv4.tcp_wmem net.ipv6.conf.all.disable_ipv6; do
    printf '%-43s %s\n' "$key" "$(sysctl -n "$key" 2>/dev/null || echo unavailable)"
  done
  echo; echo '--- 内核与负载 ---'
  printf '%-24s %s\n' '内核版本' "$(uname -r)" '系统负载' "$(awk '{print $1, $2, $3}' /proc/loadavg 2>/dev/null || echo unavailable)" 'CPU steal(%)' "$(awk '/^cpu / {total=$2+$3+$4+$5+$6+$7+$8+$9; if (total>0) printf "%.2f", $9*100/total}' /proc/stat 2>/dev/null || echo unavailable)"
  if [[ -r /proc/net/softnet_stat ]]; then
    IFS=' ' read -r processed dropped squeezed _ < <(awk 'NR==1 {print $1, $2, $3}' /proc/net/softnet_stat)
    printf 'softnet 本 CPU：processed=%s dropped=%s time_squeeze=%s\n' "${processed:-?}" "${dropped:-?}" "${squeezed:-?}"
  fi
  if [[ -n "$NIC" && -d "/sys/class/net/$NIC/statistics" ]]; then
    for metric in rx_errors tx_errors rx_dropped tx_dropped; do printf '网卡 %-12s %s\n' "$metric" "$(cat "/sys/class/net/$NIC/statistics/$metric" 2>/dev/null || echo unavailable)"; done
  fi
  if have ss; then ss -s 2>/dev/null || true; fi
  if have systemctl; then
    for svc in xboard xray sing-box hysteria-server; do
      state="$(systemctl is-active "$svc" 2>/dev/null || true)"; [[ -n "$state" ]] && printf '%-22s %s\n' "$svc" "$state"
    done
  fi
  echo; echo '--- 适用性 ---'
  if (( SUPPORTED_OS )); then echo '系统在支持列表内，可执行自动优化。'; else echo '当前系统不在自动修改支持列表内：仅提供检测，不会写入配置。'; fi
  (( BBR_AVAILABLE )) || echo '当前内核未提供 BBR；将保留现有拥塞控制算法。'
  echo '注意：软件参数无法修复运营商上游丢包、跨境路由绕行或物理链路拥塞。'
}

choose_qdisc(){
  if (( FQ_AVAILABLE )); then echo fq
  elif (( FQ_CODEL_AVAILABLE )); then echo fq_codel
  else echo ""; fi
}

build_plan(){
  read_system
  (( SUPPORTED_OS )) || die "不支持自动修改 $OS_PRETTY；检测报告可正常使用。"
  local qdisc; qdisc="$(choose_qdisc)"
  PLAN=()
  if (( BBR_AVAILABLE )); then PLAN+=("net.ipv4.tcp_congestion_control=bbr"); fi
  if [[ -n "$qdisc" ]]; then PLAN+=("net.core.default_qdisc=$qdisc"); fi
  if [[ "$PROFILE" == small ]]; then
    PLAN+=("net.core.rmem_max=4194304" "net.core.wmem_max=4194304" "net.ipv4.tcp_rmem=4096 87380 4194304" "net.ipv4.tcp_wmem=4096 65536 4194304" "net.core.netdev_max_backlog=2048" "net.core.somaxconn=1024" "net.ipv4.tcp_max_syn_backlog=1024")
  elif [[ "$PROFILE" == medium ]]; then
    PLAN+=("net.core.rmem_max=8388608" "net.core.wmem_max=8388608" "net.ipv4.tcp_rmem=4096 87380 8388608" "net.ipv4.tcp_wmem=4096 65536 8388608" "net.core.netdev_max_backlog=4096" "net.core.somaxconn=2048" "net.ipv4.tcp_max_syn_backlog=2048")
  else
    PLAN+=("net.core.rmem_max=16777216" "net.core.wmem_max=16777216" "net.ipv4.tcp_rmem=4096 87380 16777216" "net.ipv4.tcp_wmem=4096 65536 16777216" "net.core.netdev_max_backlog=8192" "net.core.somaxconn=4096" "net.ipv4.tcp_max_syn_backlog=4096")
  fi
}

show_plan(){
  build_plan
  echo "========== 自动优化方案 =========="
  echo "资源档位：$PROFILE（CPU ${CPU_CORES}核 / RAM ${RAM_MB}MB）"
  echo "策略：仅调整可识别且受支持的 TCP / 队列参数；不改 MTU、路由、防火墙、SSH、服务配置。"
  if (( BBR_AVAILABLE )); then echo '拥塞控制：BBR（内核已明确支持）'; else echo '拥塞控制：保持当前算法（内核不支持 BBR）'; fi
  local p; for p in "${PLAN[@]}"; do printf '  %s\n' "$p"; done
  echo 'IPv6：保持现状，不擅自关闭。'
}

snapshot(){
  mkdir -p "$STATE_DIR"; chmod 700 "$STATE_DIR"
  if [[ -f "$MARKER" ]]; then warn '检测到已有优化备份；为避免覆盖首次快照，将沿用原始回滚点。'; return; fi
  : > "$STATE_FILE"
  local p key
  for p in "${PLAN[@]}"; do key="${p%%=*}"; printf '%s=%s\n' "$key" "$(sysctl -n "$key" 2>/dev/null || true)" >> "$STATE_FILE"; done
  if [[ -e "$CONF" ]]; then cp -a "$CONF" "$CONF_BACKUP"; touch "$CONF_EXISTED"; fi
}

apply(){
  [[ $EUID -eq 0 ]] || die '请使用 root 执行。'
  build_plan
  echo '即将应用以下配置：'; show_plan
  echo; read -r -p '确认应用？输入 YES 继续：' answer
  [[ "$answer" == YES ]] || { echo '已取消，未修改。'; exit 0; }
  snapshot
  {
    echo '# Managed by VPS Optimizer. Local changes may be overwritten.'
    echo "# Generated: $(date -Is) | Version: $VERSION | Profile: $PROFILE"
    local p; for p in "${PLAN[@]}"; do printf '%s = %s\n' "${p%%=*}" "${p#*=}"; done
  } > "$CONF"
  if ! sysctl -p "$CONF"; then
    warn '配置应用失败，正在回滚。'; rollback_internal; die '应用失败，已尝试恢复。'
  fi
  touch "$MARKER"
  log '优化参数已应用；未重启系统，未触碰防火墙、SSH、MTU、IPv6开关或代理服务。'
  echo "备份：$STATE_DIR"; echo '查看状态：sudo bash vps-optimizer.sh status'; echo '回滚：sudo bash vps-optimizer.sh rollback'
}

rollback_internal(){
  [[ -f "$STATE_FILE" ]] || return 1
  if [[ -f "$CONF_EXISTED" && -f "$CONF_BACKUP" ]]; then cp -a "$CONF_BACKUP" "$CONF"; else rm -f "$CONF"; fi
  while IFS='=' read -r key value; do [[ -n "$key" ]] && sysctl -w "$key=$value" >/dev/null 2>&1 || true; done < "$STATE_FILE"
  rm -f "$MARKER"
}
rollback(){
  [[ $EUID -eq 0 ]] || die '请使用 root 执行。'
  [[ -f "$MARKER" ]] || die '没有找到本工具的优化记录，无法回滚。'
  rollback_internal || die '回滚失败。'
  log '已恢复首次运行前记录的 sysctl 值和配置文件。'
  echo '注意：其他 sysctl 配置文件可能在下次启动或执行 sysctl --system 时覆盖这些值。'
}

usage(){ cat <<USAGE
VPS Optimizer $VERSION
用法：sudo bash vps-optimizer.sh <命令>

  detect    检测系统、硬件、网卡和当前网络参数（只读）
  plan      根据检测结果生成优化方案（只读）
  apply     交互确认后应用自适应优化
  status    显示当前参数和系统状态
  rollback  回滚本工具首次应用前保存的参数
  help      显示帮助

默认不关闭 IPv6，不修改防火墙/SSH/MTU/路由，不安装内核，不重启服务器。
USAGE
}

case "${1:-help}" in
  detect|status) print_report ;;
  plan) show_plan ;;
  apply) apply ;;
  rollback) rollback ;;
  help|-h|--help) usage ;;
  *) usage; exit 2 ;;
esac
