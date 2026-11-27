import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ApprovalFlowTests(unittest.TestCase):
 def test_yes_no_approval_plan_is_accepted_by_executor(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); diagnosis=root/"diagnosis.json"; plan=root/"plan.json"; txn=root/"txn"; state=root/"sysctl-state"
   fake=root/"sysctl"; fake.write_text("""#!/usr/bin/env python3
import os,sys
p=os.environ['FAKE_SYSCTL_STATE']
if sys.argv[1]=='-n':
 print(open(p).read() if os.path.exists(p) else 'cubic'); raise SystemExit(0)
if sys.argv[1]=='-w':
 open(p,'w').write(sys.argv[2].split('=',1)[1]); raise SystemExit(0)
raise SystemExit(2)
"""); fake.chmod(0o755); state.write_text("cubic")
   diagnosis.write_text(json.dumps({"recommendations":[{"id":"tcp-bbr-review","category":"network","name":"BBR","evidence":["kernel supports bbr"],"recommendation":"test","risk":"medium","action":{"key":"net.ipv4.tcp_congestion_control","value":"bbr"}}]}))
   p=subprocess.run([sys.executable,str(ROOT/"tools/approve_plan.py"),str(diagnosis),str(plan)],input="YES\nNO\n",text=True,capture_output=True,check=True)
   data=json.loads(plan.read_text())
   self.assertEqual(data["approved"][0]["recommendation_id"],"tcp-bbr-review")
   self.assertFalse(data["approved"][0]["persist"])
   env=os.environ.copy(); env["PATH"]=str(root)+os.pathsep+env["PATH"]; env["FAKE_SYSCTL_STATE"]=str(state)
   subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=env,check=True)
   self.assertEqual(state.read_text(),"bbr")
if __name__=="__main__": unittest.main()
