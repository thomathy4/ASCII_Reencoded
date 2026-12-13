import csv
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_iana_registry import classify_row, generate, normalize


class IanaRegistryTests(unittest.TestCase):
    def test_normalization_ignores_ascii_punctuation_and_case(self):
        self.assertEqual(normalize("ISO_8859-1:1987"), "iso885911987")

    def test_whatwg_profile_classification(self):
        status, profile = classify_row({
            "Preferred MIME Name": "Shift_JIS",
            "Name": "Shift_JIS",
            "Aliases": "MS_Kanji\ncsShiftJIS"
        })
        self.assertEqual(status, "WHATWG mapping/profile present")
        self.assertEqual(profile, "shift_jis")

    def test_iso_8859_1_is_not_misreported_as_exact_iso_mapping(self):
        status, profile = classify_row({
            "Preferred MIME Name": "ISO-8859-1",
            "Name": "ISO_8859-1:1987",
            "Aliases": "latin1\\nl1"
        })
        self.assertIn("not a separate ISO-8859-1 mapping", status)
        self.assertEqual(profile, "windows-1252")

    def test_ebcdic_ccsid_classification(self):
        status, profile = classify_row({
            "Preferred MIME Name": "IBM037",
            "Name": "IBM037",
            "Aliases": "csIBM037\nCP037"
        })
        self.assertIn("EBCDIC", status)
        self.assertEqual(profile, "CCSID 37")

    def test_zero_padded_euro_ebcdic_ccsid_alias(self):
        status, profile = classify_row({
            "Preferred MIME Name": "",
            "Name": "IBM01140",
            "Aliases": "CP01140\\ncsIBM01140\\nebcdic-us-37+euro"
        })
        self.assertIn("EBCDIC", status)
        self.assertEqual(profile, "CCSID 1140")

    def test_iso_8859_9_alias_maps_to_windows_1254(self):
        status, profile = classify_row({
            "Preferred MIME Name": "ISO-8859-9",
            "Name": "ISO_8859-9:1989",
            "Aliases": "latin5\\nl5"
        })
        self.assertIn("windows-1254", status)
        self.assertEqual(profile, "windows-1254")

    def test_registry_only_is_not_claimed_as_mapped(self):
        status, profile = classify_row({
            "Preferred MIME Name": "X-PRIVATE-EXAMPLE",
            "Name": "X-PRIVATE-EXAMPLE",
            "Aliases": ""
        })
        self.assertEqual(status, "registry entry only; mapping not yet implemented")
        self.assertEqual(profile, "")

    def test_registry_csv_preserves_source_columns_and_adds_coverage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "iana.csv"
            output = root / "out"
            source.write_text(
                "Preferred MIME Name,Name,MIBenum,Source,Reference,Aliases,Note\n"
                "Shift_JIS,Shift_JIS,17,Example,RFC,MS_Kanji,\n"
                "X-PRIVATE,X-PRIVATE,9999,Vendor,Spec,,private\n",
                encoding="ascii",
            )
            manifest = generate(source, output)
            with (output / "iana_charset_registry.csv").open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["Coverage Status"], "WHATWG mapping/profile present")
            self.assertEqual(rows[1]["Coverage Status"], "registry entry only; mapping not yet implemented")
            self.assertEqual(manifest["data_rows"], 2)


if __name__ == "__main__":
    unittest.main()
