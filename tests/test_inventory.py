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
            return "package:com.android.settings\\npackage:com.example.userapp"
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
