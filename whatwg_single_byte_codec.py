#!/usr/bin/env python3
"""Strict/replacement byte codecs for WHATWG single-byte encoding profiles."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from generate_whatwg_catalogues import SINGLE_BYTE

def validate_profile(encoding: str, indexes: dict) -> list[int | None]:
    if encoding not in SINGLE_BYTE:
        raise ValueError(f"unsupported WHATWG single-byte encoding: {encoding}")
    if encoding not in indexes:
        raise ValueError(f"index data does not contain {encoding}")
    values = indexes[encoding]
    if len(values) != 128:
        raise ValueError(f"{encoding} index must contain exactly 128 upper-byte entries")
    return values

def build_reverse_index(values: list[int | None]) -> dict[int, int]:
    """Return the first pointer for each code point, matching canonical index lookup."""
    reverse = {}
    for pointer, cp in enumerate(values):
        if cp is not None and cp not in reverse:
            reverse[cp] = pointer
    return reverse

def decode_bytes(data: bytes, encoding: str, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = validate_profile(encoding, indexes)
    output = []
    for offset, byte in enumerate(data):
        if byte < 0x80:
            output.append(chr(byte))
            continue
        cp = values[byte - 0x80]
        if cp is None:
            if errors == "replace":
                output.append("\\uFFFD")
                continue
            raise UnicodeDecodeError(encoding, data, offset, offset + 1, "undefined byte mapping")
        output.append(chr(cp))
    return "".join(output)

def encode_text(text: str, encoding: str, indexes: dict) -> bytes:
    values = validate_profile(encoding, indexes)
    reverse = build_reverse_index(values)
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError(encoding, text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            output.append(cp)
            continue
        pointer = reverse.get(cp)
        if pointer is None:
            raise UnicodeEncodeError(encoding, text, offset, offset + 1, "character is not representable")
        output.append(pointer + 0x80)
    return bytes(output)

def load_indexes(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encode", "decode"))
    parser.add_argument("encoding", help="canonical WHATWG single-byte encoding name")
    parser.add_argument("value", help="Unicode text for encode; space-separated hex bytes for decode")
    parser.add_argument("--indexes", type=Path, default=Path("data/source/whatwg-indexes.json"))
    parser.add_argument("--errors", choices=("strict", "replace"), default="strict", help="decode error policy")
    args = parser.parse_args()
    indexes = load_indexes(args.indexes)
    if args.operation == "encode":
        result = encode_text(args.value, args.encoding, indexes)
        print(" ".join(f"{byte:02X}" for byte in result))
    else:
        raw = bytes.fromhex(args.value)
        print(decode_bytes(raw, args.encoding, indexes, errors=args.errors))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
