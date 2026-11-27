#!/usr/bin/env python3
"""Evidence-only host resource rules. Emits recommendations, never mutates the host."""
import json,sys
h=json.load(open(sys.argv[1])); rec=[]; r=h.get("resources",{}); hw=h.get("hardware",{})
mem=r.get("memory",{})
st=mem.get("SwapTotal_bytes") or 0; sf=mem.get("SwapFree_bytes")
mt=mem.get("MemTotal_bytes") or 0; ma=mem.get("MemAvailable_bytes")
if mt>0 and isinstance(ma,int) and ma/mt<.1:
 rec.append({"id":"memory-available-low","category":"memory","name":"可用内存比例偏低","evidence":[f"MemAvailable={ma}/{mt} bytes ({100*ma/mt:.1f}%)"],"recommendation":"检查进程 RSS、缓存回收、容器限制和 OOM 记录；Linux 页缓存本身不是内存泄漏。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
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
conn_count=r.get("conntrack_count"); conn_max=r.get("conntrack_max")
if isinstance(conn_count,int) and isinstance(conn_max,int) and conn_max>0 and conn_count/conn_max>=.8:
 rec.append({"id":"conntrack-pressure","category":"network","name":"连接跟踪表使用率偏高","evidence":[f"conntrack {conn_count}/{conn_max} ({100*conn_count/conn_max:.1f}%)"],"recommendation":"检查连接生命周期、异常连接和业务并发；不要直接盲目提高 conntrack_max，以免增加内存占用。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
tcp_ext=r.get("tcp_extended_counters",{})
for key,label in (("ListenOverflows","监听队列溢出"),("ListenDrops","监听队列丢弃"),("TCPBacklogDrop","TCP backlog 丢弃")):
 value=tcp_ext.get(key)
 if isinstance(value,int) and value>0:
  rec.append({"id":"tcp-"+key.lower(),"category":"network","name":f"发现累计 TCP {label}计数","evidence":[f"{key} 自启动以来累计值：{value}"],"recommendation":"需在固定时间窗口内差分采样，并结合服务监听队列和应用日志定位；累计值不能代表当前故障。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
psi=r.get("pressure_stall_information",{})
for resource_name,kind,label in (("cpu","some","CPU"),("memory","some","内存"),("io","some","I/O")):
 avg=psi.get(resource_name,{}).get(kind,{}).get("avg10")
 if isinstance(avg,(int,float)) and avg>=10:
  rec.append({"id":"psi-"+resource_name,"category":resource_name,"name":f"{label}压力指标偏高","evidence":[f"PSI {resource_name} some avg10={avg:.2f}%"],"recommendation":"结合业务高峰、进程、磁盘延迟和内存回收分析；PSI 是压力时间占比，不是资源使用率。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
cpu_sample=r.get("cpu_sample_1s",{})
steal=cpu_sample.get("steal_percent"); iowait=cpu_sample.get("iowait_percent")
if isinstance(steal,(int,float)) and steal>=5:
 rec.append({"id":"cpu-steal","category":"cpu","name":"CPU steal time 偏高","evidence":[f"1 秒采样 steal={steal:.2f}%"],"recommendation":"可能存在宿主机 CPU 争用；跨时段复测并与 VPS 商家核对，不建议通过 sysctl 强行处理。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
if isinstance(iowait,(int,float)) and iowait>=20:
 rec.append({"id":"cpu-iowait","category":"disk","name":"CPU I/O wait 偏高","evidence":[f"1 秒采样 iowait={iowait:.2f}%"],"recommendation":"检查块设备延迟、队列和业务 I/O；单次短采样需重复确认。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
for disk,metrics in r.get("disk_sample_1s",{}).items():
 for kind,key in (("read","avg_read_latency_ms"),("write","avg_write_latency_ms")):
  latency=metrics.get(key)
  if isinstance(latency,(int,float)) and latency>=50:
   rec.append({"id":f"disk-latency-{disk}-{kind}","category":"disk","name":f"磁盘 {disk} {kind} latency 偏高","evidence":[f"1 秒采样平均 {kind} latency={latency:.2f} ms，IOPS={metrics.get(kind+'_ops_per_sec')}"],"recommendation":"短时采样可能受偶发 I/O 影响；重复采样并结合业务负载判断，禁止直接修改磁盘调度器。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
fd_limit=h.get("resources",{}).get("open_files_soft_limit")
if isinstance(fd_limit,int) and fd_limit<1024:
 rec.append({"id":"fd-limit-low","category":"system","name":"进程文件描述符软限制偏低","evidence":[f"RLIMIT_NOFILE soft={fd_limit}"],"recommendation":"根据实际连接并发和服务 systemd LimitNOFILE 配置评估；不要只提高全局限制而忽略单服务限制。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
security=h.get("resources",{}).get("security_inventory",{})
ssh=security.get("ssh_effective_config",{})
if ssh.get("passwordauthentication")=="yes":
 rec.append({"id":"ssh-password-auth","category":"security","name":"SSH 密码认证已启用","evidence":["sshd -T: passwordauthentication yes"],"recommendation":"确认是否确实需要密码登录；如要关闭，先验证密钥登录和控制台恢复方式，避免远程锁死。","risk":"medium","requires_confirmation":False,"decision":"informational","action":None})
if ssh.get("permitrootlogin")=="yes":
 rec.append({"id":"ssh-root-login","category":"security","name":"SSH 允许 root 直接登录","evidence":["sshd -T: permitrootlogin yes"],"recommendation":"考虑使用普通管理用户加 sudo；任何调整前先验证备用会话和云控制台，优化猫不会自动修改 SSH。","risk":"high","requires_confirmation":False,"decision":"informational","action":None})
try:
 max_auth=int(ssh.get("maxauthtries",0))
 if max_auth>6:
  rec.append({"id":"ssh-max-auth-tries","category":"security","name":"SSH 最大认证尝试次数较高","evidence":[f"MaxAuthTries={max_auth}"],"recommendation":"根据运维需求评估降低认证尝试次数；本工具不自动修改 SSH。","risk":"low","requires_confirmation":False,"decision":"informational","action":None})
except (ValueError,TypeError): pass
json.dump({"recommendations":rec},open(sys.argv[2],"w"),ensure_ascii=False,indent=2)
