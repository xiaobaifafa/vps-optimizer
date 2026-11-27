#!/usr/bin/env python3
import json,sys,datetime
host=json.load(open(sys.argv[1])); report=json.load(open(sys.argv[2])); diag=json.load(open(sys.argv[3])); identity=json.load(open(sys.argv[4]))
lines=["# VPS Optimizer 3.0 诊断与优化报告","",f"生成时间：{datetime.datetime.now(datetime.timezone.utc).isoformat()}","","## VPS 信息",f"- 系统：{host.get('system',{}).get('os_id')} {host.get('system',{}).get('os_version')}",f"- 内核：{host.get('system',{}).get('kernel')}",f"- CPU：{host.get('hardware',{}).get('cpu_model')} / {host.get('hardware',{}).get('cpu_cores')} 核",f"- 内存：{host.get('hardware',{}).get('memory_bytes')} bytes",f"- 公网 IPv4：{host.get('network',{}).get('public_ipv4') or '未检测到'}","","## NodeQuality 报告",f"- 来源：{report.get('source')}",f"- 格式：{report.get('format','unknown')}",f"- 身份核验：{identity.get('status')}"]
for w in report.get("warnings",[]): lines.append("- 注意："+w)
for c in identity.get("checks",[]): lines.append(f"- 核验 {c['field']}：{'一致' if c['match'] else '不一致'}")
lines += ["","## 诊断建议"]
for x in diag.get("recommendations",[]): lines += [f"### {x['name']}",f"- 分类：{x['category']}",f"- 证据：{'；'.join(x.get('evidence',[]))}",f"- 建议：{x['recommendation']}",f"- 风险：{x['risk']}",f"- 决策：{x.get('decision')}"]
lines += ["","## 验证边界","配置修改并通过即时读取验证，不等于性能已经改善。只有存在优化前后可比测试数据时，才报告性能改善。"]
probe_path=sys.argv[6] if len(sys.argv)>6 else ""
if probe_path:
 try:
  probe=json.load(open(probe_path))
  lines += ["","## ICMP 网络探测",f"- 测试时间：{probe.get('tested_at')}",f"- 方法：{probe.get('method')}"]
  for x in probe.get("results",[]):
   lines.append(f"- {x.get('target')}：状态 {x.get('status')}，丢包 {x.get('packet_loss_percent')}%，平均 RTT {x.get('rtt_avg_ms')} ms，抖动 {x.get('rtt_jitter_ms')} ms")
 except (OSError,json.JSONDecodeError):
  lines += ["","## ICMP 网络探测","- 探测结果文件无法读取"]
open(sys.argv[5],"w").write("\\n".join(lines)+"\\n")
