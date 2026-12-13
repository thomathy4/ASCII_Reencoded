import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_big5_shift_jis_codec import (
    decode_big5, encode_big5, decode_shift_jis, encode_shift_jis,
)


class WhatwgBig5CodecTests(unittest.TestCase):
    def setUp(self):
        self.big5 = [None] * 19782
        self.big5[5024] = 0x4E00
        self.big5[1133] = None
        self.big5[1135] = None
        self.big5[1164] = None
        self.big5[1166] = None
        self.big5[6000] = 0x2550
        self.big5[7000] = 0x2550

    def test_ascii_identity(self):
        self.assertEqual(decode_big5(b"ABC", {"big5": self.big5}), "ABC")
        self.assertEqual(encode_big5("ABC", {"big5": self.big5}), b"ABC")

    def test_two_byte_mapping_and_encoder_lower_bound(self):
        self.assertEqual(decode_big5(bytes.fromhex("A1 40"), {"big5": self.big5}), "\u4E00")
        self.assertEqual(encode_big5("\u4E00", {"big5": self.big5}), bytes.fromhex("A1 40"))

    def test_four_special_decode_sequences(self):
        expected = {
            1133: "\u00CA\u0304",
            1135: "\u00CA\u030C",
            1164: "\u00EA\u0304",
            1166: "\u00EA\u030C",
        }
        for pointer, text in expected.items():
            lead = pointer // 157 + 0x81
            trail_index = pointer % 157
            trail = trail_index + (0x40 if trail_index < 0x3F else 0x62)
            with self.subTest(pointer=pointer):
                self.assertEqual(decode_big5(bytes((lead, trail)), {"big5": self.big5}), text)

    def test_required_duplicate_uses_last_pointer(self):
        # The six WHATWG-specified Big5 duplicates use the last pointer.
        encoded = encode_big5("\u2550", {"big5": self.big5})
        pointer = (encoded[0] - 0x81) * 157 + encoded[1] - (0x40 if encoded[1] < 0x7F else 0x62)
        self.assertEqual(pointer, 7000)

    def test_invalid_ascii_trail_is_reprocessed(self):
        self.assertEqual(decode_big5(bytes.fromhex("81 41"), {"big5": self.big5}, errors="replace"), "\uFFFDA")

    def test_invalid_and_incomplete_sequences(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_big5(bytes.fromhex("80"), {"big5": self.big5})
        with self.assertRaises(UnicodeDecodeError):
            decode_big5(bytes.fromhex("81"), {"big5": self.big5})
        self.assertEqual(decode_big5(bytes.fromhex("81"), {"big5": self.big5}, errors="replace"), "\uFFFD")


class WhatwgShiftJisCodecTests(unittest.TestCase):
    def setUp(self):
        self.jis = [None] * 11280
        self.jis[0] = 0x3000
        self.jis[60] = 0xFF0D
        self.jis[100] = 0x3042
        self.indexes = {"jis0208": self.jis}

    def test_ascii_and_0x80_identity(self):
        self.assertEqual(decode_shift_jis(bytes.fromhex("41 80"), self.indexes), "A\u0080")
        self.assertEqual(encode_shift_jis("A\u0080", self.indexes), bytes.fromhex("41 80"))

    def test_halfwidth_katakana(self):
        self.assertEqual(decode_shift_jis(bytes.fromhex("A1 DF"), self.indexes), "\uFF61\uFF9F")
        self.assertEqual(encode_shift_jis("\uFF61\uFF9F", self.indexes), bytes.fromhex("A1 DF"))

    def test_two_byte_index_mapping(self):
        self.assertEqual(decode_shift_jis(bytes.fromhex("81 40"), self.indexes), "\u3000")
        self.assertEqual(encode_shift_jis("\u3000", self.indexes), bytes.fromhex("81 40"))
        self.assertEqual(decode_shift_jis(bytes.fromhex("81 A5"), self.indexes), "\u3042")

    def test_eudc_private_use_mapping(self):
        self.assertEqual(decode_shift_jis(bytes.fromhex("F0 40"), self.indexes), "\uE000")
        self.assertEqual(encode_shift_jis("\uE000", self.indexes), bytes.fromhex("F0 40"))
        self.assertEqual(decode_shift_jis(bytes.fromhex("F9 FC"), self.indexes), "\uE757")

    def test_special_encoder_aliases(self):
        self.assertEqual(encode_shift_jis("\u00A5\u203E\u2212", self.indexes), bytes.fromhex("5C 7E 81 7C"))

    def test_ascii_trail_is_reprocessed(self):
        self.assertEqual(decode_shift_jis(bytes.fromhex("81 41"), self.indexes, errors="replace"), "\uFFFDA")

    def test_invalid_and_incomplete_sequences(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_shift_jis(bytes.fromhex("FD"), self.indexes)
        with self.assertRaises(UnicodeDecodeError):
            decode_shift_jis(bytes.fromhex("81"), self.indexes)
        self.assertEqual(decode_shift_jis(bytes.fromhex("81"), self.indexes, errors="replace"), "\uFFFD")

    def test_surrogates_and_unrepresentable_characters_rejected(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_shift_jis("\uD800", self.indexes)
        with self.assertRaises(UnicodeEncodeError):
            encode_shift_jis("\u2603", self.indexes)


if __name__ == "__main__":
    unittest.main()
