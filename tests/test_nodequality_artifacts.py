import json,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import report_parser
class NodeQualityArtifactsTests(unittest.TestCase):
 def test_directory_preserves_json_and_log_metadata(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/"hardware_quality.json").write_text('{"cpu":"Xeon"}')
   (p/"net_quality.log").write_text("Report: https://Report.Check.Place/net/ABC123.svg\\nInsert failed")
   (p/"header_info.log").write_text("报告时间：2026-11-28 12:30:00 CST")
   result=report_parser.parse(p)
   self.assertEqual(result["format"],"directory-json")
   self.assertEqual(result["data"]["hardware_quality"]["cpu"],"Xeon")
   self.assertTrue(result["data"]["_meta"]["upload_failed"])
   self.assertTrue(result["data"]["_meta"]["report_timestamp"].startswith("2026-11-28T04:30:00"))
   self.assertIn("ABC123.svg",result["data"]["_meta"]["network_quality_report_url"])
 def test_directory_with_api_zip_and_record_metadata(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); archive=p/"nodequality-record.zip"
   with zipfile.ZipFile(archive,"w") as z:
    z.writestr("hardware_quality.json",'{"CPU":{"model":"Xeon"}}')
    z.writestr("header_info.log","报告时间：2026-11-28 12:30:00 CST")
   (p/"record-meta.json").write_text(json.dumps({"created_at":"2026-11-28T04:30:00+00:00","token":"hidden"}))
   result=report_parser.parse(p)
   self.assertEqual(result["data"]["hardware_quality"]["CPU"]["model"],"Xeon")
   self.assertTrue(result["data"]["_meta"]["report_timestamp"].startswith("2026-11-28T04:30:00"))
 def test_html_only_directory_is_not_treated_as_metrics(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/"report.html").write_text("<html><title>NodeQuality</title></html>")
   result=report_parser.parse(p)
   self.assertEqual(result["format"],"directory-logs")
   self.assertTrue(any("HTML 仅存档" in w for w in result["warnings"]))
   self.assertNotIn("hardware_quality",result["data"])
 def test_zip_path_traversal_is_ignored(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"result.zip"
   with zipfile.ZipFile(p,"w") as z:
    z.writestr("../escape.json",'{"bad":true}')
    z.writestr("ip_quality.json",'{"ok":true}')
   result=report_parser.parse(p)
   self.assertNotIn("escape",result["data"])
   self.assertIn("ip_quality",result["data"])
if __name__=="__main__": unittest.main()
