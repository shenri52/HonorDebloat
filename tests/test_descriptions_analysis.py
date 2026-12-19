import unittest

from honor_debloat.classification import CLASSIFICATION
from honor_debloat.descriptions import (
    PACKAGE_DESCRIPTIONS, UNKNOWN_DESCRIPTION, describe_package,
)


class AnalysisDescriptionTests(unittest.TestCase):
    def test_classified_package_without_catalogue_entry_uses_analysis(self):
        self.assertNotIn("com.android.egg", PACKAGE_DESCRIPTIONS)
        description, source = describe_package("com.android.egg")
        self.assertEqual(source, "analyse")
        self.assertEqual(description, "Easter egg Android.")

    def test_medium_confidence_is_flagged(self):
        package = next(
            p for p, info in CLASSIFICATION.items()
            if info["confidence"] == "moyenne" and p not in PACKAGE_DESCRIPTIONS
        )
        description, source = describe_package(package)
        self.assertEqual(source, "analyse")
        self.assertTrue(description.endswith("(à confirmer)."))

    def test_device_specific_state_is_not_leaked(self):
        for package in CLASSIFICATION:
            with self.subTest(package=package):
                self.assertNotIn("déjà désactivé", describe_package(package)[0])

    def test_catalogue_takes_precedence(self):
        package = next(p for p in CLASSIFICATION if p in PACKAGE_DESCRIPTIONS)
        self.assertEqual(describe_package(package)[1], "catalogue")

    def test_every_classified_package_is_documented(self):
        for package in CLASSIFICATION:
            with self.subTest(package=package):
                description, source = describe_package(package)
                self.assertNotEqual(description, UNKNOWN_DESCRIPTION)
                self.assertIn(source, {"catalogue", "analyse"})

    def test_truly_unknown_package_stays_unidentified(self):
        self.assertEqual(describe_package("com.vendor.inconnu"), (UNKNOWN_DESCRIPTION, "unknown"))

    def test_added_protected_components_are_documented(self):
        for package in ("com.android.shell", "com.android.ons", "androidhnext"):
            self.assertEqual(describe_package(package)[1], "catalogue")


if __name__ == "__main__":
    unittest.main()
