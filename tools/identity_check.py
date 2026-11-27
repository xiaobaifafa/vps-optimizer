#!/usr/bin/env python3
import json,sys,re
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
 ("IPv4",h.get("network",{}).get("public_ipv4"),("ipv4","ip address")),
 ("CPU",h.get("hardware",{}).get("cpu_model"),("cpu model","processor")),
 ("CPU cores",h.get("hardware",{}).get("cpu_cores"),("cpu cores","cores")),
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
has_ip=any(x["field"]=="IPv4" for x in checks)\nhas_hardware=any(x["field"] in ("CPU","CPU cores") for x in checks)\nstatus="unverifiable" if not (has_ip and has_hardware) else ("matched" if all(x["match"] for x in checks) else "mismatch")
result={"status":status,"checks":checks,"trusted_for_report_derived_diagnosis":status=="matched","minimum_independent_checks":2}
out=json.dumps(result,ensure_ascii=False,indent=2)
if len(sys.argv)>3: open(sys.argv[3],"w").write(out)
print(out)
sys.exit(0 if status=="matched" else 1)
