import csv
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_iana_charset_registry import CSV_HEADER, generate, read_registry


class IanaCharsetRegistryTests(unittest.TestCase):
    def test_reads_registry_records_without_normalizing_aliases(self):
        sample = (
            ",".join(CSV_HEADER) + "\n"
            + '"US-ASCII","US-ASCII","3","ANSI X3.4-1986","RFC 2046","iso-ir-6\nANSI_X3.4-1968\ncsASCII",""\n'
            + '"","IBM037","2028","IBM NLS","RFC 1345","cp037\nCP01149\ncsIBM01149",""\n'
        ).encode("utf-8")
        rows = read_registry(sample)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][0], "US-ASCII")
        self.assertEqual(rows[0][5], "iso-ir-6\nANSI_X3.4-1968\ncsASCII")
        self.assertEqual(rows[1][1], "IBM037")

    def test_rejects_changed_header_and_wrong_width(self):
        with self.assertRaises(ValueError):
            read_registry(b"Wrong,Header\nA,B\n")
        malformed = (",".join(CSV_HEADER) + "\nA,B\n").encode("ascii")
        with self.assertRaises(ValueError):
            read_registry(malformed)

    def test_generates_csv_and_provenance_manifest(self):
        sample = (
            ",".join(CSV_HEADER) + "\n"
            + '"US-ASCII","US-ASCII","3","ANSI X3.4-1986","RFC 2046","iso-ir-6",""\n'
        ).encode("utf-8")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "iana.csv"
            output = root / "out"
            source.write_bytes(sample)
            manifest = generate(source, output)
            self.assertEqual(manifest["record_count"], 1)
            self.assertEqual(manifest["csv_columns"], CSV_HEADER)
            with (output / "iana-character-sets.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.reader(handle))
            self.assertEqual(rows[0], CSV_HEADER)
            self.assertEqual(rows[1][2], "3")
            self.assertTrue((output / "iana-character-sets.manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
