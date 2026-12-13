import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatwg_single_byte_codec import build_reverse_index, decode_bytes, encode_text


class WhatwgSingleByteCodecTests(unittest.TestCase):
    def setUp(self):
        self.indexes = {"windows-1252": [0x20AC, None, 0x20AC] + [None] * 125}

    def test_ascii_identity_region(self):
        raw = bytes(range(0x80))
        self.assertEqual(decode_bytes(raw, "windows-1252", self.indexes), "".join(map(chr, range(0x80))))
        self.assertEqual(encode_text("A\\n", "windows-1252", self.indexes), b"A\\n")

    def test_upper_region_decode_and_canonical_encode(self):
        self.assertEqual(decode_bytes(bytes([0x80]), "windows-1252", self.indexes), "\\u20AC")
        self.assertEqual(encode_text("\\u20AC", "windows-1252", self.indexes), bytes([0x80]))

    def test_undefined_byte_strict_and_replacement(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_bytes(bytes([0x81]), "windows-1252", self.indexes)
        self.assertEqual(decode_bytes(bytes([0x81]), "windows-1252", self.indexes, errors="replace"), "\\uFFFD")

    def test_duplicate_mapping_uses_first_pointer(self):
        reverse = build_reverse_index([0x20AC, None, 0x20AC])
        self.assertEqual(reverse[0x20AC], 0)
        self.assertEqual(encode_text("\\u20AC", "windows-1252", self.indexes), bytes([0x80]))

    def test_unrepresentable_character_fails_without_loss(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_text("A\\u2603", "windows-1252", self.indexes)

    def test_surrogate_is_rejected(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_text("\\uD800", "windows-1252", self.indexes)

    def test_unsupported_multibyte_profile_is_not_misrepresented(self):
        with self.assertRaises(ValueError):
            decode_bytes(b"\\x81\\x40", "shift_jis", self.indexes)


if __name__ == "__main__":
    unittest.main()
