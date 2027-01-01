"""Les chiffres cités dans le README doivent suivre le classement réel (ils dérivaient déjà)."""
import re
import unittest
from pathlib import Path

from honor_debloat.classification import CLASSIFICATION, KEEP

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


class ReadmeCountsTests(unittest.TestCase):
    def test_number_of_classified_packages(self):
        cited = re.search(r"Le classement des (\d+) packages", README)
        self.assertIsNotNone(cited, "phrase « Le classement des N packages » introuvable")
        self.assertEqual(int(cited.group(1)), len(CLASSIFICATION))

    def test_number_of_protected_packages(self):
        cited = re.search(r"classés « À conserver » \((\d+)\)", README)
        self.assertIsNotNone(cited, "phrase « classés « À conserver » (N) » introuvable")
        actual = sum(1 for info in CLASSIFICATION.values() if info["tier"] == KEEP)
        self.assertEqual(int(cited.group(1)), actual)

    def test_no_link_to_a_missing_document(self):
        for name in re.findall(r"`(docs/[\w\-.]+\.md)`", README):
            with self.subTest(document=name):
                self.assertTrue((Path(__file__).resolve().parent.parent / name).is_file())


if __name__ == "__main__":
    unittest.main()
