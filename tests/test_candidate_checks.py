"""Consignes des packages retenus après vérification auprès de sources publiques."""
import unittest

from honor_debloat.classification import CLASSIFICATION, check_for


class CandidateChecksTests(unittest.TestCase):
    def test_google_app_warns_about_lens_assistant_and_discover(self):
        role = CLASSIFICATION["com.google.android.googlequicksearchbox"]["role"]
        check = check_for("com.google.android.googlequicksearchbox")
        for word in ("Lens", "OK Google", "Discover"):
            with self.subTest(word=word):
                self.assertIn(word, role)
                self.assertIn(word, check)
        self.assertIn("Google Lens", check)

    def test_payment_service_role_is_only_medium_confidence(self):
        info = CLASSIFICATION["com.hihonor.hnpanpayservice"]
        self.assertEqual(info["confidence"], "moyenne")
        self.assertIn("non documenté", info["role"])
        self.assertIn("NFC", check_for("com.hihonor.hnpanpayservice"))

    def test_adservices_check_explains_what_happens_if_android_refuses(self):
        self.assertIn("refuse", check_for("com.google.android.adservices.api"))


if __name__ == "__main__":
    unittest.main()
