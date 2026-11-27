import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class TransactionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.d=Path(self.tmp.name)
  self.bin=self.d/"bin"; self.bin.mkdir()
  self.state=self.d/"state"
  self.state.write_text("cubic")
  fake=self.bin/"sysctl"
  fake.write_text("""#!/usr/bin/env python3
import sys,os
p=os.environ['FAKE_SYSCTL_STATE']
if sys.argv[1]=='-n': print(open(p).read().strip()); raise SystemExit(0)
if sys.argv[1]=='-w':
 open(p,'w').write(sys.argv[2].split('=',1)[1]); print(sys.argv[2]); raise SystemExit(0)
raise SystemExit(2)
""")
  fake.chmod(0o755)
  self.env=os.environ.copy(); self.env["PATH"]=str(self.bin)+os.pathsep+self.env["PATH"]; self.env["FAKE_SYSCTL_STATE"]=str(self.state)
 def tearDown(self): self.tmp.cleanup()
 def test_apply_and_rollback(self):
  plan=self.d/"plan.json"; txn=self.d/"txn"
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr"}]}))
  subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,check=True)
  self.assertEqual(self.state.read_text(),"bbr")
  journal=json.loads((txn/"journal.json").read_text()); self.assertEqual(journal["status"],"applied")
  subprocess.run([sys.executable,str(ROOT/"tools/rollback.py"),str(txn)],env=self.env,check=True)
  self.assertEqual(self.state.read_text(),"cubic")
  self.assertEqual(json.loads((txn/"journal.json").read_text())["status"],"rolled_back")
 def test_reject_unknown_key_before_write(self):
  plan=self.d/"plan.json"; txn=self.d/"txn"
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.ip_forward","value":"1"}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertEqual(self.state.read_text(),"cubic")
if __name__=="__main__": unittest.main()
