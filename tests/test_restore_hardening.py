"""Une restauration ne doit pas pouvoir être détournée par un journal de session falsifié."""
import json
import tempfile
import unittest

from honor_debloat.actions import restore_to_state
from honor_debloat.cleaner import run_restore_mode
from honor_debloat.session import Session
from tests.fake_adb import MultiFakeAdb, make_device, make_inventory

STRICT = "com.android.phone"    # protection stricte
KEPT = "com.hihonor.ouc"        # classé « À conserver » (protection préventive)
NORMAL = "com.example.a"


def answers(*values):
    iterator = iter(values)
    return lambda _prompt="": next(iterator)


class RestoreHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.names = (STRICT, KEPT, NORMAL)
        self.adb = MultiFakeAdb({name: {} for name in self.names})
        self.inv = make_inventory([(name, "system", True) for name in self.names])
        self.device = make_device()
        self.out = []

    def forge(self, entries, snapshot=None):
        """Crée une vraie session, puis remplace son journal (et éventuellement l'inventaire)."""
        session = Session.create(self.tmp.name, self.device, self.inv)
        lines = [
            {"action": "disable", "package": package, "ok": True,
             "before": {"installed": True, "enabled": enabled}}
            for package, enabled in entries
        ]
        (session.path / "journal.jsonl").write_text(
            "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        if snapshot is not None:
            (session.path / "before_inventory.json").write_text(json.dumps(
                [{"package": p, "kind": "system", "enabled": e} for p, e in snapshot.items()]
            ), encoding="utf-8")
        return session.path

    def restore(self, path, *replies, device=None):
        return run_restore_mode(
            self.adb, "S", device or self.device, self.inv, path,
            input_fn=answers(*replies), print_fn=self.out.append)

    def text(self):
        return "\n".join(self.out)

    def test_forged_session_cannot_disable_a_protected_package(self):
        for package in (STRICT, KEPT):
            with self.subTest(package=package):
                # Journal ET inventaire falsifiés de façon cohérente : seule la protection arrête.
                path = self.forge([(package, False)], snapshot={package: False})
                self.assertEqual(self.restore(path), 2)
                self.assertEqual(self.adb.mutations(), [])
                self.assertFalse(self.adb.pkgs[package]["disabled"])
                self.assertIn("package protégé", self.text())

    def test_restore_to_state_refuses_a_protected_redisable_directly(self):
        with self.assertRaises(PermissionError):
            restore_to_state(self.adb, "S", 0, STRICT, {"installed": True, "enabled": False})
        self.assertEqual(self.adb.mutations(), [])

    def test_package_missing_from_the_inventory_is_refused(self):
        path = self.forge([(NORMAL, False)], snapshot={STRICT: True})
        self.assertEqual(self.restore(path), 2)
        self.assertEqual(self.adb.mutations(), [])
        self.assertIn("absent de l'inventaire", self.text())

    def test_journal_contradicting_the_inventory_is_refused(self):
        path = self.forge([(NORMAL, False)], snapshot={NORMAL: True})
        self.assertEqual(self.restore(path), 2)
        self.assertEqual(self.adb.mutations(), [])
        self.assertIn("incohérent", self.text())

    def test_missing_inventory_file_is_a_session_error(self):
        path = self.forge([(NORMAL, True)])
        (path / "before_inventory.json").unlink()
        self.assertEqual(self.restore(path), 1)
        self.assertEqual(self.adb.mutations(), [])

    def test_other_android_version_is_refused(self):
        path = self.forge([(NORMAL, True)], snapshot={NORMAL: True})
        other = make_device()
        other["android_version"] = "14"
        self.assertEqual(self.restore(path, device=other), 2)
        self.assertEqual(self.adb.mutations(), [])
        self.assertIn("android_version", self.text())

    def test_legitimate_restore_still_works(self):
        self.adb.pkgs[NORMAL]["disabled"] = True
        path = self.forge([(NORMAL, True)], snapshot={NORMAL: True})
        self.assertEqual(self.restore(path, "CONFIRMER RESTAURER 1"), 0)
        self.assertFalse(self.adb.pkgs[NORMAL]["disabled"])

    def test_protected_package_can_still_be_reenabled_from_a_session(self):
        self.adb.pkgs[STRICT]["disabled"] = True
        path = self.forge([(STRICT, True)], snapshot={STRICT: True})
        self.assertEqual(self.restore(path, "CONFIRMER RESTAURER 1"), 0)
        self.assertFalse(self.adb.pkgs[STRICT]["disabled"])

    def test_mixed_session_restores_the_legitimate_part_and_reports_the_refusal(self):
        self.adb.pkgs[NORMAL]["disabled"] = True
        path = self.forge([(NORMAL, True), (STRICT, False)],
                          snapshot={NORMAL: True, STRICT: False})
        self.assertEqual(self.restore(path, "CONFIRMER RESTAURER 1"), 1)
        self.assertFalse(self.adb.pkgs[NORMAL]["disabled"])
        self.assertFalse(self.adb.pkgs[STRICT]["disabled"])

    def test_refusal_is_logged_in_the_session(self):
        path = self.forge([(STRICT, False)], snapshot={STRICT: False})
        self.restore(path)
        entries = Session.load(path).entries()
        refused = [e for e in entries if e.get("action") == "restore_refused"]
        self.assertEqual([e["package"] for e in refused], [STRICT])
        self.assertFalse(refused[0]["ok"])


if __name__ == "__main__":
    unittest.main()
