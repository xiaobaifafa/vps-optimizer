#!/usr/bin/env python3
"""Restore a recorded transaction and verify each restored sysctl value."""
import json,subprocess,sys,os,base64,tempfile
txn=sys.argv[1]; state=json.load(open(os.path.join(txn,"before.json")))
journal_path=os.path.join(txn,"journal.json")
journal=json.load(open(journal_path)) if os.path.isfile(journal_path) else {}
def atomic_json(path,value):
 directory=os.path.dirname(path)
 fd,tmp=tempfile.mkstemp(prefix=".vps-optimizer-json-",dir=directory)
 try:
  with os.fdopen(fd,"w") as f:
   json.dump(value,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
  os.chmod(tmp,0o600); os.replace(tmp,path)
  dfd=os.open(directory,os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
  try: os.fsync(dfd)
  finally: os.close(dfd)
 finally:
  if os.path.exists(tmp): os.unlink(tmp)
if journal and journal.get("status") not in ("applying","applied","rollback_failed","rollback_after_error"):
 raise SystemExit("该事务不是可回滚状态："+str(journal.get("status")))
allow={"net.ipv4.tcp_congestion_control"}
failures=[]
config_backup=os.path.join(txn,"before-config.json")
if os.path.isfile(config_backup):
 try:
  cb=json.load(open(config_backup))
  config_path=journal.get("persistent_config")
  if cb.get("changed") and config_path:
   if cb.get("existed"):
    data=base64.b64decode(cb["content_b64"])
    directory=os.path.dirname(config_path)
    fd,tmp=tempfile.mkstemp(prefix=".vps-optimizer-rollback-",dir=directory)
    with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp,cb.get("mode") or 0o644); os.replace(tmp,config_path)
   else:
    try: os.unlink(config_path)
    except FileNotFoundError: pass
   print("已恢复持久化 sysctl 配置文件。")
 except Exception as e: failures.append({"config":config_path if "config_path" in locals() else "unknown","error":str(e)})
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
 atomic_json(journal_path,journal)
if failures:
 print(json.dumps(failures,ensure_ascii=False,indent=2),file=sys.stderr); raise SystemExit(1)
