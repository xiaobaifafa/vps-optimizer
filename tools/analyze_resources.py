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
json.dump({"recommendations":rec},open(sys.argv[2],"w"),ensure_ascii=False,indent=2)
