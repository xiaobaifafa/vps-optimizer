#!/usr/bin/env python3
"""Fail-closed transactional sysctl executor with optional managed persistence."""
import json,subprocess,sys,os,datetime,base64,tempfile
plan=json.load(open(sys.argv[1])); txn=sys.argv[2]
if plan.get("schema_version")!=1: raise SystemExit("拒绝：不支持的优化计划版本")
allow={"net.ipv4.tcp_congestion_control":{"bbr","cubic","reno"}}
actions=plan.get("approved",[])
if not isinstance(actions,list) or len(actions)>16: raise SystemExit("拒绝：approved 必须是最多 16 项的数组")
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
before={}; persistent=[]; seen=set()
for action in actions:
 if not isinstance(action,dict): raise SystemExit("拒绝：动作格式错误")
 if set(action)-{"key","value","persist","recommendation_id"}: raise SystemExit("拒绝：动作包含未知字段")
 if "recommendation_id" in action and not isinstance(action["recommendation_id"],str): raise SystemExit("拒绝：recommendation_id 必须是字符串")
 key,value=action.get("key"),action.get("value")
 if not isinstance(key,str) or not isinstance(value,str): raise SystemExit("拒绝：key/value 必须是字符串")
 if key in seen: raise SystemExit("拒绝：同一参数不能在计划中重复出现："+key)
 seen.add(key)
 persist=action.get("persist",False)
 if not isinstance(persist,bool): raise SystemExit("拒绝：persist 必须为布尔值")
 if key not in allow or value not in allow[key]: raise SystemExit("拒绝未列入白名单的参数或值："+str(key)+"="+value)
 old=subprocess.run(["sysctl","-n",key],text=True,capture_output=True)
 if old.returncode: raise SystemExit("无法读取："+key)
 before[key]=old.stdout.strip()
 if persist: persistent.append(action)
os.makedirs(txn,mode=0o700,exist_ok=True)
before_path=os.path.join(txn,"before.json")
atomic_json(before_path,before)
config_dir=os.environ.get("VPS_OPTIMIZER_SYSCTL_DIR","/etc/sysctl.d")
config_path=os.path.join(config_dir,"99-vps-optimizer.conf")
if os.path.isfile(config_path):
 existing=open(config_path,"r",errors="replace").read()
 if "# Managed by VPS Optimizer" in existing:
  for action in actions:
   if not action.get("persist",False):
    key=action["key"]
    if any(line.strip().split("=",1)[0].strip()==key for line in existing.splitlines() if "=" in line and not line.lstrip().startswith("#")):
     raise SystemExit("现有工具管理配置已持久化该参数，但本次选择仅运行时生效；请先回滚旧事务或明确批准持久化变更。")
config_before={"changed":bool(persistent),"existed":os.path.isfile(config_path),"content_b64":None,"mode":None}
if persistent:
 os.makedirs(config_dir,exist_ok=True)
 if config_before["existed"]:
  old_data=open(config_path,"rb").read()
  if b"# Managed by VPS Optimizer" not in old_data:
   raise SystemExit("拒绝覆盖非本工具管理的 sysctl 配置："+config_path)
  config_before["content_b64"]=base64.b64encode(old_data).decode()
  config_before["mode"]=os.stat(config_path).st_mode & 0o777
 atomic_json(os.path.join(txn,"before-config.json"),config_before)
journal={"started_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"applying","approved_actions":actions,"applied":[],"persistent_config":config_path if persistent else None}
journal_path=os.path.join(txn,"journal.json")
def save():
 atomic_json(journal_path,journal)
def restore_config():
 if not persistent: return
 if config_before["existed"]:
  data=base64.b64decode(config_before["content_b64"])
  fd,tmp=tempfile.mkstemp(prefix=".vps-optimizer-",dir=config_dir)
  with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
  os.chmod(tmp,config_before["mode"] or 0o644); os.replace(tmp,config_path)
 else:
  try: os.unlink(config_path)
  except FileNotFoundError: pass
save()
try:
 if persistent:
  lines=["# Managed by VPS Optimizer; changes are recorded in transaction journal."]
  for action in persistent: lines.append(f"{action['key']} = {action['value']}")
  fd,tmp=tempfile.mkstemp(prefix=".vps-optimizer-",dir=config_dir)
  with os.fdopen(fd,"w") as f: f.write("\n".join(lines)+"\n"); f.flush(); os.fsync(f.fileno())
  os.chmod(tmp,0o644); os.replace(tmp,config_path)
  subprocess.run(["sysctl","-p",config_path],check=True,capture_output=True,text=True)
 for action in actions:
  key,value=action["key"],str(action["value"])
  if not action.get("persist",False):
   subprocess.run(["sysctl","-w",f"{key}={value}"],check=True,capture_output=True,text=True)
  actual=subprocess.check_output(["sysctl","-n",key],text=True).strip()
  if actual!=value: raise RuntimeError(f"验证不一致：{key} expected={value} actual={actual}")
  journal["applied"].append(key); save()
 journal["status"]="applied"; journal["completed_at"]=datetime.datetime.now(datetime.timezone.utc).isoformat(); save()
 if persistent:\n  print("持久化配置已写入并即时读回验证；性能改善仍需同方法复测。")\n else:\n  print("仅运行时参数已生效并即时读回验证；未写入持久化配置，重启后通常恢复原值。性能改善仍需同方法复测。")
except Exception as exc:
 journal["status"]="rollback_after_error"; journal["error"]=str(exc); save()
 failures=[]
 try: restore_config()
 except Exception as e: failures.append({"config":config_path,"error":str(e)})
 for key,value in before.items():
  p=subprocess.run(["sysctl","-w",f"{key}={value}"],text=True,capture_output=True)
  if p.returncode: failures.append({"key":key,"error":p.stderr})
 journal["rollback_failures"]=failures; journal["status"]="rollback_failed" if failures else "rolled_back"; save()
 raise
