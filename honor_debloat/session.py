"""Sessions : instantané avant modification et journal de chaque opération (JSON Lines).

Aucun numéro de série ni identifiant personnel n'est enregistré : seulement le modèle,
le build, la version d'Android et l'identifiant d'utilisateur Android.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1
MODIFYING_ACTIONS = frozenset({"disable", "uninstall"})
_DEVICE_KEYS = ("manufacturer", "model", "device", "product", "android_version", "build")


class SessionError(ValueError):
    """Session absente, incomplète ou corrompue."""


class Session:
    def __init__(self, path: Path | str):
        self.path = Path(path)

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
        journal = self.path / "journal.jsonl"
        if not journal.is_file():
            return []
        result = []
        for number, line in enumerate(journal.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                result.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SessionError(f"journal.jsonl ligne {number} corrompue.") from exc
        return result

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
            if entry.get("action") in MODIFYING_ACTIONS and isinstance(entry.get("before"), dict):
                states.setdefault(entry["package"], entry["before"])
        return states


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
