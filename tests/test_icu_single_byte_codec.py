import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from icu_single_byte_codec import decode_bytes, encode_text, load_profile


class IcuSingleByteCodecTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "profile": "windows-1252",
            "family": "ASCII",
            "byte_to_unicode": [None] * 256,
            "unicode_to_byte": {"000041": 0x41, "0020AC": 0x80},
            "fallback_unicode_to_byte": {"002126": 0x8C},
            "always_fallback_unicode_to_byte": {"00E000": 0x81},
        }
        self.profile["byte_to_unicode"][0x41] = 0x41
        self.profile["byte_to_unicode"][0x80] = 0x20AC

    def test_roundtrip(self):
        self.assertEqual(decode_bytes(bytes.fromhex("41 80"), self.profile), "A\u20AC")
        self.assertEqual(encode_text("A\u20AC", self.profile), bytes.fromhex("41 80"))

    def test_undefined_byte_strict_and_replace(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_bytes(bytes.fromhex("00"), self.profile)
        self.assertEqual(decode_bytes(bytes.fromhex("00"), self.profile, errors="replace"), "\uFFFD")

    def test_optional_fallback_and_private_use_fallback(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_text("\u2126", self.profile)
        self.assertEqual(encode_text("\u2126", self.profile, allow_fallback=True), bytes.fromhex("8C"))
        self.assertEqual(encode_text("\uE000", self.profile), bytes.fromhex("81"))

    def test_surrogates_and_invalid_tables_are_rejected(self):
        with self.assertRaises(UnicodeEncodeError):
            encode_text("\uD800", self.profile)
        invalid = dict(self.profile)
        invalid["byte_to_unicode"] = [None]
        with self.assertRaises(ValueError):
            decode_bytes(b"A", invalid)
        invalid = dict(self.profile)
        invalid["byte_to_unicode"] = list(self.profile["byte_to_unicode"])
        invalid["byte_to_unicode"][0x42] = 0xD800
        with self.assertRaises(ValueError):
            decode_bytes(bytes.fromhex("42"), invalid)

    def test_load_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            import json
            path.write_text(json.dumps(self.profile), encoding="utf-8")
            self.assertEqual(load_profile(path)["profile"], "windows-1252")


if __name__ == "__main__":
    unittest.main()
