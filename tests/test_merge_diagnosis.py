import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class MergeDiagnosisTests(unittest.TestCase):
 def test_merges_unique_recommendations(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d)/"base.json"; extra=Path(d)/"extra.json"; out=Path(d)/"out.json"
   base.write_text(json.dumps({"schema_version":1,"report_trusted":False,"recommendations":[{"id":"bbr"}]}))
   extra.write_text(json.dumps({"recommendations":[{"id":"bbr"},{"id":"memory"}]}))
   subprocess.run([sys.executable,str(ROOT/"tools/merge_diagnosis.py"),str(base),str(extra),str(out)],check=True)
   data=json.loads(out.read_text())
   self.assertEqual([x["id"] for x in data["recommendations"]],["bbr","memory"])
   self.assertFalse(data["report_trusted"])
if __name__=="__main__": unittest.main()
