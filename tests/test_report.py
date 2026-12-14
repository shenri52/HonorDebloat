import csv
import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.report import write_reports


class ReportExportTests(unittest.TestCase):
    def make_inventory(self):
        return {
            "schema_version": 1,
            "tool": "HonorDebloat",
            "android_user_id": 0,
            "device": {
                "model": "ANY-LX1",
                "android_version": "13",
                "build": "7.1.0.250(C431E65R2P3)",
                "serial": "must-not-be-exported",
                "compatibility": {"status": "compatible_exact"},
            },
            "packages": [
                {"package": "com.example.app", "kind": "user", "enabled": True,
                 "state": "enabled_or_default", "risk": "unassessed", "selected": False}
            ],
        }

    def test_writes_json_and_csv_reports(self):
        with tempfile.TemporaryDirectory() as temp:
            json_path, csv_path = write_reports(self.make_inventory(), Path(temp))
            self.assertTrue(json_path.is_file())
            self.assertTrue(csv_path.is_file())

            exported = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(exported["packages"]), 1)
            self.assertEqual(exported["device"]["compatibility"]["status"], "compatible_exact")

            with csv_path.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["package"], "com.example.app")
            self.assertIn("app_label", rows[0])
            self.assertIn("display_name", rows[0])
            self.assertIn("entry_type", rows[0])
            self.assertIn("description", rows[0])
            self.assertIn("description_source", rows[0])
            self.assertEqual(rows[0]["selected"], "False")

    def test_json_does_not_export_device_serial(self):
        with tempfile.TemporaryDirectory() as temp:
            json_path, _ = write_reports(self.make_inventory(), Path(temp))
            content = json_path.read_text(encoding="utf-8")
            self.assertNotIn("must-not-be-exported", content)
            self.assertNotIn('"serial"', content)


if __name__ == "__main__":
    unittest.main()
