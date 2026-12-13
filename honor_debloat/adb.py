"""Small, timeout-bound ADB wrapper. Commands are passed as argument lists."""
from __future__ import annotations
import shutil
import subprocess
from typing import Sequence

class AdbError(RuntimeError):
    """Raised when ADB is missing, unavailable, or returns an unexpected result."""

class AdbClient:
    def __init__(self, executable: str | None = None, timeout: int = 20):
        resolved = executable or shutil.which("adb")
        if not resolved:
            raise AdbError("adb.exe introuvable. Installe Android Platform-Tools ou indique --adb.")
        self.executable = resolved
        self.timeout = timeout

    def _run(self, args: Sequence[str], serial: str | None = None) -> str:
        command = [self.executable]
        if serial:
            command.extend(["-s", serial])
        command.extend(args)
        try:
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=self.timeout, check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired as exc:
            raise AdbError(f"ADB n'a pas répondu dans le délai ({self.timeout} s).") from exc
        except OSError as exc:
            raise AdbError(f"Impossible de lancer ADB : {exc}") from exc
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise AdbError(f"Échec ADB ({result.returncode}) : {detail or 'erreur non précisée'}")
        return result.stdout.strip()

    def devices(self):
        output = self._run(["devices", "-l"])
        devices = []
        for line in output.splitlines()[1:]:
            line = line.strip()
            if not line or line.startswith("*"):
                continue
            fields = line.split()
            if len(fields) >= 2:
                devices.append({"serial": fields[0], "state": fields[1]})
        return devices

    def shell(self, serial: str, *args: str) -> str:
        return self._run(["shell", *args], serial=serial)

    def getprop(self, serial: str, prop: str) -> str:
        return self.shell(serial, "getprop", prop)
