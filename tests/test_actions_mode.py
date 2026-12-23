import unittest
from types import SimpleNamespace
from unittest.mock import patch

import main
from honor_debloat import cleaner as cleaner_module


class ActionModeSecurityTests(unittest.TestCase):

    def setUp(self):
        self.adb = object()
        self.device = {
            "compatibility": {
                "status": "compatible_exact",
                "message": "Appareil compatible"
            }
        }
        self.inventory = {
            "packages": [{"package": "com.example.app"}],
            "android_user_id": 0
        }
        self.rule = SimpleNamespace(
            level=SimpleNamespace(value="UNKNOWN"),
            reason="Package non évalué"
        )

    def test_incompatible_device_blocks_actions(self):
        self.device["compatibility"]["status"] = "unverified"

        with patch("builtins.input") as user_input:
            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )

        self.assertEqual(result, 2)
        user_input.assert_not_called()

    def test_protected_package_blocks_action(self):
        with patch.object(main, "choose_action", return_value="disable"), \
             patch.object(main, "choose_package", return_value="com.example.app"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=True), \
             patch("builtins.input") as user_input:

            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )

        self.assertEqual(result, 2)
        user_input.assert_not_called()

    def test_wrong_confirmation_prevents_action(self):
        with patch.object(main, "choose_action", return_value="disable"), \
             patch.object(main, "choose_package", return_value="com.example.app"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=False), \
             patch("builtins.input", return_value="oui"), \
             patch.object(main, "disable_package") as action:

            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )

        self.assertEqual(result, 0)
        action.assert_not_called()

    def test_exact_confirmation_calls_disable(self):
        with patch.object(main, "choose_action", return_value="disable"), \
             patch.object(main, "choose_package", return_value="com.example.app"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=False), \
             patch("builtins.input", return_value="CONFIRMER com.example.app"), \
             patch.object(
                 main,
                 "disable_package",
                 return_value={
                     "verified": True,
                     "package": "com.example.app",
                     "cache_status": "skipped_unsupported"
                 }
             ) as action:

            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )

        self.assertEqual(result, 0)
        action.assert_called_once_with(
            self.adb, "serial", 0, "com.example.app"
        )

    def test_unverified_package_prints_warning_but_still_runs(self):
        with patch.object(cleaner_module, "VERIFIED_ON_DEVICE", {}), \
             patch.object(main, "choose_action", return_value="disable"), \
             patch.object(main, "choose_package", return_value="com.hihonor.pcassistant"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=False), \
             patch("builtins.input", return_value="CONFIRMER com.hihonor.pcassistant"), \
             patch("builtins.print") as out, \
             patch.object(
                 main, "disable_package",
                 return_value={"verified": True, "package": "com.hihonor.pcassistant"},
             ) as action:
            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )
        self.assertEqual(result, 0)
        action.assert_called_once()
        printed = " ".join(str(c.args[0]) for c in out.call_args_list if c.args)
        self.assertIn("non validé sur appareil", printed)

    def _run_uninstall(self, kind):
        self.inventory["packages"] = [{"package": "com.example.app", "kind": kind}]
        with patch.object(main, "choose_action", return_value="uninstall"), \
             patch.object(main, "choose_package", return_value="com.example.app"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=False), \
             patch("builtins.input", return_value="CONFIRMER com.example.app") as user_input, \
             patch.object(
                 main, "uninstall_package",
                 return_value={"verified": True, "package": "com.example.app"},
             ) as action:
            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )
        return result, action, user_input

    def test_uninstall_of_user_app_is_refused_before_any_prompt(self):
        for kind in ("user", "unknown", None):
            with self.subTest(kind=kind):
                result, action, user_input = self._run_uninstall(kind)
                self.assertEqual(result, 2)
                action.assert_not_called()
                user_input.assert_not_called()

    def test_uninstall_of_system_app_still_works(self):
        result, action, _ = self._run_uninstall("system")
        self.assertEqual(result, 0)
        action.assert_called_once()

    def test_uninstall_of_package_missing_from_inventory_is_refused(self):
        self.inventory["packages"] = []
        with patch.object(main, "choose_action", return_value="uninstall"), \
             patch.object(main, "choose_package", return_value="com.example.app"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=False), \
             patch("builtins.input") as user_input, \
             patch.object(main, "uninstall_package") as action:
            result = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory
            )
        self.assertEqual(result, 2)
        action.assert_not_called()
        user_input.assert_not_called()


if __name__ == "__main__":
    unittest.main()
