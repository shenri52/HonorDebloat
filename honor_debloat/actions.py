"""Explicit, verified Android package actions."""
from __future__ import annotations

import re

from .adb import AdbClient, AdbError
from .protection import is_action_blocked, is_protected

_PACKAGE_RE = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*$")


def _validate_target(user_id: int | str, package: str) -> str:
    user = str(user_id)
    if not user.isdigit():
        raise ValueError("Identifiant utilisateur Android invalide.")
    if not isinstance(package, str) or not _PACKAGE_RE.fullmatch(package):
        raise ValueError("Nom de package Android invalide.")
    return user


def _authorize(package: str, action: str, allowlist=None) -> None:
    """Gate for actions that REMOVE or DISABLE something.

    Recovery operations that bring a package back (enable, restore) are deliberately
    not gated: blocking them would trap the user with a package they can no longer
    re-enable. Putting a package back to « disabled » is a disable like any other:
    restore_to_state refuses it for protected packages (see there).
    """
    if is_action_blocked(package, action, allowlist):
        raise PermissionError(
            f"Action bloquée pour {package} : package protégé ou non évalué."
        )


def _package_set(
    adb: AdbClient,
    serial: str,
    user: str,
    *,
    disabled: bool = False,
    system: bool = False,
) -> set[str]:
    args = ["pm", "list", "packages"]
    if disabled:
        args.append("-d")
    if system:
        args.append("-s")
    args.extend(["--user", user])
    output = adb.shell(serial, *args)
    packages = {
        line.strip()[len("package:"):]
        for line in output.splitlines()
        if line.strip().startswith("package:")
    }
    if not packages and not disabled:
        # Un téléphone a toujours des packages : une liste vide est une réponse ADB
        # invalide, pas la preuve qu'un package est absent. On refuse de conclure.
        raise AdbError(
            "Réponse vide ou invalide de « pm list packages » : "
            "opération annulée par prudence, rien n'a été modifié."
        )
    return packages


def _require_installed(adb: AdbClient, serial: str, user: str, package: str) -> None:
    if package not in _package_set(adb, serial, user):
        raise AdbError(f"{package} n'est pas installé pour l'utilisateur {user}.")


def supports_cache_only(adb: AdbClient, serial: str) -> bool:
    """Only use cache clearing when this device explicitly advertises support."""
    help_text = adb.shell(serial, "pm", "help")
    return any(
        line.strip().startswith("clear ") and "--cache-only" in line
        for line in help_text.splitlines()
    )


