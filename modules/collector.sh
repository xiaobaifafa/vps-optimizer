#!/usr/bin/env bash
set -Eeuo pipefail
collect_host(){
  local output="$1"
  require_python
  local os_id os_version virt cpu cores ram kernel arch ipv4 ipv6 nic mtu cc qdisc
  os_id="$(. /etc/os-release 2>/dev/null; printf '%s' "${ID:-unknown}")"
  os_version="$(. /etc/os-release 2>/dev/null; printf '%s' "${VERSION_ID:-unknown}")"
  virt="$(systemd-detect-virt 2>/dev/null || echo unknown)"
  cpu="$(awk -F: '/model name|Hardware/ {sub(/^[ \t]+/,"",$2); print $2; exit}' /proc/cpuinfo)"
  cores="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)"
  ram="$(awk '/MemTotal:/ {print $2*1024}' /proc/meminfo)"
  kernel="$(uname -r)"; arch="$(uname -m)"
  ipv4="$(curl -4fsS --connect-timeout 4 --max-time 6 https://api.ipify.org 2>/dev/null || true)"
  ipv6="$(curl -6fsS --connect-timeout 4 --max-time 6 https://api64.ipify.org 2>/dev/null || true)"
  nic="$(ip -o route show default 2>/dev/null | awk 'NR==1 {for(i=1;i<=NF;i++) if($i=="dev"){print $(i+1);exit}}')"
  mtu=""; [[ -n "$nic" && -r "/sys/class/net/$nic/mtu" ]] && mtu="$(cat "/sys/class/net/$nic/mtu")"
  cc="$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null || true)"
  available_cc="$(cat /proc/sys/net/ipv4/tcp_available_congestion_control 2>/dev/null || true)"
  qdisc="$(tc qdisc show 2>/dev/null | head -n 8 || true)"
  export os_id os_version virt cpu cores ram kernel arch ipv4 ipv6 nic mtu cc qdisc available_cc
  python3 - "$output" <<'PY'
import json,os,sys,datetime
d={"collected_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"system":{"os_id":os.getenv("os_id"),"os_version":os.getenv("os_version"),"kernel":os.getenv("kernel"),"architecture":os.getenv("arch"),"virtualization":os.getenv("virt")},
"hardware":{"cpu_model":os.getenv("cpu"),"cpu_cores":int(os.getenv("cores") or 0),"memory_bytes":int(os.getenv("ram") or 0)},
"network":{"public_ipv4":os.getenv("ipv4") or None,"public_ipv6":os.getenv("ipv6") or None,"interface":os.getenv("nic") or None,"mtu":int(os.getenv("mtu") or 0) or None,"congestion_control":os.getenv("cc"),"available_congestion_controls":os.getenv("available_cc","").split(),"qdisc":os.getenv("qdisc")}}
with open(sys.argv[1],"w") as f: json.dump(d,f,indent=2,ensure_ascii=False)
PY
  python3 "$ROOT_DIR/tools/resource_enrich.py" "$output"
  chmod 600 "$output"
}
