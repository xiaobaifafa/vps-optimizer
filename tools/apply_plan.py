#!/usr/bin/env python3
"""Apply an allow-listed sysctl plan with per-transaction backup and verification."""
import json,subprocess,sys,os
plan=json.load(open(sys.argv[1])); txn=sys.argv[2]
allow={"net.ipv4.tcp_congestion_control","net.core.default_qdisc","net.core.rmem_max","net.core.wmem_max"}
before={}
for action in plan.get("approved",[]):
 key,value=action.get("key"),str(action.get("value",""))
 if key not in allow: raise SystemExit("拒绝未列入白名单的参数："+str(key))
 old=subprocess.run(["sysctl","-n",key],text=True,capture_output=True)
 if old.returncode: raise SystemExit("无法读取："+key)
 before[key]=old.stdout.strip()
json.dump(before,open(os.path.join(txn,"before.json"),"w"),indent=2)
os.chmod(os.path.join(txn,"before.json"),0o600)
applied=[]
try:
 for action in plan.get("approved",[]):
  key,value=action["key"],str(action["value"])
  subprocess.run(["sysctl","-w",f"{key}={value}"],check=True,capture_output=True,text=True)
  actual=subprocess.check_output(["sysctl","-n",key],text=True).strip()
  if actual!=value: raise RuntimeError(f"验证不一致：{key} expected={value} actual={actual}")
  applied.append(key)
 json.dump({"applied":applied},open(os.path.join(txn,"applied.json"),"w"),indent=2)
 print("修改及即时读取验证完成；不代表性能已经改善。")
except Exception:
 for key,value in before.items(): subprocess.run(["sysctl","-w",f"{key}={value}"],capture_output=True)
 raise
