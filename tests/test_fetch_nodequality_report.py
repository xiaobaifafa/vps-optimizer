import base64,hashlib,importlib.util,io,json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))\nimport report_parser\nspec=importlib.util.spec_from_file_location("fetch_nq",Path(__file__).resolve().parents[1]/"tools"/"fetch_nodequality_report.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class FetchNodeQualityTests(unittest.TestCase):
 def make_record(self):
  b=io.BytesIO()
  with zipfile.ZipFile(b,"w") as z: z.writestr("header_info.log","报告时间：2026-11-28 12:30:00 CST")
  return {"data":{"result":base64.b64encode(b.getvalue()).decode(),"created_at":"2026-11-28"}}
 def test_decode_record_zip(self):
  blob,meta=mod.decode_record(self.make_record())
  self.assertTrue(blob.startswith(b"PK")); self.assertEqual(meta["created_at"],"2026-11-28")
 def test_fetch_uses_dynamic_signature(self):
  ipinfo={"ip":"203.0.113.9","ts":123456}
  record=self.make_record()
  calls=[]
  def fake(url,headers):
   calls.append((url,headers.copy()))
   return ipinfo if url.endswith("/ipinfo") else record
  with patch.object(mod,"request_json",side_effect=fake):
   token,blob,meta=mod.fetch("https://nodequality.com/r/ABCDEFGHIJKLMNOP")
  self.assertEqual(token,"ABCDEFGHIJKLMNOP")
  self.assertEqual(len(calls),2)
  record_url=mod.API+"/api/v1/record/ABCDEFGHIJKLMNOP"
  payload="\n\n".join(["GET",record_url,mod.USER_AGENT,"203.0.113.9123456",""])
  expected=hashlib.sha1(payload.encode()).hexdigest()
  self.assertEqual(calls[1][1]["x-dynamic-sign-v"],expected)
  self.assertEqual(calls[1][1]["x-dynamic-sign-t"],"123456")
 def test_browser_exported_record_json_import(self):
  b=io.BytesIO()
  with zipfile.ZipFile(b,"w") as z:
   z.writestr("hardware_quality.json",'{"CPU":{"model":"Intel Xeon"}}')
   z.writestr("header_info.log","报告时间：2026-11-28 12:30:00 CST")
  record={"data":{"result":base64.b64encode(b.getvalue()).decode()}}
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"record.json"; p.write_text(json.dumps(record))
   parsed=report_parser.parse(p)
   self.assertIn("hardware_quality",parsed["data"])
   self.assertEqual(parsed["data"]["hardware_quality"]["CPU"]["model"],"Intel Xeon")
 def test_rejects_zip_traversal(self):
  b=io.BytesIO()
  with zipfile.ZipFile(b,"w") as z: z.writestr("../bad.json","{}")
  record={"data":{"result":base64.b64encode(b.getvalue()).decode()}}
  with self.assertRaises(ValueError): mod.decode_record(record)
if __name__=="__main__": unittest.main()
