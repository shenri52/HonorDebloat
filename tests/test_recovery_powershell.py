"""Exécute réellement le script d'urgence sous PowerShell, contre un faux adb à état.

Ignoré si PowerShell (`pwsh`) n'est pas installé ou hors Linux/macOS (la CI Ubuntu le fournit).
"""
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from honor_debloat.cleaner import apply_logged
from honor_debloat.recovery import run_recovery_script_mode
from honor_debloat.session import Session
from tests.fake_adb import MultiFakeAdb, make_device, make_inventory

FAKE_ADB = r'''#!/usr/bin/env python3
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(here, "state.json")
state = json.load(open(path))
args = sys.argv[1:]
if args[:1] == ["-s"]:
    args = args[2:]
if args == ["devices"]:
    print("List of devices attached")
    for serial in state["devices"]:
        print(serial + "\tdevice")
    sys.exit(0)
if args == ["shell", "pm", "list", "packages", "-d", "--user", "0"] and "list_disabled" in state.get("fail", []):
    print("simulated ADB failure", file=sys.stderr)
    sys.exit(7)
if args[:3] == ["shell", "pm", "list"]:
    only_disabled = "-d" in args
    for name, p in sorted(state["packages"].items()):
        if p["installed"] and (not only_disabled or p["disabled"]):
            print("package:" + name)
    sys.exit(0)
name = args[-1]
if args[:3] == ["shell", "pm", "enable"] and name not in state["stuck"]:
    if name in state["packages"] and state["packages"][name]["installed"]:
        state["packages"][name]["disabled"] = False
elif args[:3] == ["shell", "pm", "install-existing"] and name in state["packages"]:
    state["packages"][name]["installed"] = True
json.dump(state, open(path, "w"))
'''
PWSH = shutil.which("pwsh")
ALLOW = {n: frozenset({"disable"}) for n in ("com.example.a", "com.example.b")}


@unittest.skipUnless(PWSH and os.name == "posix", "PowerShell (pwsh) indisponible")
class RecoveryScriptRunsUnderPowerShell(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.adb = root / "fake_adb.py"
        self.adb.write_text(FAKE_ADB, encoding="utf-8")
        self.adb.chmod(self.adb.stat().st_mode | stat.S_IEXEC)
        fake = MultiFakeAdb({n: {} for n in ALLOW})
        inventory = make_inventory([(n, "system", True) for n in ALLOW])
        session = Session.create(root / "sessions", make_device(), inventory)
        apply_logged(fake, "S", 0, session, "com.example.a", "disable", allowlist=ALLOW)
        # Entrée d'une ancienne version (désinstallation), toujours comprise par le script.
        with open(session.path / "journal.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "action": "uninstall", "package": "com.example.b", "ok": True, "user_id": 0,
                "before": {"installed": True, "enabled": True}}) + "\n")
        self.assertEqual(run_recovery_script_mode(root / "sessions", root / "reports",
                                                  print_fn=lambda *_: None), 0)
        (self.script,) = (root / "reports").glob("*.ps1")

    def state(self, devices=("SER1",), stuck=(), fail=()):
        data = {"devices": list(devices), "stuck": list(stuck), "fail": list(fail), "packages": {
            "com.example.a": {"installed": True, "disabled": True},
            "com.example.b": {"installed": False, "disabled": False}}}
        (self.adb.parent / "state.json").write_text(json.dumps(data), encoding="utf-8")

    def current(self):
        packages = json.loads((self.adb.parent / "state.json").read_text())["packages"]
        return {n: (not p["installed"], p["disabled"]) for n, p in packages.items()}

    def run_script(self, *extra):
        env = dict(os.environ, DOTNET_SYSTEM_GLOBALIZATION_INVARIANT="1")
        return subprocess.run(
            [PWSH, "-NoProfile", "-NonInteractive", "-File", str(self.script),
             "-Adb", str(self.adb), *extra],
            capture_output=True, text=True, timeout=120, env=env)

    def test_simulation_changes_nothing(self):
        self.state()
        result = self.run_script("-Simulation")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.current(), {"com.example.a": (False, True), "com.example.b": (True, False)})

    def test_real_run_reenables_and_reinstalls(self):
        self.state()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.current(), {"com.example.a": (False, False), "com.example.b": (False, False)})

    def test_a_package_that_cannot_be_enabled_gives_exit_code_1(self):
        self.state(stuck=["com.example.a"])
        self.assertEqual(self.run_script().returncode, 1)

    def test_adb_failure_during_verification_is_not_reported_as_success(self):
        self.state(fail=["list_disabled"])
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ECHEC", result.stdout)
        self.assertNotIn("OK", result.stdout)

    def test_no_phone_or_two_phones_gives_exit_code_2(self):
        self.state(devices=())
        self.assertEqual(self.run_script().returncode, 2)
        self.state(devices=("SER1", "SER2"))
        self.assertEqual(self.run_script().returncode, 2)
        self.assertEqual(self.run_script("-Serial", "SER2").returncode, 0)


if __name__ == "__main__":
    unittest.main()
