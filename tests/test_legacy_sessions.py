"""Sessions créées avant le retrait de la désinstallation : elles doivent encore se restaurer."""
import json
import tempfile
import unittest

from honor_debloat.actions import package_state
from honor_debloat.cleaner import run_restore_mode
from honor_debloat.session import Session
from tests.fake_adb import MultiFakeAdb, make_device, make_inventory

PACKAGE = "com.example.a"
OTHER = "com.android.settings"  # un vrai téléphone a toujours d'autres packages


def answers(*values):
    iterator = iter(values)
    return lambda _="": next(iterator)


class LegacyUninstallSessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = []

    def old_session(self, original_enabled):
        inventory = make_inventory([(PACKAGE, "system", original_enabled)])
        session = Session.create(self.tmp.name, make_device(), inventory)
        (session.path / "journal.jsonl").write_text(json.dumps({
            "action": "uninstall", "package": PACKAGE, "ok": True, "user_id": 0,
            "before": {"installed": True, "enabled": original_enabled}}) + "\n", encoding="utf-8")
        return inventory, session.path

    def restore(self, adb, inventory, path):
        return run_restore_mode(adb, "S", make_device(), inventory, path,
                                input_fn=answers("CONFIRMER RESTAURER 1"), print_fn=self.out.append)

    def test_an_old_uninstall_is_reinstalled_and_reenabled(self):
        inventory, path = self.old_session(original_enabled=True)
        adb = MultiFakeAdb({PACKAGE: {"installed": False}, OTHER: {}})
        self.assertEqual(self.restore(adb, inventory, path), 0)
        self.assertEqual(package_state(adb, "S", 0, PACKAGE), {"installed": True, "enabled": True})

    def test_a_package_disabled_before_the_old_uninstall_returns_disabled(self):
        inventory, path = self.old_session(original_enabled=False)
        adb = MultiFakeAdb({PACKAGE: {"installed": False, "disabled": True}, OTHER: {}})
        self.assertEqual(self.restore(adb, inventory, path), 0)
        self.assertEqual(package_state(adb, "S", 0, PACKAGE), {"installed": True, "enabled": False})


if __name__ == "__main__":
    unittest.main()
