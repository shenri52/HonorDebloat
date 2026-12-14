import unittest

from honor_debloat.descriptions import describe_package


class PackageDescriptionTests(unittest.TestCase):
    def test_known_package_has_reviewed_description(self):
        description, source = describe_package("com.android.bluetooth")
        self.assertIn("Bluetooth", description)
        self.assertEqual(source, "catalogue")

    def test_additional_honor_packages_have_cautious_descriptions(self):
        packages = (
            "com.hihonor.aipluginengine",
            "com.hihonor.android.hnaps",
            "com.hihonor.android.instantshare",
            "com.hihonor.android.wfdft",
            "com.hihonor.deviceauth",
            "com.hihonor.hiview",
            "com.hihonor.hnasm",
            "com.hihonor.android.FloatTasks",
            "com.hihonor.android.magicx.media.audioengine",
            "com.hihonor.android.upgradeguide",
            "com.hihonor.assetsyncservice",
            "com.hihonor.audioaccessorymanager",
            "com.hihonor.autoinstallapkfrommcc",
            "com.hihonor.awareness",
            "com.hihonor.behaviorauth",
            "com.hihonor.browserhomepage",
            "com.hihonor.contacts.sync",
            "com.hihonor.ddmp",
            "com.hihonor.detectrepair",
            "com.hihonor.devicegroupmanage",
            "com.hihonor.dsdscardmanager",
            "com.hihonor.fido.uafclient",
            "com.hihonor.game.kitserver",
            "com.hihonor.hndockbar",
            "com.hihonor.hnpanpayservice",
            "com.hihonor.hnstartupguide",
            "com.hihonor.iconnect",
            "com.hihonor.id",
            "com.hihonor.imedia.sws",
            "com.hihonor.keychain",
            "com.hihonor.koBackup",
            "com.hihonor.lens",
            "com.hihonor.magazine",
            "com.hihonor.mmitest",
            "com.hihonor.motionservice",
            "com.hihonor.numberidentity",
            "com.hihonor.omacp",
            "com.hihonor.pcassistant",
            "com.hihonor.phoneservice",
            "com.hihonor.photos",
            "com.hihonor.printservice",
            "com.hihonor.remotepassword",
            "com.hihonor.search",
            "com.hihonor.searchservice",
            "com.hihonor.securitypluginbase",
            "com.hihonor.synergy",
            "com.hihonor.trustcircle",
            "com.hihonor.brain",
            "com.hihonor.carrierlocation",
            "com.hihonor.medialibrary",
            "com.hihonor.mediamaterial",
            "com.hihonor.msdp",
            "com.hihonor.cooperatedconfig",
        )
        for package in packages:
            with self.subTest(package=package):
                description, source = describe_package(package)
                self.assertNotIn("À identifier", description)
                self.assertEqual(source, "catalogue")

    def test_unknown_package_is_not_guessed(self):
        description, source = describe_package("com.vendor.unknowncomponent")
        self.assertIn("À identifier", description)
        self.assertEqual(source, "unknown")


if __name__ == "__main__":
    unittest.main()
