"""Small, timeout-bound ADB wrapper. Commands are passed as argument lists."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Sequence


class AdbError(RuntimeError):
    """Raised when ADB is missing, unavailable, or returns an unexpected result."""


def _find_adb(executable: str | None = None) -> str | None:
    """Find ADB in PATH, Android SDK locations, or common Windows install folders.

    An explicitly supplied path is authoritative: if it is invalid, do not silently
    fall back to a different ADB installation.
    """
    if executable:
        located = shutil.which(executable)
        if located:
            return located
        candidate = Path(executable).expanduser()
        return str(candidate) if candidate.is_file() else None

    located = shutil.which("adb")
    if located:
        return located

    env = os.environ
    roots = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = env.get(key)
        if value:
            roots.append(Path(value).expanduser())

    candidates = []
    for root in roots:
        candidates.extend((root / "platform-tools" / "adb.exe",
                           root / "platform-tools" / "adb"))
    local_app_data = env.get("LOCALAPPDATA")
    if local_app_data:
        sdk = Path(local_app_data) / "Android" / "Sdk" / "platform-tools"
        candidates.extend((sdk / "adb.exe", sdk / "adb"))

    # Path.home() can fail in stripped-down environments (including tests or
    # service accounts). It is only an optional search location.
    try:
        home = Path.home()
    except (RuntimeError, OSError):
        home = None
    cwd = Path.cwd()
    folders = [cwd / "platform-tools", Path("C:/platform-tools")]
    if home is not None:
        folders.insert(0, home / "platform-tools")
    for folder in folders:
        candidates.extend((folder / "adb.exe", folder / "adb"))

    seen = set()
    for candidate in candidates:
        key = str(candidate).casefold()
        if key not in seen:
            seen.add(key)
            if candidate.is_file():
                return str(candidate)
    return None


class AdbClient:
    def __init__(self, executable: str | None = None, timeout: int = 20):
        resolved = _find_adb(executable)
        if not resolved:
            raise AdbError(
                "adb.exe introuvable. Installe Android Platform-Tools, ajoute "
                "platform-tools au PATH ou indique --adb."
            )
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
