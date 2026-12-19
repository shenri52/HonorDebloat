import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.allowlist import AllowlistError, load_allowlist
from honor_debloat.classification import (
    CLASSIFICATION, KEEP, LOW, KEEP_REASONS, proposed_allowlist,
)
from honor_debloat.protection import ProtectionLevel, get_protection, is_action_blocked


class ClassificationTests(unittest.TestCase):
    def test_every_entry_is_well_formed(self):
        for package, info in CLASSIFICATION.items():
            with self.subTest(package=package):
                self.assertIn(info["tier"], {"K", "M", "O", "L"})
                self.assertIn(info["confidence"], {"haute", "moyenne"})
                self.assertTrue(info["role"])

    def test_keep_packages_are_protected_and_cannot_be_allowlisted(self):
        self.assertGreater(len(KEEP_REASONS), 50)
        with tempfile.TemporaryDirectory() as tmp:
            for package in KEEP_REASONS:
                with self.subTest(package=package):
                    self.assertEqual(get_protection(package).level, ProtectionLevel.PREVENTIVE)
                    forged = {package: frozenset({"disable", "uninstall"})}
                    self.assertTrue(is_action_blocked(package, "disable", forged))
            path = Path(tmp) / "a.json"
            path.write_text(json.dumps({"schema_version": 1, "packages": {
                "com.android.vending": {"actions": ["disable"]}}}), encoding="utf-8")
            with self.assertRaises(AllowlistError):
                load_allowlist(path)

    def test_critical_packages_are_kept(self):
        for package in ("com.android.vending", "com.hihonor.ouc", "com.hihonor.smartshot",
                        "com.google.android.apps.messaging",
                        "com.android.providers.contacts", "com.android.mtp"):
            with self.subTest(package=package):
                self.assertEqual(CLASSIFICATION[package]["tier"], KEEP)

    def test_non_keep_packages_stay_unknown_for_the_policy(self):
        for package, info in CLASSIFICATION.items():
            if info["tier"] != KEEP:
                self.assertEqual(get_protection(package).level, ProtectionLevel.UNKNOWN)

    def test_proposal_only_contains_low_tier_disable_actions_and_loads(self):
        proposal = proposed_allowlist()
        self.assertTrue(proposal["packages"])
        for package, entry in proposal["packages"].items():
            self.assertEqual(CLASSIFICATION[package]["tier"], LOW)
            self.assertEqual(entry["actions"], ["disable"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.json"
            path.write_text(json.dumps(proposal), encoding="utf-8")
            self.assertEqual(set(load_allowlist(path)), set(proposal["packages"]))

    def test_shipped_proposal_file_is_in_sync(self):
        shipped = json.loads(Path("docs/allowlist.proposition.json").read_text(encoding="utf-8"))
        self.assertEqual(shipped, proposed_allowlist())


if __name__ == "__main__":
    unittest.main()
