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
 obj=hardware[0]
 cpu=obj.get("CPU",{}) if isinstance(obj.get("CPU"),dict) else {}
 memory=obj.get("Memory",{}) if isinstance(obj.get("Memory"),dict) else {}
 mem=memory.get("summary",{}) if isinstance(memory.get("summary"),dict) else {}
 disk=obj.get("Disk",{}) if isinstance(obj.get("Disk"),dict) else {}
 disk_summary=disk.get("summary",{}) if isinstance(disk.get("summary"),dict) else {}
 benchmark=cpu.get("benchmarks",{}) if isinstance(cpu.get("benchmarks"),dict) else {}
 out["metrics"]["hardware"]={"cpu_model":cpu.get("model"),"cpu_cores":cpu.get("cores") or cpu.get("logical_cores"),"memory_total":mem.get("total"),"disk_total_bytes":disk_summary.get("total_bytes"),"geekbench5":benchmark.get("geekbench5")}
ip_objects=objects(data.get("ip_quality")); ip_summary=[]
for obj in ip_objects:
 head=obj.get("Head",{}) if isinstance(obj.get("Head"),dict) else {}
 info=obj.get("Info",{}) if isinstance(obj.get("Info"),dict) else {}
 ip=str(head.get("IP",""))
 factors=obj.get("Factor",{}) if isinstance(obj.get("Factor"),dict) else {}
 flagged=[]
 for group in ("Proxy","Tor","VPN","Abuser","Robot"):
  flags=factors.get(group,{})
  if isinstance(flags,dict): flagged.extend(k for k,v in flags.items() if v is True)
 mail=obj.get("Mail",{}) if isinstance(obj.get("Mail"),dict) else {}
 dnsbl=mail.get("DNSBlacklist",{}) if isinstance(mail.get("DNSBlacklist"),dict) else {}
 try: blacklisted=int(dnsbl.get("Blacklisted") or 0)
 except (ValueError,TypeError): blacklisted=0
 city=info.get("City")
 city_name=city.get("Name") if isinstance(city,dict) else city
 ip_summary.append({"ip":ip,"organization":info.get("Organization"),"city":city_name,"flagged_factors":flagged,"blacklisted_count":blacklisted})
 if blacklisted>0:
  out["recommendations"].append({"id":"nq-ip-blacklist","category":"ip-reputation","name":"NodeQuality IP 黑名单检测存在命中","evidence":[f"{ip or 'IP'}：黑名单命中 {blacklisted} 项"],"recommendation":"这是 IP 声誉问题，不是 TCP 参数问题；检查地址历史、邮件/滥用记录及业务解锁表现，必要时向服务商申请更换 IP。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
 if flagged:
  out["recommendations"].append({"id":"nq-ip-proxy-risk","category":"ip-reputation","name":"NodeQuality 第三方库识别到代理/VPN/滥用风险标记","evidence":[f"{ip or 'IP'}：{', '.join(flagged)}"],"recommendation":"代理/VPN 服务 IP 被识别为代理可能是预期现象，但可能影响流媒体、AI 服务和风控；不要尝试通过系统参数掩盖 IP 声誉。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
if ip_summary: out["metrics"]["ip_quality"]=ip_summary
net_objects=objects(data.get("net_quality")); speed=[]; transfer=[]
for obj in net_objects:
 speed_items=obj.get("Speedtest",[]) if isinstance(obj.get("Speedtest",[]),list) else []
 for item in speed_items:
  speed.append({"node":f"{item.get('City','')} {item.get('Provider','')}".strip(),"upload_mbps":mbps(item.get("SendSpeed")),"download_mbps":mbps(item.get("ReceiveSpeed")),"upload_delay_ms":item.get("SendDelay"),"download_delay_ms":item.get("ReceiveDelay")})
 transfer_items=obj.get("Transfer",[]) if isinstance(obj.get("Transfer",[]),list) else []
 for item in transfer_items:
  delay=item.get("Delay",{}) if isinstance(item.get("Delay"),dict) else {}
  transfer.append({"city":item.get("City"),"upload_mbps":mbps(item.get("SendSpeed")),"download_mbps":mbps(item.get("ReceiveSpeed")),"latency_ms":delay.get("Average"),"upload_retransmits":item.get("SendRetransmits"),"download_retransmits":item.get("ReceiveRetransmits")})
if speed:
 downloads=[x["download_mbps"] for x in speed if x["download_mbps"] is not None]
 uploads=[x["upload_mbps"] for x in speed if x["upload_mbps"] is not None]
 delays=[]
 for item in speed:
  try:
   if item["download_delay_ms"] not in (None,""): delays.append(float(re.sub(r"[^0-9.]","",str(item["download_delay_ms"]))))
  except (ValueError,TypeError): pass
 out["metrics"]["speedtest"]={"results":speed,"average_download_mbps":round(sum(downloads)/len(downloads),2) if downloads else None,"average_upload_mbps":round(sum(uploads)/len(uploads),2) if uploads else None,"average_download_delay_ms":round(sum(delays)/len(delays),2) if delays else None}
if transfer:
 downloads=[x["download_mbps"] for x in transfer if x["download_mbps"] is not None]
 lat=[]
 for item in transfer:
  try:
   if item["latency_ms"] not in (None,""): lat.append(float(re.sub(r"[^0-9.]","",str(item["latency_ms"]))))
  except (ValueError,TypeError): pass
 avg_latency=sum(lat)/len(lat) if lat else None
 out["metrics"]["international_transfer"]={"results":transfer,"average_download_mbps":round(sum(downloads)/len(downloads),2) if downloads else None,"average_latency_ms":round(avg_latency,2) if avg_latency is not None else None}
 if avg_latency is not None and avg_latency>250:
  out["recommendations"].append({"id":"nq-international-latency","category":"routing","name":"NodeQuality 国际测速平均延迟偏高","evidence":[f"国际测速平均延迟 {avg_latency:.1f} ms"],"recommendation":"优先分析具体目的地区域的回程/去程路由和运营商互联；这类延迟通常不能靠增大 TCP 缓冲区消除。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
logs=data.get("_logs",{})
route_log=logs.get("backroute_trace.log","") if isinstance(logs,dict) else ""
if route_log:
 lines=[x.strip() for x in route_log.splitlines() if x.strip() and ("AS" in x or "地理路径" in x)]
 out["metrics"]["backroute_trace_excerpt"]=lines[:30]
json.dump(out,open(sys.argv[3],"w"),ensure_ascii=False,indent=2)
