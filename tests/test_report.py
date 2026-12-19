import csv
import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.report import write_reports


class WriteReportsTests(unittest.TestCase):
    def test_csv_exports_package_origin_classification(self):
        inventory = {
            "device": {"model": "ANY-LX1", "serial": "secret"},
            "packages": [{
                "package": "com.hihonor.example",
                "app_label": "Example",
                "app_label_source": "package_manager",
                "display_name": "Example",
                "display_name_source": "package_manager",
                "entry_type": "package",
                "description": "Test",
                "description_source": "test",
                "kind": "system",
                "preinstalled": True,
                "origin": "preinstalled_system",
                "brand_family": "honor_namespace_candidate",
                "debloat_scope": "honor_preinstalled_review",
                "enabled": True,
                "state": "enabled_or_default",
                "risk": "unassessed",
                "selected": False,
            }],
        }

        with tempfile.TemporaryDirectory() as directory:
            json_path, csv_path = write_reports(inventory, Path(directory))

            with csv_path.open(encoding="utf-8-sig", newline="") as file:
                row = next(csv.DictReader(file))

            self.assertEqual(row["origin"], "preinstalled_system")
            self.assertEqual(row["debloat_scope"], "honor_preinstalled_review")
            self.assertEqual(row["preinstalled"], "True")

            exported = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertNotIn("serial", exported["device"])


if __name__ == "__main__":
    unittest.main()
