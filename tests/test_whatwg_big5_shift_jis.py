import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_multibyte_codec import (
    decode_big5, decode_shift_jis, encode_big5, encode_shift_jis
)


class WhatwgBig5CodecTests(unittest.TestCase):
    def setUp(self):
        self.values = [None] * 19782
        self.values[5024] = 0x4E00
        self.values[1133] = 0x00CA
        self.indexes = {"big5": self.values}

    def test_ascii_identity_and_pair_mapping(self):
        self.assertEqual(decode_big5(b"ABC", self.indexes), "ABC")
        self.assertEqual(decode_big5(bytes([0x81, 0x40]), self.indexes), "\u4E00")
        self.assertEqual(encode_big5("\u4E00", self.indexes), bytes([0x81, 0x40]))

    def test_big5_special_two_scalar_decode(self):
        self.assertEqual(decode_big5(bytes([0x88, 0x62]), self.indexes), "\u00CA\u0304")

    def test_invalid_ascii_trail_is_reprocessed(self):
        self.assertEqual(decode_big5(b"\x81B", self.indexes, errors="replace"), "\uFFFDB")

    def test_incomplete_and_invalid_bytes(self):
        self.assertEqual(decode_big5(b"\x81", self.indexes, errors="replace"), "\uFFFD")
        self.assertEqual(decode_big5(b"\x80", self.indexes, errors="replace"), "\uFFFD")

    def test_unrepresentable_character(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_big5("\u2603", self.indexes)


class WhatwgShiftJisCodecTests(unittest.TestCase):
    def setUp(self):
        self.values = [None] * 11280
        self.values[0] = 0x3042
        self.values[1] = None
        self.values[60] = 0xFF0D
        self.indexes = {"jis0208": self.values}

    def test_ascii_and_single_byte_specials(self):
        self.assertEqual(decode_shift_jis(b"A\x80\xA1", self.indexes), "A\u0080\uFF61")
        self.assertEqual(encode_shift_jis("A\u0080\uFF61", self.indexes), b"A\x80\xA1")

    def test_two_byte_pointer_mapping(self):
        self.assertEqual(decode_shift_jis(bytes([0x81, 0x40]), self.indexes), "\u3042")
        self.assertEqual(encode_shift_jis("\u3042", self.indexes), bytes([0x81, 0x40]))

    def test_eudc_private_use_mapping(self):
        self.assertEqual(decode_shift_jis(bytes([0xF0, 0x40]), self.indexes), "\uE000")
        with self.assertRaises(UnicodeEncodeError):
            encode_shift_jis("\uE000", self.indexes)

    def test_yen_overline_and_minus_compatibility(self):
        self.assertEqual(encode_shift_jis("\u00A5\u203E\u2212", self.indexes), bytes([0x5C, 0x7E, 0x81, 0x7C]))

    def test_invalid_ascii_trail_is_reprocessed(self):
        self.assertEqual(decode_shift_jis(b"\x81B", self.indexes, errors="replace"), "\uFFFDB")

    def test_incomplete_and_invalid_bytes(self):
        self.assertEqual(decode_shift_jis(b"\x81", self.indexes, errors="replace"), "\uFFFD")
        self.assertEqual(decode_shift_jis(b"\xFD", self.indexes, errors="replace"), "\uFFFD")

    def test_unrepresentable_character(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_shift_jis("\u2603", self.indexes)


if __name__ == "__main__":
    unittest.main()
