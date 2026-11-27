#!/usr/bin/env python3
"""Fail-closed transactional sysctl executor with value validation and read-back."""
import json,subprocess,sys,os,datetime
plan=json.load(open(sys.argv[1])); txn=sys.argv[2]
if plan.get("schema_version")!=1: raise SystemExit("拒绝：不支持的优化计划版本")
allow={"net.ipv4.tcp_congestion_control":{"bbr","cubic","reno"}}
actions=plan.get("approved",[])
if not isinstance(actions,list): raise SystemExit("拒绝：approved 必须是数组")
before={}
for action in actions:
 if not isinstance(action,dict): raise SystemExit("拒绝：动作格式错误")
 key,value=action.get("key"),str(action.get("value",""))
 if key not in allow or value not in allow[key]: raise SystemExit("拒绝未列入白名单的参数或值："+str(key)+"="+value)
 old=subprocess.run(["sysctl","-n",key],text=True,capture_output=True)
 if old.returncode: raise SystemExit("无法读取："+key)
 before[key]=old.stdout.strip()
os.makedirs(txn,mode=0o700,exist_ok=True)
before_path=os.path.join(txn,"before.json")
with open(before_path,"w") as f: json.dump(before,f,indent=2)
os.chmod(before_path,0o600)
journal={"started_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"applying","approved_actions":actions,"applied":[]}
journal_path=os.path.join(txn,"journal.json")
def save(): 
 with open(journal_path,"w") as f: json.dump(journal,f,ensure_ascii=False,indent=2)
 os.chmod(journal_path,0o600)
save()
try:
 for action in actions:
  key,value=action["key"],str(action["value"])
  subprocess.run(["sysctl","-w",f"{key}={value}"],check=True,capture_output=True,text=True)
  actual=subprocess.check_output(["sysctl","-n",key],text=True).strip()
  if actual!=value: raise RuntimeError(f"验证不一致：{key} expected={value} actual={actual}")
  journal["applied"].append(key); save()
 journal["status"]="applied"; journal["completed_at"]=datetime.datetime.now(datetime.timezone.utc).isoformat(); save()
 print("配置写入并即时读回验证完成；这不代表性能已经改善，也不会自动持久化到重启后。")
except Exception as exc:
 journal["status"]="rollback_after_error"; journal["error"]=str(exc); save()
 failures=[]
 for key,value in before.items():
  p=subprocess.run(["sysctl","-w",f"{key}={value}"],text=True,capture_output=True)
  if p.returncode: failures.append({"key":key,"error":p.stderr})
 journal["rollback_failures"]=failures; journal["status"]="rollback_failed" if failures else "rolled_back"; save()
 raise
