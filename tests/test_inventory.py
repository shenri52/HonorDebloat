import unittest
from honor_debloat.inventory import parse_package_list

class ParsePackageListTests(unittest.TestCase):
    def test_parses_package_lines(self):
        self.assertEqual(parse_package_list("package:com.android.settings\npackage:com.hihonor.test"),
                         {"com.android.settings", "com.hihonor.test"})
    def test_ignores_noise(self):
        self.assertEqual(parse_package_list("\nList of packages:\n* daemon started\npackage:com.example.app\n"),
                         {"com.example.app"})
    def test_handles_apk_path_format(self):
        self.assertEqual(parse_package_list("package:/system/app/Settings.apk=com.android.settings"),
                         {"com.android.settings"})
    def test_empty_output(self):
        self.assertEqual(parse_package_list(""), set())

if __name__ == "__main__":
    unittest.main()