def disable_package(
    adb: AdbClient,
    serial: str,
    user_id: int | str,
    package: str,
    *,
    clear_cache: bool = True,
    allowlist=None,
) -> dict:
    """Disable one installed package and verify its disabled state."""
    user = _validate_target(user_id, package)
    _authorize(package, "disable", allowlist)
    _require_installed(adb, serial, user, package)

    disable_output = adb.shell(
        serial, "pm", "disable-user", "--user", user, package
    )
    disabled_list = _package_set(adb, serial, user, disabled=True)
    if package not in disabled_list:
        raise AdbError(
            f"La désactivation de {package} n'a pas été confirmée."
        )

    result = {
        "action": "disable",
        "package": package,
        "user_id": int(user),
        "success": True,
        "verified": True,
        "command_output": disable_output,
        "verification_output": sorted(disabled_list),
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
    result["cache_status"] = (
        "cleared" if output.strip().lower() == "success" else "failed"
    )
    return result


def enable_package(
    adb: AdbClient,
    serial: str,
    user_id: int | str,
    package: str,
) -> dict:
    """Re-enable a package and verify it is no longer in the disabled list.

    Recovery operation: not gated by the protection policy.
    """
    user = _validate_target(user_id, package)
    _require_installed(adb, serial, user, package)

    output = adb.shell(serial, "pm", "enable", "--user", user, package)
    disabled = _package_set(adb, serial, user, disabled=True)
    if package in disabled:
        raise AdbError(f"La réactivation de {package} n'a pas été confirmée.")

    return {
        "action": "enable",
        "package": package,
        "user_id": int(user),
        "success": True,
        "verified": True,
        "command_output": output,
    }


def uninstall_package(
    adb: AdbClient,
    serial: str,
    user_id: int | str,
    package: str,
    *,
    allowlist=None,
) -> dict:
    """Uninstall for the selected Android user only; never use global uninstall."""
    user = _validate_target(user_id, package)
    _authorize(package, "uninstall", allowlist)
    _require_installed(adb, serial, user, package)
    # Règle centrale (et non seulement dans les menus) : seule une application
    # préinstallée peut être désinstallée, car `install-existing` ne sait pas ramener
    # une application installée par l'utilisateur, dont les données seraient perdues.
    if package not in _package_set(adb, serial, user, system=True):
        raise ValueError(
            f"{package} n'est pas une application préinstallée : "
            "désinstallation refusée (ses données seraient perdues sans retour possible)."
        )

    output = adb.shell(serial, "pm", "uninstall", "--user", user, package)
    remaining = _package_set(adb, serial, user)
    if package in remaining:
        raise AdbError(f"La désinstallation de {package} n'a pas été confirmée.")

    return {
        "action": "uninstall",
        "package": package,
        "user_id": int(user),
        "success": True,
        "verified": True,
        "command_output": output,
    }


def restore_package(
    adb: AdbClient,
    serial: str,
    user_id: int | str,
    package: str,
) -> dict:
    """Restore an existing system package for one user when Android permits it.

    Recovery operation: not gated by the protection policy.
    """
    user = _validate_target(user_id, package)

    output = adb.shell(
        serial, "cmd", "package", "install-existing", "--user", user, package
    )
    installed = _package_set(adb, serial, user)
    if package not in installed:
        raise AdbError(
            f"La restauration de {package} n'a pas été confirmée. "
            "Une application téléchargée peut nécessiter son APK ou le Play Store."
        )

    return {
        "action": "restore",
        "package": package,
        "user_id": int(user),
        "success": True,
        "verified": True,
        "command_output": output,
    }


def package_state(
    adb: AdbClient, serial: str, user_id: int | str, package: str
) -> dict:
    """Current state of one package for one user: installed and enabled flags."""
    user = _validate_target(user_id, package)
    installed = package in _package_set(adb, serial, user)
    disabled = installed and package in _package_set(
        adb, serial, user, disabled=True
    )
    return {"installed": installed, "enabled": installed and not disabled}


def restore_to_state(
    adb: AdbClient,
    serial: str,
    user_id: int | str,
    package: str,
    target: dict,
) -> dict:
    """Bring a package back to a state recorded before a modification.

    Reinstalls for the user if needed, then re-enables or re-disables to match the
    recorded state, and verifies it. Bringing a package back is never gated, but the
    record comes from a local file that can be edited: returning a package to
    « disabled » is refused for protected packages, so a forged session cannot be
    used to disable one.
    """
    user = _validate_target(user_id, package)
    if (
        not isinstance(target, dict)
        or not isinstance(target.get("installed"), bool)
        or not isinstance(target.get("enabled"), bool)
    ):
        raise ValueError("État cible invalide (installed/enabled attendus).")
    if not target["installed"]:
        raise ValueError(
            f"{package} était absent à l'origine : rien à restaurer."
        )
    if not target["enabled"] and is_protected(package):
        raise PermissionError(
            f"Restauration refusée pour {package} : package protégé, il ne peut pas "
            "être remis à l'état « désactivé »."
        )

    before = package_state(adb, serial, user, package)
    outputs: list[str] = []
    current = before

    if not current["installed"]:
        outputs.append(adb.shell(
            serial, "cmd", "package", "install-existing", "--user", user, package
        ))
        current = package_state(adb, serial, user, package)
        if not current["installed"]:
            raise AdbError(
                f"La restauration de {package} n'a pas été confirmée. "
                "Une application téléchargée peut nécessiter son APK ou le Play Store."
            )

    if target["enabled"] and not current["enabled"]:
        outputs.append(adb.shell(serial, "pm", "enable", "--user", user, package))
    elif not target["enabled"] and current["enabled"]:
        outputs.append(
            adb.shell(serial, "pm", "disable-user", "--user", user, package)
        )

    after = package_state(adb, serial, user, package)
    if after != {"installed": True, "enabled": target["enabled"]}:
        raise AdbError(
            f"Le retour de {package} à l'état d'origine n'a pas été confirmé."
        )

    return {
        "action": "restore_state",
        "package": package,
        "user_id": int(user),
        "success": True,
        "verified": True,
        "before": before,
        "after": after,
        "command_output": " | ".join(o for o in outputs if o),
    }
