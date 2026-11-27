import json,subprocess,sys,tempfile,unittest,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def ts(days=0):
 return (datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(days=days)).isoformat()
class IdentityTests(unittest.TestCase):
 def run_check(self,host,report):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; r=Path(d)/"r.json"; o=Path(d)/"i.json"
   h.write_text(json.dumps(host)); r.write_text(json.dumps(report))
   p=subprocess.run([sys.executable,str(ROOT/"tools/identity_check.py"),str(h),str(r),str(o)],capture_output=True,text=True)
   return p.returncode,json.loads(o.read_text())
 def test_matching_two_signals_and_fresh_timestamp(self):
  host={"network":{"public_ipv4":"203.0.113.8"},"hardware":{"cpu_model":"Intel Xeon Gold"}}
  report={"data":{"header":{"ipv4":"203.0.113.8","cpu_model":"Intel Xeon Gold"},"_meta":{"report_timestamp":ts()}}}
  rc,out=self.run_check(host,report)
  self.assertEqual(rc,0); self.assertEqual(out["status"],"matched"); self.assertTrue(out["trusted_for_report_derived_diagnosis"])
 def test_nodequality_ipquality_head_ip_field(self):
  host={"network":{"public_ipv4":"203.0.113.8"},"hardware":{"cpu_model":"Intel Xeon Gold"}}
  report={"data":{"IPQuality":{"Head":{"IP":"203.0.113.8"},"CPU":{"model":"Intel Xeon Gold"}},"_meta":{"report_timestamp":ts()}}}
  rc,out=self.run_check(host,report)
  self.assertEqual(rc,0); self.assertTrue(out["trusted_for_report_derived_diagnosis"])
 def test_memory_mismatch_fails_identity(self):
  host={"network":{"public_ipv4":"203.0.113.8"},"hardware":{"cpu_model":"Intel Xeon Gold","memory_bytes":4*1024**3}}
  report={"data":{"header":{"ipv4":"203.0.113.8","cpu_model":"Intel Xeon Gold"},"hardware_quality":{"Memory":{"summary":{"total":"16 GB"}}},"_meta":{"report_timestamp":ts()}}}
  rc,out=self.run_check(host,report)
  self.assertNotEqual(rc,0); self.assertEqual(out["status"],"mismatch")
 def test_virtualization_is_advisory(self):
  host={"system":{"virtualization":"kvm"},"network":{"public_ipv4":"203.0.113.8"},"hardware":{"cpu_model":"Intel Xeon Gold"}}
  report={"data":{"header":{"ipv4":"203.0.113.8","cpu_model":"Intel Xeon Gold"},"hardware_quality":{"OS":{"virtualization":{"type":"qemu"}}},"_meta":{"report_timestamp":ts()}}}
  rc,out=self.run_check(host,report)
  self.assertEqual(rc,0); self.assertEqual(out["status"],"matched")
  self.assertEqual(out["advisory_checks"][0]["field"],"virtualization")
 def test_mismatch_is_not_trusted(self):
  host={"network":{"public_ipv4":"203.0.113.8"},"hardware":{"cpu_model":"Intel Xeon Gold"}}
  report={"data":{"header":{"ipv4":"198.51.100.4","cpu_model":"Intel Xeon Gold"},"_meta":{"report_timestamp":ts()}}}
  rc,out=self.run_check(host,report)
  self.assertNotEqual(rc,0); self.assertEqual(out["status"],"mismatch"); self.assertFalse(out["trusted_for_report_derived_diagnosis"])
 def test_one_signal_is_not_enough(self):
  rc,out=self.run_check({"network":{"public_ipv4":"203.0.113.8"}},{"data":{"header":{"ipv4":"203.0.113.8"},"_meta":{"report_timestamp":ts()}}})
  self.assertNotEqual(rc,0); self.assertEqual(out["status"],"unverifiable")
 def test_stale_report_not_trusted(self):
  host={"network":{"public_ipv4":"203.0.113.8"},"hardware":{"cpu_model":"Intel Xeon Gold"}}
  report={"data":{"header":{"ipv4":"203.0.113.8","cpu_model":"Intel Xeon Gold"},"_meta":{"report_timestamp":ts(60)}}}
  rc,out=self.run_check(host,report)
  self.assertNotEqual(rc,0); self.assertEqual(out["freshness"],"stale"); self.assertFalse(out["trusted_for_report_derived_diagnosis"])
 def test_html_without_identity_is_unverifiable(self):
  rc,out=self.run_check({"network":{"public_ipv4":"203.0.113.8"}},{"format":"html","data":{"title":"NodeQuality"}})
  self.assertNotEqual(rc,0); self.assertEqual(out["status"],"unverifiable")
if __name__=="__main__": unittest.main()
