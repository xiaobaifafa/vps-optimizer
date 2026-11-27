#!/usr/bin/env python3
"""Add resource inventory using Python stdlib only; read-only."""
import json,sys,os,shutil
p=sys.argv[1]
with open(p) as f: d=json.load(f)
try: d.setdefault("resources",{})["load_average"]=list(os.getloadavg())
except (AttributeError,OSError): pass
try: d["resources"]["uptime_seconds"]=int(float(open("/proc/uptime").read().split()[0]))
except (OSError,ValueError,IndexError): pass
try:
 mem={}
 for line in open("/proc/meminfo"):
  k,_,v=line.partition(":")
  if k in ("SwapTotal","SwapFree","MemAvailable","MemTotal"):
   mem[k+"_bytes"]=int(v.split()[0])*1024
 d["resources"]["memory"]=mem
except OSError: pass
d["resources"]["filesystems"]=[]
for mount in ("/","/var","/tmp"):
 if os.path.exists(mount):
  try:
   u=shutil.disk_usage(mount)
   if not any(x["mount"]==mount for x in d["resources"]["filesystems"]):
    d["resources"]["filesystems"].append({"mount":mount,"total_bytes":u.total,"used_bytes":u.used,"free_bytes":u.free,"use_percent":round(100*u.used/u.total,1) if u.total else None})
  except OSError: pass
try: d["resources"]["process_count"]=len(os.listdir("/proc"))-len([x for x in os.listdir("/proc") if not x.isdigit()])
except OSError: pass
with open(p,"w") as f: json.dump(d,f,ensure_ascii=False,indent=2)
