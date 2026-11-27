#!/usr/bin/env python3
"""Conservative evidence-based local and report-aware diagnostic rules."""
import json,sys,subprocess,pathlib
host=json.load(open(sys.argv[1])); report=json.load(open(sys.argv[2])); identity=json.load(open(sys.argv[3]))
items=[]
resource_out=subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name("analyze_resources.py")),sys.argv[1],"/dev/stdout"],capture_output=True,text=True)
if resource_out.returncode == 0:
 try: items.extend(json.loads(resource_out.stdout).get("recommendations",[]))
 except json.JSONDecodeError: pass
net=host.get("network",{})
cc=net.get("congestion_control")
available=net.get("available_congestion_controls",[])
if cc and cc!="bbr" and "bbr" in available:
 items.append({"id":"tcp-bbr-review","category":"network","name":"评估启用 BBR","evidence":[f"当前算法：{cc}",f"运行内核可用算法：{', '.join(available)}"],"recommendation":"可将 TCP 拥塞控制算法切换为 BBR；这不改变物理线路时延，实际收益取决于链路和业务负载。","risk":"medium","requires_confirmation":True,"rollback_supported":True,"decision":"pending","action":{"key":"net.ipv4.tcp_congestion_control","value":"bbr"}})
elif cc and cc!="bbr":
 items.append({"id":"tcp-bbr-unavailable","category":"network","name":"当前内核未确认提供 BBR","evidence":[f"当前算法：{cc}",f"可用算法：{', '.join(available) or '未获取'}"],"recommendation":"先确认内核模块/发行版内核能力；本工具不会自动更换内核。","risk":"high","requires_confirmation":False,"rollback_supported":False,"decision":"informational","action":None})
if not net.get("public_ipv4") and not net.get("public_ipv6"):
 items.append({"id":"public-ip-unavailable","category":"network","name":"公网地址无法确认","evidence":["IPv4 与 IPv6 外部探测均未返回结果"],"recommendation":"检查出站网络/DNS/外部探测可达性；暂不修改网络配置。","risk":"low","requires_confirmation":False,"rollback_supported":True,"decision":"informational","action":None})
report_trusted=identity.get("trusted_for_report_derived_diagnosis",False)
result={"schema_version":1,"report_source":report.get("source"),"report_identity":identity.get("status"),"report_trusted":report_trusted,"recommendations":items,"notes":["本版仅启用已实现并有本机证据支持的初始规则。","未通过身份核验的 NodeQuality 报告不会进入报告派生规则。","网络路径、时延、丢包等指标需由真实测试数据支持。"]}
json.dump(result,open(sys.argv[4],"w"),ensure_ascii=False,indent=2)
