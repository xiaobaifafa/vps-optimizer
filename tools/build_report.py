#!/usr/bin/env python3
import json,sys,datetime
host=json.load(open(sys.argv[1])); report=json.load(open(sys.argv[2])); diag=json.load(open(sys.argv[3])); identity=json.load(open(sys.argv[4]))
lines=["# VPS Optimizer 3.0 诊断与优化报告","",f"生成时间：{datetime.datetime.now(datetime.timezone.utc).isoformat()}","","## VPS 信息",f"- 系统：{host.get('system',{}).get('os_id')} {host.get('system',{}).get('os_version')}",f"- 内核：{host.get('system',{}).get('kernel')}",f"- CPU：{host.get('hardware',{}).get('cpu_model')} / {host.get('hardware',{}).get('cpu_cores')} 核",f"- 内存：{host.get('hardware',{}).get('memory_bytes')} bytes",f"- 公网 IPv4：{host.get('network',{}).get('public_ipv4') or '未检测到'}","","## NodeQuality 报告",f"- 来源：{report.get('source')}",f"- 格式：{report.get('format','unknown')}",f"- 身份核验：{identity.get('status')}",f"- 报告时效：{identity.get('freshness')}（年龄 {identity.get('report_age_days')} 天）",f"- 报告是否可用于派生诊断：{identity.get('trusted_for_report_derived_diagnosis')}"]
for w in report.get("warnings",[]): lines.append("- 注意："+w)
nqdata=report.get("data",{})
if isinstance(nqdata.get("_meta"),dict): nqdata=nqdata["_meta"]
if nqdata.get("network_quality_report_url"):
 lines.append("- NodeQuality 网络质量图表（补充链接）："+nqdata["network_quality_report_url"])
if nqdata.get("upload_failed"):
 lines.append("- NodeQuality 综合报告上传：检测到上传失败提示；不能假定完整报告已保存")
for c in identity.get("checks",[]): lines.append(f"- 核验 {c['field']}：{'一致' if c['match'] else '不一致'}")
report_metrics=diag.get("report_metrics",{})
if report_metrics:
 lines += ["","## NodeQuality 专项分析"]
 hw=report_metrics.get("hardware",{})
 if hw: lines.append(f"- 测试硬件：CPU {hw.get('cpu_model')} / {hw.get('cpu_cores')} 核；内存 {hw.get('memory_total')}；Geekbench 5 {hw.get('geekbench5')}")
 for ip in report_metrics.get("ip_quality",[]):
  lines.append(f"- IP 声誉：{ip.get('ip')}；组织 {ip.get('organization')}；位置 {ip.get('city')}；黑名单命中 {ip.get('blacklisted_count')}；标记 {', '.join(ip.get('flagged_factors',[])) or '无'}")
 speed=report_metrics.get("speedtest",{})
 if speed: lines.append(f"- Speedtest 平均下载：{speed.get('average_download_mbps')} Mbps；平均上传：{speed.get('average_upload_mbps')} Mbps；平均下载延迟：{speed.get('average_download_delay_ms')} ms（{len(speed.get('results',[]))} 个测试点）")
 intl=report_metrics.get("international_transfer",{})
 if intl: lines.append(f"- 国际传输平均下载：{intl.get('average_download_mbps')} Mbps；平均延迟：{intl.get('average_latency_ms')} ms")
 for route in report_metrics.get("backroute_trace_excerpt",[]): lines.append("- 回程路由："+route)
for w in diag.get("report_insights_warnings",[]): lines.append("- NodeQuality 分析注意："+w)
lines += ["","## 诊断建议"]
for x in diag.get("recommendations",[]): lines += [f"### {x['name']}",f"- 分类：{x['category']}",f"- 证据：{'；'.join(x.get('evidence',[]))}",f"- 建议：{x['recommendation']}",f"- 风险：{x['risk']}",f"- 决策：{x.get('decision')}"]
def safe_scalar_rows(obj,prefix="",limit=60):
 rows=[]
 if isinstance(obj,dict):
  for k,v in obj.items():
   key=str(k)
   if any(x in key.lower() for x in ("password","token","secret","credential","authorization","cookie","private_key","privatekey","api_key","apikey","email","ssh_key")): continue
   rows.extend(safe_scalar_rows(v,f"{prefix}.{key}" if prefix else key,limit-len(rows)))
   if len(rows)>=limit: break
 elif isinstance(obj,list):
  for n,v in enumerate(obj[:20]):
   rows.extend(safe_scalar_rows(v,f"{prefix}[{n}]",limit-len(rows)))
   if len(rows)>=limit: break
 elif obj is None or isinstance(obj,(str,int,float,bool)):
  rows.append((prefix,str(obj)[:200]))
 return rows[:limit]
rawdata=report.get("data",{})
if identity.get("trusted_for_report_derived_diagnosis") and isinstance(rawdata,dict) and rawdata:
 lines += ["","## NodeQuality 原始测试指标摘录"]
 for section,obj in rawdata.items():
  if section in ("_meta","_logs","_html_pages","preview","html_path"): continue
  rows=safe_scalar_rows(obj)
  if rows:
   lines.append(f"### {section}")
   for key,value in rows: lines.append(f"- {key}: {value}")
