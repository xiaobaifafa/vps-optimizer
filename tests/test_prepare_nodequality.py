import importlib.util,sys,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("prepare_nodequality",Path(__file__).resolve().parents[1]/"tools"/"prepare_nodequality.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class PrepareNodeQualityTests(unittest.TestCase):
 def test_git_blob_hash(self):
  self.assertEqual(mod.git_blob_sha1(b"hello"),"b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0")
 def test_refuses_hash_mismatch_without_mutation(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"NodeQuality.sh"; original=b"#!/bin/bash\n"
   p.write_bytes(original)
   with self.assertRaises(ValueError): mod.prepare(p,expected="0"*40)
   self.assertEqual(p.read_bytes(),original)
 def test_prepares_only_expected_script_layout(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"NodeQuality.sh"
   original=(mod.RAW_OLD+"\n"+mod.WORK+"\nfunction post_cleanup(){\n"+mod.CLEANUP+"\n}\n").encode()
   p.write_bytes(original)
   mod.prepare(p,expected=mod.git_blob_sha1(original))
   text=p.read_text()
   self.assertIn(mod.RAW_NEW,text)
   self.assertIn('preserve_result_dir="$PWD/nodequality-results"',text)
   self.assertIn('cp -a "$work_dir/BenchOs/result/." "$preserve_result_dir/"',text)
if __name__=="__main__": unittest.main()
