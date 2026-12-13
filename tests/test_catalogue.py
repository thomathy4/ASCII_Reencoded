import csv
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_catalogue import category_definition, generate, token
from generate_ascii_1963 import rows as ascii_1963_rows


class CatalogueTests(unittest.TestCase):
    def test_historical_ascii_1963_has_128_positions(self):
        entries = list(ascii_1963_rows())
        self.assertEqual(len(entries), 128)
        self.assertEqual(entries[0][1], r"\x00")
        self.assertEqual(entries[-1][1], r"\x7F")
        self.assertTrue(all(len(row) == 3 for row in entries))
        self.assertTrue(all(row[1].isascii() and row[2].isascii() for row in entries))

    def test_token_shapes(self):
        self.assertEqual(token(0x41), r"\u0041")
        self.assertEqual(token(0x1F600), r"\U0001F600")
        self.assertTrue(token(0x41).isascii())
        self.assertTrue(token(0x1F600).isascii())

    def test_status_definitions(self):
        self.assertIn("SURROGATE", category_definition(0xD800, "", "Cn")[0])
        self.assertIn("NONCHARACTER", category_definition(0xFDD0, "", "Cn")[0])
        self.assertIn("PRIVATE-USE", category_definition(0xE000, "", "Co")[0])
        self.assertIn("UNASSIGNED", category_definition(0x378, "", "Cn")[0])

    def test_newer_ucd_assignment_does_not_depend_on_host_python(self):
        # U+1C89 was assigned after the Unicode database shipped with Python 3.12.
        glyph, definition = category_definition(0x1C89, "CYRILLIC CAPITAL LETTER TJE", "Lu")
        self.assertEqual(glyph, chr(0x1C89))
        self.assertIn("general category Lu", definition)

    def test_non_graphic_categories_are_labeled(self):
        for cp, name, category in (
            (0x0301, "COMBINING ACUTE ACCENT", "Mn"),
            (0x200D, "ZERO WIDTH JOINER", "Cf"),
            (0x2028, "LINE SEPARATOR", "Zl"),
        ):
            with self.subTest(cp=cp):
                glyph, definition = category_definition(cp, name, category)
                self.assertTrue(glyph.startswith(f"[U+{cp:04X} "))
                self.assertIn(f"general category {category}", definition)

    def test_pinned_unicode_source_checksum_is_enforced(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "UnicodeData.txt"
            output = root / "catalogue.csv"
            source.write_text("0041;LATIN CAPITAL LETTER A;Lu;0;L;;;;;N;;;;0061;\\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                generate(source, output)
            self.assertFalse(output.exists())

    def test_three_column_header_and_full_domain(self):
        control = "0000;<control>;Cc;0;BN;;;;;N;NULL;;;;\n"
        letter = "0041;LATIN CAPITAL LETTER A;Lu;0;L;;;;;N;;;;0061;\n"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, output = root / "UnicodeData.txt", root / "catalogue.csv"
            source.write_text(control + letter, encoding="ascii")
            manifest = generate(source, output, version="test")
            with output.open(encoding="utf-8", newline="") as handle:
                reader = csv.reader(handle)
                self.assertEqual(next(reader), ["Character", "ASCII Re-encoding", "Definition"])
                first = next(reader)
                self.assertEqual(first, ["[CONTROL U+0000]", r"\u0000", "Unicode control character; name: <control> (NULL)."])
            self.assertEqual(manifest["data_rows"], 1_114_112)
            self.assertEqual(manifest["columns"], ["Character", "ASCII Re-encoding", "Definition"])
            self.assertEqual(manifest["token_grammar"], r"\uXXXX (BMP); \UXXXXXXXX (supplementary)")
            self.assertEqual(manifest["source_integrity"], "not pinned")
            self.assertTrue(output.with_suffix(".csv.manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
