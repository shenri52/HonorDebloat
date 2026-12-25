import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import main
from honor_debloat import cleaner as cleaner_module


class ActionModeSecurityTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sessions = self.tmp.name
        patcher = patch.object(
            main, "package_state", return_value={"installed": True, "enabled": True})
        patcher.start()
        self.addCleanup(patcher.stop)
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
            )

        self.assertEqual(result, 0)
        action.assert_called_once_with(
            self.adb, "serial", 0, "com.example.app", allowlist=None, clear_cache=True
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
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
                self.adb, "serial", self.device, self.inventory,
                sessions_dir=self.sessions,
            )
        self.assertEqual(result, 2)
        action.assert_not_called()
        user_input.assert_not_called()

    def _run(self, action_name, operation, *, op_result=None, op_error=None, confirm=True):
        """Lance run_action_mode avec une opération simulée ; retourne (code, sortie)."""
        answer = "CONFIRMER com.example.app" if confirm else "non"
        mock_kwargs = {"side_effect": op_error} if op_error else {"return_value": op_result or {
            "verified": True, "package": "com.example.app"}}
        self.inventory["packages"] = [{"package": "com.example.app", "kind": "system"}]
        out = io.StringIO()
        with patch.object(main, "choose_action", return_value=action_name), \
             patch.object(main, "choose_package", return_value="com.example.app"), \
             patch.object(main, "get_protection", return_value=self.rule), \
             patch.object(main, "is_action_blocked", return_value=False), \
             patch("builtins.input", return_value=answer), \
             patch.object(main, operation, **mock_kwargs), \
             redirect_stdout(out):
            code = main.run_action_mode(
                self.adb, "serial", self.device, self.inventory, sessions_dir=self.sessions)
        return code, out.getvalue()

    def _journal(self):
        (session_dir,) = Path(self.sessions).iterdir()
        lines = (session_dir / "journal.jsonl").read_text(encoding="utf-8").splitlines()
        return session_dir, [json.loads(line) for line in lines]

    def test_disable_is_journaled_before_and_after_and_prints_the_restore_command(self):
        code, text = self._run("disable", "disable_package")
        self.assertEqual(code, 0)
        session_dir, entries = self._journal()
        self.assertEqual([e["status"] for e in entries], ["pending", "done"])
        self.assertIn("À vérifier après redémarrage", text)
        self.assertEqual(entries[0]["before"], {"installed": True, "enabled": True})
        self.assertIn(f'--restore-session "{session_dir}"', text)

    def test_wrong_confirmation_creates_no_session(self):
        code, _ = self._run("disable", "disable_package", confirm=False)
        self.assertEqual(code, 0)
        self.assertEqual(list(Path(self.sessions).iterdir()), [])

    def test_recovery_actions_do_not_create_a_session(self):
        code, _ = self._run("enable", "enable_package")
        self.assertEqual(code, 0)
        self.assertEqual(list(Path(self.sessions).iterdir()), [])

    def test_blocked_operation_returns_2_and_is_journaled_as_failed(self):
        code, text = self._run("disable", "disable_package",
                               op_error=PermissionError("politique de protection"))
        self.assertEqual(code, 2)
        self.assertIn("Action bloquée", text)
        _, entries = self._journal()
        self.assertEqual(entries[-1]["status"], "failed")

    def test_adb_failure_returns_1_and_keeps_the_restore_command(self):
        code, text = self._run("disable", "disable_package", op_error=ValueError("échec simulé"))
        self.assertEqual(code, 1)
        self.assertIn("Échec de l'action", text)
        self.assertIn("--restore-session", text)

    def test_uninstall_always_warns_about_data_loss_and_missing_validation(self):
        code, text = self._run("uninstall", "uninstall_package")
        self.assertEqual(code, 0)
        self.assertIn("jamais été validée sur un téléphone réel", text)
        self.assertIn("données de l'application seront perdues", text)


if __name__ == "__main__":
    unittest.main()
