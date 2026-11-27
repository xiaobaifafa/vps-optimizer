#!/usr/bin/env python3
"""Interpret NodeQuality measurements only after identity and freshness checks pass."""
import json,sys,re
report=json.load(open(sys.argv[1])); identity=json.load(open(sys.argv[2]))
trusted=identity.get("trusted_for_report_derived_diagnosis",False)
out={"trusted":trusted,"metrics":{},"recommendations":[],"warnings":[]}
if not trusted:
 out["warnings"].append("NodeQuality 报告身份或时效未通过；不生成报告派生结论。")
 json.dump(out,open(sys.argv[3],"w"),ensure_ascii=False,indent=2); raise SystemExit(0)
data=report.get("data",{})
def objects(value):
 if isinstance(value,list): return [x for x in value if isinstance(x,dict)]
 if isinstance(value,dict): return [value]
 return []
def mbps(value):
 try: return round(float(value)*8/1_000_000,2)
 except (ValueError,TypeError): return None
hardware=objects(data.get("hardware_quality"))
if hardware:
 obj=hardware[0]; cpu=obj.get("CPU",{}); mem=obj.get("Memory",{}).get("summary",{}); disk=obj.get("Disk",{}).get("summary",{})
 out["metrics"]["hardware"]={"cpu_model":cpu.get("model"),"cpu_cores":cpu.get("cores") or cpu.get("logical_cores"),"memory_total":mem.get("total"),"disk_total_bytes":disk.get("total_bytes"),"geekbench5":cpu.get("benchmarks",{}).get("geekbench5")}
ip_objects=objects(data.get("ip_quality"))
ip_summary=[]
for obj in ip_objects:
 ip=str(obj.get("Head",{}).get("IP",""))
 factors=obj.get("Factor",{}); flagged=[]
 for group in ("Proxy","Tor","VPN","Abuser","Robot"):
  flags=factors.get(group,{})
  if isinstance(flags,dict):
   flagged.extend(k for k,v in flags.items() if v is True)
 dnsbl=obj.get("Mail",{}).get("DNSBlacklist",{})
 blacklisted=int(dnsbl.get("Blacklisted") or 0) if isinstance(dnsbl,dict) else 0
 ip_summary.append({"ip":ip,"organization":obj.get("Info",{}).get("Organization"),"city":obj.get("Info",{}).get("City",{}).get("Name") if isinstance(obj.get("Info",{}).get("City"),dict) else None,"flagged_factors":flagged,"blacklisted_count":blacklisted})
 if blacklisted>0:
  out["recommendations"].append({"id":"nq-ip-blacklist","category":"ip-reputation","name":"NodeQuality IP 黑名单检测存在命中","evidence":[f"{ip or 'IP'}：黑名单命中 {blacklisted} 项"],"recommendation":"这是 IP 声誉问题，不是 TCP 参数问题；检查地址历史、邮件/滥用记录及业务解锁表现，必要时向服务商申请更换 IP。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
 if flagged:
  out["recommendations"].append({"id":"nq-ip-proxy-risk","category":"ip-reputation","name":"NodeQuality 第三方库识别到代理/VPN/滥用风险标记","evidence":[f"{ip or 'IP'}：{', '.join(flagged)}"],"recommendation":"代理/VPN 服务 IP 被识别为代理可能是预期现象，但可能影响流媒体、AI 服务和风控；不要尝试通过系统参数掩盖 IP 声誉。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
if ip_summary: out["metrics"]["ip_quality"]=ip_summary
net_objects=objects(data.get("net_quality"))
speed=[]
transfer=[]
for obj in net_objects:
 for item in (obj.get("Speedtest",[]) if isinstance(obj.get("Speedtest",[]),list) else []):
  speed.append({"node":f"{item.get('City','')} {item.get('Provider','')}".strip(),"upload_mbps":mbps(item.get("SendSpeed")),"download_mbps":mbps(item.get("ReceiveSpeed")),"upload_delay_ms":item.get("SendDelay"),"download_delay_ms":item.get("ReceiveDelay")})
 for item in (obj.get("Transfer",[]) if isinstance(obj.get("Transfer",[]),list) else []):
  delay=item.get("Delay",{})
  transfer.append({"city":item.get("City"),"upload_mbps":mbps(item.get("SendSpeed")),"download_mbps":mbps(item.get("ReceiveSpeed")),"latency_ms":delay.get("Average") if isinstance(delay,dict) else None,"upload_retransmits":item.get("SendRetransmits"),"download_retransmits":item.get("ReceiveRetransmits")})
if speed:
 vals=[x["download_mbps"] for x in speed if x["download_mbps"] is not None]
 uploads=[x["upload_mbps"] for x in speed if x["upload_mbps"] is not None]
 delays=[float(x["download_delay_ms"]) for x in speed if x["download_delay_ms"] not in (None,"")]
 out["metrics"]["speedtest"]={"results":speed,"average_download_mbps":round(sum(vals)/len(vals),2) if vals else None,"average_upload_mbps":round(sum(uploads)/len(uploads),2) if uploads else None,"average_download_delay_ms":round(sum(delays)/len(delays),2) if delays else None}
if transfer:
 vals=[x["download_mbps"] for x in transfer if x["download_mbps"] is not None]
 lat=[]\n for x in transfer:\n  try:\n   if x["latency_ms"] not in (None,""): lat.append(float(re.sub(r"[^0-9.]", "", str(x["latency_ms"]))))\n  except (ValueError,TypeError): pass
 out["metrics"]["international_transfer"]={"results":transfer,"average_download_mbps":round(sum(vals)/len(vals),2) if vals else None,"average_latency_ms":round(sum(lat)/len(lat),2) if lat else None}
 if lat and sum(lat)/len(lat)>250:
  out["recommendations"].append({"id":"nq-international-latency","category":"routing","name":"NodeQuality 国际测速平均延迟偏高","evidence":[f"国际测速平均延迟 {sum(lat)/len(lat):.1f} ms"],"recommendation":"优先分析具体目的地区域的回程/去程路由和运营商互联；这类延迟通常不能靠增大 TCP 缓冲区消除。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
logs=data.get("_logs",{})
route_log=logs.get("backroute_trace.log","") if isinstance(logs,dict) else ""
if route_log:
 lines=[x.strip() for x in route_log.splitlines() if x.strip() and ("AS" in x or "地理路径" in x)]
 out["metrics"]["backroute_trace_excerpt"]=lines[:30]
json.dump(out,open(sys.argv[3],"w"),ensure_ascii=False,indent=2)
