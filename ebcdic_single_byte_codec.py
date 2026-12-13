#!/usr/bin/env python3
"""Encode/decode IBM/ICU single-byte EBCDIC profiles from generated mapping JSON."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

def decode_bytes(data: bytes, profile: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    table = profile["byte_to_unicode"]
    if len(table) != 256:
        raise ValueError("EBCDIC decoder table must contain 256 byte positions")
    output = []
    for offset, byte in enumerate(data):
        cp = table[byte]
        if cp is None:
            if errors == "replace":
                output.append("\uFFFD")
                continue
            raise UnicodeDecodeError(profile["profile"], data, offset, offset + 1, "undefined EBCDIC byte mapping")
        output.append(chr(cp))
    return "".join(output)

def encode_text(text: str, profile: dict, allow_fallback: bool = False) -> bytes:
    mapping = {int(cp, 16): byte for cp, byte in profile["unicode_to_byte"].items()}
    fallback = {int(cp, 16): byte for cp, byte in profile.get("fallback_unicode_to_byte", {}).items()}
    always_fallback = {int(cp, 16): byte for cp, byte in profile.get("always_fallback_unicode_to_byte", {}).items()}
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError(profile["profile"], text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        byte = mapping.get(cp)
        if byte is None:
            byte = always_fallback.get(cp)
        if byte is None and allow_fallback:
            byte = fallback.get(cp)
        if byte is None:
            raise UnicodeEncodeError(profile["profile"], text, offset, offset + 1, "character is not representable in this EBCDIC profile")
        output.append(byte)
    return bytes(output)

def load_profile(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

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
