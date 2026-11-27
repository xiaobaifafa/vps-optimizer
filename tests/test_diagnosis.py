import json, tempfile, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class DiagnosisTests(unittest.TestCase):
 def test_no_bbr_action_is_auto_applied(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; r=Path(d)/"r.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"network":{"congestion_control":"cubic"}}))
   r.write_text(json.dumps({"source":"unavailable"}))
   subprocess.run([sys.executable,str(ROOT/"tools/diagnose.py"),str(h),str(r),str(o)],check=True)
   result=json.loads(o.read_text())
   self.assertTrue(result["recommendations"])
   self.assertTrue(all(x.get("action") is None for x in result["recommendations"]))
if __name__=="__main__": unittest.main()
