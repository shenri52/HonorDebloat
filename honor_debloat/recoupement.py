"""Recoupe notre classement avec la base d'un autre outil (UAD-ng), fournie par l'utilisateur.

La base de Universal Android Debloater Next Generation est sous licence GPL-3.0 : elle n'est
PAS copiée dans ce dépôt. Cet outil la lit depuis un fichier local (le fichier
`resources/assets/uad_lists.json` du dépôt de UAD-ng, à télécharger soi-même) et n'imprime
que des comparaisons. Aucun texte de leur base n'est repris.

    python -m honor_debloat.recoupement --uad C:\\chemin\\vers\\uad_lists.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .classification import CLASSIFICATION, KEEP, VERIFIED_ON_DEVICE

TIER_NAMES = {"L": "Faible", "M": "Modéré", "K": "À conserver", "O": "Optionnel"}
UAD_COLUMNS = ("Recommended", "Advanced", "Expert", "Unsafe", "absent")


def compare(uad: dict) -> dict:
    """Compare chaque package classé à son évaluation (« removal ») dans la base UAD-ng."""
    matrix = {tier: Counter() for tier in TIER_NAMES}
    result = {"matrix": matrix, "serious": [], "kept_but_removable": [],
              "dependency_conflicts": [], "absent": []}
    for package, info in sorted(CLASSIFICATION.items()):
        entry = uad.get(package)
        tier = info["tier"]
        matrix[tier][entry["removal"] if entry else "absent"] += 1
        if entry is None:
            result["absent"].append(package)
            continue
        if tier != KEEP and entry["removal"] in ("Expert", "Unsafe"):
            result["serious"].append((package, tier, entry["removal"], package in VERIFIED_ON_DEVICE))
        if tier == KEEP and entry["removal"] == "Recommended":
            result["kept_but_removable"].append(package)
        if tier != KEEP:
            blockers = [d for d in entry.get("neededBy", [])
                        if d in CLASSIFICATION and CLASSIFICATION[d]["tier"] == KEEP]
            if blockers:
                result["dependency_conflicts"].append((package, blockers))
    result["covered"] = len(CLASSIFICATION) - len(result["absent"])
    return result


def format_report(result: dict) -> str:
    lines = [f"Recoupement avec UAD-ng : {result['covered']} package(s) sur {len(CLASSIFICATION)} "
             "retrouvés dans leur base.", "", "Notre niveau (lignes) × évaluation UAD-ng (colonnes) :",
             f"{'':14}" + "".join(f"{c:>13}" for c in UAD_COLUMNS)]
    for tier, name in TIER_NAMES.items():
        lines.append(f"{name:14}" + "".join(f"{result['matrix'][tier][c]:>13}" for c in UAD_COLUMNS))
    lines += ["", "Désaccords : nous ne protégeons pas, UAD-ng classe Expert ou Unsafe :"]
    lines += [f"  {p} (niveau {t}, UAD-ng {r}){'  [validé sur appareil]' if v else ''}"
              for p, t, r, v in result["serious"]] or ["  aucun"]
    lines += ["", "Dépendances : package non protégé nécessaire à un package protégé :"]
    lines += [f"  {p} → {', '.join(b)}" for p, b in result["dependency_conflicts"]] or ["  aucune"]
    lines += ["", "Conservés chez nous, mais UAD-ng les juge retirables (à examiner, rien d'automatique) :"]
    lines += [f"  {p}" for p in result["kept_but_removable"]] or ["  aucun"]
    lines += ["", "Absents de la base UAD-ng : " + (", ".join(result["absent"]) or "aucun")]
    return "\n".join(lines)


def load_uad(path: Path | str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(v, dict) and "removal" in v for v in data.values()):
        raise ValueError("Fichier inattendu : il faut le uad_lists.json de UAD-ng.")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--uad", required=True, help="Chemin du fichier uad_lists.json de UAD-ng.")
    args = parser.parse_args(argv)
    try:
        uad = load_uad(args.uad)
    except (OSError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    print(format_report(compare(uad)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
