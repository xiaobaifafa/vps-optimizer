#!/usr/bin/env python3
"""Conservative evidence-based rule engine; recommendations are not auto-applied."""
import json,sys
host=json.load(open(sys.argv[1])); report=json.load(open(sys.argv[2]))
items=[]
cc=host.get("network",{}).get("congestion_control")
if cc and cc!="bbr":
 items.append({"id":"tcp-bbr-review","category":"network","name":"评估 BBR 拥塞控制","evidence":[f"当前拥塞控制算法：{cc}"],"recommendation":"先检查运行内核是否提供 BBR，并评估业务连接特征；不自动安装内核或切换算法。","risk":"medium","requires_confirmation":True,"rollback_supported":True,"decision":"pending","action":None})
if not host.get("network",{}).get("public_ipv4") and not host.get("network",{}).get("public_ipv6"):
 items.append({"id":"public-ip-unavailable","category":"network","name":"公网地址无法确认","evidence":["IPv4 与 IPv6 外部探测均未返回结果"],"recommendation":"检查出站网络/DNS/外部探测可达性；暂不修改网络配置。","risk":"low","requires_confirmation":False,"rollback_supported":True,"decision":"informational","action":None})
result={"schema_version":1,"report_source":report.get("source"),"recommendations":items,"notes":["NodeQuality 分享页若没有结构化数据，不会被当作已解析的性能测试。","网络路径、时延、丢包等指标需由真实测试数据支持。"]}
json.dump(result,open(sys.argv[3],"w"),ensure_ascii=False,indent=2)
