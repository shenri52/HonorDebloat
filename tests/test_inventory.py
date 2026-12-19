import unittest
from honor_debloat.inventory import collect_inventory, parse_package_list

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


class FakeAdb:
    def shell(self, serial, *args):
        command = tuple(args)
        if command == ("am", "get-current-user"):
            return "10"
        if command == ("pm", "list", "packages", "--user", "10"):
            return "package:com.android.settings\npackage:com.example.userapp"
        if command == ("pm", "list", "packages", "-3", "--user", "10"):
            return "package:com.example.userapp"
        if command == ("pm", "list", "packages", "-s", "--user", "10"):
            return "package:com.android.settings"
        if command == ("pm", "list", "packages", "-d", "--user", "10"):
            return ""
        raise AssertionError(f"Unexpected ADB command: {command}")


class CollectInventoryMetadataTests(unittest.TestCase):
    def test_package_id_is_not_misrepresented_as_official_app_label(self):
        inventory = collect_inventory(FakeAdb(), "serial-placeholder", {"model": "test"})
        settings = next(p for p in inventory["packages"]
                        if p["package"] == "com.android.settings")
        self.assertIsNone(settings["app_label"])
        self.assertEqual(settings["app_label_source"], "not_collected")
        self.assertEqual(settings["display_name"], "com.android.settings")
        self.assertEqual(settings["display_name_source"], "package_id_fallback")
        self.assertEqual(settings["entry_type"], "package")

    def test_inventory_keeps_user_and_system_package_kinds(self):
        inventory = collect_inventory(FakeAdb(), "serial-placeholder", {"model": "test"})
        kinds = {p["package"]: p["kind"] for p in inventory["packages"]}
        self.assertEqual(kinds["com.android.settings"], "system")
        self.assertEqual(kinds["com.example.userapp"], "user")


if __name__ == "__main__":
    unittest.main()

class PackageClassificationTests(unittest.TestCase):
    def test_honor_system_package_is_reviewed_as_preinstalled(self):
        from honor_debloat.inventory import classify_package

        result = classify_package("com.hihonor.test", set(), {"com.hihonor.test"})
        self.assertEqual(result["kind"], "system")
        self.assertTrue(result["preinstalled"])
        self.assertEqual(result["origin"], "preinstalled_system")
        self.assertEqual(result["debloat_scope"], "honor_preinstalled_review")

    def test_user_installed_package_is_excluded(self):
        from honor_debloat.inventory import classify_package

        result = classify_package("com.example.app", {"com.example.app"}, set())
        self.assertFalse(result["preinstalled"])
        self.assertEqual(result["origin"], "user_installed")
        self.assertEqual(result["debloat_scope"], "excluded_user_installed")

    def test_android_system_package_is_not_assumed_to_be_honor(self):
        from honor_debloat.inventory import classify_package

        result = classify_package("com.android.settings", set(), {"com.android.settings"})
        self.assertTrue(result["preinstalled"])
        self.assertEqual(result["brand_family"], "unknown")
        self.assertEqual(result["debloat_scope"], "other_preinstalled_review")

    def test_unknown_package_is_not_eligible(self):
        from honor_debloat.inventory import classify_package

        result = classify_package("com.example.unknown", set(), set())
        self.assertIsNone(result["preinstalled"])
        self.assertEqual(result["origin"], "unknown")
        self.assertEqual(result["debloat_scope"], "unknown_review")
