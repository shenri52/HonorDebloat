import unittest

from honor_debloat.protection import (
    PROTECTION_RULES,
    ProtectionLevel,
    get_protection,
    is_action_blocked,
)


class ProtectionPolicyTests(unittest.TestCase):
    def test_strict_android_components_are_blocked(self):
        for package in (
            "android",
            "com.android.systemui",
            "com.android.phone",
            "com.android.providers.telephony",
            "com.google.android.permissioncontroller",
            "com.google.android.gms",
            "com.qualcomm.qcrilmsgtunnel",
            "org.codeaurora.ims",
        ):
            with self.subTest(package=package):
                rule = get_protection(package)
                self.assertEqual(rule.level, ProtectionLevel.STRICT)
                self.assertTrue(rule.reason)
                self.assertTrue(is_action_blocked(package))

    def test_honor_components_are_preventively_blocked(self):
        for package in (
            "com.hihonor.android.launcher",
            "com.hihonor.camera",
            "com.hihonor.dsdscardmanager",
            "com.hihonor.ddmp",
            "com.hihonor.keychain",
            "com.hihonor.securityserver",
            "com.hihonor.deviceauth",
            "com.hihonor.trustcircle",
            "com.hihonor.powergenie",
        ):
            with self.subTest(package=package):
                rule = get_protection(package)
                self.assertEqual(rule.level, ProtectionLevel.PREVENTIVE)
                self.assertTrue(is_action_blocked(package))

    def test_unknown_package_fails_closed(self):
        rule = get_protection("com.example.not.reviewed")
        self.assertEqual(rule.level, ProtectionLevel.UNKNOWN)
        self.assertIn("non évalué", rule.reason)
        self.assertTrue(is_action_blocked("com.example.not.reviewed"))

    def test_policy_has_no_duplicate_package_keys(self):
        self.assertEqual(len(PROTECTION_RULES), len(set(PROTECTION_RULES)))

    def test_all_rules_have_a_reason(self):
        for package, rule in PROTECTION_RULES.items():
            with self.subTest(package=package):
                self.assertEqual(package, rule.package)
                self.assertTrue(rule.reason.strip())

    def test_no_package_is_declared_safe(self):
        self.assertTrue(all(is_action_blocked(package) for package in PROTECTION_RULES))


if __name__ == "__main__":
    unittest.main()
