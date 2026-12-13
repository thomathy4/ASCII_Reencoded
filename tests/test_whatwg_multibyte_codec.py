import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_multibyte_codec import build_reverse_index, decode_euc_kr, encode_euc_kr


class WhatwgEucKrCodecTests(unittest.TestCase):
    def setUp(self):
        self.values = [None] * 23940
        self.values[0] = 0xAC00
        self.values[1] = 0xAC01
        self.values[2] = 0xAC00
        self.indexes = {"euc-kr": self.values}

    def test_ascii_identity(self):
        self.assertEqual(decode_euc_kr(b"ABC", self.indexes), "ABC")
        self.assertEqual(encode_euc_kr("ABC", self.indexes), b"ABC")

    def test_two_byte_pointer_mapping(self):
        self.assertEqual(decode_euc_kr(bytes([0x81, 0x41]), self.indexes), "\uAC00")
        self.assertEqual(encode_euc_kr("\uAC00", self.indexes), bytes([0x81, 0x41]))

    def test_pointer_to_byte_boundaries(self):
        self.assertEqual(decode_euc_kr(bytes([0x81, 0x42]), self.indexes), "\uAC01")
        self.assertEqual(encode_euc_kr("\uAC01", self.indexes), bytes([0x81, 0x42]))

    def test_duplicate_mapping_uses_first_pointer(self):
        self.assertEqual(build_reverse_index(self.values)[0xAC00], 0)
        self.assertEqual(encode_euc_kr("\uAC00", self.indexes), bytes([0x81, 0x41]))

    def test_invalid_lead_byte(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_euc_kr(b"\x80", self.indexes)
        self.assertEqual(decode_euc_kr(b"\x80", self.indexes, errors="replace"), "\uFFFD")

    def test_incomplete_pair(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_euc_kr(b"\x81", self.indexes)
        self.assertEqual(decode_euc_kr(b"\x81", self.indexes, errors="replace"), "\uFFFD")

    def test_ascii_trail_is_reprocessed_after_invalid_pair(self):
        self.assertEqual(decode_euc_kr(b"\x81E", self.indexes, errors="replace"), "\uFFFDE")

    def test_unmapped_pair(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_euc_kr(b"\x81\x44", self.indexes)
        self.assertEqual(decode_euc_kr(b"\x81\x44", self.indexes, errors="replace"), "\uFFFDD")

    def test_unrepresentable_and_surrogate_rejected(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_euc_kr("\u2603", self.indexes)
        with self.assertRaises(UnicodeEncodeError):
            encode_euc_kr("\uD800", self.indexes)


if __name__ == "__main__":
    unittest.main()
