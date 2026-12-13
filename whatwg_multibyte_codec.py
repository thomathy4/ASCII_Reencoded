#!/usr/bin/env python3
"""EUC-KR byte codec using the pinned WHATWG euc-kr index."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

INDEX_NAME = "euc-kr"
INDEX_LENGTH = 23940

def validate_index(indexes: dict) -> list[int | None]:
    if INDEX_NAME not in indexes:
        raise ValueError("WHATWG index data does not contain euc-kr")
    values = indexes[INDEX_NAME]
    if len(values) != INDEX_LENGTH:
        raise ValueError(f"euc-kr index must contain {INDEX_LENGTH} entries")
    return values

def build_reverse_index(values: list[int | None]) -> dict[int, int]:
    reverse = {}
    for pointer, cp in enumerate(values):
        if cp is not None and cp not in reverse:
            reverse[cp] = pointer
    return reverse

def decode_euc_kr(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = validate_index(indexes)
    output = []
    leading = None
    leading_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if leading is not None:
            pointer = None
            if 0x41 <= byte <= 0xFE:
                pointer = (leading - 0x81) * 190 + (byte - 0x41)
            cp = values[pointer] if pointer is not None and pointer < len(values) else None
            if cp is not None:
                output.append(chr(cp))
                leading = None
                leading_offset = None
                offset += 1
                continue
            start = leading_offset
            end = offset + 1
            reason = "invalid or unmapped EUC-KR lead/trail sequence"
            leading = None
            leading_offset = None
            if byte < 0x80:
                end = start + 1
            else:
                offset += 1
            if errors == "strict":
                raise UnicodeDecodeError("euc-kr", data, start, end, reason)
            output.append("\uFFFD")
            continue
        if byte < 0x80:
            output.append(chr(byte))
            offset += 1
        elif 0x81 <= byte <= 0xFE:
            leading = byte
            leading_offset = offset
            offset += 1
        else:
            if errors == "strict":
                raise UnicodeDecodeError("euc-kr", data, offset, offset + 1, "invalid EUC-KR lead byte")
            output.append("\uFFFD")
            offset += 1
    if leading is not None:
        if errors == "strict":
            raise UnicodeDecodeError("euc-kr", data, leading_offset, len(data), "incomplete EUC-KR sequence")
        output.append("\uFFFD")
    return "".join(output)

def encode_euc_kr(text: str, indexes: dict) -> bytes:
    values = validate_index(indexes)
    reverse = build_reverse_index(values)
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("euc-kr", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            output.append(cp)
            continue
        pointer = reverse.get(cp)
        if pointer is None:
            raise UnicodeEncodeError("euc-kr", text, offset, offset + 1, "character is not representable")
        output.append(pointer // 190 + 0x81)
        output.append(pointer % 190 + 0x41)
    return bytes(output)

def load_indexes(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encode", "decode"))
    parser.add_argument("value", help="Unicode text for encode; space-separated hex bytes for decode")
    parser.add_argument("--indexes", type=Path, default=Path("data/source/whatwg-indexes.json"))
    parser.add_argument("--errors", choices=("strict", "replace"), default="strict")
    args = parser.parse_args()
    indexes = load_indexes(args.indexes)
    if args.operation == "encode":
        result = encode_euc_kr(args.value, indexes)
        print(" ".join(f"{byte:02X}" for byte in result))
    else:
        print(decode_euc_kr(bytes.fromhex(args.value), indexes, errors=args.errors))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
