#!/usr/bin/env python3
"""Bounded opt-in ICMP probe; does not modify system configuration."""
import argparse,json,subprocess,re,shutil,datetime
TARGETS=["1.1.1.1","8.8.8.8","223.5.5.5"]
def probe(target,count,timeout):
 if not shutil.which("ping"): return {"target":target,"status":"unavailable","reason":"ping command not installed"}
 try: p=subprocess.run(["ping","-n","-c",str(count),"-W",str(timeout),target],text=True,capture_output=True,timeout=count*(timeout+1)+3)
 except subprocess.TimeoutExpired: return {"target":target,"status":"timeout"}
 output=p.stdout+"\n"+p.stderr
 loss=re.search(r"([0-9.]+)% packet loss",output)
 rtt=re.search(r"rtt min/avg/max/(?:mdev|stddev) = ([0-9.]+)/([0-9.]+)/([0-9.]+)/([0-9.]+)",output)
 return {"target":target,"status":"ok" if p.returncode==0 else "partial_or_failed","packet_loss_percent":float(loss.group(1)) if loss else None,"rtt_min_ms":float(rtt.group(1)) if rtt else None,"rtt_avg_ms":float(rtt.group(2)) if rtt else None,"rtt_max_ms":float(rtt.group(3)) if rtt else None,"rtt_jitter_ms":float(rtt.group(4)) if rtt else None,"raw_summary":output[-1200:]}
def main():
 a=argparse.ArgumentParser(); a.add_argument("--count",type=int,default=4); a.add_argument("--timeout",type=int,default=2); a.add_argument("--output",required=True); x=a.parse_args()
 if not 1<=x.count<=10 or not 1<=x.timeout<=5: raise SystemExit("count must be 1..10 and timeout 1..5")
 result={"schema_version":1,"tested_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"method":"ICMP echo to fixed public targets; not a substitute for TCP/HTTPS or route tests","results":[probe(t,x.count,x.timeout) for t in TARGETS]}
 with open(x.output,"w") as f: json.dump(result,f,ensure_ascii=False,indent=2)
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
