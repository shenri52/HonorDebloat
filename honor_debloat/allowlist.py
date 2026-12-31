"""Liste d'autorisation choisie par l'utilisateur (vide par défaut = tout reste bloqué).

Le projet ne déclare aucun package sûr. Cette liste ne sert qu'à enregistrer, de façon
explicite et réversible, les décisions que l'utilisateur prend après examen. Elle ne
peut JAMAIS débloquer un package protégé (strict ou préventif) : un tel package dans
le fichier provoque une erreur claire au chargement plutôt qu'un contournement silencieux.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .protection import ProtectionLevel, get_protection

DEFAULT_PATH = Path("local_data") / "allowlist.json"
SCHEMA_VERSION = 1
ALLOWED_ACTIONS = frozenset({"disable"})
_PACKAGE_RE = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*$")


class AllowlistError(ValueError):
    """Fichier de liste d'autorisation invalide ou tentative de débloquer un package protégé."""


def load_allowlist(path: Path | str | None = None) -> dict[str, frozenset[str]]:
    """Retourne {package: actions autorisées}. Un fichier absent donne une liste vide."""
    path = Path(path) if path else DEFAULT_PATH
    if not path.is_file():
        return {}

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AllowlistError(f"Lecture impossible de {path} : {exc}") from exc

    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise AllowlistError(
            f"{path} : schema_version {SCHEMA_VERSION} attendu."
        )
    entries = data.get("packages")
    if not isinstance(entries, dict):
        raise AllowlistError(f"{path} : l'objet « packages » est requis.")

    result: dict[str, frozenset[str]] = {}
    for package, entry in entries.items():
        if not isinstance(package, str) or not _PACKAGE_RE.fullmatch(package):
            raise AllowlistError(f"Nom de package invalide : {package!r}")
        actions = entry.get("actions") if isinstance(entry, dict) else None
        if not isinstance(actions, list) or not actions:
            raise AllowlistError(f"{package} : « actions » doit être une liste non vide.")
        unknown = set(actions) - ALLOWED_ACTIONS
        if "uninstall" in unknown:
            raise AllowlistError(
                f"{package} : la désinstallation n'est pas prise en charge par ce programme. "
                'Remplacez "uninstall" par "disable" dans votre liste d\'autorisation.'
            )
        if unknown:
            raise AllowlistError(
                f"{package} : action(s) inconnue(s) {sorted(unknown)} "
                f"(permises : {sorted(ALLOWED_ACTIONS)})."
            )
        level = get_protection(package).level
        if level is not ProtectionLevel.UNKNOWN:
            raise AllowlistError(
                f"{package} est protégé ({level.value}) : il ne peut pas être autorisé."
            )
        result[package] = frozenset(actions)
    return result


def load_notes(path: Path | str | None = None) -> dict[str, str]:
    """Notes libres par package (affichage uniquement ; sans effet sur les autorisations)."""
    path = Path(path) if path else DEFAULT_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return {
            pkg: str(entry.get("note", ""))
            for pkg, entry in data.get("packages", {}).items()
            if isinstance(entry, dict)
        }
    except (OSError, ValueError, AttributeError):
        return {}
