import unittest

from honor_debloat.actions import disable_package
from honor_debloat.adb import AdbError


class FakeAdb:
    def __init__(self, help_text="clear [--user USER_ID] [--cache-only] PACKAGE", fail=None):
        self.help_text = help_text
        self.fail = fail
        self.calls = []

    def shell(self, serial, *args):
        self.calls.append(args)
        if self.fail == args:
            raise AdbError("simulated failure")
        if args == ("pm", "help"):
            return self.help_text
        if args[:2] == ("pm", "disable-user"):
            return "Package new state: disabled-user"
        if args[:4] == ("pm", "list", "packages", "-d"):
            return "" if self.fail == "not-disabled" else "package:com.example.app"
        if args[:2] == ("pm", "clear"):
            return "Success"
        raise AssertionError(args)


class DisablePackageTests(unittest.TestCase):
    def test_disables_then_clears_only_cache_when_supported(self):
        adb = FakeAdb()
        result = disable_package(adb, "serial", 0, "com.example.app")
        self.assertTrue(result["disabled"])
        self.assertTrue(result["disabled_verified"])
        self.assertEqual(result["cache_status"], "cleared")
        self.assertEqual(adb.calls[0], ("pm", "disable-user", "--user", "0", "com.example.app"))
        self.assertEqual(adb.calls[3], ("pm", "clear", "--user", "0", "--cache-only", "com.example.app"))

    def test_skips_cache_when_not_advertised(self):
        adb = FakeAdb("clear [--user USER_ID] PACKAGE")
        result = disable_package(adb, "serial", 0, "com.example.app")
        self.assertEqual(result["cache_status"], "skipped_unsupported")
        self.assertFalse(any("--cache-only" in call for call in adb.calls))

    def test_never_clears_cache_when_not_requested(self):
        adb = FakeAdb()
        result = disable_package(adb, "serial", 0, "com.example.app", clear_cache=False)
        self.assertEqual(result["cache_status"], "not_requested")
        self.assertEqual(len(adb.calls), 2)

    def test_rejects_invalid_package(self):
        adb = FakeAdb()
        with self.assertRaises(ValueError):
            disable_package(adb, "serial", 0, "com.example.app; pm clear")

    def test_does_not_clear_cache_when_disable_is_not_verified(self):
        adb = FakeAdb()
        adb.fail = "not-disabled"
        with self.assertRaises(AdbError):
            disable_package(adb, "serial", 0, "com.example.app")
        self.assertFalse(any(call[:2] == ("pm", "clear") for call in adb.calls))

    def test_capability_check_failure_does_not_run_clear(self):
        adb = FakeAdb()
        adb.fail = ("pm", "help")
        result = disable_package(adb, "serial", 0, "com.example.app")
        self.assertEqual(result["cache_status"], "skipped_capability_check_failed")
        self.assertFalse(any(call[:2] == ("pm", "clear") for call in adb.calls))


if __name__ == "__main__":
    unittest.main()
