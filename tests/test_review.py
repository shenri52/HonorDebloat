import tempfile
import unittest
from pathlib import Path

from honor_debloat.review import (
    CatalogError,
    category_of,
    filter_catalog,
    load_catalog,
)


class CatalogTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "catalogue.csv"
        self.path.write_text(
            "display_name;package;description;protection;"
            "classement_initial;action_autorisee;famille\n"
            "Burger King;com.example.burger;Restaurant;unknown;"
            "CANDIDAT_APPLICATION_OPTIONNELLE;NON;Restauration\n"
            "WebView;com.android.webview;Composant web;strict;"
            "PROTEGE;NON;Android\n"
            "Application inconnue;com.example.unknown;Description;unknown;"
            "A_EXAMINER;NON;Divers\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_loads_catalogue(self):
        rows = load_catalog(self.path)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["display_name"], "Burger King")

    def test_categories(self):
        rows = load_catalog(self.path)
        self.assertEqual(
            [category_of(row) for row in rows],
            ["candidates", "protected", "review"],
        )

    def test_filter_candidates(self):
        rows = filter_catalog(load_catalog(self.path), "candidates")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["package"], "com.example.burger")

    def test_filter_protected(self):
        rows = filter_catalog(load_catalog(self.path), "protected")
        self.assertEqual(len(rows), 1)

    def test_filter_review(self):
        rows = filter_catalog(load_catalog(self.path), "review")
        self.assertEqual(len(rows), 1)

    def test_search_by_name(self):
        rows = filter_catalog(load_catalog(self.path), query="burger")
        self.assertEqual(len(rows), 1)

    def test_search_by_package(self):
        rows = filter_catalog(load_catalog(self.path), query="com.example.unknown")
        self.assertEqual(len(rows), 1)

    def test_unknown_category_is_rejected(self):
        with self.assertRaises(ValueError):
            filter_catalog([], "inconnue")

    def test_missing_file_is_rejected(self):
        with self.assertRaises(CatalogError):
            load_catalog(self.path.parent / "absent.csv")


if __name__ == "__main__":
    unittest.main()
