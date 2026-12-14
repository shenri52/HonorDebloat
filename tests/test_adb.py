import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from honor_debloat.adb import AdbClient, AdbError, _find_adb


class FindAdbTests(unittest.TestCase):
    def test_finds_adb_in_android_home(self):
        with tempfile.TemporaryDirectory() as temp:
            adb_path = Path(temp) / "platform-tools" / "adb.exe"
            adb_path.parent.mkdir()
            adb_path.write_text("", encoding="utf-8")
            with patch("honor_debloat.adb.shutil.which", return_value=None), \
                 patch.dict(os.environ, {"ANDROID_HOME": temp}, clear=True):
                self.assertEqual(_find_adb(), str(adb_path))

    def test_finds_adb_in_project_platform_tools_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            adb_path = Path(temp) / "platform-tools" / "adb.exe"
            adb_path.parent.mkdir()
            adb_path.write_text("", encoding="utf-8")
            with patch("honor_debloat.adb.shutil.which", return_value=None), \
                 patch.dict(os.environ, {}, clear=True), \
                 patch.object(Path, "home", return_value=Path(temp)), \
                 patch.object(Path, "cwd", return_value=Path(temp)):
                self.assertEqual(_find_adb(), str(adb_path))

    def test_explicit_missing_path_does_not_fall_back_to_path(self):
        with patch("honor_debloat.adb.shutil.which", return_value=None):
            self.assertIsNone(_find_adb("Z:/missing/adb.exe"))

    def test_missing_adb_has_actionable_error(self):
        with patch("honor_debloat.adb._find_adb", return_value=None):
            with self.assertRaisesRegex(AdbError, "platform-tools au PATH"):
                AdbClient()


if __name__ == "__main__":
    unittest.main()
