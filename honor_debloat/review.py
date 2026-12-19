"""Lecture et filtrage du catalogue local des applications."""

import csv
from pathlib import Path


REQUIRED_COLUMNS = {
    "display_name",
    "package",
    "description",
    "protection",
    "classement_initial",
    "action_autorisee",
}


class CatalogError(ValueError):
    """Erreur de lecture ou de structure du catalogue."""


def load_catalog(path):
    """Charge le catalogue CSV sans modifier ni autoriser aucune action."""
    path = Path(path)

    if not path.is_file():
        raise CatalogError(f"Catalogue introuvable : {path}")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")

            columns = set(reader.fieldnames or [])
            missing = REQUIRED_COLUMNS - columns
            if missing:
                raise CatalogError(
                    "Colonnes manquantes : " + ", ".join(sorted(missing))
                )

            rows = []
            seen = set()

            for line_number, row in enumerate(reader, start=2):
                package = (row.get("package") or "").strip()
                if not package:
                    raise CatalogError(
                        f"Identifiant de package absent à la ligne {line_number}"
                    )
                if package in seen:
                    raise CatalogError(f"Package en double : {package}")

                seen.add(package)
                rows.append({
                    key: (value or "").strip()
                    for key, value in row.items()
                    if key is not None
                })

    except UnicodeError as exc:
        raise CatalogError("Encodage du catalogue invalide.") from exc
    except csv.Error as exc:
        raise CatalogError(f"CSV invalide : {exc}") from exc

    return rows


def category_of(row):
    """Classe une ligne pour la consultation, jamais pour autoriser une action."""
    initial = row.get("classement_initial", "").strip().upper()
    protection = row.get("protection", "").strip().lower()

    if initial == "CANDIDAT_APPLICATION_OPTIONNELLE":
        return "candidates"

    if initial == "PROTEGE" or protection in {"strict", "preventive"}:
        return "protected"

    return "review"


def filter_catalog(rows, category="all", query=""):
    """Filtre par catégorie et recherche dans le nom, le package ou la description."""
    allowed = {"all", "candidates", "protected", "review"}
    if category not in allowed:
        raise ValueError(f"Catégorie inconnue : {category}")

    term = (query or "").strip().casefold()
    results = []

    for row in rows:
        if category != "all" and category_of(row) != category:
            continue

        searchable = " ".join((
            row.get("display_name", ""),
            row.get("package", ""),
            row.get("description", ""),
            row.get("famille", ""),
        )).casefold()

        if term and term not in searchable:
            continue

        results.append(row)

    return results
