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
if sys.argv[1]=='-p':
 if os.environ.get('FAKE_SYSCTL_FAIL_P')=='1': raise SystemExit(1)
 for line in open(sys.argv[2]):
  line=line.strip()
  if line and not line.startswith('#') and '=' in line: open(p,'w').write(line.split('=',1)[1].strip())
 raise SystemExit(0)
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
 def test_persistent_apply_and_rollback(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-persist"; conf=self.d/"sysctl.d"; conf.mkdir()
  self.env["VPS_OPTIMIZER_SYSCTL_DIR"]=str(conf)
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr","persist":True}]}))
  subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,check=True)
  config=conf/"99-vps-optimizer.conf"
  self.assertIn("net.ipv4.tcp_congestion_control = bbr",config.read_text())
  self.assertEqual(self.state.read_text(),"bbr")
  journal=json.loads((txn/"journal.json").read_text()); journal["status"]="applying"; (txn/"journal.json").write_text(json.dumps(journal))
  subprocess.run([sys.executable,str(ROOT/"tools/rollback.py"),str(txn)],env=self.env,check=True)
  self.assertFalse(config.exists()); self.assertEqual(self.state.read_text(),"cubic")
 def test_persistent_apply_failure_restores_config_and_runtime(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-fail"; conf=self.d/"sysctl-fail"; conf.mkdir()
  self.env["VPS_OPTIMIZER_SYSCTL_DIR"]=str(conf); self.env["FAKE_SYSCTL_FAIL_P"]="1"
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr","persist":True}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0)
  self.assertFalse((conf/"99-vps-optimizer.conf").exists())
  self.assertEqual(self.state.read_text(),"cubic")
  self.assertEqual(json.loads((txn/"journal.json").read_text())["status"],"rolled_back")
 def test_restore_preexisting_managed_config(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-existing"; conf=self.d/"sysctl-owned"; conf.mkdir()
  self.env["VPS_OPTIMIZER_SYSCTL_DIR"]=str(conf)
  config=conf/"99-vps-optimizer.conf"; original="# Managed by VPS Optimizer\nnet.ipv4.tcp_congestion_control = cubic\n"; config.write_text(original)
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr","persist":True}]}))
  subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,check=True)
  self.assertIn(" = bbr",config.read_text())
  subprocess.run([sys.executable,str(ROOT/"tools/rollback.py"),str(txn)],env=self.env,check=True)
  self.assertEqual(config.read_text(),original)
 def test_runtime_only_refuses_existing_persistent_value(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-runtime-only"; conf=self.d/"sysctl-old"; conf.mkdir()
  self.env["VPS_OPTIMIZER_SYSCTL_DIR"]=str(conf)
  config=conf/"99-vps-optimizer.conf"; original="# Managed by VPS Optimizer\nnet.ipv4.tcp_congestion_control = bbr\n"; config.write_text(original)
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr","persist":False}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertIn("仅运行时",p.stderr)
  self.assertEqual(config.read_text(),original); self.assertEqual(self.state.read_text(),"cubic")
 def test_refuse_overwrite_unmanaged_sysctl_file(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-unmanaged"; conf=self.d/"sysctl-other"; conf.mkdir()
  self.env["VPS_OPTIMIZER_SYSCTL_DIR"]=str(conf)
  config=conf/"99-vps-optimizer.conf"; config.write_text("# admin config\\n")
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr","persist":True}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertEqual(config.read_text(),"# admin config\\n"); self.assertEqual(self.state.read_text(),"cubic")
 def test_approved_recommendation_metadata_is_accepted(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-recommendation"
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr","persist":False,"recommendation_id":"tcp-bbr-review"}]}))
  subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,check=True)
  self.assertEqual(self.state.read_text(),"bbr")
  self.assertEqual(json.loads((txn/"journal.json").read_text())["approved_actions"][0]["recommendation_id"],"tcp-bbr-review")
 def test_rejects_unapproved_sysctl_value(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-bad-value"
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.tcp_congestion_control","value":"bbr;touch /tmp/pwned"}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertEqual(self.state.read_text(),"cubic")
 def test_rejects_duplicate_and_unknown_action_fields(self):
  plan=self.d/"plan.json"; txn=self.d/"txn-duplicate"
  action={"key":"net.ipv4.tcp_congestion_control","value":"bbr"}
  plan.write_text(json.dumps({"schema_version":1,"approved":[action,action]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertEqual(self.state.read_text(),"cubic")
  plan.write_text(json.dumps({"schema_version":1,"approved":[{**action,"shell":"echo bad"}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertEqual(self.state.read_text(),"cubic")
 def test_reject_unknown_key_before_write(self):
  plan=self.d/"plan.json"; txn=self.d/"txn"
  plan.write_text(json.dumps({"schema_version":1,"approved":[{"key":"net.ipv4.ip_forward","value":"1"}]}))
  p=subprocess.run([sys.executable,str(ROOT/"tools/apply_plan.py"),str(plan),str(txn)],env=self.env,capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0); self.assertEqual(self.state.read_text(),"cubic")
if __name__=="__main__": unittest.main()
