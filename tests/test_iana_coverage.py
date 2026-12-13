import csv
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_iana_coverage import classify_row, generate, normalize


class IanaCoverageTests(unittest.TestCase):
    def test_ascii_core(self):
        status, profile = classify_row({"Preferred MIME Name":"US-ASCII","Name":"US-ASCII","Aliases":"ANSI_X3.4-1968"})
        self.assertEqual(status, "ASCII core profile present")
        self.assertIn("historical ASCII", profile)

    def test_iso_8859_1_is_a_whatwg_alias_not_an_exact_table(self):
        status, profile = classify_row({"Preferred MIME Name":"ISO-8859-1","Name":"ISO_8859-1:1987","Aliases":"latin1\nl1"})
        self.assertEqual(status, "WHATWG alias to another implemented profile")
        self.assertEqual(profile, "windows-1252")

    def test_whatwg_label(self):
        status, profile = classify_row({"Preferred MIME Name":"Shift_JIS","Name":"Shift_JIS","Aliases":"MS_Kanji\ncsShiftJIS"})
        self.assertEqual(status, "WHATWG mapping/profile present")
        self.assertEqual(profile, "shift_jis")

    def test_ebcdic_ccsid_and_zero_padded_alias(self):
        profiles = {"0037":{"ccsid":37,"profile":"ibm-37_P100-1995"},"1140":{"ccsid":1140,"profile":"ibm-1140_P100-1997"}}
        status, profile = classify_row({"Preferred MIME Name":"IBM037","Name":"IBM037","Aliases":"cp037\ncsIBM037"}, profiles)
        self.assertEqual(status, "ICU EBCDIC single-byte profile present")
        self.assertEqual(profile, "ibm-37_P100-1995")
        status, profile = classify_row({"Preferred MIME Name":"","Name":"IBM01140","Aliases":"CP01140\ncsIBM01140"}, profiles)
        self.assertEqual(status, "ICU EBCDIC single-byte profile present")
        self.assertEqual(profile, "ibm-1140_P100-1997")

    def test_icu_non_ebcdic_profile_alias_is_recognized(self):
        profiles = {
            "ibm_1006_p100_1995": {
                "profile": "ibm-1006_P100-1995",
                "aliases": ["cp1006"],
            }
        }
        status, profile = classify_row(
            {"Preferred MIME Name": "CP1006", "Name": "CP1006", "Aliases": "csIBM1006"},
            icu_profiles=profiles,
        )
        self.assertEqual(status, "ICU non-EBCDIC single-byte profile present")
        self.assertEqual(profile, "ibm-1006_P100-1995")

    def test_ambiguous_icu_profile_aliases_are_reported_as_multiple(self):
        profiles = {
            "revision_a": {"profile": "ibm-1252_A", "aliases": ["vendor-code-page"]},
            "revision_b": {"profile": "ibm-1252_B", "aliases": ["vendor-code-page"]},
        }
        status, profile = classify_row(
            {"Preferred MIME Name": "vendor-code-page", "Name": "vendor-code-page", "Aliases": ""},
            icu_profiles=profiles,
        )
        self.assertEqual(status, "multiple ICU non-EBCDIC single-byte profiles match")
        self.assertEqual(profile, "ibm-1252_A; ibm-1252_B")

    def test_unimplemented_registry_entry_is_not_misrepresented(self):
        status, profile = classify_row({"Preferred MIME Name":"X-PRIVATE","Name":"X-PRIVATE","Aliases":""})
        self.assertEqual(status, "registry entry only; mapping not yet implemented")
        self.assertEqual(profile, "")

    def test_generate_separate_coverage_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            registry=root/"iana.csv"
            registry.write_text(
                "Preferred MIME Name,Name,MIBenum,Source,Reference,Aliases,Note\n"
                "US-ASCII,US-ASCII,3,ANSI,RFC,ANSI_X3.4-1968,\n"
                "X-PRIVATE,X-PRIVATE,9999,Vendor,Spec,,\n",
                encoding="ascii"
            )
            manifest=generate(registry,root/"out")
            with (root/"out"/"iana-coverage.csv").open(encoding="utf-8",newline="") as handle:
                rows=list(csv.DictReader(handle))
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0]["Coverage Status"],"ASCII core profile present")
            self.assertEqual(rows[1]["Coverage Status"],"registry entry only; mapping not yet implemented")
            self.assertEqual(manifest["record_count"],2)


if __name__ == "__main__":
    unittest.main()
