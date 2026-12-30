"""Le script d'urgence doit récupérer ce qu'il faut, et rien d'autre."""
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import main
from honor_debloat.cleaner import apply_logged
from honor_debloat.recovery import build_script, collect_targets, run_recovery_script_mode
from honor_debloat.session import Session
from tests.fake_adb import MultiFakeAdb, make_device, make_inventory

ALLOW = {name: frozenset({"disable"}) for name in ("com.example.a", "com.example.b")}
ROW = re.compile(r"^    @\{ Package = '[A-Za-z0-9_.]+'; User = \d+; Reinstall = \$(true|false) \}[,]?$")


def forge_session(base, entries, snapshot_enabled=True):
    """Session réelle dont le journal est remplacé (entrées : (package, action, before, user))."""
    device, inventory = make_device(), make_inventory([("com.example.a", "system", True)])
    session = Session.create(base, device, inventory)
    lines = [{"action": a, "package": p, "ok": True, "before": b, "user_id": u}
             for p, a, b, u in entries]
    (session.path / "journal.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return session


class FrozenClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 26, 10, 0, 0, tzinfo=tz)


class RecoveryScriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sessions = Path(self.tmp.name) / "sessions"
        self.out = Path(self.tmp.name) / "reports"
        self.printed = []

    def real_session(self):
        adb = MultiFakeAdb({"com.example.a": {}, "com.example.b": {}})
        inventory = make_inventory([("com.example.a", "system", True), ("com.example.b", "system", True)])
        session = Session.create(self.sessions, make_device(), inventory)
        apply_logged(adb, "S", 0, session, "com.example.a", "disable", allowlist=ALLOW)
        apply_logged(adb, "S", 0, session, "com.example.b", "disable", allowlist=ALLOW)
        return session

    def test_lists_modified_packages(self):
        self.real_session()
        data = collect_targets(self.sessions)
        self.assertEqual(
            [(t["package"], t["user"], t["reinstall"]) for t in data["targets"]],
            [("com.example.a", 0, False), ("com.example.b", 0, False)])

    def test_old_sessions_with_an_uninstall_entry_still_set_the_reinstall_flag(self):
        # Sessions créées avant le retrait de la désinstallation : encore comprises.
        enabled = {"installed": True, "enabled": True}
        forge_session(self.sessions, [("com.example.a", "disable", enabled, 0),
                                      ("com.example.b", "uninstall", enabled, 0)])
        data = collect_targets(self.sessions)
        self.assertEqual(
            [(t["package"], t["reinstall"]) for t in data["targets"]],
            [("com.example.a", False), ("com.example.b", True)])
        self.assertIn("Reinstall = $true", build_script(data["targets"]))

    def test_script_can_only_re_enable_never_disable_or_uninstall(self):
        self.real_session()
        script = build_script(collect_targets(self.sessions)["targets"])
        self.assertIn("'pm', 'enable'", script)
        self.assertIn("'pm', 'install-existing'", script)
        code = "\n".join(l for l in script.splitlines() if not l.lstrip().startswith("#"))
        for forbidden in ("disable", "uninstall", "'clear'", "Remove-Item", "Invoke-Expression", "iex "):
            self.assertNotIn(forbidden, code)

    def test_package_rows_follow_the_strict_format(self):
        self.real_session()
        script = build_script(collect_targets(self.sessions)["targets"])
        rows = [l for l in script.splitlines() if l.startswith("    @{ Package")]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(ROW.match(r) for r in rows), rows)
        self.assertTrue(rows[0].endswith("},") and rows[1].endswith("}"))  # pas de virgule finale

    def test_originally_disabled_or_absent_packages_are_left_alone(self):
        forge_session(self.sessions, [
            ("com.example.a", "disable", {"installed": True, "enabled": False}, 0),
            ("com.example.b", "disable", {"installed": False, "enabled": False}, 0),
            ("com.example.c", "disable", {"installed": True, "enabled": True}, 0)])
        data = collect_targets(self.sessions)
        self.assertEqual([t["package"] for t in data["targets"]], ["com.example.c"])
        self.assertEqual(len(data["notes"]), 2)

    def test_forged_names_and_users_never_reach_the_script(self):
        evil = "com.x'; Remove-Item C:\\* -Recurse #"
        forge_session(self.sessions, [
            (evil, "disable", {"installed": True, "enabled": True}, 0),
            ("a b", "disable", {"installed": True, "enabled": True}, 0),
            ("com.example.ok", "disable", {"installed": True, "enabled": True}, "0; calc"),
            ("com.example.fine", "disable", {"installed": True, "enabled": True}, 0)])
        data = collect_targets(self.sessions)
        self.assertEqual([t["package"] for t in data["targets"]], ["com.example.fine"])
        self.assertEqual(len(data["warnings"]), 3)
        script = build_script(data["targets"])
        self.assertNotIn("Remove-Item C:", script)
        self.assertNotIn("calc", script)

    def test_oldest_session_defines_the_original_state(self):
        forge_session(self.sessions, [("com.example.a", "disable", {"installed": True, "enabled": True}, 0)])
        # La 2e session est créée après la 1re : son nom de dossier est donc plus récent.
        forge_session(self.sessions, [("com.example.a", "disable", {"installed": True, "enabled": False}, 0)])
        data = collect_targets(self.sessions)
        self.assertEqual([t["package"] for t in data["targets"]], ["com.example.a"])

    def test_sessions_of_another_phone_model_are_ignored(self):
        enabled = {"installed": True, "enabled": True}
        other = dict(make_device(), model="AUTRE-MODELE", device="autre")
        old = Session.create(self.sessions, other, make_inventory([("com.example.old", "system", True)]))
        (old.path / "journal.jsonl").write_text(json.dumps(
            {"action": "disable", "package": "com.example.old", "ok": True,
             "before": enabled, "user_id": 0}) + "\n", encoding="utf-8")
        forge_session(self.sessions, [("com.example.current", "disable", enabled, 0)])
        data = collect_targets(self.sessions)
        self.assertEqual([t["package"] for t in data["targets"]], ["com.example.current"])
        self.assertEqual(data["sessions"], 1)
        self.assertEqual(len(data["warnings"]), 1)
        self.assertIn("autre téléphone", data["warnings"][0])
        self.assertIn(old.path.name, data["warnings"][0])

    def test_sessions_of_one_phone_raise_no_warning(self):
        self.real_session()
        self.real_session()
        data = collect_targets(self.sessions)
        self.assertEqual(data["warnings"], [])
        self.assertEqual(data["sessions"], 2)

    def test_no_sessions_generates_nothing(self):
        code = run_recovery_script_mode(self.sessions, self.out, print_fn=self.printed.append)
        self.assertEqual(code, 2)
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_written_file_has_bom_crlf_and_never_overwrites(self):
        self.real_session()
        with patch("honor_debloat.recovery.datetime", FrozenClock):
            first = run_recovery_script_mode(self.sessions, self.out, print_fn=self.printed.append)
            second = run_recovery_script_mode(self.sessions, self.out, print_fn=self.printed.append)
        self.assertEqual((first, second), (0, 0))
        files = sorted(self.out.glob("recuperation_urgence_*.ps1"))
        self.assertEqual(len(files), 2)
        raw = files[0].read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\r\n", raw)
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        self.assertIn("-Simulation", "\n".join(self.printed))

    def test_script_text_is_plain_ascii_after_the_bom(self):
        self.real_session()
        script = build_script(collect_targets(self.sessions)["targets"])
        script.encode("ascii")  # lève une exception si un accent s'est glissé


class RecoveryCliTests(unittest.TestCase):
    def test_option_is_exclusive_with_other_modes(self):
        with patch.object(sys, "argv", ["main.py", "--recovery-script", "--clean"]), \
                self.assertRaises(SystemExit):
            main.parse_args()

    def test_option_is_accepted_alone(self):
        with patch.object(sys, "argv", ["main.py", "--recovery-script"]):
            self.assertTrue(main.parse_args().recovery_script)


if __name__ == "__main__":
    unittest.main()
