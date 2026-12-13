import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_multibyte_codec import decode_iso2022_jp, encode_iso2022_jp


class WhatwgIso2022JpCodecTests(unittest.TestCase):
    def setUp(self):
        self.jis0208 = [None] * 11280
        self.jis0208[2] = 0x3002
        self.jis0208[283] = 0x3042
        self.katakana = [None] * 63
        self.katakana[0] = 0x3002
        self.indexes = {"jis0208": self.jis0208, "iso-2022-jp-katakana": self.katakana}

    def test_ascii_identity(self):
        self.assertEqual(decode_iso2022_jp(b"ABC", self.indexes), "ABC")
        self.assertEqual(encode_iso2022_jp("ABC", self.indexes), b"ABC")

    def test_jis0208_decode_and_encode(self):
        raw = bytes.fromhex("1B 24 42 24 22 1B 28 42")
        self.assertEqual(decode_iso2022_jp(raw, self.indexes), "\u3042")
        self.assertEqual(encode_iso2022_jp("\u3042", self.indexes), raw)

    def test_roman_state_yen_and_overline(self):
        raw = bytes.fromhex("1B 28 4A 5C 7E 1B 28 42")
        self.assertEqual(decode_iso2022_jp(raw, self.indexes), "\u00A5\u203E")
        self.assertEqual(encode_iso2022_jp("\u00A5\u203E", self.indexes), raw)

    def test_katakana_state_and_encoder_index_mapping(self):
        self.assertEqual(decode_iso2022_jp(bytes.fromhex("1B 28 49 21"), self.indexes), "\uFF61")
        self.assertEqual(encode_iso2022_jp("\uFF61", self.indexes), bytes.fromhex("1B 24 42 21 23 1B 28 42"))

    def test_invalid_escape_restores_bytes(self):
        self.assertEqual(decode_iso2022_jp(bytes.fromhex("1B 28 58"), self.indexes, errors="replace"), "\uFFFD(X")

    def test_consecutive_state_changes_without_output_error(self):
        raw = bytes.fromhex("1B 28 42 1B 28 4A")
        self.assertEqual(decode_iso2022_jp(raw, self.indexes, errors="replace"), "\uFFFD")

    def test_incomplete_escape_and_pair(self):
        self.assertEqual(decode_iso2022_jp(bytes.fromhex("1B 28"), self.indexes, errors="replace"), "\uFFFD(")
        self.assertEqual(decode_iso2022_jp(bytes.fromhex("1B 24 42 21"), self.indexes, errors="replace"), "\uFFFD")

    def test_invalid_jis_pointer(self):
        self.assertEqual(decode_iso2022_jp(bytes.fromhex("1B 24 42 21 21"), self.indexes, errors="replace"), "\uFFFD")

    def test_unrepresentable_control_and_surrogate_rejected(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_iso2022_jp("\u2603", self.indexes)
        with self.assertRaises(UnicodeEncodeError):
            encode_iso2022_jp("\u001B", self.indexes)
        with self.assertRaises(UnicodeEncodeError):
            encode_iso2022_jp("\uD800", self.indexes)


if __name__ == "__main__":
    unittest.main()
