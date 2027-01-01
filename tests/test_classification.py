import csv
import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.allowlist import AllowlistError, load_allowlist
from honor_debloat.classification import (
    CLASSIFICATION, DEFAULT_CHECK, GROUPS, GROUP_OF, KEEP, LOW, KEEP_REASONS, VERIFICATIONS,
    VERIFIED_ON_DEVICE, check_for, export, proposed_allowlist,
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
                    forged = {package: frozenset({"disable"})}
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


    def test_proposal_carries_confidence_verification_and_group(self):
        for package, entry in proposed_allowlist()["packages"].items():
            with self.subTest(package=package):
                self.assertEqual(entry["confidence"], CLASSIFICATION[package]["confidence"])
                self.assertEqual(entry["verified_on_device"], package in VERIFIED_ON_DEVICE)
                self.assertEqual(entry.get("verified_date"), VERIFIED_ON_DEVICE.get(package))
                self.assertEqual(entry.get("group"), GROUP_OF.get(package))

    def test_verified_packages_are_classified_and_never_kept(self):
        self.assertEqual(VERIFIED_ON_DEVICE, {
            "com.android.egg": "2026-12-19",
            "com.android.htmlviewer": "2026-12-20",
            "com.google.android.printservice.recommendation": "2026-12-21",
            "com.hihonor.mmitest": "2026-12-21",
            "com.hihonor.pcassistant": "2026-12-23",
            "com.hihonor.printservice": "2026-12-23",
            "com.google.android.feedback": "2026-12-23",
            "com.hihonor.linktowindowsservice": "2026-12-23",
            "com.microsoftsdk.crossdeviceservicebroker": "2026-12-23",
            "com.hihonor.browserhomepage": "2026-12-25",
            "com.hihonor.mediamaterial": "2026-12-26",
            "com.hihonor.game.kitserver": "2026-12-25",
            "com.hihonor.android.projectmenu": "2026-12-26",
            "com.hihonor.magazine": "2026-12-26",
            "com.hihonor.android.mirrorshare": "2026-12-26",
            "com.hihonor.android.instantshare": "2026-12-27",
            "com.hihonor.nearby": "2026-12-27",
            "com.hihonor.airlink": "2026-12-29",
            "com.hihonor.iconnect": "2026-12-29",
            "com.hihonor.koBackup": "2026-12-31",
            "com.hihonor.autoinstallapkfrommcc": "2027-01-01",
            "com.hihonor.hndockbar": "2027-01-01",
        })
        for package in VERIFIED_ON_DEVICE:
            with self.subTest(package=package):
                self.assertIn(package, CLASSIFICATION)
                self.assertNotEqual(CLASSIFICATION[package]["tier"], KEEP)

    def test_groups_are_consistent(self):
        self.assertEqual(
            set(GROUPS["link_to_windows"]),
            {"com.hihonor.linktowindowsservice", "com.hihonor.pcassistant",
             "com.microsoftsdk.crossdeviceservicebroker"},
        )
        for name, members in GROUPS.items():
            with self.subTest(group=name):
                self.assertGreaterEqual(len(members), 2)
                self.assertEqual({CLASSIFICATION[p]["tier"] for p in members} - {KEEP}, {
                    CLASSIFICATION[members[0]]["tier"]})

    def test_every_actionable_package_has_a_check_and_protected_ones_have_none(self):
        for package, info in CLASSIFICATION.items():
            with self.subTest(package=package):
                if info["tier"] == KEEP:
                    self.assertEqual(check_for(package), "")
                else:
                    self.assertTrue(check_for(package).strip())

    def test_specific_checks_replace_the_default_where_known(self):
        self.assertIn("navigateur", check_for("com.hihonor.browserhomepage"))
        self.assertIn("jeu", check_for("com.hihonor.game.kitserver"))
        self.assertIn("Projection sans fil", check_for("com.hihonor.android.projectmenu"))
        self.assertNotEqual(check_for("com.hihonor.mediamaterial"), DEFAULT_CHECK)
        self.assertEqual(check_for("com.exemple.inconnu"), DEFAULT_CHECK)
        self.assertTrue(set(VERIFICATIONS) <= set(CLASSIFICATION))

    def test_proposal_entries_carry_the_check(self):
        for package, entry in proposed_allowlist()["packages"].items():
            with self.subTest(package=package):
                self.assertEqual(entry["check"], check_for(package))

    def test_shipped_csv_is_in_sync(self):
        def rows(path):
            with open(path, newline="", encoding="utf-8-sig") as handle:
                return list(csv.reader(handle, delimiter=";"))
        with tempfile.TemporaryDirectory() as tmp:
            export(Path(tmp) / "c.csv", Path(tmp) / "a.json")
            self.assertEqual(rows("docs/classification_magic4lite.csv"), rows(Path(tmp) / "c.csv"))


if __name__ == "__main__":
    unittest.main()
