import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate_icu_single_byte_catalogues as generator


class IcuSingleByteCatalogueTests(unittest.TestCase):
    def test_multibyte_mapping_in_single_byte_header_is_recorded_as_skipped(self):
        source = '''<code_set_name> "gsm-03.38-2009"
<mb_cur_max> 1
<icu:charsetFamily> "ASCII"
CHARMAP
<U00A4> \\x1B\\x65 |0
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sources, output = root / "src", root / "out"
            sources.mkdir()
            (sources / "gsm-03.38-2009.ucm").write_text(source, encoding="ascii")
            ucd = root / "UnicodeData.txt"
            ucd.write_text("test", encoding="ascii")
            digest = hashlib.sha256(b"test").hexdigest()
            with patch.object(generator, "UCD_SHA256", digest), patch.object(generator, "parse_ucd", return_value={}):
                manifest = generator.generate(sources, ucd, output, ["gsm-03.38-2009.ucm"])
            self.assertEqual(manifest["profiles"], {})
            self.assertEqual(len(manifest["skipped"]), 1)
            self.assertIn("multi-byte mapping entries", manifest["skipped"][0]["reason"])


    def test_raw_github_rate_limit_falls_back_to_pinned_cdn(self):
        raw_url = generator.MAPPINGS_BASE + "windows-1252.ucm"
        calls = []

        def fake_urlopen(request, timeout=90):
            calls.append(request.full_url)
            if len(calls) == 1:
                raise generator.urllib.error.HTTPError(
                    request.full_url, 403, "rate limit exceeded", None, None
                )
            return io.BytesIO(b"pinned UCM bytes")

        with patch.object(generator.urllib.request, "urlopen", side_effect=fake_urlopen):
            self.assertEqual(generator.request_bytes(raw_url), b"pinned UCM bytes")

        self.assertEqual(len(calls), 2)
        self.assertIn("cdn.jsdelivr.net/gh/unicode-org/icu@", calls[1])
        self.assertIn(generator.ICU_COMMIT, calls[1])

    def test_profile_key_is_stable_and_filename_based(self):
        self.assertEqual(generator.profile_key("iso-8859_10-1998.ucm"), "iso_8859_10_1998")

    def test_discovery_requires_pinned_tree_identity_and_collects_ucm_only(self):
        payload = {"sha": generator.ICU_COMMIT, "truncated": False, "tree": [
            {"type": "blob", "path": "icu4c/source/data/mappings/a.ucm"},
            {"type": "blob", "path": "icu4c/source/data/mappings/readme.txt"},
            {"type": "tree", "path": "icu4c/source/data/mappings/subdir"},
        ]}
        with patch.object(generator, "request_bytes", return_value=json.dumps(payload).encode("utf-8")):
            names, digest = generator.discover_sources()
        self.assertEqual(names, ["a.ucm"])
        self.assertEqual(len(digest), 64)

    def test_discovery_rejects_wrong_or_truncated_tree(self):
        with patch.object(generator, "request_bytes", return_value=b'{"sha":"wrong","tree":[]}'):
            with self.assertRaises(ValueError):
                generator.discover_sources()

    def test_generated_profile_has_256_ascii_documented_rows(self):
        source = '''<code_set_name> "windows-1252"
<mb_cur_max> 1
<icu:charsetFamily> "ASCII"
<icu:alias> "cp1252"
CHARMAP
<U0041> \\x41 |0
<U20AC> \\x80 |0
<U2126> \\x8C |1
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sources, output = root / "src", root / "out"
            sources.mkdir()
            (sources / "windows-1252.ucm").write_text(source, encoding="ascii")
            ucd = root / "UnicodeData.txt"
            ucd.write_text("test", encoding="ascii")
            digest = hashlib.sha256(b"test").hexdigest()
            with patch.object(generator, "UCD_SHA256", digest), patch.object(generator, "parse_ucd", return_value={0x41: ("LATIN CAPITAL LETTER A", "Lu"), 0x20AC: ("EURO SIGN", "Sc")}):
                manifest = generator.generate(sources, ucd, output, ["windows-1252.ucm"])
            self.assertEqual(len(manifest["profiles"]), 1)
            profile = next(iter(manifest["profiles"].values()))
            self.assertEqual(profile["mapped_bytes"], 2)
            rows = list(__import__("csv").reader((output / profile["csv_file"]).open(encoding="utf-8")))
            self.assertEqual(len(rows), 257)
            self.assertEqual(rows[0], ["Character", "ASCII Re-encoding", "Definition"])
            self.assertTrue(all(len(row) == 3 and row[1].isascii() and row[2].isascii() for row in rows[1:]))
            saved = json.loads((output / profile["codec_file"]).read_text(encoding="ascii"))
            self.assertEqual(saved["byte_to_unicode"][0x80], 0x20AC)
            self.assertEqual(saved["fallback_unicode_to_byte"]["002126"], 0x8C)

    def test_ebcdic_named_profile_without_family_header_is_not_misclassified(self):
        source = '''<code_set_name> "ebcdic-xml-us"
<mb_cur_max> 1
CHARMAP
<U0041> \\xC1 |0
END CHARMAP
'''
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sources, output = root / "src", root / "out"
            sources.mkdir()
            (sources / "ebcdic-xml-us.ucm").write_text(source, encoding="ascii")
            ucd = root / "UnicodeData.txt"
            ucd.write_text("test", encoding="ascii")
            digest = hashlib.sha256(b"test").hexdigest()
            with patch.object(generator, "UCD_SHA256", digest), patch.object(generator, "parse_ucd", return_value={}):
                manifest = generator.generate(sources, ucd, output, ["ebcdic-xml-us.ucm"])
        self.assertEqual(manifest["profiles"], {})
        self.assertTrue(any(item["file"] == "ebcdic-xml-us.ucm" for item in manifest["skipped"]))

if __name__ == "__main__":
    unittest.main()
