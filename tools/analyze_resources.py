#!/usr/bin/env python3
"""Evidence-only host resource rules. Emits recommendations, never mutates the host."""
import json,sys
h=json.load(open(sys.argv[1])); rec=[]; r=h.get("resources",{}); hw=h.get("hardware",{})
mem=r.get("memory",{})
st=mem.get("SwapTotal_bytes") or 0; sf=mem.get("SwapFree_bytes")
if st and sf is not None and sf/st < .1:
 rec.append({"id":"swap-nearly-full","category":"memory","name":"Swap 空间接近耗尽","evidence":[f"Swap 总量 {st} bytes，剩余 {sf} bytes"],"recommendation":"检查持续内存压力和异常进程；不要盲目增加 Swap 或调整 swappiness。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
for fs in r.get("filesystems",[]):
 pct=fs.get("use_percent")
 if pct is not None and pct>=90:
  rec.append({"id":"disk-space-"+fs.get("mount","root").replace("/","_"),"category":"disk","name":"文件系统空间紧张","evidence":[f"{fs.get('mount')} 使用率 {pct:.1f}%"],"recommendation":"定位日志、缓存和业务数据增长来源；先备份再清理，不自动删除文件。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
load=r.get("load_average")
if load:
 try:
  one=float(load[0]); cores=int(hw.get("cpu_cores") or 1)
  if one>cores*2:
   rec.append({"id":"load-high","category":"cpu","name":"系统负载明显高于 CPU 核数","evidence":[f"1 分钟 load={one:g}，逻辑核数={cores}"],"recommendation":"进一步检查 CPU 利用率、I/O wait、进程和 steal time；单看 load 不能断定 CPU 不足。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
 except (ValueError,IndexError,TypeError): pass
for name,c in r.get("network_interfaces",{}).items():
 errors=sum(c.get(k,0) for k in ("rx_errors","tx_errors","rx_dropped","tx_dropped"))
 if errors>0:
  rec.append({"id":"nic-errors-"+name,"category":"network","name":"网卡累计错误或丢包计数非零","evidence":[f"{name} 累计错误/丢弃包计数={errors}"],"recommendation":"这是自系统启动以来的累计计数，需结合采样间隔、驱动统计和业务流量判断；不能直接认定当前线路丢包。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
tcp=r.get("tcp_counters",{})
try:
 out=int(tcp.get("OutSegs",0)); retrans=int(tcp.get("RetransSegs",0))
 if out>0 and retrans/out>=.01:
  rec.append({"id":"tcp-retrans-cumulative","category":"network","name":"TCP 累计重传比例偏高，建议复测","evidence":[f"累计 RetransSegs/OutSegs={100*retrans/out:.2f}%"],"recommendation":"该比例是自启动以来累计值，受历史流量和内核计数口径影响；请进行定时差分采样后再判断当前重传率。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
except (ValueError,TypeError,ZeroDivisionError): pass
failed=r.get("failed_systemd_units")
if isinstance(failed,int) and failed>0:
 rec.append({"id":"failed-services","category":"system","name":"存在 systemd 失败服务","evidence":[f"systemctl 报告失败单元数：{failed}"],"recommendation":"逐项查看 systemctl --failed 和 journalctl；本工具不自动重启或禁用服务。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
oom=r.get("kernel_oom_log_matches")
if isinstance(oom,int) and oom>0:
 rec.append({"id":"kernel-oom-events","category":"memory","name":"本次启动内核日志存在 OOM 相关记录","evidence":[f"匹配记录数：{oom}"],"recommendation":"检查内存峰值、服务内存限制和 OOM 时间；日志匹配数量不等于独立 OOM 事件数。","risk":"high","requires_confirmation":False,"decision":"informational","action":None})
json.dump({"recommendations":rec},open(sys.argv[2],"w"),ensure_ascii=False,indent=2)
