import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import report_parser
class NodeQualityLogTests(unittest.TestCase):
 def test_extract_network_svg_and_upload_failure(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"run.log"
   p.write_text("报告链接：https://Report.Check.Place/net/NBFVVFN9D.svg\nInsert failed\n")
   r=report_parser.parse(p)
   self.assertEqual(r["data"]["network_quality_report_url"],"https://Report.Check.Place/net/NBFVVFN9D.svg")
   self.assertTrue(r["data"]["upload_failed"])
 def test_no_invented_link(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"run.log"; p.write_text("test finished")
   r=report_parser.parse(p)
   self.assertIsNone(r["data"]["network_quality_report_url"])
   self.assertFalse(r["data"]["upload_failed"])
if __name__=="__main__": unittest.main()
