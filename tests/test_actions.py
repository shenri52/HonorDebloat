import unittest
from unittest.mock import patch

from honor_debloat.actions import (
    disable_package,
    enable_package,
    uninstall_package,
    restore_package,
)
from honor_debloat.adb import AdbError


class FakeAdb:
    def __init__(self, help_text="clear [--user USER_ID] [--cache-only] PACKAGE"):
        self.help_text = help_text
        self.calls = []
        self.installed = True
        self.disabled = False

        # Pannes simulées uniquement après le lancement de l'action.
        self.fail_help = False
        self.fail_disable = False
        self.uninstall_keeps_installed = False

    def shell(self, serial, *args):
        self.calls.append(args)

        if args == ("pm", "help"):
            if self.fail_help:
                raise AdbError("Aide Package Manager indisponible")
            return self.help_text

        if args[:3] == ("pm", "list", "packages"):
            if "-d" in args:
                return "package:com.example.app" if self.disabled else ""
            # Un vrai téléphone a toujours d'autres packages : une liste vide serait invalide.
            others = "package:com.android.settings"
            return others + ("\npackage:com.example.app" if self.installed else "")

        if args[:2] == ("pm", "disable-user"):
            if not self.fail_disable:
                self.disabled = True
            return "Package new state: disabled-user"

        if args[:2] == ("pm", "enable"):
            self.disabled = False
            return "Package new state: enabled"

        if args[:2] == ("pm", "uninstall"):
            if not self.uninstall_keeps_installed:
                self.installed = False
            return "Success"

        if args[:3] == ("cmd", "package", "install-existing"):
            self.installed = True
            return "Package installed for user"

        if args[:2] == ("pm", "clear"):
            return "Success"

        raise AssertionError(f"Commande ADB inattendue : {args}")


class PackageActionTests(unittest.TestCase):
    def setUp(self):
        self.adb = FakeAdb()
        self.policy_patcher = patch(
            "honor_debloat.actions.is_action_blocked",
            return_value=False,
        )
        self.policy_patcher.start()
        self.addCleanup(self.policy_patcher.stop)

    def test_disable_and_cache_only(self):
        result = disable_package(
            self.adb, "serial", 10, "com.example.app",
        )
        self.assertTrue(result["verified"])
        self.assertEqual(result["cache_status"], "cleared")
        self.assertIn(
            ("pm", "disable-user", "--user", "10", "com.example.app"),
            self.adb.calls,
        )
        self.assertIn(
            ("pm", "clear", "--user", "10", "--cache-only", "com.example.app"),
            self.adb.calls,
        )

    def test_disable_without_cache(self):
        result = disable_package(
            self.adb, "serial", 10, "com.example.app",
            clear_cache=False,
        )
        self.assertEqual(result["cache_status"], "not_requested")
        self.assertFalse(any(c[:2] == ("pm", "clear") for c in self.adb.calls))

    def test_disable_skips_cache_when_unsupported(self):
        self.adb.help_text = "clear [--user USER_ID] PACKAGE"
        result = disable_package(
            self.adb, "serial", 10, "com.example.app",
        )
        self.assertEqual(result["cache_status"], "skipped_unsupported")
        self.assertFalse(any(c[:2] == ("pm", "clear") for c in self.adb.calls))

    def test_disable_skips_cache_when_help_check_fails(self):
        self.adb.fail_help = True
        result = disable_package(
            self.adb, "serial", 10, "com.example.app",
        )
        self.assertTrue(result["verified"])
        self.assertFalse(any(c[:2] == ("pm", "clear") for c in self.adb.calls))

    def test_disable_failure_does_not_clear_cache(self):
        self.adb.fail_disable = True
        with self.assertRaises(AdbError):
            disable_package(
                self.adb, "serial", 10, "com.example.app",
            )

        self.assertIn(
            ("pm", "disable-user", "--user", "10", "com.example.app"),
            self.adb.calls,
        )
        self.assertFalse(any(c[:2] == ("pm", "clear") for c in self.adb.calls))

    def test_enable_verifies_state(self):
        self.adb.disabled = True
        result = enable_package(
            self.adb, "serial", 10, "com.example.app",
        )
        self.assertTrue(result["verified"])
        self.assertFalse(self.adb.disabled)

    def test_uninstall_targets_only_selected_user(self):
        result = uninstall_package(
            self.adb, "serial", 10, "com.example.app",
        )
        self.assertTrue(result["verified"])
        self.assertFalse(self.adb.installed)
        self.assertIn(
            ("pm", "uninstall", "--user", "10", "com.example.app"),
            self.adb.calls,
        )

    def test_uninstall_fails_if_package_remains_after_command(self):
        self.adb.uninstall_keeps_installed = True

        with self.assertRaises(AdbError):
            uninstall_package(
                self.adb, "serial", 10, "com.example.app",
            )

        self.assertIn(
            ("pm", "uninstall", "--user", "10", "com.example.app"),
            self.adb.calls,
        )

    def test_restore_uses_install_existing_and_verifies(self):
        self.adb.installed = False
        result = restore_package(
            self.adb, "serial", 10, "com.example.app",
        )
        self.assertTrue(result["verified"])
        self.assertTrue(self.adb.installed)
        self.assertIn(
            ("cmd", "package", "install-existing", "--user", "10", "com.example.app"),
            self.adb.calls,
        )

    def test_production_policy_blocks_unknown_package(self):
        self.policy_patcher.stop()
        with self.assertRaises(PermissionError):
            disable_package(self.adb, "serial", 10, "com.example.app")
        self.assertEqual(self.adb.calls, [])

    def test_production_policy_blocks_sim_manager(self):
        self.policy_patcher.stop()
        with self.assertRaises(PermissionError):
            uninstall_package(
                self.adb, "serial", 10, "com.hihonor.dsdscardmanager"
            )
        self.assertEqual(self.adb.calls, [])

    def test_invalid_package_is_rejected(self):
        with self.assertRaises(ValueError):
            uninstall_package(
                self.adb, "serial", 10, "com.example.app; pm clear",
            )

    def test_invalid_user_is_rejected(self):
        with self.assertRaises(ValueError):
            disable_package(
                self.adb, "serial", "10;0", "com.example.app",
            )


if __name__ == "__main__":
    unittest.main()
