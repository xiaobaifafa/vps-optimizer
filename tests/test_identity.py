import datetime
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def ts(days=0):
    return (datetime.datetime.now(datetime.timezone.utc) -
            datetime.timedelta(days=days)).isoformat()


class IdentityTests(unittest.TestCase):
    def run_check(self, host, report):
        with tempfile.TemporaryDirectory() as directory:
            host_path = Path(directory) / "host.json"
            report_path = Path(directory) / "report.json"
            output_path = Path(directory) / "identity.json"
            host_path.write_text(json.dumps(host), encoding="utf-8")
            report_path.write_text(json.dumps(report), encoding="utf-8")
            process = subprocess.run(
                [sys.executable, str(ROOT / "tools/identity_check.py"),
                 str(host_path), str(report_path), str(output_path)],
                capture_output=True, text=True
            )
            return process.returncode, json.loads(output_path.read_text(encoding="utf-8"))

    def sample_host(self):
        return {
            "system": {"virtualization": "kvm"},
            "network": {"public_ipv4": "216.23.123.112"},
            "hardware": {
                "cpu_model": "Intel Xeon Platinum 8369B @ 2.90GHz",
                "cpu_cores": 1,
                "memory_bytes": 1012273152
            }
        }

    def sample_report(self, ip="216.23.*.*"):
        return {"data": {
            "hardware_quality": {
                "Head": {"IP": ip},
                "OS": {"virtualization": {"type": "kvm"}},
                "CPU": {
                    "model": "Intel Xeon Platinum 8369B @ 2.90GHz",
                    "topology": {"cores": 1}
                },
                "Memory": {"summary": {"total": "965 MB"}}
            },
            "_meta": {"report_timestamp": ts()}
        }}

    def test_redacted_ip_does_not_block_matching_hardware(self):
        rc, result = self.run_check(self.sample_host(), self.sample_report())
        self.assertEqual(rc, 0)
        self.assertEqual(result["status"], "matched")
        self.assertTrue(result["trusted_for_report_derived_diagnosis"])
        ip = next(item for item in result["checks"] if item["field"] == "IPv4")
        self.assertEqual(ip["visibility"], "redacted")
        self.assertTrue(ip["match"])

    def test_ip_mismatch_is_advisory_not_a_hard_failure(self):
        rc, result = self.run_check(self.sample_host(), self.sample_report("198.51.*.*"))
        self.assertEqual(rc, 0)
        self.assertEqual(result["status"], "matched")
        self.assertTrue(result["trusted_for_report_derived_diagnosis"])

    def test_visible_ip_match_is_recorded(self):
        rc, result = self.run_check(self.sample_host(), self.sample_report("216.23.123.112"))
        self.assertEqual(rc, 0)
        ip = next(item for item in result["checks"] if item["field"] == "IPv4")
        self.assertEqual(ip["visibility"], "visible")
        self.assertTrue(ip["match"])

    def test_cpu_and_cores_are_enough_without_ip_or_memory(self):
        host = self.sample_host()
        host["network"]["public_ipv4"] = None
        host["hardware"]["memory_bytes"] = None
        report = self.sample_report()
        del report["data"]["hardware_quality"]["Head"]
        del report["data"]["hardware_quality"]["Memory"]
        rc, result = self.run_check(host, report)
        self.assertEqual(rc, 0)
        self.assertEqual(result["status"], "matched")

    def test_memory_mismatch_fails_identity(self):
        host = self.sample_host()
        report = self.sample_report()
        report["data"]["hardware_quality"]["Memory"]["summary"]["total"] = "4 GB"
        rc, result = self.run_check(host, report)
        self.assertNotEqual(rc, 0)
        self.assertEqual(result["status"], "mismatch")

    def test_cpu_vendor_marks_and_generic_cpu_label_are_ignored(self):
        host = self.sample_host()
        host["hardware"]["cpu_model"] = "Intel(R) Xeon(R) Platinum 8369B CPU @ 2.90GHz"
        report = self.sample_report()
        report["data"]["hardware_quality"]["CPU"]["model"] = (
            "Intel Xeon Platinum 8369B @ 2.90GHz"
        )
        rc, result = self.run_check(host, report)
        self.assertEqual(rc, 0)
        cpu = next(item for item in result["checks"] if item["field"] == "CPU model")
        self.assertTrue(cpu["match"])
        self.assertEqual(result["status"], "matched")
        self.assertTrue(result["trusted_for_report_derived_diagnosis"])

    def test_cpu_mismatch_fails_identity(self):
        host = self.sample_host()
        report = self.sample_report()
        report["data"]["hardware_quality"]["CPU"]["model"] = "Different CPU"
        rc, result = self.run_check(host, report)
        self.assertNotEqual(rc, 0)
        self.assertEqual(result["status"], "mismatch")

    def test_insufficient_hardware_signals_is_unverifiable(self):
        host = self.sample_host()
        report = self.sample_report()
        del report["data"]["hardware_quality"]["CPU"]["topology"]
        del report["data"]["hardware_quality"]["Memory"]
        rc, result = self.run_check(host, report)
        self.assertNotEqual(rc, 0)
        self.assertEqual(result["status"], "unverifiable")

    def test_virtualization_is_advisory(self):
        report = self.sample_report()
        report["data"]["hardware_quality"]["OS"]["virtualization"]["type"] = "qemu"
        rc, result = self.run_check(self.sample_host(), report)
        self.assertEqual(rc, 0)
        self.assertEqual(result["status"], "matched")
        self.assertFalse(result["advisory_checks"][0]["match"])

    def test_stale_report_not_trusted(self):
        report = self.sample_report()
        report["data"]["_meta"]["report_timestamp"] = ts(60)
        rc, result = self.run_check(self.sample_host(), report)
        self.assertNotEqual(rc, 0)
        self.assertEqual(result["freshness"], "stale")
        self.assertFalse(result["trusted_for_report_derived_diagnosis"])

    def test_missing_timestamp_not_trusted(self):
        report = self.sample_report()
        del report["data"]["_meta"]["report_timestamp"]
        rc, result = self.run_check(self.sample_host(), report)
        self.assertNotEqual(rc, 0)
        self.assertEqual(result["freshness"], "unknown")

    def test_future_report_not_trusted(self):
        report = self.sample_report()
        report["data"]["_meta"]["report_timestamp"] = (
            datetime.datetime.now(datetime.timezone.utc) +
            datetime.timedelta(days=2)
        ).isoformat()
        rc, result = self.run_check(self.sample_host(), report)
        self.assertNotEqual(rc, 0)
        self.assertEqual(result["freshness"], "future_or_invalid")


if __name__ == "__main__":
    unittest.main()
