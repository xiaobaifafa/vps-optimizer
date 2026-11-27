#!/usr/bin/env python3
"""Bounded opt-in ICMP, TCP-connect and HTTPS timing probes; read-only."""
import argparse,json,subprocess,re,shutil,datetime,socket,time
TARGETS=["1.1.1.1","8.8.8.8","223.5.5.5"]
HTTPS_TARGETS=["https://www.cloudflare.com/cdn-cgi/trace","https://www.google.com/generate_204"]
def probe_icmp(target,count,timeout):
 if not shutil.which("ping"): return {"target":target,"status":"unavailable","reason":"ping command not installed"}
 try: p=subprocess.run(["ping","-n","-c",str(count),"-W",str(timeout),target],text=True,capture_output=True,timeout=count*(timeout+1)+3)
 except subprocess.TimeoutExpired: return {"target":target,"status":"timeout"}
 output=p.stdout+"\n"+p.stderr
 loss=re.search(r"([0-9.]+)% packet loss",output)
 rtt=re.search(r"rtt min/avg/max/(?:mdev|stddev) = ([0-9.]+)/([0-9.]+)/([0-9.]+)/([0-9.]+)",output)
 return {"target":target,"status":"ok" if p.returncode==0 else "partial_or_failed","packet_loss_percent":float(loss.group(1)) if loss else None,"rtt_min_ms":float(rtt.group(1)) if rtt else None,"rtt_avg_ms":float(rtt.group(2)) if rtt else None,"rtt_max_ms":float(rtt.group(3)) if rtt else None,"rtt_jitter_ms":float(rtt.group(4)) if rtt else None,"raw_summary":output[-1200:]}
def probe_tcp(target,port=443,count=2,timeout=2):
 samples=[]; errors=[]
 for _ in range(count):
  start=time.monotonic()
  try:
   with socket.create_connection((target,port),timeout=timeout): samples.append((time.monotonic()-start)*1000)
  except OSError as e: errors.append(type(e).__name__)
 return {"target":target,"port":port,"status":"ok" if samples else "failed","successes":len(samples),"attempts":count,"connect_avg_ms":round(sum(samples)/len(samples),3) if samples else None,"connect_min_ms":round(min(samples),3) if samples else None,"errors":errors}
def probe_https(url):
 if not shutil.which("curl"): return {"url":url,"status":"unavailable","reason":"curl command not installed"}
 fmt="%{time_namelookup}\t%{time_connect}\t%{time_appconnect}\t%{time_starttransfer}\t%{time_total}\t%{http_code}\t%{remote_ip}"
 try:
  p=subprocess.run(["curl","--silent","--show-error","--output","/dev/null","--connect-timeout","4","--max-time","8","--max-redirs","2","--location","--write-out",fmt,url],text=True,capture_output=True,timeout=10)
 except subprocess.TimeoutExpired: return {"url":url,"status":"timeout"}
 values=p.stdout.strip().split("\t")
 if len(values)!=7: return {"url":url,"status":"failed","error":p.stderr[-300:]}
 try:
  dns,connect,tls,ttfb,total=map(float,values[:5])
  return {"url":url,"status":("ok" if p.returncode==0 and 200<=int(values[5])<400 else ("http_error" if p.returncode==0 else "failed")),"dns_ms":round(dns*1000,2),"tcp_connect_ms":round(connect*1000,2),"tls_handshake_ms":round(max(0,tls-connect)*1000,2),"time_to_first_byte_ms":round(ttfb*1000,2),"total_ms":round(total*1000,2),"http_status":values[5],"remote_ip":values[6],"error":p.stderr[-300:]}
 except ValueError: return {"url":url,"status":"failed","error":"unparseable curl timing"}
def probe_route(target="1.1.1.1",max_hops=12,wait=1):
 if shutil.which("tracepath"):
  cmd=["tracepath","-n","-m",str(max_hops),"-w",str(wait),target]; method="tracepath"
 elif shutil.which("traceroute"):
  cmd=["traceroute","-n","-m",str(max_hops),"-q","1","-w",str(wait),target]; method="traceroute"
 else: return {"target":target,"status":"unavailable","reason":"tracepath/traceroute not installed"}
 try: p=subprocess.run(cmd,text=True,capture_output=True,timeout=max_hops*wait+5)
 except subprocess.TimeoutExpired: return {"target":target,"status":"timeout","method":method}
 return {"target":target,"status":"ok" if p.returncode==0 else "partial_or_failed","method":method,"exit_code":p.returncode,"output":(p.stdout+"\\n"+p.stderr)[-5000:]}
def main():
 a=argparse.ArgumentParser(); a.add_argument("--count",type=int,default=4); a.add_argument("--timeout",type=int,default=2); a.add_argument("--output",required=True); x=a.parse_args()
 if not 1<=x.count<=10 or not 1<=x.timeout<=5: raise SystemExit("count must be 1..10 and timeout 1..5")
 result={"schema_version":1,"tested_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"method":"ICMP echo, TCP connect to port 443, and HTTPS timing against fixed public targets; ICMP filtering is not equivalent to application packet loss","results":[probe_icmp(t,x.count,x.timeout) for t in TARGETS],"tcp_results":[probe_tcp(t) for t in TARGETS],"https_results":[probe_https(u) for u in HTTPS_TARGETS],"route_results":[probe_route()]}
 with open(x.output,"w") as f: json.dump(result,f,ensure_ascii=False,indent=2)
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
