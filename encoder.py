#!/usr/bin/env python3
"""Reversible ASCII-only Unicode code-point encoder."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

HEX = frozenset("0123456789ABCDEFabcdef")

def encode_text(text: str) -> str:
    """Encode every scalar value as one printable ASCII token."""
    out = []
    for ch in text:
        cp = ord(ch)
        if 0xD800 <= cp <= 0xDFFF:
            raise ValueError(f"lone surrogate U+{cp:04X} is not a Unicode scalar value")
        out.append(f"\\u{cp:04X}" if cp <= 0xFFFF else f"\\U{cp:08X}")
    return "".join(out)

def decode_text(encoded: str) -> str:
    """Decode adjacent fixed-width tokens, rejecting malformed input."""
    out, i = [], 0
    while i < len(encoded):
        prefix = encoded[i:i + 2]
        if prefix == r"\u":
            width = 4
        elif prefix == r"\U":
            width = 8
        else:
            raise ValueError(f"unexpected text at offset {i}; expected \\u or \\U token")
        digits = encoded[i + 2:i + 2 + width]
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
        i += 2 + width
    return "".join(out)

def read_utf8_exact(path: str) -> str:
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        return handle.read()

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("encode"); p.add_argument("text")
    p = sub.add_parser("decode"); p.add_argument("text")
    p = sub.add_parser("encode-file"); p.add_argument("source"); p.add_argument("destination")
    p = sub.add_parser("decode-file"); p.add_argument("source"); p.add_argument("destination")
    args = parser.parse_args(argv)
    try:
        if args.command == "encode":
            sys.stdout.write(encode_text(args.text) + "\n")
        elif args.command == "decode":
            sys.stdout.write(decode_text(args.text) + "\n")
        elif args.command == "encode-file":
            Path(args.destination).write_text(encode_text(read_utf8_exact(args.source)), encoding="ascii", newline="")
        else:
            with Path(args.source).open("r", encoding="ascii", newline="") as handle:
                encoded = handle.read()
            Path(args.destination).write_text(decode_text(encoded), encoding="utf-8", newline="")
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
