"""Décisions de l'utilisateur : ces packages ne doivent plus pouvoir être désactivés."""
import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.allowlist import AllowlistError, load_allowlist
from honor_debloat.classification import CLASSIFICATION, KEEP, check_for
from honor_debloat.protection import is_action_blocked

DECIDED = ("com.hihonor.hnstartupguide", "com.hihonor.lens")


class KeepDecisionTests(unittest.TestCase):
    def test_packages_are_classified_keep_with_a_reason(self):
        for package in DECIDED:
            with self.subTest(package=package):
                self.assertEqual(CLASSIFICATION[package]["tier"], KEEP)
                self.assertGreater(len(CLASSIFICATION[package]["role"]), 30)
                self.assertEqual(check_for(package), "")

    def test_even_an_allowlisted_package_is_blocked(self):
        for package in DECIDED:
            with self.subTest(package=package):
                allow = {package: frozenset({"disable", "uninstall"})}
                self.assertTrue(is_action_blocked(package, "disable", allow))
                self.assertTrue(is_action_blocked(package, "uninstall", allow))

    def test_an_allowlist_file_containing_them_is_refused(self):
        for package in DECIDED:
            with self.subTest(package=package), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "allowlist.json"
                path.write_text(json.dumps({"schema_version": 1, "packages": {
                    package: {"actions": ["disable"], "note": "test"}}}), encoding="utf-8")
                with self.assertRaises(AllowlistError):
                    load_allowlist(path)


if __name__ == "__main__":
    unittest.main()
