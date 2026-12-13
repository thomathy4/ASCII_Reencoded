import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_multibyte_codec import (
    decode_gb18030, encode_gbk, encode_gb18030,
    gb18030_range_codepoint, gb18030_range_pointer
)


class WhatwgGbkGb18030CodecTests(unittest.TestCase):
    def setUp(self):
        self.gb_index = [None] * 23940
        self.gb_index[0] = 0x4E00
        self.gb_index[6432] = 0x20AC
        self.ranges = [[0, 0x80], [189000, 0x10000]]
        self.indexes = {"gb18030": self.gb_index, "gb18030-ranges": self.ranges}

    def test_ascii_and_euro_single_byte_mapping(self):
        self.assertEqual(decode_gb18030(b"A\x80", self.indexes), "A\u20AC")
        self.assertEqual(encode_gbk("A\u20AC", self.indexes), b"A\x80")
        self.assertEqual(encode_gb18030("A\u20AC", self.indexes), bytes.fromhex("41 A2 E3"))

    def test_two_byte_pointer_mapping(self):
        self.assertEqual(decode_gb18030(bytes([0x81, 0x40]), self.indexes), "\u4E00")
        self.assertEqual(encode_gbk("\u4E00", self.indexes), bytes([0x81, 0x40]))
        self.assertEqual(encode_gb18030("\u4E00", self.indexes), bytes([0x81, 0x40]))

    def test_four_byte_range_mapping(self):
        raw = bytes.fromhex("90 30 81 30")
        self.assertEqual(decode_gb18030(raw, self.indexes), "\U00010000")
        self.assertEqual(encode_gb18030("\U00010000", self.indexes), raw)
        with self.assertRaises(UnicodeEncodeError):
            encode_gbk("\U00010000", self.indexes)

    def test_range_pointer_special_case_and_gap_limits(self):
        self.assertEqual(gb18030_range_codepoint(189000, self.ranges), 0x10000)
        self.assertEqual(gb18030_range_pointer(0x10000, self.ranges), 189000)
        self.assertEqual(gb18030_range_codepoint(7457, self.ranges), 0xE7C7)
        self.assertIsNone(gb18030_range_codepoint(39420, self.ranges))
        self.assertIsNone(gb18030_range_codepoint(1237576, self.ranges))

    def test_incomplete_sequences_replace_or_raise(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_gb18030(b"\x81\x30\x81", self.indexes)
        self.assertEqual(decode_gb18030(b"\x81\x30\x81", self.indexes, errors="replace"), "\uFFFD")

    def test_four_byte_invalid_digit_restores_following_bytes(self):
        raw = b"\x81\x30\x81\x20"
        self.assertEqual(decode_gb18030(raw, self.indexes, errors="replace"), "\uFFFD0\uFFFD ")

    def test_invalid_two_byte_ascii_trail_is_reprocessed(self):
        self.assertEqual(decode_gb18030(b"\x81B", self.indexes, errors="replace"), "\uFFFDB")

    def test_private_use_exclusion(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_gb18030("\uE5E5", self.indexes)

    def test_unrepresentable_gbk_character(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_gbk("\u2603", self.indexes)


if __name__ == "__main__":
    unittest.main()
