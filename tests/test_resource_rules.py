import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ResourceRuleTests(unittest.TestCase):
 def test_disk_full_is_informational(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"filesystems":[{"mount":"/","use_percent":95}]}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   result=json.loads(o.read_text())["recommendations"]
   self.assertEqual(result[0]["category"],"disk")
   self.assertIsNone(result[0]["action"])
 def test_conntrack_pressure_is_reported_not_tuned(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"conntrack_count":900,"conntrack_max":1000}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   rec=json.loads(o.read_text())["recommendations"]
   self.assertEqual(rec[0]["id"],"conntrack-pressure")
   self.assertIsNone(rec[0]["action"])
 def test_no_pressure_no_recommendation(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"filesystems":[{"mount":"/","use_percent":40}],"memory":{"SwapTotal_bytes":100,"SwapFree_bytes":80},"load_average":[0.1,0.2,0.3]},"hardware":{"cpu_cores":4}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   self.assertEqual(json.loads(o.read_text())["recommendations"],[])
if __name__=="__main__": unittest.main()
