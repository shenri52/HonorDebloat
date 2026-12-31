"""Le recoupement avec UAD-ng ne repose que sur un fichier local : testé avec une base fictive."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from honor_debloat.classification import CLASSIFICATION, KEEP, check_for
from honor_debloat.recoupement import compare, format_report, load_uad, main


def entry(removal, needed_by=()):
    return {"list": "Oem", "description": "x", "dependencies": [], "labels": [],
            "neededBy": list(needed_by), "removal": removal}


FAKE_UAD = {
    "com.android.egg": entry("Recommended"),                       # d'accord avec nous (Faible)
    "com.android.htmlviewer": entry("Expert"),                     # plus prudent que nous
    "com.hihonor.hnstartupguide": entry("Recommended"),            # nous le conservons
    "com.hihonor.magazine": entry("Recommended", ["com.hihonor.ouc"]),  # dépendance protégée
}


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.result = compare(FAKE_UAD)

    def test_counts_and_absent_packages(self):
        self.assertEqual(self.result["covered"], 4)
        self.assertIn("com.android.dynsystem", self.result["absent"])
        self.assertEqual(self.result["matrix"]["L"]["Recommended"], 1)

    def test_serious_disagreement_is_reported_with_validation_status(self):
        self.assertEqual(self.result["serious"], [("com.android.htmlviewer", "L", "Expert", True)])

    def test_kept_but_removable_and_dependency_conflicts(self):
        self.assertEqual(self.result["kept_but_removable"], ["com.hihonor.hnstartupguide"])
        self.assertEqual(self.result["dependency_conflicts"],
                         [("com.hihonor.magazine", ["com.hihonor.ouc"])])

    def test_report_is_readable_french(self):
        text = format_report(self.result)
        self.assertIn("4 package(s)", text)
        self.assertIn("[validé sur appareil]", text)
        self.assertIn("com.hihonor.magazine → com.hihonor.ouc", text)


class FileHandlingTests(unittest.TestCase):
    def write(self, tmp, content):
        path = Path(tmp) / "uad_lists.json"
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return path

    def test_main_prints_a_report(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["--uad", str(self.write(tmp, FAKE_UAD))]), 0)
        self.assertIn("Recoupement avec UAD-ng", out.getvalue())

    def test_a_wrong_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ("pas du json", [1, 2], {"a": "b"}):
                with self.subTest(bad=bad), redirect_stderr(io.StringIO()):
                    path = self.write(tmp, bad)
                    self.assertEqual(main(["--uad", str(path)]), 2)
            with self.assertRaises(OSError):
                load_uad(Path(tmp) / "absent.json")


class ConsolidationDecisionsTests(unittest.TestCase):
    def test_packages_flagged_by_both_sources_are_protected(self):
        for package in ("com.google.android.sdksandbox", "com.android.printspooler",
                        "com.android.dynsystem"):
            with self.subTest(package=package):
                self.assertEqual(CLASSIFICATION[package]["tier"], KEEP)
                self.assertIn("UAD-ng", CLASSIFICATION[package]["role"])
                self.assertEqual(check_for(package), "")

    def test_roles_corroborated_by_another_source_have_high_confidence(self):
        for package in ("com.google.android.adservices.api", "com.google.android.as",
                        "com.hihonor.numberidentity", "com.hihonor.android.FloatTasks"):
            with self.subTest(package=package):
                self.assertEqual(CLASSIFICATION[package]["confidence"], "haute")

    def test_the_validated_package_flagged_expert_keeps_a_warning_note(self):
        self.assertIn("Expert", CLASSIFICATION["com.android.htmlviewer"]["role"])


if __name__ == "__main__":
    unittest.main()
