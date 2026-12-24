"""Le compagnon Android annonce ne rien envoyer : le manifeste ne doit pas le contredire."""
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

MANIFEST = (Path(__file__).resolve().parent.parent
            / "android-label-bridge" / "app" / "src" / "main" / "AndroidManifest.xml")
ANDROID = "{http://schemas.android.com/apk/res/android}name"


class AndroidManifestTests(unittest.TestCase):
    def test_only_the_documented_permission_is_requested(self):
        names = {e.get(ANDROID) for e in ET.parse(MANIFEST).getroot().iter("uses-permission")}
        # QUERY_ALL_PACKAGES est documentée dans android-label-bridge/README.md ;
        # toute autre permission (INTERNET, contacts, stockage…) doit être discutée avant d'être ajoutée.
        self.assertEqual(names, {"android.permission.QUERY_ALL_PACKAGES"})

    def test_backup_is_disabled(self):
        app = ET.parse(MANIFEST).getroot().find("application")
        self.assertEqual(app.get("{http://schemas.android.com/apk/res/android}allowBackup"), "false")


if __name__ == "__main__":
    unittest.main()
