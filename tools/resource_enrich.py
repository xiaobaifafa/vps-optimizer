#!/usr/bin/env python3
"""Add read-only host resource inventory using Python standard library only."""
import json,sys,os,shutil,resource,subprocess,re,time
p=sys.argv[1]
with open(p) as f: d=json.load(f)
r=d.setdefault("resources",{})
try: r["load_average"]=list(os.getloadavg())
except (AttributeError,OSError): pass
try: r["uptime_seconds"]=int(float(open("/proc/uptime").read().split()[0]))
except (OSError,ValueError,IndexError): pass
try:
 mem={}
 for line in open("/proc/meminfo"):
  k,_,v=line.partition(":")
  if k in ("SwapTotal","SwapFree","MemAvailable","MemTotal"):
   mem[k+"_bytes"]=int(v.split()[0])*1024
 r["memory"]=mem
except OSError: pass
r["filesystems"]=[]
for mount in ("/","/var","/tmp"):
 if os.path.exists(mount):
  try:
   u=shutil.disk_usage(mount)
   if not any(x["mount"]==mount for x in r["filesystems"]):
    r["filesystems"].append({"mount":mount,"total_bytes":u.total,"used_bytes":u.used,"free_bytes":u.free,"use_percent":round(100*u.used/u.total,1) if u.total else None})
  except OSError: pass
try: r["process_count"]=sum(1 for x in os.listdir("/proc") if x.isdigit())
except OSError: pass
try: r["open_files_soft_limit"]=resource.getrlimit(resource.RLIMIT_NOFILE)[0]
except (AttributeError,OSError): pass
try: r["open_files_soft_limit"]=resource.getrlimit(resource.RLIMIT_NOFILE)[0]
except (AttributeError,OSError): pass
interfaces={}
for name in os.listdir("/sys/class/net"):
 if name=="lo": continue
 counters={}
 for key in ("rx_bytes","tx_bytes","rx_errors","tx_errors","rx_dropped","tx_dropped"):
  try: counters[key]=int(open(f"/sys/class/net/{name}/statistics/{key}").read())
  except (OSError,ValueError): pass
 interfaces[name]=counters
r["network_interfaces"]=interfaces
try:
 q=subprocess.run(["systemctl","list-units","--failed","--no-legend","--plain"],capture_output=True,text=True,timeout=3)
 r["failed_systemd_units"]=len([x for x in q.stdout.splitlines() if x.strip()]) if q.returncode==0 else None
except (FileNotFoundError,subprocess.TimeoutExpired): r["failed_systemd_units"]=None
try:
 q=subprocess.run(["journalctl","-k","-b","--no-pager","-g","out of memory|oom-kill|killed process"],capture_output=True,text=True,timeout=4)
 r["kernel_oom_log_matches"]=len([x for x in q.stdout.splitlines() if x.strip()]) if q.returncode==0 else None
except (FileNotFoundError,subprocess.TimeoutExpired): r["kernel_oom_log_matches"]=None
try:
 lines=open("/proc/net/snmp").read().splitlines()
 for i,line in enumerate(lines[:-1]):
  if line.startswith("Tcp:") and lines[i+1].startswith("Tcp:"):
   keys=line.split()[1:]; vals=lines[i+1].split()[1:]
   data=dict(zip(keys,vals))
   r["tcp_counters"]={k:int(data[k]) for k in ("ActiveOpens","PassiveOpens","AttemptFails","EstabResets","InSegs","OutSegs","RetransSegs") if k in data}
   break
except (OSError,ValueError): pass
try:
 lines=open("/proc/net/netstat").read().splitlines()
 for i,line in enumerate(lines[:-1]):
  if line.startswith("TcpExt:") and lines[i+1].startswith("TcpExt:"):
   keys=line.split()[1:]; vals=lines[i+1].split()[1:]; data=dict(zip(keys,vals))
   r["tcp_extended_counters"]={k:int(data[k]) for k in ("ListenOverflows","ListenDrops","TCPTimeouts","TCPSynRetrans","TCPBacklogDrop") if k in data}
   break
