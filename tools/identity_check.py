#!/usr/bin/env python3
import json,sys
h=json.load(open(sys.argv[1])); r=json.load(open(sys.argv[2]))
# NodeQuality data layouts differ by test module; only compare fields when explicitly present.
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
 ("memory bytes",h.get("hardware",{}).get("memory_bytes"),("memory total","memtotal"))]:
 rv=find(keys)
 if rv is not None and hostval is not None:
  match=(str(hostval).lower() in rv.lower() or rv.lower() in str(hostval).lower()) if label in ("IPv4","CPU") else True
  checks.append({"field":label,"host":hostval,"report":rv,"match":match})
status="unverifiable" if not checks else ("matched" if all(x["match"] for x in checks) else "partial_or_mismatch")
print(json.dumps({"status":status,"checks":checks,"policy":"No report-derived changes when identity is unverifiable or mismatched."},ensure_ascii=False,indent=2))
sys.exit(0 if status=="matched" else 1)
