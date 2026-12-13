import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from encoder import encode_text, decode_text


class CodecTests(unittest.TestCase):
    def test_ascii_is_explicitly_encoded(self):
        self.assertEqual(encode_text("A"), r"\u0041")
        self.assertEqual(encode_text(" "), r"\u0020")
        self.assertEqual(encode_text("\n"), r"\u000A")

    def test_mixed_round_trip(self):
        value = "ASCII / caf\u00E9 / \u6771\u4EAC / \U0001F600"
        encoded = encode_text(value)
        self.assertTrue(encoded.isascii())
        self.assertEqual(decode_text(encoded), value)

    def test_all_scalar_values_round_trip(self):
        # Exercise all scalar values in bounded chunks.
        chunk = []
        for cp in range(0x110000):
            if 0xD800 <= cp <= 0xDFFF:
                continue
            chunk.append(chr(cp))
            if len(chunk) == 4096:
                value = "".join(chunk)
                encoded = encode_text(value)
                self.assertTrue(encoded.isascii())
                self.assertEqual(decode_text(encoded), value)
                chunk.clear()
        if chunk:
            value = "".join(chunk)
            self.assertEqual(decode_text(encode_text(value)), value)

    def test_reject_surrogates(self):
        with self.assertRaises(ValueError):
            encode_text("\ud800")
        with self.assertRaises(ValueError):
            decode_text(r"\uD800")

    def test_reject_malformed(self):
        for value in (r"\u123", r"\U0001F60", r"\uZZZZ", "A", r"\U00000041", r"\u10000"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode_text(value)


if __name__ == "__main__":
    unittest.main()