except (OSError,ValueError): pass
for label,path in (("count","/proc/sys/net/netfilter/nf_conntrack_count"),("max","/proc/sys/net/netfilter/nf_conntrack_max")):
 try: r["conntrack_"+label]=int(open(path).read().strip())
 except (OSError,ValueError): r["conntrack_"+label]=None
psi={}
for resource_name in ("cpu","memory","io"):
 try:
  entries={}
  for line in open(f"/proc/pressure/{resource_name}"):
   fields=line.split()
   if not fields: continue
   kind=fields[0]; values={}
   for item in fields[1:]:
    if "=" in item:
     k,v=item.split("=",1)
     try: values[k]=float(v)
     except ValueError: pass
   entries[kind]=values
  psi[resource_name]=entries
 except OSError: pass
r["pressure_stall_information"]=psi
def cpu_ticks():
 try:
  fields=open("/proc/stat").readline().split()[1:]
  return [int(x) for x in fields]
 except (OSError,ValueError): return []
def disk_ticks():
 result={}
 try:
  for name in os.listdir("/sys/block"):
   try:
    v=[int(x) for x in open(f"/sys/block/{name}/stat").read().split()]
    if len(v)>=10: result[name]={"read_ops":v[0],"read_ms":v[3],"write_ops":v[4],"write_ms":v[7],"in_progress":v[8]}
   except (OSError,ValueError): pass
 except OSError: pass
 return result
cpu_a=cpu_ticks(); disk_a=disk_ticks(); time.sleep(1); cpu_b=cpu_ticks(); disk_b=disk_ticks()
if len(cpu_a)>=8 and len(cpu_b)>=8:
 delta=[max(0,b-a) for a,b in zip(cpu_a,cpu_b)]; total=sum(delta[:8])
 if total:
  r["cpu_sample_1s"]={"busy_percent":round(100*(total-delta[3]-delta[4])/total,2),"iowait_percent":round(100*delta[4]/total,2),"steal_percent":round(100*delta[7]/total,2)}
disk_sample={}
for name,b in disk_b.items():
 a=disk_a.get(name)
 if not a: continue
 rd=b["read_ops"]-a["read_ops"]; wr=b["write_ops"]-a["write_ops"]
 disk_sample[name]={"read_ops_per_sec":rd,"write_ops_per_sec":wr,"avg_read_latency_ms":round((b["read_ms"]-a["read_ms"])/rd,2) if rd>0 else None,"avg_write_latency_ms":round((b["write_ms"]-a["write_ms"])/wr,2) if wr>0 else None,"io_in_progress":b["in_progress"]}
r["disk_sample_1s"]=disk_sample
security={}
if shutil.which("sshd"):
 try:
  q=subprocess.run(["sshd","-T"],capture_output=True,text=True,timeout=4)
  if q.returncode==0:
   cfg={}
   for line in q.stdout.splitlines():
    parts=line.split()
    if len(parts)>=2 and parts[0] in ("permitrootlogin","passwordauthentication","pubkeyauthentication","maxauthtries","port"):
     cfg[parts[0]]=parts[1]
   security["ssh_effective_config"]=cfg
 except subprocess.TimeoutExpired: security["ssh_effective_config_status"]="timeout"
for service in ("ufw","firewalld","nftables"):
 try:
  q=subprocess.run(["systemctl","is-active",service],capture_output=True,text=True,timeout=2)
  security.setdefault("firewall_service_states",{})[service]=q.stdout.strip() or "unknown"
 except (FileNotFoundError,subprocess.TimeoutExpired): security.setdefault("firewall_service_states",{})[service]="unknown"
try:
 q=subprocess.run(["ss","-H","-lntu"],capture_output=True,text=True,timeout=3)
 if q.returncode==0:
  ports=set()
  for line in q.stdout.splitlines():
   parts=line.split()
   if len(parts)>=5:
    endpoint=parts[4]
    if ":" in endpoint: ports.add(endpoint.rsplit(":",1)[-1].strip("[]"))
  security["listening_ports"]=sorted(ports)
except (FileNotFoundError,subprocess.TimeoutExpired): pass
r["security_inventory"]=security
with open(p,"w") as f: json.dump(d,f,ensure_ascii=False,indent=2)
