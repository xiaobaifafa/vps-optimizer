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
 def test_steal_iowait_and_disk_latency_rules(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"cpu_sample_1s":{"steal_percent":8,"iowait_percent":25},"disk_sample_1s":{"vda":{"avg_read_latency_ms":80,"read_ops_per_sec":2}}}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   ids={x["id"] for x in json.loads(o.read_text())["recommendations"]}
   self.assertIn("cpu-steal",ids); self.assertIn("cpu-iowait",ids); self.assertIn("disk-latency-vda-read",ids)
 def test_ssh_posture_is_advisory_only(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"security_inventory":{"ssh_effective_config":{"passwordauthentication":"yes","permitrootlogin":"yes","maxauthtries":"8"}}}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   rec=json.loads(o.read_text())["recommendations"]
   ids={x["id"] for x in rec}
   self.assertIn("ssh-password-auth",ids); self.assertIn("ssh-root-login",ids)
   self.assertTrue(all(x.get("action") is None for x in rec))
 def test_low_fd_limit_is_advisory(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"open_files_soft_limit":256}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   rec=json.loads(o.read_text())["recommendations"]
   self.assertEqual(rec[0]["id"],"fd-limit-low"); self.assertIsNone(rec[0]["action"])
 def test_low_available_memory_is_reported(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"memory":{"MemTotal_bytes":1000,"MemAvailable_bytes":50}}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   rec=json.loads(o.read_text())["recommendations"]
   self.assertEqual(rec[0]["id"],"memory-available-low")
 def test_no_pressure_no_recommendation(self):
  with tempfile.TemporaryDirectory() as d:
   h=Path(d)/"h.json"; o=Path(d)/"o.json"
   h.write_text(json.dumps({"resources":{"filesystems":[{"mount":"/","use_percent":40}],"memory":{"SwapTotal_bytes":100,"SwapFree_bytes":80},"load_average":[0.1,0.2,0.3]},"hardware":{"cpu_cores":4}}))
   subprocess.run([sys.executable,str(ROOT/"tools/analyze_resources.py"),str(h),str(o)],check=True)
   self.assertEqual(json.loads(o.read_text())["recommendations"],[])
if __name__=="__main__": unittest.main()
