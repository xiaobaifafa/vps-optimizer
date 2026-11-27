import json, tempfile, unittest, zipfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import report_parser
class ParserTests(unittest.TestCase):
 def test_json(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"report.json"; p.write_text('{"ok":true}')
   self.assertEqual(report_parser.parse(p)["data"], {"ok":True})
 def test_html_never_claims_metrics(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"report.html"; p.write_text("<html><title>Example</title><script>alert(1)</script></html>")
   r=report_parser.parse(p)
   self.assertEqual(r["format"],"html")
   self.assertTrue(any("尚无" in x for x in r["warnings"]))
 def test_zip(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"r.zip"
   with zipfile.ZipFile(p,"w") as z: z.writestr("hardware_quality.json",'{"cpu":"test"}')
   self.assertIn("hardware_quality",report_parser.parse(p)["data"])
if __name__=="__main__": unittest.main()
