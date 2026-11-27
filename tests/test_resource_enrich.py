import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ResourceEnrichTests(unittest.TestCase):
 def test_linux_resource_enrichment(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"host.json"; p.write_text(json.dumps({"system":{},"hardware":{},"network":{}}))
   subprocess.run([sys.executable,str(ROOT/"tools/resource_enrich.py"),str(p)],check=True,timeout=15)
   data=json.loads(p.read_text()); r=data["resources"]
   self.assertIn("memory",r); self.assertIn("filesystems",r)
   self.assertIn("cpu_sample_1s",r); self.assertIn("disk_sample_1s",r)
   self.assertIn("security_inventory",r)
if __name__=="__main__": unittest.main()
