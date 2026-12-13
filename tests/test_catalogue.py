import csv
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_catalogue import category_definition, generate, token


class CatalogueTests(unittest.TestCase):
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

    def test_three_column_header_and_full_domain(self):
        # Minimal synthetic UnicodeData input; generator still emits the full code-point domain.
        sample = "0041;LATIN CAPITAL LETTER A;Lu;0;L;;;;;N;;;;0061;\n"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, output = root / "UnicodeData.txt", root / "catalogue.csv"
            source.write_text(sample, encoding="ascii")
            manifest = generate(source, output, version="test")
            with output.open(encoding="utf-8", newline="") as handle:
                reader = csv.reader(handle)
                self.assertEqual(next(reader), ["Character", "ASCII Re-encoding", "Definition"])
                first = next(reader)
                self.assertEqual(first, ["[CONTROL U+0000]", r"\u0000", "Unassigned code point in the pinned Unicode Character Database version."])
            self.assertEqual(manifest["data_rows"], 1_114_112)
            self.assertEqual(manifest["columns"], ["Character", "ASCII Re-encoding", "Definition"])
            self.assertTrue(output.with_suffix(".csv.manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
