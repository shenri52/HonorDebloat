"""Garde-fous centraux au niveau des actions ADB : une réponse vide n'est jamais lue comme une absence."""
import unittest

from honor_debloat.actions import disable_package, package_state
from honor_debloat.adb import AdbError
from tests.fake_adb import MultiFakeAdb

SYSTEM_APP = "com.example.system"
ALLOW = {SYSTEM_APP: frozenset({"disable"})}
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
if __name__ == "__main__":
    unittest.main()
