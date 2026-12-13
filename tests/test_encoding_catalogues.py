import json
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_utf_catalogues import byte_sequence, scheme_metadata
from generate_whatwg_catalogues import generate as generate_whatwg


class EncodingCatalogueTests(unittest.TestCase):
    def test_utf8_boundaries(self):
        cases = {
            0x41: bytes.fromhex("41"),
            0x7F: bytes.fromhex("7F"),
            0x80: bytes.fromhex("C2 80"),
            0x7FF: bytes.fromhex("DF BF"),
            0x800: bytes.fromhex("E0 A0 80"),
            0xFFFF: bytes.fromhex("EF BF BF"),
            0x10000: bytes.fromhex("F0 90 80 80"),
            0x10FFFF: bytes.fromhex("F4 8F BF BF"),
        }
        for cp, expected in cases.items():
            with self.subTest(cp=cp):
                self.assertEqual(byte_sequence(cp, "utf-8"), expected)

    def test_utf16_surrogate_pair_and_endian_order(self):
        self.assertEqual(byte_sequence(0x1F600, "utf-16be"), bytes.fromhex("D8 3D DE 00"))
        self.assertEqual(byte_sequence(0x1F600, "utf-16le"), bytes.fromhex("3D D8 00 DE"))

    def test_utf32_fixed_width_and_endian_order(self):
        self.assertEqual(byte_sequence(0x1F600, "utf-32be"), bytes.fromhex("00 01 F6 00"))
        self.assertEqual(byte_sequence(0x1F600, "utf-32le"), bytes.fromhex("00 F6 01 00"))

    def test_surrogates_are_not_utf_scalars(self):
        for encoding in ("utf-8", "utf-16be", "utf-16le", "utf-32be", "utf-32le"):
            with self.subTest(encoding=encoding):
                with self.assertRaises(ValueError):
                    byte_sequence(0xD800, encoding)

    def test_scheme_inventory_distinguishes_forms_and_schemes(self):
        metadata = scheme_metadata()
        self.assertEqual(set(metadata["catalogue_files"]), {"utf-8", "utf-16be", "utf-16le", "utf-32be", "utf-32le"})
        self.assertIn("UTF-16", metadata["encoding_schemes"])
        self.assertIn("UTF-32", metadata["encoding_schemes"])
        self.assertEqual(metadata["encoding_schemes"]["UTF-8"]["bom_prefix"], "EF BB BF (optional signature; not part of UTF-8 encoding form)")
        self.assertEqual(metadata["token_grammar"], r"\\uXXXX (BMP); \\UXXXXXXXX (supplementary)")

    def test_whatwg_index_tables_preserve_null_pointers_and_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ucd = root / "UnicodeData.txt"
            index = root / "indexes.json"
            out = root / "out"
            ucd.write_text(
                "0041;LATIN CAPITAL LETTER A;Lu;0;L;;;;;N;;;;0061;\\n"
                "0042;LATIN CAPITAL LETTER B;Lu;0;L;;;;;N;;;;0062;\\n",
                encoding="ascii",
            )
            # Use the complete expected index inventory, with small deterministic arrays.
            from generate_whatwg_catalogues import INDEX_NAMES
            data = {name: [0x41, None, 0x41] for name in INDEX_NAMES}
            data["gb18030-ranges"] = [[0, 0x80], [1, 0x81]]
            index.write_text(json.dumps(data), encoding="ascii")
            # The generator verifies the pinned UCD checksum; exercise row formatting
            # through the helper with a temporary test-only checksum override.
            import generate_whatwg_catalogues as module
            import generate_catalogue as catalogue
            original = catalogue.UCD_SHA256
            try:
                module.UCD_SHA256 = __import__("hashlib").sha256(ucd.read_bytes()).hexdigest()
                result = generate_whatwg(index, ucd, out)
            finally:
                module.UCD_SHA256 = original
            self.assertEqual(result["whatwg_commit"], "45c90d7e46727d282aaf7794fbae60973831749b")
            self.assertTrue((out / "windows-1252.csv").exists())
            content = (out / "windows-1252.csv").read_text(encoding="utf-8")
            self.assertIn("byte=0x41", content)
            self.assertIn("pointer=1", content)
            self.assertEqual(result["indexes"]["windows-1252"]["rows"], 131)
            self.assertEqual(result["indexes"]["windows-1252"]["unmapped_entries"], 1)


if __name__ == "__main__":
    unittest.main()
