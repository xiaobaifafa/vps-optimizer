#!/usr/bin/env python3
"""Interactive YES/NO approval; emits an empty plan unless safe, explicitly approved actions exist."""
import json,sys
d=json.load(open(sys.argv[1])); approved=[]
for item in d.get("recommendations",[]):
 print("\n["+item["category"]+"] "+item["name"])
 print("证据："+("; ".join(item.get("evidence",[])) or "无"))
 print("建议："+item["recommendation"])
 print("风险："+item["risk"])
 if item.get("action"):
  ans=input("执行此项？[YES/NO] ").strip().upper()
  if ans=="YES": approved.append(item["action"])
 else: print("此项目前仅提供诊断，不提供自动修改动作。")
json.dump({"approved":approved},open(sys.argv[2],"w"),ensure_ascii=False,indent=2)
