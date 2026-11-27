import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class NodeQualityRulesTests(unittest.TestCase):
 def run_rules(self,report,identity):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/"r.json"; i=Path(d)/"i.json"; o=Path(d)/"o.json"
   r.write_text(json.dumps(report)); i.write_text(json.dumps(identity))
   subprocess.run([sys.executable,str(ROOT/"tools/report_rules.py"),str(r),str(i),str(o)],check=True)
   return json.loads(o.read_text())
 def test_untrusted_report_generates_no_findings(self):
  out=self.run_rules({"data":{"ip_quality":[{"Head":{"IP":"203.0.113.8"},"Factor":{"VPN":{"a":True}}}]}},{"trusted_for_report_derived_diagnosis":False})
  self.assertEqual(out["recommendations"],[]); self.assertEqual(out["metrics"],{})
 def test_trusted_ip_and_network_metrics(self):
  report={"data":{
   "ip_quality":[{"Head":{"IP":"203.0.113.8"},"Info":{"Organization":"Example ISP","City":{"Name":"Tokyo"}},"Factor":{"VPN":{"provider":True}},"Mail":{"DNSBlacklist":{"Blacklisted":2}}}],
   "net_quality":[{"Transfer":[{"City":"Tokyo","SendSpeed":100000000,"ReceiveSpeed":400000000,"Delay":{"Average":"300"},"SendRetransmits":2,"ReceiveRetransmits":3}],"Speedtest":[{"City":"Tokyo","Provider":"ISP","SendSpeed":100000000,"ReceiveSpeed":400000000,"SendDelay":10,"ReceiveDelay":20}]}]
  }}
  out=self.run_rules(report,{"trusted_for_report_derived_diagnosis":True})
  ids={x["id"] for x in out["recommendations"]}
  self.assertIn("nq-ip-blacklist",ids); self.assertIn("nq-ip-proxy-risk",ids); self.assertIn("nq-international-latency",ids)
  self.assertEqual(out["metrics"]["speedtest"]["average_download_mbps"],3200.0)\n  self.assertEqual(out["metrics"]["speedtest"]["average_upload_mbps"],800.0)\n  self.assertEqual(out["metrics"]["speedtest"]["average_download_delay_ms"],20.0)
if __name__=="__main__": unittest.main()
