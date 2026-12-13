import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ebcdic_single_byte_codec import decode_bytes, encode_text


class EbcdicSingleByteCodecTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "profile": "ibm-37_P100-1995",
            "byte_to_unicode": [None] * 256,
            "unicode_to_byte": {"000041": 0xC1, "00005A": 0xE9},
            "fallback_unicode_to_byte": {"00FF21": 0xC1},
            "always_fallback_unicode_to_byte": {"00E000": 0x42},
        }
        self.profile["byte_to_unicode"][0xC1] = 0x41
        self.profile["byte_to_unicode"][0xE9] = 0x5A

    def test_roundtrip_mapping(self):
        self.assertEqual(decode_bytes(bytes.fromhex("C1 E9"), self.profile), "AZ")
        self.assertEqual(encode_text("AZ", self.profile), bytes.fromhex("C1 E9"))

    def test_undefined_byte_strict_and_replace(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_bytes(bytes.fromhex("00"), self.profile)
        self.assertEqual(decode_bytes(bytes.fromhex("00"), self.profile, errors="replace"), "\uFFFD")

    def test_fallback_is_opt_in(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_text("\uFF21", self.profile)
        self.assertEqual(encode_text("\uFF21", self.profile, allow_fallback=True), bytes.fromhex("C1"))

    def test_private_use_fallback_is_always_available(self):
        self.assertEqual(encode_text("\\uE000", self.profile), bytes.fromhex("42"))

    def test_unrepresentable_and_surrogate(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_text("\u2603", self.profile)
        with self.assertRaises(UnicodeEncodeError):
            encode_text("\uD800", self.profile)


if __name__ == "__main__":
    unittest.main()
