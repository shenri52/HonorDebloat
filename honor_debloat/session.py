"""Sessions : instantané avant modification et journal de chaque opération (JSON Lines).

Aucun numéro de série ni identifiant personnel n'est enregistré : seulement le modèle,
le build, la version d'Android et l'identifiant d'utilisateur Android.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1
# « uninstall » n'est plus proposé, mais reste lu pour restaurer d'éventuelles sessions anciennes.
MODIFYING_ACTIONS = frozenset({"disable", "uninstall"})
_DEVICE_KEYS = ("manufacturer", "model", "device", "product", "android_version", "build")


class SessionError(ValueError):
    """Session absente, incomplète ou corrompue."""


def redact(text, serial: str | None = None) -> str:
    """Masque le numéro de série et les suites de 15 chiffres (IMEI) avant journalisation.

    Les messages d'erreur d'ADB peuvent citer l'appareil (« device 'XXXX' not found »).
    """
    text = str(text)
    if serial and len(serial) >= 4:
        text = text.replace(serial, "<serial>")
    return re.sub(r"\b\d{15}\b", "<identifiant>", text)


class Session:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.damaged_lines = 0

    # ---- création / chargement -------------------------------------------------
    @classmethod
    def create(cls, base_dir: Path | str, device: dict, inventory: dict) -> "Session":
        base = Path(base_dir)
        base.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = base / stamp
        suffix = 1
        while path.exists():
            suffix += 1
            path = base / f"{stamp}-{suffix}"
        path.mkdir()

        meta = {
            "schema_version": SCHEMA_VERSION,
            "tool": "HonorDebloat",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "android_user_id": int(inventory["android_user_id"]),
            "device": {k: device.get(k) for k in _DEVICE_KEYS},
        }
        snapshot = [
            {
                "package": item["package"],
                "kind": item.get("kind"),
                "enabled": item.get("enabled"),
            }
            for item in inventory.get("packages", [])
        ]
        _write_json(path / "session.json", meta)
        _write_json(path / "before_inventory.json", snapshot)
        return cls(path)

    @classmethod
    def load(cls, path: Path | str) -> "Session":
        session = cls(path)
        meta_path = session.path / "session.json"
        if not meta_path.is_file():
            raise SessionError(f"Session introuvable ou incomplète : {session.path}")
        session.meta  # valide le JSON dès le chargement
        return session

    @property
    def meta(self) -> dict:
        try:
            data = json.loads((self.path / "session.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SessionError(f"session.json illisible : {exc}") from exc
        if data.get("schema_version") != SCHEMA_VERSION:
            raise SessionError("Version de session non prise en charge.")
        return data

    # ---- journal ---------------------------------------------------------------
    def log(self, **entry) -> None:
        entry["ts"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(self.path / "journal.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def entries(self) -> list[dict]:
        """Entrées lisibles du journal. Les lignes illisibles sont ignorées et comptées.

        Une interruption brutale peut laisser une dernière ligne tronquée : elle ne doit pas
        empêcher de restaurer tout le reste. `damaged_lines` permet d'en avertir l'utilisateur.
        """
        self.damaged_lines = 0
        journal = self.path / "journal.jsonl"
        if not journal.is_file():
            return []
        result = []
        for line in journal.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                self.damaged_lines += 1
                continue
            if isinstance(entry, dict):
                result.append(entry)
            else:
                self.damaged_lines += 1
        return result

    def interrupted(self) -> list[str]:
        """Packages dont l'opération a été annoncée (« pending ») mais jamais conclue."""
        open_operations: dict[str, bool] = {}
        for entry in self.entries():
            package = entry.get("package")
            if not isinstance(package, str):
                continue
            if entry.get("status") == "pending":
                open_operations[package] = True
            elif entry.get("status") in ("done", "failed"):
                open_operations.pop(package, None)
        return list(open_operations)

    def inventory_snapshot(self) -> dict[str, object]:
        """{package: enabled} tel qu'enregistré au début de la session.

        Sert à vérifier qu'une restauration lue dans le journal correspond bien à un
        package vu par l'outil, dans l'état où il l'a vu.
        """
        path = self.path / "before_inventory.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SessionError(f"before_inventory.json illisible : {exc}") from exc
        if not isinstance(data, list):
            raise SessionError("before_inventory.json invalide.")
        return {
            item["package"]: item.get("enabled")
            for item in data
            if isinstance(item, dict) and isinstance(item.get("package"), str)
        }

    def original_states(self) -> dict[str, dict]:
        """État d'origine de chaque package modifié = le plus ancien « before » enregistré.

        Les opérations en échec comptent aussi : l'état réel après une erreur est incertain,
        et revenir à l'état d'origine est idempotent.
        """
        states: dict[str, dict] = {}
        for entry in self.entries():
            if entry.get("action") not in MODIFYING_ACTIONS:
                continue
            if not isinstance(entry.get("package"), str):
                self.damaged_lines += 1  # entrée incomplète : ignorée, jamais fatale
                continue
            if isinstance(entry.get("before"), dict):
                states.setdefault(entry["package"], entry["before"])
        return states


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
