import unittest

from honor_debloat.descriptions import describe_package


class PackageDescriptionTests(unittest.TestCase):
    def test_known_package_has_reviewed_description(self):
        description, source = describe_package("com.android.bluetooth")
        self.assertIn("Bluetooth", description)
        self.assertEqual(source, "catalogue")

    def test_unknown_package_is_not_guessed(self):
        description, source = describe_package("com.vendor.unknowncomponent")
        self.assertIn("À identifier", description)
        self.assertEqual(source, "unknown")


if __name__ == "__main__":
    unittest.main()
