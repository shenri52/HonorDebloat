"""Le journal doit rester utilisable après un arrêt brutal, et ne rien divulguer."""
import json
import tempfile
import unittest

from honor_debloat.adb import AdbError
from honor_debloat.cleaner import apply_logged, run_restore_mode
from honor_debloat.session import Session, redact
from tests.fake_adb import MultiFakeAdb, make_device, make_inventory

PACKAGE = "com.example.a"
ALLOW = {PACKAGE: frozenset({"disable", "uninstall"})}


class Interrupt(BaseException):
    """Simule une coupure brutale (Ctrl+C, coupure de courant, fermeture de la fenêtre)."""


class CrashingAdb(MultiFakeAdb):
    """Exécute vraiment la désactivation, puis « plante » avant que le programme conclue."""
    crash = True

    def shell(self, serial, *args):
        result = super().shell(serial, *args)
        if self.crash and args[:2] == ("pm", "disable-user"):
            raise Interrupt()
        return result


class JournalRobustnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.device = make_device()
        self.inv = make_inventory([(PACKAGE, "system", True)])
        self.session = Session.create(self.tmp.name, self.device, self.inv)
        self.out = []

    def test_interrupted_operation_is_journaled_and_restorable(self):
        adb = CrashingAdb({PACKAGE: {}})
        with self.assertRaises(Interrupt):
            apply_logged(adb, "S", 0, self.session, PACKAGE, "disable", allowlist=ALLOW)
        self.assertTrue(adb.pkgs[PACKAGE]["disabled"])  # le téléphone a bien été modifié…
        loaded = Session.load(self.session.path)
        self.assertEqual(loaded.interrupted(), [PACKAGE])  # …et le journal en garde la trace
        self.assertEqual(loaded.original_states(),
                         {PACKAGE: {"installed": True, "enabled": True}})

        adb.crash = False
        replies = iter(["CONFIRMER RESTAURER 1"])
        code = run_restore_mode(adb, "S", self.device, self.inv, self.session.path,
                                input_fn=lambda _="": next(replies), print_fn=self.out.append)
        self.assertEqual(code, 0)
        self.assertFalse(adb.pkgs[PACKAGE]["disabled"])
        self.assertIn("opération interrompue détectée", "\n".join(self.out))

    def test_completed_operation_is_not_reported_as_interrupted(self):
        adb = MultiFakeAdb({PACKAGE: {}})
        entry = apply_logged(adb, "S", 0, self.session, PACKAGE, "disable", allowlist=ALLOW)
        self.assertTrue(entry["ok"])
        self.assertEqual(Session.load(self.session.path).interrupted(), [])

    def test_truncated_last_line_does_not_prevent_restoration(self):
        adb = MultiFakeAdb({PACKAGE: {}})
        apply_logged(adb, "S", 0, self.session, PACKAGE, "disable", allowlist=ALLOW)
        with open(self.session.path / "journal.jsonl", "a", encoding="utf-8") as handle:
            handle.write('{"package": "com.exa')  # ligne coupée par l'arrêt brutal
        replies = iter(["CONFIRMER RESTAURER 1"])
        code = run_restore_mode(adb, "S", self.device, self.inv, self.session.path,
                                input_fn=lambda _="": next(replies), print_fn=self.out.append)
        self.assertEqual(code, 0)
        self.assertFalse(adb.pkgs[PACKAGE]["disabled"])
        self.assertIn("illisible", "\n".join(self.out))

    def test_incomplete_entry_is_ignored_instead_of_crashing(self):
        (self.session.path / "journal.jsonl").write_text(
            json.dumps({"action": "disable", "before": {"installed": True, "enabled": True}})
            + "\n", encoding="utf-8")
        loaded = Session.load(self.session.path)
        self.assertEqual(loaded.original_states(), {})
        self.assertEqual(loaded.damaged_lines, 1)

    def test_redact_hides_serial_and_imei_like_numbers(self):
        text = "device 'R5CT12ABCDE' not found (imei 123456789012345)"
        cleaned = redact(text, "R5CT12ABCDE")
        self.assertNotIn("R5CT12ABCDE", cleaned)
        self.assertNotIn("123456789012345", cleaned)
        self.assertIn("<serial>", cleaned)

    def test_adb_error_is_redacted_before_it_reaches_the_journal(self):
        class Leaky(MultiFakeAdb):
            def shell(self, serial, *args):
                if args[:2] == ("pm", "disable-user"):
                    raise AdbError(f"device '{serial}' not found")
                return super().shell(serial, *args)
        adb = Leaky({PACKAGE: {}})
        entry = apply_logged(adb, "SERIE-SECRETE-42", 0, self.session, PACKAGE, "disable",
                             allowlist=ALLOW)
        self.assertFalse(entry["ok"])
        journal = (self.session.path / "journal.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("SERIE-SECRETE-42", journal)
        self.assertIn("<serial>", journal)

    def test_policy_refusal_is_flagged_as_blocked(self):
        adb = MultiFakeAdb({PACKAGE: {}})
        entry = apply_logged(adb, "S", 0, self.session, PACKAGE, "disable", allowlist={})
        self.assertFalse(entry["ok"])
        self.assertTrue(entry["blocked"])
        self.assertEqual(adb.mutations(), [])

    def test_dry_run_restore_does_not_write_to_the_journal(self):
        protected = "com.android.phone"
        adb = MultiFakeAdb({protected: {}})
        inv = make_inventory([(protected, "system", False)])
        session = Session.create(self.tmp.name, self.device, inv)
        (session.path / "journal.jsonl").write_text(json.dumps(
            {"action": "disable", "package": protected, "ok": True,
             "before": {"installed": True, "enabled": False}}) + "\n", encoding="utf-8")
        before = (session.path / "journal.jsonl").read_text(encoding="utf-8")
        run_restore_mode(adb, "S", self.device, inv, session.path, dry_run=True,
                         print_fn=self.out.append)
        self.assertEqual((session.path / "journal.jsonl").read_text(encoding="utf-8"), before)


if __name__ == "__main__":
    unittest.main()
