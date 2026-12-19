import unittest
from types import SimpleNamespace
from unittest.mock import patch

import main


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


if __name__ == "__main__":
    unittest.main()
