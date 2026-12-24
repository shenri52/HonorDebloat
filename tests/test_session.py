import json
import tempfile
import unittest
from pathlib import Path

from honor_debloat.session import Session, SessionError
from tests.fake_adb import make_device, make_inventory


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.inv = make_inventory([("com.example.a", "system", True)])
        self.session = Session.create(self.tmp.name, make_device(), self.inv)

    def test_files_are_created_without_serial(self):
        for name in ("session.json", "before_inventory.json"):
            self.assertTrue((self.session.path / name).is_file())
        meta = (self.session.path / "session.json").read_text(encoding="utf-8")
        self.assertNotIn("serial", meta.lower())
        self.assertEqual(self.session.meta["device"]["model"], "ANY-LX1")

    def test_two_sessions_in_same_second_do_not_collide(self):
        other = Session.create(self.tmp.name, make_device(), self.inv)
        self.assertNotEqual(other.path, self.session.path)

    def test_log_and_entries(self):
        self.session.log(package="com.example.a", action="disable", ok=True)
        entries = self.session.entries()
        self.assertEqual(len(entries), 1)
        self.assertIn("ts", entries[0])

    def test_original_state_is_the_earliest_before(self):
        first = {"installed": True, "enabled": True}
        second = {"installed": True, "enabled": False}
        self.session.log(package="com.example.a", action="disable", before=first, ok=True)
        self.session.log(package="com.example.a", action="uninstall", before=second, ok=True)
        self.session.log(package="com.example.a", action="restore_state", before=second, ok=True)
        self.assertEqual(self.session.original_states(), {"com.example.a": first})

    def test_failed_operations_still_count(self):
        before = {"installed": True, "enabled": True}
        self.session.log(package="com.example.a", action="disable", before=before, ok=False)
        self.assertEqual(self.session.original_states(), {"com.example.a": before})

    def test_load_rejects_missing_and_corrupt(self):
        with self.assertRaises(SessionError):
            Session.load(Path(self.tmp.name) / "nope")

    def test_corrupt_journal_lines_are_skipped_and_counted(self):
        good = {"package": "com.example.a", "action": "disable",
                "before": {"installed": True, "enabled": True}}
        (self.session.path / "journal.jsonl").write_text(
            json.dumps(good) + "\n{pas json\n[1, 2]\n", encoding="utf-8")
        session = Session.load(self.session.path)
        self.assertEqual(session.entries(), [good])
        self.assertEqual(session.damaged_lines, 2)
        self.assertEqual(session.original_states(), {"com.example.a": good["before"]})

    def test_unsupported_schema_is_rejected(self):
        (self.session.path / "session.json").write_text(
            json.dumps({"schema_version": 99}), encoding="utf-8")
        with self.assertRaises(SessionError):
            Session.load(self.session.path)


if __name__ == "__main__":
    unittest.main()
