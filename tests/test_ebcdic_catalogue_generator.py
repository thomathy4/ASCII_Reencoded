import sys
import tempfile
import urllib.error
from unittest.mock import patch
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_ebcdic_catalogues import parse_ucm, partition_sources, download_sources


class EbcdicUcmParserTests(unittest.TestCase):
    def test_roundtrip_reverse_fallback_and_encoder_only_mappings(self):
        source = '''<code_set_name> "ibm-37_P100-1995"
<mb_cur_max> 1
<icu:charsetFamily> "EBCDIC"
<icu:alias> "ibm-37_STD"
CHARMAP
<U0041> \\xC1 |0
<U00A0> \\x41 |3
<UFF21> \\xC1 |1
<UE000> \\x42 |1
<U2126> \\x5B |4
<U0000> \\x00 |2
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.ucm"
            path.write_text(source, encoding="ascii")
            parsed = parse_ucm(path)
        self.assertTrue(parsed["eligible"])
        self.assertEqual(parsed["decode"][0xC1], 0x41)
        self.assertEqual(parsed["decode"][0x41], 0x00A0)
        self.assertEqual(parsed["decode_flags"][0x41], 3)
        self.assertEqual(parsed["encode"][0x41], 0xC1)
        self.assertEqual(parsed["encode"][0x2126], 0x5B)
        self.assertEqual(parsed["fallback"][0xFF21], 0xC1)
        self.assertEqual(parsed["always_fallback"][0xE000], 0x42)
        self.assertNotIn(0, parsed["encode"])
        self.assertEqual(parsed["counts"]["subchar"], 1)

    def test_multibyte_profiles_are_skipped(self):
        source = '''<code_set_name> "ibm-930_P120-1999"
<mb_cur_max> 2
<icu:charsetFamily> "EBCDIC"
CHARMAP
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.ucm"
            path.write_text(source, encoding="ascii")
            parsed = parse_ucm(path)
        self.assertFalse(parsed["eligible"])
        self.assertEqual(parsed["mb_cur_max"], 2)


    def test_missing_source_is_recorded_instead_of_assumed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "available.ucm").write_text("present", encoding="ascii")
            available, missing = partition_sources(root, ["available.ucm", "retired.ucm"])
        self.assertEqual(available, ["available.ucm"])
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["file"], "retired.ucm")
        self.assertIn("not present", missing[0]["status"])


    def test_download_404_is_recorded_and_skipped(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            error = urllib.error.HTTPError("https://example.invalid/missing.ucm", 404, "Not Found", {}, None)
            with patch("generate_ebcdic_catalogues.urllib.request.urlopen", side_effect=error):
                available, missing = download_sources(root, ["missing.ucm"])
        self.assertEqual(available, [])
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["http_status"], 404)



    def test_non_ebcdic_single_byte_profile_can_be_parsed_explicitly(self):
        source = '''<code_set_name> "windows-1252"
<mb_cur_max> 1
<icu:charsetFamily> "ASCII"
CHARMAP
<U0041> \\x41 |0
<U20AC> \\x80 |0
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "windows-1252.ucm"
            path.write_text(source, encoding="ascii")
            parsed = parse_ucm(path, required_family=None)
        self.assertTrue(parsed["eligible"])
        self.assertEqual(parsed["family"], "ASCII")
        self.assertEqual(parsed["decode"][0x80], 0x20AC)

    def test_non_ebcdic_mode_still_rejects_ebcdic_when_filtered_by_caller(self):
        source = '''<code_set_name> "ibm-37_P100-1995"
<mb_cur_max> 1
<icu:charsetFamily> "EBCDIC"
CHARMAP
<U0041> \\xC1 |0
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ebcdic.ucm"
            path.write_text(source, encoding="ascii")
            parsed = parse_ucm(path, required_family="ASCII")
        self.assertFalse(parsed["eligible"])

    def test_ascii_source_file(self):
        source = Path(__file__).resolve().parents[1] / "generate_ebcdic_catalogues.py"
        source.read_bytes().decode("ascii")


if __name__ == "__main__":
    unittest.main()