elif rawdata:
 lines += ["","## NodeQuality 原始测试指标","由于报告身份或时效核验未通过，原始指标不会被引用或用于诊断。"]
resources=host.get("resources",{})
memory=resources.get("memory",{})
if memory:
 lines += ["","## 资源状态",f"- MemAvailable：{memory.get('MemAvailable_bytes')} bytes",f"- Swap：{memory.get('SwapFree_bytes')} / {memory.get('SwapTotal_bytes')} bytes 可用/总量"]
for fs in resources.get("filesystems",[]):
 lines.append(f"- 文件系统 {fs.get('mount')}：使用 {fs.get('use_percent')}%，剩余 {fs.get('free_bytes')} bytes")
if resources.get("conntrack_max"):
 lines.append(f"- Conntrack：{resources.get('conntrack_count')} / {resources.get('conntrack_max')}")
cpu_sample=resources.get("cpu_sample_1s",{})
if cpu_sample: lines.append(f"- CPU 1 秒采样：busy {cpu_sample.get('busy_percent')}%，iowait {cpu_sample.get('iowait_percent')}%，steal {cpu_sample.get('steal_percent')}%")
for disk,metrics in resources.get("disk_sample_1s",{}).items():
 lines.append(f"- 磁盘 {disk} 1 秒采样：读 {metrics.get('read_ops_per_sec')} IOPS / {metrics.get('avg_read_latency_ms')} ms，写 {metrics.get('write_ops_per_sec')} IOPS / {metrics.get('avg_write_latency_ms')} ms")
if resources.get("open_files_soft_limit") is not None: lines.append(f"- 文件描述符软限制：{resources.get('open_files_soft_limit')}")
if resources.get("tcp_counters"):
 lines.append("- TCP 累计计数："+", ".join(f"{k}={v}" for k,v in resources["tcp_counters"].items()))
if resources.get("tcp_extended_counters"):
 lines.append("- TCP 扩展累计计数："+", ".join(f"{k}={v}" for k,v in resources["tcp_extended_counters"].items()))
if resources.get("failed_systemd_units") is not None:
 lines.append(f"- systemd 失败单元数：{resources.get('failed_systemd_units')}")
if resources.get("kernel_oom_log_matches") is not None:
 lines.append(f"- 本次启动 OOM 关键词匹配数：{resources.get('kernel_oom_log_matches')}")
security=resources.get("security_inventory",{})
if security.get("ssh_effective_config"):
 lines.append("- SSH 有效配置："+", ".join(f"{k}={v}" for k,v in security["ssh_effective_config"].items()))
if security.get("firewall_service_states"):
 lines.append("- 防火墙服务状态："+", ".join(f"{k}={v}" for k,v in security["firewall_service_states"].items()))
if security.get("listening_ports") is not None:
 lines.append("- 监听端口："+", ".join(security["listening_ports"]))
probe_before=sys.argv[6] if len(sys.argv)>6 else ""
host_after_path=sys.argv[7] if len(sys.argv)>7 else ""
probe_after=sys.argv[8] if len(sys.argv)>8 else ""
apply_log_path=sys.argv[11] if len(sys.argv)>11 else ""
journal_path=sys.argv[9] if len(sys.argv)>9 else ""
plan_path=sys.argv[10] if len(sys.argv)>10 else ""
if plan_path:
 try:
  plan=json.load(open(plan_path))
  lines += ["","## 用户确认与执行记录"]
  for decision in plan.get("decisions",[]): lines.append(f"- {decision.get('id')}: {decision.get('decision')}")
  for action in plan.get("approved",[]): lines.append(f"- 已批准动作：{action.get('key')}={action.get('value')}；持久化：{'是' if action.get('persist') else '否'}")
 except (OSError,json.JSONDecodeError): lines += ["","## 用户确认与执行记录","- 无法读取审批记录"]
if journal_path and __import__("os").path.isfile(journal_path):
 try:
  journal=json.load(open(journal_path))
  lines += ["","## 优化事务状态",f"- 状态：{journal.get('status')}",f"- 已应用参数：{', '.join(journal.get('applied',[])) or '无'}",f"- 持久化配置：{'已配置' if journal.get('persistent_config') else '未启用'}"]
  if journal.get("rollback_failures"): lines.append(f"- 回滚异常：{journal.get('rollback_failures')}")
 except (OSError,json.JSONDecodeError): lines += ["","## 优化事务状态","- 无法读取事务日志"]

if host_after_path:
 try:
  after=json.load(open(host_after_path))
  lines += ["","## 配置调整后本机状态",f"- TCP 拥塞控制：{host.get('network',{}).get('congestion_control')} → {after.get('network',{}).get('congestion_control')}",f"- Swap 剩余：{host.get('resources',{}).get('memory',{}).get('SwapFree_bytes')} → {after.get('resources',{}).get('memory',{}).get('SwapFree_bytes')} bytes"]
 except (OSError,json.JSONDecodeError): lines += ["","## 配置调整后本机状态","- 优化后快照无法读取"]
