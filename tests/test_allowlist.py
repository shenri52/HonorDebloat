import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.allowlist import AllowlistError, load_allowlist, load_notes
from honor_debloat.protection import is_action_blocked


class AllowlistTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "allowlist.json"

    def write(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def doc(self, packages):
        return {"schema_version": 1, "packages": packages}

    def test_missing_file_means_empty_list(self):
        self.assertEqual(load_allowlist(self.path), {})

    def test_valid_file(self):
        self.write(self.doc({"com.example.a": {"actions": ["disable"], "note": "x"}}))
        allowlist = load_allowlist(self.path)
        self.assertEqual(allowlist, {"com.example.a": frozenset({"disable"})})
        self.assertEqual(load_notes(self.path), {"com.example.a": "x"})

    def test_protected_package_cannot_be_allowed(self):
        for package in ("com.android.phone", "com.hihonor.camera"):
            with self.subTest(package=package):
                self.write(self.doc({package: {"actions": ["disable"]}}))
                with self.assertRaises(AllowlistError):
                    load_allowlist(self.path)

    def test_invalid_documents_are_rejected(self):
        bad = [
            {"schema_version": 2, "packages": {}},
            {"schema_version": 1},
            self.doc({"com.example.a": {"actions": []}}),
            self.doc({"com.example.a": {"actions": ["format"]}}),
            self.doc({"com.example.a; rm": {"actions": ["disable"]}}),
            self.doc({"com.example.a": "disable"}),
        ]
        for data in bad:
            with self.subTest(data=data):
                self.write(data)
                with self.assertRaises(AllowlistError):
                    load_allowlist(self.path)

    def test_invalid_json_is_rejected(self):
        self.path.write_text("{pas du json", encoding="utf-8")
        with self.assertRaises(AllowlistError):
            load_allowlist(self.path)


class PolicyWithAllowlistTests(unittest.TestCase):
    allowlist = {"com.example.a": frozenset({"disable"})}

    def test_default_still_blocks_everything(self):
        self.assertTrue(is_action_blocked("com.example.a"))
        self.assertTrue(is_action_blocked("com.example.a", "disable"))

    def test_only_the_listed_action_is_unblocked(self):
        self.assertFalse(is_action_blocked("com.example.a", "disable", self.allowlist))
        self.assertTrue(is_action_blocked("com.example.a", "uninstall", self.allowlist))
        self.assertTrue(is_action_blocked("com.example.b", "disable", self.allowlist))

    def test_an_old_file_asking_for_uninstall_is_refused_with_a_clear_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "allowlist.json"
            path.write_text(json.dumps({"schema_version": 1, "packages": {
                "com.example.a": {"actions": ["uninstall"]}}}), encoding="utf-8")
            with self.assertRaisesRegex(AllowlistError, "désinstallation n'est pas prise en charge"):
                load_allowlist(path)

    def test_missing_action_stays_blocked(self):
        self.assertTrue(is_action_blocked("com.example.a", None, self.allowlist))

    def test_protected_stays_blocked_even_if_listed(self):
        forged = {"com.android.phone": frozenset({"disable"})}
        self.assertTrue(is_action_blocked("com.android.phone", "disable", forged))


if __name__ == "__main__":
    unittest.main()
