"""Mode « clean » : sélection multiple, aperçu, confirmation, journal, et restauration.

Aucune décision de sécurité n'est prise ici : chaque action passe par les fonctions de
`actions`, qui appliquent la politique de protection et vérifient le résultat.
"""
from __future__ import annotations

import re

from .actions import (
    disable_package,
    package_state,
    restore_to_state,
    uninstall_package,
)
from .adb import AdbError
from .classification import CLASSIFICATION, GROUPS, VERIFIED_ON_DEVICE, check_for
from .protection import is_action_blocked, is_protected
from .session import Session, SessionError, redact

ACTION_LABELS = {
    "disable": "DÉSACTIVER",
    "uninstall": "DÉSINSTALLER (utilisateur courant)",
}
_LETTER_TO_ACTION = {"d": "disable", "u": "uninstall"}
_SELECTION_RE = re.compile(r"^(\d+)(?:-(\d+))?([du])$", re.IGNORECASE)


class SelectionError(ValueError):
    """Sélection saisie invalide ou action non proposée."""


def uninstall_allowed_for(entry: dict) -> bool:
    """Seule une application préinstallée (système) peut être désinstallée par l'outil.

    Une application installée par l'utilisateur ne peut pas être ramenée par
    `install-existing` : la désinstaller détruirait ses données sans retour.
    Règle partagée par `--clean` et `--actions` pour qu'elles ne divergent pas.
    """
    return entry.get("kind") == "system"


def offered_actions(entry: dict, allowlist) -> list[str]:
    """Actions proposables pour un package de l'inventaire (jamais de décision implicite)."""
    package = entry["package"]
    actions = []
    for action in ("disable", "uninstall"):
        if is_action_blocked(package, action, allowlist):
            continue
        if action == "disable" and entry.get("enabled") is False:
            continue  # déjà désactivé
        if action == "uninstall" and not uninstall_allowed_for(entry):
            continue
        actions.append(action)
    return actions


def uninstall_warning(package: str) -> str:
    """Avertissement systématique avant toute désinstallation."""
    return (
        f"{package} : la désinstallation n'a jamais été validée sur un téléphone réel, et les "
        "données de l'application seront perdues (la restauration réinstalle l'application, "
        "pas ses données)."
    )


def unverified_warning(package: str) -> str | None:
    """Avertissement (jamais bloquant) si le package n'a pas été testé sur appareil réel."""
    if package in VERIFIED_ON_DEVICE:
        return None
    info = CLASSIFICATION.get(package)
    if info is None:
        return f"{package} : absent du classement, jamais validé sur appareil."
    return f"{package} : non validé sur appareil (confiance {info['confidence']})."


def group_warnings(packages, inventory: dict) -> list[str]:
    """Avertit si seule une partie d'un groupe de packages liés va être traitée.

    Les membres déjà désactivés ou absents du téléphone ne comptent pas comme « restants ».
    """
    packages = set(packages)
    present = {e["package"]: e for e in inventory.get("packages", [])}
    warnings = []
    for name, members in GROUPS.items():
        touched = [p for p in members if p in packages]
        if not touched:
            continue
        left = [
            p for p in members
            if p not in packages and p in present and present[p].get("enabled", True)
        ]
        if left:
            warnings.append(
                f"Groupe « {name} » : {', '.join(touched)} sera traité seul ; "
                f"{', '.join(left)} resterait actif. Ces packages fonctionnent ensemble : "
                "à désactiver ensemble, ou pas du tout."
            )
    return warnings


def preview_warnings(plan: list[tuple[dict, str]], inventory: dict) -> list[str]:
    packages = [row["package"] for row, _ in plan]
    lines = []
    for row, action in plan:
        if action == "uninstall":
            lines.append(uninstall_warning(row["package"]))
        elif (warning := unverified_warning(row["package"])):
            lines.append(warning)
    return lines + group_warnings(packages, inventory)


def eligible_rows(inventory: dict, allowlist, notes: dict | None = None) -> list[dict]:
    notes = notes or {}
    rows = []
    for entry in inventory.get("packages", []):
        actions = offered_actions(entry, allowlist)
        if not actions:
            continue
        rows.append({
            "package": entry["package"],
            "name": entry.get("display_name") or entry["package"],
            "kind": entry.get("kind"),
            "enabled": entry.get("enabled", True),
            "description": entry.get("description") or "",
            "note": notes.get(entry["package"], ""),
            "actions": actions,
        })
    return sorted(rows, key=lambda r: r["package"])


