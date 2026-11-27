import json, tempfile, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class DiagnosisTests(unittest.TestCase):
 def test_bbr_recommendation_is_not_auto_applied(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; r=Path(d)/"r.json"; i=Path(d)/"i.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"network":{"congestion_control":"cubic","available_congestion_controls":["reno","cubic","bbr"]}}))
   r.write_text(json.dumps({"source":"unavailable"}))
   i.write_text(json.dumps({"status":"unverifiable","trusted_for_report_derived_diagnosis":False}))
   subprocess.run([sys.executable,str(ROOT/"tools/diagnose.py"),str(h),str(r),str(i),str(o)],check=True)
   result=json.loads(o.read_text())
   self.assertEqual(result["recommendations"][0]["action"],{"key":"net.ipv4.tcp_congestion_control","value":"bbr"})
   self.assertFalse(result["report_trusted"])
if __name__=="__main__": unittest.main()
