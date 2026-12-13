#!/usr/bin/env python3
"""WHATWG EUC-KR, Big5, and Shift_JIS byte codecs using pinned indexes."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

INDEX_LENGTHS = {"euc-kr": 23940, "big5": 19782, "jis0208": 11280}
BIG5_SEQUENCE_MAPPINGS = {
    1133: "\u00CA\u0304",
    1135: "\u00CA\u030C",
    1164: "\u00EA\u0304",
    1166: "\u00EA\u030C",
}

def validate_index(indexes: dict, name: str) -> list[int | None]:
    if name not in INDEX_LENGTHS:
        raise ValueError(f"unsupported WHATWG multibyte index: {name}")
    if name not in indexes:
        raise ValueError(f"WHATWG index data does not contain {name}")
    values = indexes[name]
    if len(values) != INDEX_LENGTHS[name]:
        raise ValueError(f"{name} index must contain {INDEX_LENGTHS[name]} entries")
    return values

def build_reverse_index(values: list[int | None]) -> dict[int, int]:
    reverse = {}
    for pointer, cp in enumerate(values):
        if cp is not None and cp not in reverse:
            reverse[cp] = pointer
    return reverse

def _decode_error(data: bytes, encoding: str, start: int, end: int, reason: str, errors: str, output: list[str]) -> None:
    if errors == "strict":
        raise UnicodeDecodeError(encoding, data, start, end, reason)
    output.append("\uFFFD")

def decode_euc_kr(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = validate_index(indexes, "euc-kr")
    output = []
    leading = None
    leading_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if leading is not None:
            pointer = (leading - 0x81) * 190 + (byte - 0x41) if 0x41 <= byte <= 0xFE else None
            cp = values[pointer] if pointer is not None and pointer < len(values) else None
            if cp is not None:
                output.append(chr(cp))
                leading = leading_offset = None
                offset += 1
                continue
            start = leading_offset
            end = start + 1 if byte < 0x80 else offset + 1
            leading = leading_offset = None
            _decode_error(data, "euc-kr", start, end, "invalid or unmapped EUC-KR lead/trail sequence", errors, output)
            if byte >= 0x80:
                offset += 1
            continue
        if byte < 0x80:
            output.append(chr(byte))
            offset += 1
        elif 0x81 <= byte <= 0xFE:
            leading, leading_offset = byte, offset
            offset += 1
        else:
            _decode_error(data, "euc-kr", offset, offset + 1, "invalid EUC-KR lead byte", errors, output)
            offset += 1
    if leading is not None:
        _decode_error(data, "euc-kr", leading_offset, len(data), "incomplete EUC-KR sequence", errors, output)
    return "".join(output)

def encode_euc_kr(text: str, indexes: dict) -> bytes:
    values = validate_index(indexes, "euc-kr")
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
        output.extend((pointer // 190 + 0x81, pointer % 190 + 0x41))
    return bytes(output)

def decode_big5(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = validate_index(indexes, "big5")
    output = []
    leading = None
    leading_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if leading is not None:
            trail_offset = 0x40 if byte < 0x7F else 0x62
            pointer = (leading - 0x81) * 157 + (byte - trail_offset) if 0x40 <= byte <= 0x7E or 0xA1 <= byte <= 0xFE else None
            leading = None
            if pointer in BIG5_SEQUENCE_MAPPINGS:
                output.append(BIG5_SEQUENCE_MAPPINGS[pointer])
                leading_offset = None
                offset += 1
                continue
            cp = values[pointer] if pointer is not None and 0 <= pointer < len(values) else None
            if cp is not None:
                output.append(chr(cp))
                leading_offset = None
                offset += 1
                continue
            start = leading_offset
            end = start + 1 if byte < 0x80 else offset + 1
            leading_offset = None
            _decode_error(data, "big5", start, end, "invalid or unmapped Big5 lead/trail sequence", errors, output)
            if byte >= 0x80:
                offset += 1
            continue
        if byte < 0x80:
            output.append(chr(byte))
            offset += 1
        elif 0x81 <= byte <= 0xFE:
            leading, leading_offset = byte, offset
            offset += 1
        else:
            _decode_error(data, "big5", offset, offset + 1, "invalid Big5 lead byte", errors, output)
            offset += 1
    if leading is not None:
        _decode_error(data, "big5", leading_offset, len(data), "incomplete Big5 sequence", errors, output)
    return "".join(output)

def encode_big5(text: str, indexes: dict) -> bytes:
    values = validate_index(indexes, "big5")
    reverse = build_reverse_index(values)
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("big5", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            output.append(cp)
            continue
        pointer = reverse.get(cp)
        if pointer is None:
            raise UnicodeEncodeError("big5", text, offset, offset + 1, "character is not representable")
        trailing = pointer % 157
        trail_offset = 0x40 if trailing < 0x3F else 0x62
        output.extend((pointer // 157 + 0x81, trailing + trail_offset))
    return bytes(output)

def decode_shift_jis(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = validate_index(indexes, "jis0208")
    output = []
    leading = None
    leading_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if leading is not None:
            trail_offset = 0x40 if byte < 0x7F else 0x41
            leading_offset_value = 0x81 if leading < 0xA0 else 0xC1
            pointer = (leading - leading_offset_value) * 188 + byte - trail_offset if 0x40 <= byte <= 0x7E or 0x80 <= byte <= 0xFC else None
            leading = None
            if pointer is not None and 8836 <= pointer <= 10715:
                output.append(chr(0xE000 - 8836 + pointer))
                leading_offset = None
                offset += 1
                continue
            cp = values[pointer] if pointer is not None and 0 <= pointer < len(values) else None
            if cp is not None:
                output.append(chr(cp))
                leading_offset = None
                offset += 1
                continue
            start = leading_offset
            end = start + 1 if byte < 0x80 else offset + 1
            leading_offset = None
            _decode_error(data, "shift_jis", start, end, "invalid or unmapped Shift_JIS lead/trail sequence", errors, output)
            if byte >= 0x80:
                offset += 1
            continue
        if byte <= 0x80:
            output.append(chr(byte))
            offset += 1
        elif 0xA1 <= byte <= 0xDF:
            output.append(chr(0xFF61 - 0xA1 + byte))
            offset += 1
        elif 0x81 <= byte <= 0x9F or 0xE0 <= byte <= 0xFC:
            leading, leading_offset = byte, offset
            offset += 1
        else:
            _decode_error(data, "shift_jis", offset, offset + 1, "invalid Shift_JIS lead byte", errors, output)
            offset += 1
    if leading is not None:
        _decode_error(data, "shift_jis", leading_offset, len(data), "incomplete Shift_JIS sequence", errors, output)
    return "".join(output)

def encode_shift_jis(text: str, indexes: dict) -> bytes:
    values = validate_index(indexes, "jis0208")
    reverse = build_reverse_index(values)
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("shift_jis", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp <= 0x80:
            output.append(cp)
            continue
        if cp == 0x00A5:
            output.append(0x5C)
            continue
        if cp == 0x203E:
            output.append(0x7E)
            continue
        if 0xFF61 <= cp <= 0xFF9F:
            output.append(cp - 0xFF61 + 0xA1)
            continue
        if cp == 0x2212:
            cp = 0xFF0D
        pointer = reverse.get(cp)
        if pointer is None:
            raise UnicodeEncodeError("shift_jis", text, offset, offset + 1, "character is not representable")
        leading = pointer // 188
        leading_offset = 0x81 if leading < 0x1F else 0xC1
        trailing = pointer % 188
        trail_offset = 0x40 if trailing < 0x3F else 0x41
        output.extend((leading + leading_offset, trailing + trail_offset))
    return bytes(output)

def load_indexes(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encode", "decode"))
    parser.add_argument("encoding", choices=("euc-kr", "big5", "shift_jis"))
    parser.add_argument("value", help="Unicode text for encode; space-separated hex bytes for decode")
    parser.add_argument("--indexes", type=Path, default=Path("data/source/whatwg-indexes.json"))
    parser.add_argument("--errors", choices=("strict", "replace"), default="strict")
    args = parser.parse_args()
    indexes = load_indexes(args.indexes)
    if args.encoding == "euc-kr":
        result = encode_euc_kr(args.value, indexes) if args.operation == "encode" else decode_euc_kr(bytes.fromhex(args.value), indexes, args.errors)
    elif args.encoding == "big5":
        result = encode_big5(args.value, indexes) if args.operation == "encode" else decode_big5(bytes.fromhex(args.value), indexes, args.errors)
    else:
        result = encode_shift_jis(args.value, indexes) if args.operation == "encode" else decode_shift_jis(bytes.fromhex(args.value), indexes, args.errors)
    if args.operation == "encode":
        print(" ".join(f"{byte:02X}" for byte in result))
    else:
        print(result)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
