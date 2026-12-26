"""HonorDebloat inventory and explicitly confirmed package actions."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from honor_debloat.adb import AdbClient, AdbError
from honor_debloat.allowlist import (
    DEFAULT_PATH as ALLOWLIST_PATH,
    load_allowlist,
    load_notes,
)
from honor_debloat.classification import check_for
from honor_debloat.cleaner import (
    apply_logged,
    group_warnings,
    run_clean_mode,
    run_restore_mode,
    uninstall_allowed_for,
    uninstall_warning,
    unverified_warning,
)
from honor_debloat.actions import (
    disable_package,
    enable_package,
    package_state,
    uninstall_package,
    restore_package,
)
from honor_debloat.device import inspect_device
from honor_debloat.inventory import collect_inventory
from honor_debloat.protection import get_protection, is_action_blocked
from honor_debloat.recovery import run_recovery_script_mode
from honor_debloat.report import write_reports
from honor_debloat.session import Session
from honor_debloat.review import (
    CatalogError,
    category_of,
    filter_catalog,
    load_catalog,
)


PACKAGE_RE = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*$")


def parse_args():
    parser = argparse.ArgumentParser(
        description="HonorDebloat - inventaire ADB et actions explicitement confirmées."
    )
    parser.add_argument("--adb", help="Chemin vers adb.exe.")
    parser.add_argument("--serial", help="Numéro de série ADB si plusieurs appareils.")
    parser.add_argument("--output", type=Path, default=Path("reports"))
    parser.add_argument(
        "--actions",
        action="store_true",
        help="Ouvrir le mode interactif de gestion des applications.",
    )
    parser.add_argument(
        "--review",
        action="store_true",
        help="Consulter le catalogue local sans connecter le téléphone.",
    )
    parser.add_argument(
        "--recovery-script",
        action="store_true",
        help=(
            "Sans téléphone : générer un script PowerShell autonome qui réactive les packages "
            "modifiés (à garder pour les urgences, il ne nécessite que ADB)."
        ),
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help=(
            "Mode nettoyage : sélection multiple parmi les packages que vous avez "
            "autorisés, aperçu, confirmation et journal de session."
        ),
    )
    parser.add_argument(
        "--restore-session",
        type=Path,
        metavar="DOSSIER",
        help="Ramener à leur état d'origine les packages modifiés pendant une session.",
    )
    parser.add_argument(
        "--package",
        action="append",
        help="Avec --restore-session : ne restaurer que ce package (répétable).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Avec --clean ou --restore-session : afficher l'aperçu sans rien modifier.",
    )
    parser.add_argument(
        "--allowlist",
        type=Path,
        default=ALLOWLIST_PATH,
        help=f"Liste d'autorisation de l'utilisateur (défaut : {ALLOWLIST_PATH}).",
    )
    parser.add_argument(
        "--sessions-dir",
        type=Path,
        default=Path("sessions"),
        help="Dossier des sessions et journaux (défaut : sessions).",
    )
    args = parser.parse_args()

    modes = [args.review, args.actions, args.clean, bool(args.restore_session),
             args.recovery_script]
    if sum(modes) > 1:
        parser.error(
            "Choisir un seul mode : --review, --actions, --clean, --restore-session "
            "ou --recovery-script."
        )
    if args.dry_run and not (args.clean or args.restore_session):
        parser.error("--dry-run s'utilise avec --clean ou --restore-session.")
    if args.package and not args.restore_session:
        parser.error("--package s'utilise avec --restore-session.")
    return args


def select_device(adb, requested_serial):
    devices = adb.devices()
    if not devices:
        raise AdbError("Aucun appareil ADB détecté.")

    ready = [d for d in devices if d["state"] == "device"]

    if requested_serial:
        selected = next(
            (d for d in ready if d["serial"] == requested_serial), None
        )
        if selected is None:
            raise AdbError(
                "L'appareil demandé n'est pas connecté avec l'état 'device'."
            )
        return selected

    if len(ready) == 1:
        return ready[0]

    if len(ready) > 1:
        raise AdbError(
            "Plusieurs appareils sont connectés. Utilise --serial pour choisir."
        )

    states = ", ".join(sorted({d["state"] for d in devices}))
    raise AdbError(f"Aucun appareil autorisé. État(s) ADB : {states}")


def choose_package(packages):
    if not packages:
        print("Aucun package dans l'inventaire.")
        return None

    print("\nApplications détectées :")
    for index, item in enumerate(packages, start=1):
        state = item.get("state", "inconnu")
        name = item.get("display_name") or item["package"]
        print(f"  {index:3}. {name} [{state}]")
        print(f"       {item['package']}")

    answer = input("\nNuméro du package (Q pour quitter) : ").strip()
    if answer.lower() == "q":
        return None

    if not answer.isdigit() or not (1 <= int(answer) <= len(packages)):
        print("Sélection invalide.")
        return None

    return packages[int(answer) - 1]["package"]


def choose_action():
    print("\nAction souhaitée :")
    print("  1. Désactiver")
    print("  2. Réactiver")
    print("  3. Désinstaller pour l'utilisateur courant")
    print("  4. Restaurer un package système")
    print("  Q. Quitter")

    answer = input("Choix : ").strip().lower()
    return {
        "1": "disable",
        "2": "enable",
        "3": "uninstall",
        "4": "restore",
    }.get(answer)


def run_action_mode(adb, serial, device, inventory, allowlist=None, sessions_dir=Path("sessions")):
    compatibility = device["compatibility"]

    print("\n===== MODE ACTIONS =====")
    print(f"Compatibilité : {compatibility['status']}")
    print(compatibility["message"])

    if compatibility["status"] != "compatible_exact":
        print(
            "\nActions refusées : le profil exact du téléphone cible "
            "n'est pas confirmé."
        )
        return 2

    action = choose_action()
    if action is None:
        print("Aucune action demandée.")
        return 0

    if action == "restore":
        package = input(
            "\nIdentifiant exact du package à restaurer : "
        ).strip()
        if not PACKAGE_RE.fullmatch(package):
            print("Identifiant de package invalide.")
            return 1
    else:
        package = choose_package(inventory["packages"])
        if package is None:
            print("Aucun package sélectionné.")
            return 0

    rule = get_protection(package)

    print("\n===== VÉRIFICATION DE SÉCURITÉ =====")
    print(f"Package : {package}")
    print(f"Protection : {rule.level.value}")
    print(f"Motif : {rule.reason}")

    if action in ("disable", "uninstall") and is_action_blocked(
        package, action, allowlist
    ):
        print(
            "\nACTION REFUSÉE : ce package est protégé ou n'a pas encore "
            "été évalué. Aucune commande de modification n'a été exécutée."
        )
        return 2
    if action == "uninstall":
        entry = next(
            (e for e in inventory.get("packages", []) if e.get("package") == package), {}
        )
        if not uninstall_allowed_for(entry):
            print(
                "\nACTION REFUSÉE : seule une application préinstallée (système) peut être "
                "désinstallée par ce programme. Une application installée par l'utilisateur "
                "perdrait ses données sans retour possible. Utilisez plutôt la désactivation."
            )
            return 2
    if action in ("enable", "restore"):
        print(
            "\nOpération de récupération : elle n'est pas soumise à la politique "
            "de protection (elle ne fait que ramener le package vers son état d'origine)."
        )

    if action in ("disable", "uninstall"):
        first = uninstall_warning(package) if action == "uninstall" else unverified_warning(package)
        warnings = [w for w in (first,) if w]
        warnings += group_warnings({package}, inventory)
        if warnings:
            print("\nAvertissements (rien n'est bloqué, mais lisez-les) :")
            for warning in warnings:
                print(f"  ATTENTION : {warning}")

    descriptions = {
        "disable": "Désactivation pour l'utilisateur Android courant.",
        "enable": "Réactivation pour l'utilisateur Android courant.",
        "uninstall": (
            "Désinstallation pour l'utilisateur courant. "
            "Le package système peut rester présent sur le téléphone."
        ),
        "restore": (
            "Tentative de restauration d'un package existant pour "
            "l'utilisateur courant."
        ),
    }

    print(f"\nOpération : {descriptions[action]}")
    if action == "disable":
        print(
            "Le cache ne sera nettoyé que si Android annonce "
            "explicitement le support de --cache-only."
        )

    print("\nATTENTION : cette opération va modifier le téléphone.")
    confirmation = input(
        f"Tape exactement CONFIRMER {package} pour continuer : "
    ).strip()

    if confirmation != f"CONFIRMER {package}":
        print("Confirmation incorrecte. Aucune action exécutée.")
        return 0

    user_id = inventory["android_user_id"]

    operations = {
        "disable": disable_package,
        "enable": enable_package,
        "uninstall": uninstall_package,
        "restore": restore_package,
    }

    if action in ("disable", "uninstall"):
        # Même moteur et même journal que --clean : l'opération est enregistrée avant
        # d'être exécutée, donc restaurable avec --restore-session.
        session = Session.create(sessions_dir, device, inventory)
        entry = apply_logged(
            adb, serial, user_id, session, package, action,
            allowlist=allowlist,
            operations={"disable": disable_package, "uninstall": uninstall_package},
            state_fn=package_state,
        )
        if not entry["ok"]:
            if entry["blocked"]:
                print(f"\nAction bloquée : {entry['error']}")
                return 2
            print(f"\nÉchec de l'action : {entry['error']}")
            print(f'Pour annuler : python main.py --restore-session "{session.path}"')
            return 1
        result = {"verified": True, "package": package, "cache_status": entry.get("cache_status")}
        print(f"\nSession enregistrée : {session.path}")
        print(f'Pour annuler : python main.py --restore-session "{session.path}"')
        print(f"\nÀ vérifier après redémarrage : {check_for(package)}")
    else:
        try:
            result = operations[action](adb, serial, user_id, package)
        except PermissionError as exc:
            print(f"\nAction bloquée : {exc}")
            return 2
        except (AdbError, ValueError) as exc:
            print(f"\nÉchec de l'action : {exc}")
            return 1

    print("\nRésultat :")
    print(f"  Action vérifiée : {result['verified']}")
    print(f"  Package : {result['package']}")

    if result.get("cache_status") is not None:
        print(f"  État du cache : {result['cache_status']}")

    print("Opération terminée.")
    return 0




def run_catalog_review(path=Path("local_data/package_review_detaille.csv")):
    """Consultation locale du catalogue, sans aucune commande ADB."""
    try:
        rows = load_catalog(path)
    except CatalogError as exc:
        print(f"Erreur catalogue : {exc}")
        return 1

    print("\n===== CATALOGUE LOCAL HONORDEBLOAT =====")
    print(f"Packages chargés : {len(rows)}")
    print("Mode consultation uniquement : aucune action possible.")

    categories = {
        "1": ("all", "Toutes les applications"),
        "2": ("candidates", "Candidates à examiner"),
        "3": ("protected", "Applications protégées"),
        "4": ("review", "Applications à examiner"),
    }

    while True:
        print("\n===== MENU CATALOGUE =====")
        for key, (_, label) in categories.items():
            print(f"  {key}. {label}")
        print("  5. Rechercher par nom ou package")
        print("  Q. Quitter")

        choice = input("Choix : ").strip().lower()

        if choice == "q":
            print("Retour au menu principal.")
            return 0

        if choice == "5":
            query = input("Nom ou identifiant à rechercher : ").strip()
            if not query:
                print("Recherche vide.")
                continue
            selected = filter_catalog(rows, query=query)
            label = f"Résultats de recherche : {query}"
        elif choice in categories:
            category, label = categories[choice]
            selected = filter_catalog(rows, category=category)
        else:
            print("Choix invalide.")
            continue

        print(f"\n===== {label} =====")
        print(f"Résultats : {len(selected)}")

        if not selected:
            print("Aucun résultat.")
            continue

        page_size = 30
        for start in range(0, len(selected), page_size):
            page = selected[start:start + page_size]
            print(
                f"\n--- Applications {start + 1} "
                f"à {start + len(page)} sur {len(selected)} ---"
            )

            for item in page:
                name = item.get("display_name") or item["package"]
                description = (
                    item.get("description_provisoire")
                    or item.get("description")
                    or "Description indisponible."
                )
                print(f"\n{name}")
                print(f"  Package      : {item['package']}")
                print(f"  Catégorie    : {category_of(item)}")
                print(f"  Famille      : {item.get('famille') or 'à classer'}")
                print(f"  Protection   : {item.get('protection') or 'inconnue'}")
                print(f"  Description  : {description}")
                print(
                    "  Action autorisée : "
                    f"{item.get('action_autorisee') or 'NON'}"
                )
                warning = item.get("avertissement")
                if warning:
                    print(f"  Attention    : {warning}")

            if start + page_size < len(selected):
                answer = input(
                    "\nEntrée pour afficher la suite, Q pour revenir : "
                ).strip().lower()
                if answer == "q":
                    break


def make_console_safe(streams=None) -> None:
    """Évite qu'un caractère Unicode (✔, ✘, é…) fasse planter l'affichage sur une console
    Windows ancienne : un caractère non affichable devient « ? » au lieu d'une exception."""
    for stream in streams or (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def main():
    make_console_safe()
    args = parse_args()

    try:
        if args.review:
            return run_catalog_review()

        if args.recovery_script:  # mode hors ligne : aucun téléphone requis
            return run_recovery_script_mode(args.sessions_dir, args.output)

        adb = AdbClient(args.adb)
        print(f"ADB utilisé : {adb.executable}")
        selected = select_device(adb, args.serial)

        # Le numéro de série reste uniquement dans la session ADB.
        serial = selected["serial"]
        device = inspect_device(adb, serial)
        inventory = collect_inventory(adb, serial, device)

        json_path, csv_path = write_reports(inventory, args.output)

        print("\nAppareil détecté :")
        print(f"  Modèle        : {device.get('model') or 'inconnu'}")
        print(f"  Android       : {device.get('android_version') or 'inconnu'}")
        print(f"  Build         : {device.get('build') or 'inconnu'}")
        print(f"  Compatibilité : {device['compatibility']['status']}")
        print(f"  Packages      : {len(inventory['packages'])}")
        print(f"\nJSON : {json_path}")
        print(f"CSV  : {csv_path}")

        if args.clean:
            allowlist = load_allowlist(args.allowlist)
            return run_clean_mode(
                adb, serial, device, inventory, allowlist, args.sessions_dir,
                notes=load_notes(args.allowlist), dry_run=args.dry_run,
            )

        if args.restore_session:
            return run_restore_mode(
                adb, serial, device, inventory, args.restore_session,
                only=args.package, dry_run=args.dry_run,
            )

        if args.actions:
            allowlist = load_allowlist(args.allowlist)
            return run_action_mode(adb, serial, device, inventory, allowlist, args.sessions_dir)

        print("\nInventaire terminé. Aucune modification du téléphone.")
        return 0

    except (AdbError, OSError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOpération interrompue.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