def read_probe(path):
 if not path: return None
 try: return json.load(open(path))
 except (OSError,json.JSONDecodeError): return None
before=read_probe(probe_before); after_probe=read_probe(probe_after)
if before:
 lines += ["","## ICMP 优化前测试",f"- 测试时间：{before.get('tested_at')}",f"- 方法：{before.get('method')}"]
 for x in before.get("results",[]): lines.append(f"- {x.get('target')}：状态 {x.get('status')}，丢包 {x.get('packet_loss_percent')}%，平均 RTT {x.get('rtt_avg_ms')} ms，抖动 {x.get('rtt_jitter_ms')} ms")
 for x in before.get("tcp_results",[]): lines.append(f"- TCP {x.get('target')}:{x.get('port')}：{x.get('status')}，平均连接 {x.get('connect_avg_ms')} ms")
 for x in before.get("https_results",[]): lines.append(f"- HTTPS {x.get('url')}：{x.get('status')}，DNS {x.get('dns_ms')} ms，TCP {x.get('tcp_connect_ms')} ms，TLS {x.get('tls_handshake_ms')} ms，TTFB {x.get('time_to_first_byte_ms')} ms，总耗时 {x.get('total_ms')} ms，HTTP {x.get('http_status')}")
 for x in before.get("route_results",[]): lines.append(f"- 路由 {x.get('target')}（{x.get('method')}）：{x.get('status')}\n  {x.get('output',x.get('reason',''))}")
if after_probe:
 lines += ["","## ICMP 优化后复测",f"- 测试时间：{after_probe.get('tested_at')}"]
 for x in after_probe.get("results",[]): lines.append(f"- {x.get('target')}：状态 {x.get('status')}，丢包 {x.get('packet_loss_percent')}%，平均 RTT {x.get('rtt_avg_ms')} ms，抖动 {x.get('rtt_jitter_ms')} ms")
 for x in after_probe.get("tcp_results",[]): lines.append(f"- TCP {x.get('target')}:{x.get('port')}：{x.get('status')}，平均连接 {x.get('connect_avg_ms')} ms")
 for x in after_probe.get("https_results",[]): lines.append(f"- HTTPS {x.get('url')}：{x.get('status')}，DNS {x.get('dns_ms')} ms，TCP {x.get('tcp_connect_ms')} ms，TLS {x.get('tls_handshake_ms')} ms，TTFB {x.get('time_to_first_byte_ms')} ms，总耗时 {x.get('total_ms')} ms，HTTP {x.get('http_status')}")
 for x in after_probe.get("route_results",[]): lines.append(f"- 路由 {x.get('target')}（{x.get('method')}）：{x.get('status')}\n  {x.get('output',x.get('reason',''))}")
 if before:
  b={x.get("target"):x for x in before.get("results",[])}
  lines += ["","## 前后测量对照","同目标、同探测方法的结果对照；ICMP 样本数有限，不能单独证明业务体验改善。"]
  for x in after_probe.get("results",[]):
   y=b.get(x.get("target"),{})
   if y.get("rtt_avg_ms") is not None and x.get("rtt_avg_ms") is not None:
    lines.append(f"- {x['target']} 平均 RTT：{y['rtt_avg_ms']} → {x['rtt_avg_ms']} ms")
   if y.get("packet_loss_percent") is not None and x.get("packet_loss_percent") is not None:
    lines.append(f"- {x['target']} 丢包：{y['packet_loss_percent']}% → {x['packet_loss_percent']}%")
  tb={x.get("target"):x for x in before.get("tcp_results",[])}
  for x in after_probe.get("tcp_results",[]):
   y=tb.get(x.get("target"),{})
   if y.get("connect_avg_ms") is not None and x.get("connect_avg_ms") is not None:
    lines.append(f"- TCP {x['target']} 连接耗时：{y['connect_avg_ms']} → {x['connect_avg_ms']} ms")
  hb={x.get("url"):x for x in before.get("https_results",[])}
  for x in after_probe.get("https_results",[]):
   y=hb.get(x.get("url"),{})
   if y.get("total_ms") is not None and x.get("total_ms") is not None:
    lines.append(f"- HTTPS {x['url']} 总耗时：{y['total_ms']} → {x['total_ms']} ms")
   if y.get("tls_handshake_ms") is not None and x.get("tls_handshake_ms") is not None:
    lines.append(f"- HTTPS {x['url']} TLS 握手：{y['tls_handshake_ms']} → {x['tls_handshake_ms']} ms")
if apply_log_path and __import__("os").path.isfile(apply_log_path):
 try:
  lines += ["","## 优化执行器输出"]
  log_lines=open(apply_log_path,errors="replace").read().splitlines()
  lines.extend("- "+x[:300] for x in log_lines[-40:])
 except OSError: lines.append("- 无法读取执行器输出日志")
lines += ["","## 验证边界","配置修改并通过即时读取验证，不等于性能已经改善。只有存在优化前后可比测试数据时，才报告性能改善。sysctl 是否持久化取决于用户在审批时是否明确选择；未选择持久化时仅对当前运行时生效。"]
open(sys.argv[5],"w").write("\n".join(lines)+"\n")