def parse_selection(text: str, rows: list[dict]) -> list[tuple[dict, str]]:
    """« 3d 5u 7-9d » -> [(ligne, action)] ; le dernier choix pour un package l'emporte."""
    chosen: dict[int, str] = {}
    for token in text.split():
        match = _SELECTION_RE.match(token)
        if not match:
            raise SelectionError(f"Sélection invalide : « {token} » (exemples : 3d, 5u, 7-9d).")
        start = int(match.group(1))
        end = int(match.group(2) or match.group(1))
        action = _LETTER_TO_ACTION[match.group(3).lower()]
        if start < 1 or end > len(rows) or start > end:
            raise SelectionError(f"Numéro hors de la liste : « {token} ».")
        for number in range(start, end + 1):
            if action not in rows[number - 1]["actions"]:
                raise SelectionError(
                    f"{ACTION_LABELS[action].split(' ')[0].capitalize()} non proposée pour "
                    f"{rows[number - 1]['package']} (n°{number})."
                )
            chosen[number] = action
    return [(rows[number - 1], action) for number, action in sorted(chosen.items())]


def _confirmation_phrase(count: int) -> str:
    return f"CONFIRMER {count} ACTION{'S' if count > 1 else ''}"


def _compatible(device: dict, print_fn) -> bool:
    compatibility = device["compatibility"]
    print_fn(f"Compatibilité : {compatibility['status']}")
    print_fn(compatibility["message"])
    if compatibility["status"] != "compatible_exact":
        print_fn(
            "\nActions refusées : le profil exact du téléphone cible n'est pas confirmé."
        )
        return False
    return True


def apply_logged(
    adb,
    serial: str,
    user_id,
    session: Session,
    package: str,
    action: str,
    *,
    allowlist,
    clear_cache: bool = True,
    operations: dict | None = None,
    state_fn=None,
) -> dict:
    """Exécute UNE désactivation ou désinstallation en la journalisant avant et après.

    Moteur commun à `--clean` et `--actions`. L'intention est écrite dans le journal
    (statut « pending », avec l'état d'origine) AVANT la commande ADB : si le programme est
    interrompu entre la commande et la conclusion, le package reste restaurable.
    Retourne l'entrée finale ; `ok` dit si l'action a réussi, `blocked` si la politique de
    protection l'a refusée.
    """
    operations = operations or {"disable": disable_package, "uninstall": uninstall_package}
    state_fn = state_fn or package_state
    entry = {"package": package, "action": action, "user_id": user_id}
    try:
        entry["before"] = state_fn(adb, serial, user_id, package)
        session.log(**entry, status="pending")
        kwargs = {"allowlist": allowlist}
        if action == "disable":
            kwargs["clear_cache"] = clear_cache
        result = operations[action](adb, serial, user_id, package, **kwargs)
        entry.update(
            ok=True,
            after=state_fn(adb, serial, user_id, package),
            cache_status=result.get("cache_status"),
        )
    except (AdbError, PermissionError, ValueError) as exc:
        entry.update(ok=False, error=redact(exc, serial))
        entry["blocked"] = isinstance(exc, PermissionError)
        try:
            entry["after"] = state_fn(adb, serial, user_id, package)
        except (AdbError, ValueError):
            entry["after"] = None
    entry["status"] = "done" if entry["ok"] else "failed"
    session.log(**entry)
    return entry


