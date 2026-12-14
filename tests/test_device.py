import unittest

from honor_debloat.device import _build_matches


class BuildMatchingTests(unittest.TestCase):
    def test_exact_build_matches(self):
        self.assertTrue(_build_matches("7.1.0.250(C431E65R2P3)", "7.1.0.250(C431E65R2P3)"))

    def test_vendor_prefix_matches_same_exact_build_suffix(self):
        self.assertTrue(_build_matches("ANY-L21CQ 7.1.0.250(C431E65R2P3)", "7.1.0.250(C431E65R2P3)"))

    def test_different_build_does_not_match(self):
        self.assertFalse(_build_matches("ANY-L21CQ 7.1.0.251(C431E65R2P3)", "7.1.0.250(C431E65R2P3)"))

    def test_partial_or_embedded_build_does_not_match(self):
        self.assertFalse(_build_matches("prefix7.1.0.250(C431E65R2P3)", "7.1.0.250(C431E65R2P3)"))
        self.assertFalse(_build_matches("7.1.0.250(C431E65R2P3) extra", "7.1.0.250(C431E65R2P3)"))


class DeviceInspectionTests(unittest.TestCase):
    class FakeAdb:
        def __init__(self, values):
            self.values = values

        def getprop(self, serial, prop):
            return self.values.get(prop, "")

    def test_target_device_properties_are_compatible(self):
        from honor_debloat.device import inspect_device

        values = {
            "ro.product.manufacturer": "HONOR",
            "ro.product.model": "ANY-LX1",
            "ro.product.device": "HNANY-Q1",
            "ro.product.name": "ANY-LX1EEA",
            "ro.product.vendor.model": "Bengal for arm64",
            "ro.build.version.release": "13",
            "ro.build.display.id": "ANY-L21CQ 7.1.0.250(C431E65R2P3)",
        }
        result = inspect_device(self.FakeAdb(values), "test-device")

        self.assertEqual(result["compatibility"]["status"], "compatible_exact")
        self.assertEqual(result["model"], "ANY-LX1")
        self.assertEqual(result["build"], "ANY-L21CQ 7.1.0.250(C431E65R2P3)")

    def test_different_android_version_is_unverified(self):
        from honor_debloat.device import inspect_device

        values = {
            "ro.product.model": "ANY-LX1",
            "ro.build.version.release": "14",
            "ro.build.display.id": "ANY-L21CQ 7.1.0.250(C431E65R2P3)",
        }
        result = inspect_device(self.FakeAdb(values), "test-device")

        self.assertEqual(result["compatibility"]["status"], "unverified")


if __name__ == "__main__":
    unittest.main()
