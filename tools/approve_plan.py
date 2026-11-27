#!/usr/bin/env python3
"""Fail-closed per-item approval; only known, preconditioned actions enter the plan."""
import json,sys
d=json.load(open(sys.argv[1])); approved=[]; decisions=[]
ALLOWED={"net.ipv4.tcp_congestion_control":{"bbr","cubic","reno"}}
for item in d.get("recommendations",[]):
 print("\n["+item["category"]+"] "+item["name"])
 print("证据："+("; ".join(item.get("evidence",[])) or "无"))
 print("建议："+item["recommendation"])
 print("风险："+item["risk"])
 action=item.get("action")
 if not action:
  decisions.append({"id":item.get("id"),"decision":"informational"})
  print("此项仅提供诊断，不执行系统修改。")
  continue
 key=action.get("key"); value=str(action.get("value",""))
 if key not in ALLOWED or value not in ALLOWED[key]:
  decisions.append({"id":item.get("id"),"decision":"rejected_unknown_action"})
  print("拒绝：动作不在允许列表内。")
  continue
 ans=input("执行此项？输入 YES 才执行，其余均视为 NO：[YES/NO] ").strip().upper()
 if ans=="YES":
  persist=input("是否写入 /etc/sysctl.d/99-vps-optimizer.conf，重启后继续生效？输入 YES 才持久化：[YES/NO] ").strip().upper()=="YES"
  approved.append({"key":key,"value":value,"persist":persist,"recommendation_id":item.get("id")})
  decisions.append({"id":item.get("id"),"decision":"approved","persistent":persist})
 else: decisions.append({"id":item.get("id"),"decision":"declined"})
json.dump({"schema_version":1,"approved":approved,"decisions":decisions},open(sys.argv[2],"w"),ensure_ascii=False,indent=2)
