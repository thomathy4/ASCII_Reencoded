#!/usr/bin/env python3
"""Reversible ASCII-only Unicode code-point encoder.

Canonical tokens:
  BMP:          \\uXXXX
  supplementary:\\UXXXXXXXX

All code points are escaped, including printable ASCII. No normalization.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HEX = frozenset("0123456789ABCDEFabcdef")


def encode_text(text: str) -> str:
    """Encode a Python Unicode string as printable ASCII tokens."""
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if 0xD800 <= cp <= 0xDFFF:
            raise ValueError(f"lone surrogate U+{cp:04X} is not a Unicode scalar value")
        if cp <= 0xFFFF:
            out.append(f"\\u{cp:04X}")
        else:
            out.append(f"\\U{cp:08X}")
    return "".join(out)


def decode_text(encoded: str) -> str:
    """Decode a concatenation of canonical tokens; reject all malformed input."""
    out: list[str] = []
    i = 0
    while i < len(encoded):
        prefix = encoded[i:i + 2]
        if prefix == r"\u":
            width = 4
        elif prefix == r"\U":
            width = 8
        else:
            raise ValueError(f"unexpected text at offset {i}; expected \\u or \\U token")
        start = i + 2
        end = start + width
        digits = encoded[start:end]
        if len(digits) != width or any(c not in HEX for c in digits):
            raise ValueError(f"malformed Unicode escape at offset {i}")
        cp = int(digits, 16)
        if cp > 0x10FFFF:
            raise ValueError(f"code point U+{cp:X} exceeds U+10FFFF")
        if width == 4 and cp > 0xFFFF:
            raise ValueError(f"four-digit token at offset {i} is not a BMP code point")
        if width == 8 and cp <= 0xFFFF:
            raise ValueError(f"eight-digit token at offset {i} is not supplementary")
        if 0xD800 <= cp <= 0xDFFF:
            raise ValueError(f"surrogate U+{cp:04X} is not a Unicode scalar value")
        out.append(chr(cp))
        i = end
    return "".join(out)


def _read_text(path: str) -> str:
    with Path(path).open("r", encoding="utf-8", newline="") as handle:\n        return handle.read()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_enc = sub.add_parser("encode")
    p_enc.add_argument("text")
    p_dec = sub.add_parser("decode")
    p_dec.add_argument("text")
    p_ef = sub.add_parser("encode-file")
    p_ef.add_argument("source")
    p_ef.add_argument("destination")
    p_df = sub.add_parser("decode-file")
    p_df.add_argument("source")
    p_df.add_argument("destination")
    args = parser.parse_args(argv)
    try:
        if args.command == "encode":
            result = encode_text(args.text)
            sys.stdout.write(result + "\n")
        elif args.command == "decode":
            sys.stdout.write(decode_text(args.text) + "\n")
        elif args.command == "encode-file":
            Path(args.destination).write_text(encode_text(_read_text(args.source)), encoding="ascii", newline="")
        else:
            Path(args.destination).write_text(decode_text(Path(args.source).open("r", encoding="ascii", newline="").read()), encoding="utf-8", newline="")
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
