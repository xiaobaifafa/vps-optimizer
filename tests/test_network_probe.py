import importlib.util,sys,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("network_probe",Path(__file__).resolve().parents[1]/"tools"/"network_probe.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class ProbeTests(unittest.TestCase):
 def test_invalid_bounds_rejected(self):
  # CLI validation is intentionally before any network invocation.
  import subprocess
  p=subprocess.run([sys.executable,str(Path(mod.__file__)),"--count","11","--output","/tmp/no-write.json"],capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0)
 def test_fixed_targets(self):
  self.assertEqual(mod.TARGETS,["1.1.1.1","8.8.8.8","223.5.5.5"])
if __name__=="__main__": unittest.main()
