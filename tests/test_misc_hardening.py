"""Petites protections : exports, console Windows, risque affiché, compagnon Android."""
import io
import re
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import main
from honor_debloat.inventory import risk_of
from honor_debloat.report import write_reports

ROOT = Path(__file__).resolve().parent.parent


class FrozenClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 24, 10, 0, 0, tzinfo=tz)


class ReportNamesTests(unittest.TestCase):
    def test_two_exports_in_the_same_second_do_not_overwrite_each_other(self):
        inventory = {"device": {}, "packages": []}
        with tempfile.TemporaryDirectory() as tmp, \\
                patch("honor_debloat.report.datetime", FrozenClock):
            first = write_reports(inventory, Path(tmp))
            second = write_reports(inventory, Path(tmp))
            self.assertNotEqual(first, second)
            self.assertTrue(all(path.is_file() for path in (*first, *second)))
            self.assertEqual(len(list(Path(tmp).iterdir())), 4)


class ConsoleTests(unittest.TestCase):
    def test_unicode_never_crashes_an_old_windows_console(self):
        stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors="strict")
        with self.assertRaises(UnicodeEncodeError):
            print("✔", file=stream)
            stream.flush()
        stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors="strict")
        main.make_console_safe([stream])
        print("✔ désactivé", file=stream)
        stream.flush()
        # Windows writes CRLF; Unix writes LF. The assertion checks the text,
        # not the platform-specific newline convention.
        output = stream.buffer.getvalue().replace(b"\\r\\n", b"\\n")
        self.assertEqual(output, b"? d?sactiv?\\n")


class RiskTests(unittest.TestCase):
    def test_risk_comes_from_the_classification_file(self):
        self.assertEqual(risk_of("com.android.egg"), "low")
        self.assertEqual(risk_of("com.hihonor.android.upgradeguide"), "moderate")
        self.assertEqual(risk_of("com.hihonor.ouc"), "keep")
        self.assertEqual(risk_of("com.exemple.inconnu"), "unassessed")


class AndroidCompanionTests(unittest.TestCase):
    def test_min_sdk_covers_the_apis_used_by_the_code(self):
        gradle = (ROOT / "android-label-bridge/app/build.gradle.kts").read_text(encoding="utf-8")
        java = (ROOT / "android-label-bridge/app/src/main/java/fr/honordebloat/labelbridge"
                / "MainActivity.java").read_text(encoding="utf-8")
        min_sdk = int(re.search(r"minSdk\\s*=\\s*(\\d+)", gradle).group(1))
        if "Comparator.comparing(" in java:  # API 24 minimum
            self.assertGreaterEqual(min_sdk, 24)


if __name__ == "__main__":
    unittest.main()
