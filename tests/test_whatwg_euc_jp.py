import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_multibyte_codec import decode_euc_jp, encode_euc_jp


class WhatwgEucJpCodecTests(unittest.TestCase):
    def setUp(self):
        self.jis0208 = [None] * 11280
        self.jis0212 = [None] * 8836
        self.jis0208[283] = 0x3042
        self.jis0208[60] = 0xFF0D
        self.jis0212[1410] = 0x4E02
        self.indexes = {"jis0208": self.jis0208, "jis0212": self.jis0212}

    def test_ascii_identity(self):
        self.assertEqual(decode_euc_jp(b"ABC", self.indexes), "ABC")
        self.assertEqual(encode_euc_jp("ABC", self.indexes), b"ABC")

    def test_jis0208_two_byte_mapping(self):
        self.assertEqual(decode_euc_jp(bytes.fromhex("A4 A2"), self.indexes), "\u3042")
        self.assertEqual(encode_euc_jp("\u3042", self.indexes), bytes.fromhex("A4 A2"))

    def test_jis0212_three_byte_mapping(self):
        self.assertEqual(decode_euc_jp(bytes.fromhex("8F B0 A1"), self.indexes), "\u4E02")
        with self.assertRaises(UnicodeEncodeError):
            encode_euc_jp("\u4E02", self.indexes)

    def test_halfwidth_katakana(self):
        self.assertEqual(decode_euc_jp(bytes.fromhex("8E A1"), self.indexes), "\uFF61")
        self.assertEqual(encode_euc_jp("\uFF61", self.indexes), bytes.fromhex("8E A1"))

    def test_yen_overline_and_minus_compatibility(self):
        self.assertEqual(encode_euc_jp("\u00A5\u203E\u2212", self.indexes), bytes.fromhex("5C 7E A1 DD"))

    def test_invalid_ascii_trail_is_reprocessed(self):
        self.assertEqual(decode_euc_jp(b"\xA1A", self.indexes, errors="replace"), "\uFFFDA")

    def test_incomplete_and_invalid_sequences(self):
        self.assertEqual(decode_euc_jp(b"\xA1", self.indexes, errors="replace"), "\uFFFD")
        self.assertEqual(decode_euc_jp(bytes.fromhex("8F A1"), self.indexes, errors="replace"), "\uFFFD")
        self.assertEqual(decode_euc_jp(b"\x80", self.indexes, errors="replace"), "\uFFFD")

    def test_unrepresentable_and_surrogate_rejected(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_euc_jp("\u2603", self.indexes)
        with self.assertRaises(UnicodeEncodeError):
            encode_euc_jp("\uD800", self.indexes)


if __name__ == "__main__":
    unittest.main()
