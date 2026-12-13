#!/usr/bin/env python3
"""Backward-compatible command-line interface for IBM EBCDIC single-byte profiles."""
from __future__ import annotations

import argparse
from pathlib import Path

from icu_single_byte_codec import decode_bytes, encode_text, load_profile


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encode", "decode"))
    parser.add_argument("profile", type=Path, help="generated ccsid_XXXX.json profile")
    parser.add_argument("value", help="Unicode text for encode; space-separated hexadecimal bytes for decode")
    parser.add_argument("--errors", choices=("strict", "replace"), default="strict")
    parser.add_argument("--allow-fallback", action="store_true")
    args = parser.parse_args()
    profile = load_profile(args.profile)
    if args.operation == "encode":
        result = encode_text(args.value, profile, allow_fallback=args.allow_fallback)
        print(" ".join(f"{byte:02X}" for byte in result))
    else:
        print(decode_bytes(bytes.fromhex(args.value), profile, errors=args.errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
