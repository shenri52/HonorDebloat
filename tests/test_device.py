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


if __name__ == "__main__":
    unittest.main()
