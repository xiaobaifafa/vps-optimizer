import importlib.util,sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("network_probe",Path(__file__).resolve().parents[1]/"tools"/"network_probe.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class ProbeTests(unittest.TestCase):
 def test_invalid_bounds_rejected(self):
  p=subprocess.run([sys.executable,str(Path(mod.__file__)),"--count","11","--output","/tmp/no-write.json"],capture_output=True,text=True)
  self.assertNotEqual(p.returncode,0)
 def test_fixed_targets(self):
  self.assertEqual(mod.TARGETS,["1.1.1.1","8.8.8.8","223.5.5.5"])
 def test_https_timing_fields(self):
  fake=subprocess.CompletedProcess(["curl"],0,"0.010\t0.030\t0.080\t0.120\t0.150\t204\t104.16.123.96","")
  with patch.object(mod.shutil,"which",return_value="/usr/bin/curl"),patch.object(mod.subprocess,"run",return_value=fake):
   result=mod.probe_https("https://example.com")
  self.assertEqual(result["status"],"ok"); self.assertEqual(result["http_status"],"204")
  self.assertAlmostEqual(result["tls_handshake_ms"],50.0)
 def test_http_error_is_not_reported_as_transport_success(self):
  fake=subprocess.CompletedProcess(["curl"],0,"0.010\t0.030\t0.080\t0.120\t0.150\t503\t104.16.123.96","")
  with patch.object(mod.shutil,"which",return_value="/usr/bin/curl"),patch.object(mod.subprocess,"run",return_value=fake):
   result=mod.probe_https("https://example.com")
  self.assertEqual(result["status"],"http_error")
 def test_route_probe_is_bounded_and_optional(self):
  with patch.object(mod.shutil,"which",return_value=None):
   self.assertEqual(mod.probe_route()["status"],"unavailable")
  fake=subprocess.CompletedProcess(["tracepath"],0,"1: 1.1.1.1 1.2ms","")
  def which(name): return "/usr/bin/tracepath" if name=="tracepath" else None
  with patch.object(mod.shutil,"which",side_effect=which),patch.object(mod.subprocess,"run",return_value=fake) as run:
   result=mod.probe_route()
  self.assertEqual(result["status"],"ok")
  self.assertLessEqual(run.call_args.kwargs["timeout"],17)
if __name__=="__main__": unittest.main()
