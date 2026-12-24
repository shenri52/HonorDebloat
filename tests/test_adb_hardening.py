"""Garde-fous centraux au niveau des actions ADB (et non seulement dans les menus)."""
import unittest

from honor_debloat.actions import disable_package, package_state, uninstall_package
from honor_debloat.adb import AdbError
from tests.fake_adb import MultiFakeAdb

USER_APP = "com.example.user"
SYSTEM_APP = "com.example.system"
ALLOW = {name: frozenset({"disable", "uninstall"}) for name in (USER_APP, SYSTEM_APP)}


class UninstallSystemOnlyTests(unittest.TestCase):
    def setUp(self):
        self.adb = MultiFakeAdb({USER_APP: {"system": False}, SYSTEM_APP: {}})

    def test_user_app_is_refused_even_if_explicitly_allowlisted(self):
        with self.assertRaises(ValueError) as caught:
            uninstall_package(self.adb, "S", 0, USER_APP, allowlist=ALLOW)
        self.assertIn("préinstallée", str(caught.exception))
        self.assertEqual(self.adb.mutations(), [])
        self.assertTrue(self.adb.pkgs[USER_APP]["installed"])

    def test_system_app_can_still_be_uninstalled(self):
        result = uninstall_package(self.adb, "S", 0, SYSTEM_APP, allowlist=ALLOW)
        self.assertTrue(result["verified"])
        self.assertFalse(self.adb.pkgs[SYSTEM_APP]["installed"])


class EmptyAdbResponseTests(unittest.TestCase):
    def setUp(self):
        self.adb = MultiFakeAdb({SYSTEM_APP: {}})
        self.adb.empty_list = True

    def test_empty_package_list_is_not_read_as_an_absent_package(self):
        with self.assertRaises(AdbError):
            package_state(self.adb, "S", 0, SYSTEM_APP)

    def test_disable_refuses_to_act_on_an_empty_answer(self):
        with self.assertRaises(AdbError):
            disable_package(self.adb, "S", 0, SYSTEM_APP, allowlist=ALLOW)
        self.assertEqual(self.adb.mutations(), [])

    def test_uninstall_refuses_to_act_on_an_empty_answer(self):
        with self.assertRaises(AdbError):
            uninstall_package(self.adb, "S", 0, SYSTEM_APP, allowlist=ALLOW)
        self.assertEqual(self.adb.mutations(), [])


if __name__ == "__main__":
    unittest.main()
