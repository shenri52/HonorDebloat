"""Explicit package actions. Cache clearing is strictly cache-only and capability-gated."""
from __future__ import annotations

import re

from .adb import AdbClient, AdbError

_PACKAGE_RE = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*$")


def _validate_target(user_id: int | str, package: str) -> str:
    user = str(user_id)
    if not user.isdigit():
        raise ValueError("Identifiant utilisateur Android invalide.")
    if not _PACKAGE_RE.fullmatch(package):
        raise ValueError("Nom de package Android invalide.")
    return user


def supports_cache_only(adb: AdbClient, serial: str) -> bool:
    """Return true only when this device's own pm help advertises --cache-only."""
    help_text = adb.shell(serial, "pm", "help")
    return any(
        line.strip().startswith("clear ")
        and "--cache-only" in line
        for line in help_text.splitlines()
    )


def disable_package(
    adb: AdbClient,
    serial: str,
    user_id: int | str,
    package: str,
    *,
    clear_cache: bool = True,
) -> dict:
    """Disable one package, then optionally clear only its cache when supported.

    This function never uses `pm clear` without `--cache-only`; it never wipes
    application data, accounts, preferences, or files.
    """
    user = _validate_target(user_id, package)
    disable_output = adb.shell(
        serial, "pm", "disable-user", "--user", user, package
    )
    disabled_list = adb.shell(
        serial, "pm", "list", "packages", "-d", "--user", user
    )
    disabled_packages = {
        line.strip()[len("package:"):]
        for line in disabled_list.splitlines()
        if line.strip().startswith("package:")
    }
    if package not in disabled_packages:
        raise AdbError(
            f"La désactivation de {package} n'a pas été confirmée ; "
            "le nettoyage du cache n'a pas été exécuté."
        )

    result = {
        "package": package,
        "user_id": int(user),
        "disabled": True,
        "disabled_verified": True,
        "disable_output": disable_output,
        "disabled_list_output": disabled_list,
        "cache_status": "not_requested",
        "cache_output": None,
    }
    if not clear_cache:
        return result

    try:
        supported = supports_cache_only(adb, serial)
    except AdbError as exc:
        result["cache_status"] = "skipped_capability_check_failed"
        result["cache_output"] = str(exc)
        return result

    if not supported:
        result["cache_status"] = "skipped_unsupported"
        result["cache_output"] = (
            "Le pm help de cet appareil n'annonce pas --cache-only ; "
            "aucune commande de nettoyage n'a été exécutée."
        )
        return result

    try:
        output = adb.shell(
            serial, "pm", "clear", "--user", user, "--cache-only", package
        )
    except AdbError as exc:
        result["cache_status"] = "failed"
        result["cache_output"] = str(exc)
        return result

    result["cache_output"] = output
    result["cache_status"] = "cleared" if output.strip().lower() == "success" else "failed"
    return result
