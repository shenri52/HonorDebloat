"""HonorDebloat read-only inventory entry point (Windows 10+)."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path
from honor_debloat.adb import AdbClient, AdbError
from honor_debloat.device import inspect_device
from honor_debloat.inventory import collect_inventory
from honor_debloat.report import write_reports

def parse_args():
    parser = argparse.ArgumentParser(description="HonorDebloat - inventaire ADB en lecture seule.")
    parser.add_argument("--adb", help="Chemin vers adb.exe (sinon recherche dans PATH).")
    parser.add_argument("--serial", help="Numéro de série ADB à cibler si plusieurs appareils sont connectés.")
    parser.add_argument("--output", type=Path, default=Path("reports"), help="Dossier de sortie des rapports.")
    return parser.parse_args()

def main():
    args = parse_args()
    try:
        adb = AdbClient(args.adb)
        devices = adb.devices()
        if not devices:
            raise AdbError("Aucun appareil ADB détecté. Vérifie le câble, les pilotes et le débogage USB.")
        ready = [d for d in devices if d["state"] == "device"]
        if args.serial:
            selected = next((d for d in ready if d["serial"] == args.serial), None)
            if selected is None:
                raise AdbError("L'appareil demandé n'est pas connecté avec l'état 'device'.")
        elif len(ready) == 1:
            selected = ready[0]
        elif len(ready) > 1:
            raise AdbError("Plusieurs appareils sont connectés. Relance avec --serial pour choisir explicitement.")
        else:
            states = ", ".join(sorted({d["state"] for d in devices}))
            raise AdbError(f"Aucun appareil autorisé. État(s) ADB détecté(s) : {states}")
        # Serial is used only for the ADB session and is never exported.
        device = inspect_device(adb, selected["serial"])
        inventory = collect_inventory(adb, selected["serial"], device)
        json_path, csv_path = write_reports(inventory, args.output)
        print("\nAppareil détecté :")
        print(f"  Modèle        : {device.get('model') or 'inconnu'}")
        print(f"  Android       : {device.get('android_version') or 'inconnu'}")
        print(f"  Build         : {device.get('build') or 'inconnu'}")
        print(f"  Compatibilité : {device['compatibility']['status']}")
        print(f"  Packages      : {len(inventory['packages'])}")
        print("\nInventaire terminé. Aucune modification du téléphone n'a été effectuée.")
        print(f"JSON : {json_path}")
        print(f"CSV  : {csv_path}")
        return 0
    except (AdbError, OSError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
