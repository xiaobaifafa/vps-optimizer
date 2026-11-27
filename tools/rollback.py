#!/usr/bin/env python3
"""Restore a recorded transaction and verify each restored sysctl value."""
import json,subprocess,sys,os
txn=sys.argv[1]; state=json.load(open(os.path.join(txn,"before.json")))
journal_path=os.path.join(txn,"journal.json")
journal=json.load(open(journal_path)) if os.path.isfile(journal_path) else {}
if journal and journal.get("status") not in ("applied","rollback_failed","rollback_after_error"):
 raise SystemExit("该事务不是可回滚状态："+str(journal.get("status")))
allow={"net.ipv4.tcp_congestion_control"}
failures=[]
for key,value in state.items():
 if key not in allow: failures.append({"key":key,"error":"key not in rollback allow-list"}); continue
 p=subprocess.run(["sysctl","-w",f"{key}={value}"],text=True,capture_output=True)
 if p.returncode:
  failures.append({"key":key,"error":p.stderr}); continue
 actual=subprocess.run(["sysctl","-n",key],text=True,capture_output=True)
 if actual.returncode or actual.stdout.strip()!=value:
  failures.append({"key":key,"error":"read-back verification failed"})
 else: print("已恢复并验证",key,"=",value)
if journal:
 journal["status"]="rollback_failed" if failures else "rolled_back"
 journal["rollback_failures"]=failures
 with open(journal_path,"w") as f: json.dump(journal,f,ensure_ascii=False,indent=2)
if failures:
 print(json.dumps(failures,ensure_ascii=False,indent=2),file=sys.stderr); raise SystemExit(1)
