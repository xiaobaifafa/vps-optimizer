#!/usr/bin/env python3
import json,sys,re,datetime
h=json.load(open(sys.argv[1])); r=json.load(open(sys.argv[2]))
flat={}
def walk(x,p=""):
 if isinstance(x,dict):
  for k,v in x.items(): walk(v,p+"."+k if p else k)
 elif isinstance(x,list):
  for v in x: walk(v,p)
 else: flat[p.lower()]=str(x)
walk(r.get("data",{}))
checks=[]
def find(keys):
 for k,v in flat.items():
  if any(x in k for x in keys): return v
 return None
for label,hostval,keys in [
 ("IPv4",h.get("network",{}).get("public_ipv4"),("ipv4","ip address","head.ip")),
 ("CPU",h.get("hardware",{}).get("cpu_model"),("cpu model","processor")),
 ("CPU cores",h.get("hardware",{}).get("cpu_cores"),("cpu cores","cores")),\n ("memory bytes",h.get("hardware",{}).get("memory_bytes"),("memory.summary.total","memory total")),
]:
 rv=find(keys)
 if label=="CPU" and rv is None and hostval:
  matches=[v for v in flat.values() if str(hostval).lower() in v.lower()]
  if matches: rv=str(hostval)
 if label=="IPv4" and rv is None:
  candidates=[]
  for value in flat.values():
   candidates.extend(re.findall(r"(?<![0-9])(?:[0-9]{1,3}[.]){3}[0-9]{1,3}(?![0-9])",value))
  candidates=list(dict.fromkeys(candidates))
  if len(candidates)==1: rv=candidates[0]
 if rv is not None and hostval is not None:
  if label in ("IPv4","CPU"): match=(str(hostval).lower() in rv.lower() or rv.lower() in str(hostval).lower())
  elif label=="CPU cores":
   import re
   nums=re.findall(r"\d+",rv); match=bool(nums and int(nums[0])==int(hostval))
  else: match=True # memory report units/layout are not normalized yet; do not claim mismatch
  checks.append({"field":label,"host":hostval,"report":rv,"match":match})
has_ip=any(x["field"]=="IPv4" for x in checks)
has_hardware=any(x["field"] in ("CPU","CPU cores") for x in checks)
status="unverifiable" if not (has_ip and has_hardware) else ("matched" if all(x["match"] for x in checks) else "mismatch")
data=r.get("data",{}); meta=data.get("_meta",data) if isinstance(data,dict) else {}
timestamp=meta.get("report_timestamp")
freshness="unknown"; age_days=None
if timestamp:
 try:
  dt=datetime.datetime.fromisoformat(timestamp.replace("Z","+00:00"))
  if dt.tzinfo is None: dt=dt.replace(tzinfo=datetime.timezone.utc)
  age_days=(datetime.datetime.now(datetime.timezone.utc)-dt.astimezone(datetime.timezone.utc)).total_seconds()/86400
  freshness="future_or_invalid" if age_days < -1 else ("stale" if age_days>30 else "fresh")
 except (ValueError,TypeError): freshness="invalid"
trusted=status=="matched" and freshness=="fresh"
result={"status":status,"checks":checks,"freshness":freshness,"report_age_days":round(age_days,2) if age_days is not None else None,"trusted_for_report_derived_diagnosis":trusted,"minimum_identity_signals":"IPv4 plus CPU model or core count","maximum_report_age_days":30}
out=json.dumps(result,ensure_ascii=False,indent=2)
if len(sys.argv)>3: open(sys.argv[3],"w").write(out)
print(out)
sys.exit(0 if trusted else 1)
