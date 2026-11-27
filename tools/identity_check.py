#!/usr/bin/env python3
"""Verify NodeQuality report identity and freshness before trusting report-derived findings."""
import json,sys,re,datetime
host=json.load(open(sys.argv[1])); report=json.load(open(sys.argv[2]))
flat={}
def walk(x,p=""):
 if isinstance(x,dict):
  for k,v in x.items(): walk(v,p+"."+k if p else k)
 elif isinstance(x,list):
  for v in x: walk(v,p)
 else: flat[p.lower()]=str(x)
walk(report.get("data",{}))
def find(keys):
 for k,v in flat.items():
  if any(x in k for x in keys): return v
 return None
def memory_bytes(value):
 m=re.search(r"([0-9.]+)\s*(B|KB|MB|GB|TB|KIB|MIB|GIB|TIB)",str(value),re.I)
 if not m: return None
 factor={"B":1,"KB":1000,"MB":1000**2,"GB":1000**3,"TB":1000**4,"KIB":1024,"MIB":1024**2,"GIB":1024**3,"TIB":1024**4}[m.group(2).upper()]
 return float(m.group(1))*factor
checks=[]
host_net=host.get("network",{}); host_hw=host.get("hardware",{})
for label,hostval,keys in [
 ("IPv4",host_net.get("public_ipv4"),("ipv4","ip address","head.ip")),
 ("CPU",host_hw.get("cpu_model"),("cpu model","processor")),
 ("CPU cores",host_hw.get("cpu_cores"),("cpu cores","cores")),
 ("memory bytes",host_hw.get("memory_bytes"),("memory.summary.total","memory total"))]:
 rv=find(keys)
 if label=="CPU" and rv is None and hostval:
  if any(str(hostval).lower() in v.lower() for v in flat.values()): rv=str(hostval)
 if label=="IPv4" and rv is None:
  candidates=[]
  for value in flat.values(): candidates.extend(re.findall(r"(?<![0-9])(?:[0-9]{1,3}[.]){3}[0-9]{1,3}(?![0-9])",value))
  candidates=list(dict.fromkeys(candidates))
  if len(candidates)==1: rv=candidates[0]
 if rv is None or hostval is None: continue
 if label in ("IPv4","CPU"):
  match=str(hostval).lower() in rv.lower() or rv.lower() in str(hostval).lower()
 elif label=="CPU cores":
  nums=re.findall(r"\d+",rv); match=bool(nums and int(nums[0])==int(hostval))
 else:
  parsed=memory_bytes(rv)
  if parsed is None: continue
  match=abs(parsed-int(hostval))/max(int(hostval),1)<=0.2
 checks.append({"field":label,"host":hostval,"report":rv,"match":match})
has_ip=any(x["field"]=="IPv4" for x in checks)
has_hardware=any(x["field"] in ("CPU","CPU cores") for x in checks)
status="unverifiable" if not (has_ip and has_hardware) else ("matched" if all(x["match"] for x in checks) else "mismatch")
advisory_checks=[]
host_virt=str(host.get("system",{}).get("virtualization") or "").lower()
report_virt=find(("os.virtualization.type","virtualization.type"))
if host_virt and report_virt:
 advisory_checks.append({"field":"virtualization","host":host_virt,"report":report_virt,"match":host_virt==report_virt.lower()})
data=report.get("data",{}); meta=data.get("_meta",data) if isinstance(data,dict) else {}
timestamp=meta.get("report_timestamp")
freshness="unknown"; age_days=None
if timestamp:
 try:
  dt=datetime.datetime.fromisoformat(str(timestamp).replace("Z","+00:00"))
  if dt.tzinfo is None: dt=dt.replace(tzinfo=datetime.timezone.utc)
  age_days=(datetime.datetime.now(datetime.timezone.utc)-dt.astimezone(datetime.timezone.utc)).total_seconds()/86400
  freshness="future_or_invalid" if age_days < -1 else ("stale" if age_days>30 else "fresh")
 except (ValueError,TypeError): freshness="invalid"
trusted=status=="matched" and freshness=="fresh"
result={"status":status,"checks":checks,"advisory_checks":advisory_checks,"freshness":freshness,"report_age_days":round(age_days,2) if age_days is not None else None,"trusted_for_report_derived_diagnosis":trusted,"minimum_identity_signals":"IPv4 plus CPU model or core count","maximum_report_age_days":30}
out=json.dumps(result,ensure_ascii=False,indent=2)
if len(sys.argv)>3: open(sys.argv[3],"w").write(out)
print(out)
sys.exit(0 if trusted else 1)