def run_clean_mode(
    adb,
    serial: str,
    device: dict,
    inventory: dict,
    allowlist,
    sessions_dir,
    *,
    notes: dict | None = None,
    dry_run: bool = False,
    clear_cache: bool = True,
    input_fn=input,
    print_fn=print,
) -> int:
    print_fn("\n===== MODE NETTOYAGE (sélection multiple) =====")
    if not _compatible(device, print_fn):
        return 2

    rows = eligible_rows(inventory, allowlist, notes)
    if not rows:
        print_fn(
            "\nAucun package n'est autorisé. Rien n'est proposé tant que vous n'avez pas "
            "examiné une application et l'avoir ajoutée à votre liste d'autorisation "
            "(voir docs/allowlist.example.json). Aucune modification effectuée."
        )
        return 0

    print_fn("\nPackages que vous avez autorisés :")
    for number, row in enumerate(rows, start=1):
        state = "" if row["enabled"] else " [désactivé]"
        print_fn(f"  {number:3}. {row['name']}{state}")
        ident = f"{row['package']}  — " if row["name"] != row["package"] else ""
        print_fn(f"       {ident}actions : {', '.join(row['actions'])}")
        if row["description"]:
            print_fn(f"       {row['description']}")
        if row["note"]:
            print_fn(f"       Note : {row['note']}")

    print_fn(
        "\nSaisissez vos choix : 3d = désactiver le n°3, 5u = désinstaller le n°5 "
        "(utilisateur courant), 7-9d = une plage. Entrée vide ou Q = quitter."
    )
    answer = input_fn("Sélection : ").strip()
    if not answer or answer.lower() == "q":
        print_fn("Aucune action demandée.")
        return 0
    try:
        plan = parse_selection(answer, rows)
    except SelectionError as exc:
        print_fn(f"\n{exc}\nAucune action exécutée.")
        return 1

    print_fn("\n===== APERÇU =====")
    for row, action in plan:
        print_fn(f"  {ACTION_LABELS[action]} : {row['package']}")
    warnings = preview_warnings(plan, inventory)
    if warnings:
        print_fn("\nAvertissements (rien n'est bloqué, mais lisez-les) :")
        for warning in warnings:
            print_fn(f"  ATTENTION : {warning}")
    print_fn(
        "\nCette liste sera appliquée dans l'ordre ; elle s'arrête à la première erreur. "
        "L'état d'origine de chaque package est enregistré pour permettre la restauration."
    )
    if dry_run:
        print_fn("\n--dry-run : aucune modification effectuée.")
        return 0

    phrase = _confirmation_phrase(len(plan))
    if input_fn(f"\nTapez exactement {phrase} pour continuer : ").strip() != phrase:
        print_fn("Confirmation incorrecte. Aucune action exécutée.")
        return 0

    user_id = inventory["android_user_id"]
    session = Session.create(sessions_dir, device, inventory)
    failures = 0
    applied: list[str] = []
    failed_index = None
    for index, (row, action) in enumerate(plan):
        package = row["package"]
        entry = apply_logged(
            adb, serial, user_id, session, package, action,
            allowlist=allowlist, clear_cache=clear_cache,
        )
        if entry["ok"]:
            applied.append(package)
            print_fn(f"  ✔ {ACTION_LABELS[action]} : {package}")
        else:
            failures += 1
            failed_index = index
            print_fn(f"  ✘ {ACTION_LABELS[action]} : {package} — {entry['error']}")
        if failures:
            skipped = len(plan) - index - 1
            if skipped:
                print_fn(f"  {skipped} action(s) suivante(s) non exécutée(s).")
            break

    if failed_index is not None:
        failed = plan[failed_index][0]["package"]
        untouched = [r["package"] for r, _ in plan[failed_index + 1:]]
        print_fn(f"\nARRÊT à l'action {failed_index + 1}/{len(plan)} : {failed}")
        print_fn("  Appliquées avant l'erreur : " + (", ".join(applied) or "aucune"))
        if untouched:
            print_fn("  Non exécutées : " + ", ".join(untouched))
        print_fn(
            "  Le package en échec a pu être modifié en partie : "
            "son état réel est enregistré dans le journal."
        )
        print_fn(
            f'  Pour annuler seulement celui-ci : python main.py '
            f'--restore-session "{session.path}" --package {failed}'
        )

    if applied:
        print_fn("\nÀ vérifier après redémarrage (en cas de souci, restaurez ce package) :")
        for package in applied:
            print_fn(f"  - {package} : {check_for(package)}")

    print_fn(f"\nSession enregistrée : {session.path}")
    print_fn(
        "Redémarrez si nécessaire, puis testez appels, SMS, données mobiles, Wi-Fi, "
        "appareil photo, notifications et Play Store."
    )
    print_fn(f'Pour annuler : python main.py --restore-session "{session.path}"')
    return 1 if failures else 0


