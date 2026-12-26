"""Garde-fou de confidentialité : aucun fichier privé ne doit être suivi par Git.

`local_data/` (catalogue de vos applications), `reports/` (inventaires) et `sessions/`
(journaux) restent sur votre PC. Ce test échoue si l'un d'eux est indexé par erreur
(par exemple après un `git add -f`) ou si les règles `.gitignore` correspondantes
disparaissent.
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE_PREFIXES = ("local_data/", "reports/", "sessions/", "apk/")
ALLOWED = {"reports/.gitkeep"}
PRIVATE_SUFFIXES = (".zip", ".log", ".apk", ".aab", ".jks", ".keystore", ".pem", ".p12", ".pfx")
REQUIRED_IGNORE_RULES = (
    "local_data/", "sessions/", "reports/*", ".env", "*.zip", "*.log",
    "*.apk", "build/", ".gradle/", "*.jks", "*.keystore", "*.pem", "*.p12", "*.pfx", ".env.*",
    "recuperation_urgence_*.ps1",
)


def tracked_files():
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise unittest.SkipTest(f"Dépôt Git indisponible : {exc}")
    return [name for name in result.stdout.decode("utf-8").split("\0") if name]


class RepoHygieneTests(unittest.TestCase):
    def test_no_private_file_is_tracked(self):
        offenders = [
            name for name in tracked_files()
            if name not in ALLOWED and (
                name.startswith(PRIVATE_PREFIXES)
                or name.endswith(PRIVATE_SUFFIXES)
                or Path(name).name == ".env"
                or Path(name).name.startswith("recuperation_urgence_")
                or (Path(name).name.startswith(".env.") and not name.endswith(".example"))
            )
        ]
        self.assertEqual(offenders, [], "Fichiers privés suivis par Git : retirez-les "
                         "avec `git rm --cached`.")

    def test_gitignore_still_protects_private_folders(self):
        rules = {
            line.strip() for line in
            (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        }
        for rule in REQUIRED_IGNORE_RULES:
            with self.subTest(rule=rule):
                self.assertIn(rule, rules)


if __name__ == "__main__":
    unittest.main()
