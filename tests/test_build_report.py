import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ReportTests(unittest.TestCase):
 def test_before_after_probe_and_host_snapshot(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   host={"system":{"os_id":"debian","os_version":"12","kernel":"6.1"},"hardware":{"cpu_model":"test","cpu_cores":2,"memory_bytes":1024},"network":{"public_ipv4":"203.0.113.1","congestion_control":"cubic"},"resources":{}}
   after=json.loads(json.dumps(host)); after["network"]["congestion_control"]="bbr"
   report={"source":"nodequality","format":"directory-json","warnings":[],"data":{"hardware_quality":{"cpu_model":"Xeon","benchmark_score":123,"api_token":"DO_NOT_PRINT","api_key":"DO_NOT_PRINT_KEY","email":"hidden@example.com"},"_meta":{}}}
   diag={"recommendations":[],"report_metrics":{"speedtest":{"average_download_mbps":3200,"results":[{}]},"ip_quality":[{"ip":"203.0.113.8","organization":"Example","city":"Tokyo","blacklisted_count":1,"flagged_factors":["VPN"]}]}}; identity={"status":"matched","checks":[],"freshness":"fresh","report_age_days":1,"trusted_for_report_derived_diagnosis":True}
   files=[]
   for name,obj in [("host",host),("after",after),("report",report),("diag",diag),("identity",identity)]:
    f=p/(name+".json"); f.write_text(json.dumps(obj)); files.append(f)
   before=p/"before.json"; before.write_text(json.dumps({"tested_at":"before","method":"ICMP","results":[{"target":"1.1.1.1","rtt_avg_ms":100,"packet_loss_percent":0}],"tcp_results":[{"target":"1.1.1.1","connect_avg_ms":20}],"https_results":[{"url":"https://example.com","total_ms":150,"tls_handshake_ms":50}]}))
   after_probe=p/"after-probe.json"; after_probe.write_text(json.dumps({"tested_at":"after","results":[{"target":"1.1.1.1","rtt_avg_ms":90,"packet_loss_percent":0}],"tcp_results":[{"target":"1.1.1.1","connect_avg_ms":15}],"https_results":[{"url":"https://example.com","total_ms":120,"tls_handshake_ms":40}]}))
   out=p/"report.md"
   subprocess.run([sys.executable,str(ROOT/"tools/build_report.py"),str(files[0]),str(files[2]),str(files[3]),str(files[4]),str(out),str(before),str(files[1]),str(after_probe)],check=True)
   text=out.read_text()
   self.assertIn("cubic → bbr",text); self.assertIn("100 → 90 ms",text)
   self.assertIn("benchmark_score: 123",text); self.assertNotIn("DO_NOT_PRINT",text); self.assertNotIn("DO_NOT_PRINT_KEY",text); self.assertNotIn("hidden@example.com",text)
   self.assertIn("20 → 15 ms",text); self.assertIn("150 → 120 ms",text)
   self.assertIn("Speedtest 平均下载：3200 Mbps",text); self.assertIn("203.0.113.8",text)
 def test_untrusted_report_metrics_are_suppressed(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; r=Path(d)/"r.json"; g=Path(d)/"g.json"; i=Path(d)/"i.json"; o=Path(d)/"o.md"
   h.write_text(json.dumps({"system":{},"hardware":{},"network":{},"resources":{}}))
   r.write_text(json.dumps({"source":"nodequality","data":{"hardware_quality":{"CPU":{"model":"UNTRUSTED-CPU"}}}}))
   g.write_text(json.dumps({"recommendations":[],"report_metrics":{}}))
   i.write_text(json.dumps({"status":"mismatch","freshness":"fresh","trusted_for_report_derived_diagnosis":False,"checks":[]}))
   subprocess.run([sys.executable,str(ROOT/"tools/build_report.py"),str(h),str(r),str(g),str(i),str(o)],check=True)
   text=o.read_text()
   self.assertNotIn("UNTRUSTED-CPU",text)
   self.assertIn("身份或时效核验未通过",text)
if __name__=="__main__": unittest.main()