def _restore_refusal(package: str, target, snapshot: dict) -> str | None:
    """Raison de refuser une restauration lue dans le journal, ou None si elle est acceptable.

    Le journal est un fichier local modifiable : on ne lui fait pas confiance seul.
    Chaque restauration doit correspondre à l'inventaire enregistré au début de la session,
    et un package protégé ne peut jamais être remis à l'état « désactivé ».
    """
    if package not in snapshot:
        return "absent de l'inventaire enregistré au début de la session."
    if not isinstance(target, dict) or snapshot[package] != target.get("enabled"):
        return "état d'origine incohérent avec l'inventaire de la session (journal modifié ?)."
    if target.get("enabled") is False and is_protected(package):
        return "package protégé : il ne peut pas être remis à l'état « désactivé »."
    return None


def run_restore_mode(
    adb,
    serial: str,
    device: dict,
    inventory: dict,
    session_path,
    *,
    only: list[str] | None = None,
    dry_run: bool = False,
    input_fn=input,
    print_fn=print,
) -> int:
    print_fn("\n===== RESTAURATION DEPUIS UNE SESSION =====")
    try:
        session = Session.load(session_path)
        meta = session.meta
        targets = session.original_states()
        snapshot = session.inventory_snapshot()
        interrupted = session.interrupted()
    except SessionError as exc:
        print_fn(f"Erreur session : {exc}")
        return 1

    saved = meta["device"]
    differing = [k for k in ("model", "build") if saved.get(k) != device.get(k)]
    differing += [
        k for k in ("manufacturer", "device", "product", "android_version")
        if saved.get(k) is not None and saved.get(k) != device.get(k)
    ]
    if differing:
        print_fn(
            f"Restauration refusée : la session vient de {saved.get('model')} / "
            f"{saved.get('build')}, l'appareil connecté est {device.get('model')} / "
            f"{device.get('build')}. Champs différents : {', '.join(differing)}."
        )
        return 2
    if meta.get("android_user_id") != inventory["android_user_id"]:
        print_fn("Restauration refusée : l'utilisateur Android courant a changé.")
        return 2

    if only:
        targets = {pkg: state for pkg, state in targets.items() if pkg in only}
    if not targets:
        print_fn("Rien à restaurer.")
        return 0

    if session.damaged_lines:
        print_fn(
            f"ATTENTION : {session.damaged_lines} ligne(s) du journal illisible(s) ou incomplète(s) "
            "ont été ignorées (arrêt brutal du programme ?). Le reste est restauré normalement."
        )
    if interrupted:
        print_fn(
            "ATTENTION : opération interrompue détectée pour : " + ", ".join(interrupted)
            + ". Le programme s'est arrêté pendant la modification ; ces packages sont "
            "restaurés comme les autres."
        )

    refused = {}
    for package, state in list(targets.items()):
        reason = _restore_refusal(package, state, snapshot)
        if reason:
            refused[package] = reason
            del targets[package]
    for package, reason in refused.items():
        print_fn(f"  ✘ REFUSÉ : {package} — {reason}")
        if not dry_run:  # une simulation ne doit rien écrire dans le journal
            session.log(package=package, action="restore_refused", ok=False, error=reason)
    if not targets:
        print_fn("Aucun package ne peut être restauré depuis cette session.")
        return 2

    print_fn("Packages qui seront ramenés à leur état d'origine :")
    for package, state in targets.items():
        label = "activé" if state["enabled"] else "désactivé"
        print_fn(f"  - {package} (installé, {label})")
    if dry_run:
        print_fn("\n--dry-run : aucune modification effectuée.")
        return 0

    phrase = f"CONFIRMER RESTAURER {len(targets)}"
    if input_fn(f"\nTapez exactement {phrase} pour continuer : ").strip() != phrase:
        print_fn("Confirmation incorrecte. Aucune action exécutée.")
        return 0

    user_id = inventory["android_user_id"]
    failures = 0
    for package, target in reversed(list(targets.items())):
        entry = {"package": package, "action": "restore_state", "user_id": user_id,
                 "target": target}
        try:
            result = restore_to_state(adb, serial, user_id, package, target)
            entry.update(ok=True, before=result["before"], after=result["after"])
            print_fn(f"  ✔ restauré : {package}")
        except (AdbError, ValueError, PermissionError) as exc:
            failures += 1
            entry.update(ok=False, error=str(exc))
            print_fn(f"  ✘ {package} — {exc}")
        session.log(**entry)
    return 1 if failures or refused else 0
