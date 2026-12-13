#!/usr/bin/env python3
"""WHATWG EUC-KR, Big5, and Shift_JIS byte codecs using pinned indexes."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

INDEX_LENGTHS = {"euc-kr": 23940, "big5": 19782, "jis0208": 11280, "jis0212": 8836, "iso-2022-jp-katakana": 63, "gb18030": 23940}
GB18030_RANGE_LIMITS = (39419, 189000, 1237575)
GB18030_PUA_ENCODER = {
    0xE78D: bytes.fromhex("A6 D9"), 0xE78E: bytes.fromhex("A6 DA"),
    0xE78F: bytes.fromhex("A6 DB"), 0xE790: bytes.fromhex("A6 DC"),
    0xE791: bytes.fromhex("A6 DD"), 0xE792: bytes.fromhex("A6 DE"),
    0xE793: bytes.fromhex("A6 DF"), 0xE794: bytes.fromhex("A6 EC"),
    0xE795: bytes.fromhex("A6 ED"), 0xE796: bytes.fromhex("A6 F3"),
    0xE81E: bytes.fromhex("FE 59"), 0xE826: bytes.fromhex("FE 61"),
    0xE82B: bytes.fromhex("FE 66"), 0xE82C: bytes.fromhex("FE 67"),
    0xE832: bytes.fromhex("FE 6D"), 0xE843: bytes.fromhex("FE 7E"),
    0xE854: bytes.fromhex("FE 90"), 0xE864: bytes.fromhex("FE A0")
}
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


def validate_gb18030_ranges(indexes: dict) -> list[list[int]]:
    values = indexes.get("gb18030-ranges")
    if not isinstance(values, list) or len(values) < 2:
        raise ValueError("WHATWG gb18030-ranges index must contain ordered range starts")
    if values[0][0] != 0 or values[-1][0] != 189000:
        raise ValueError("WHATWG gb18030-ranges must include the canonical first and final pointer starts")
    previous_pointer = previous_codepoint = -1
    for item in values:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError("each GB18030 range entry must be a [pointer, code point] pair")
        pointer, cp = item
        if not isinstance(pointer, int) or not isinstance(cp, int) or pointer <= previous_pointer or cp <= previous_codepoint:
            raise ValueError("GB18030 range starts must be strictly increasing integer pairs")
        previous_pointer, previous_codepoint = pointer, cp
    return values

def gb18030_range_codepoint(pointer: int, ranges: list[list[int]]) -> int | None:
    low_limit, high_start, max_pointer = GB18030_RANGE_LIMITS
    if (low_limit < pointer < high_start) or pointer > max_pointer:
        return None
    if pointer == 7457:
        return 0xE7C7
    candidate = None
    for pointer_start, cp_start in ranges:
        if pointer_start <= pointer:
            candidate = (pointer_start, cp_start)
        else:
            break
    if candidate is None:
        return None
    pointer_start, cp_start = candidate
    cp = cp_start + pointer - pointer_start
    if cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
        return None
    return cp

def gb18030_range_pointer(cp: int, ranges: list[list[int]]) -> int:
    if cp == 0xE7C7:
        return 7457
    candidate = None
    for pointer_start, cp_start in ranges:
        if cp_start <= cp:
            candidate = (pointer_start, cp_start)
        else:
            break
    if candidate is None:
        raise ValueError(f"no GB18030 range start for U+{cp:04X}")
    pointer_start, cp_start = candidate
    return pointer_start + cp - cp_start

def decode_gb18030(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = validate_index(indexes, "gb18030")
    ranges = validate_gb18030_ranges(indexes)
    output = []
    first = second = third = None
    first_offset = second_offset = third_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if third is not None:
            if not 0x30 <= byte <= 0x39:
                start = first_offset
                offset = second_offset
                first = second = third = None
                first_offset = second_offset = third_offset = None
                _decode_error(data, "gb18030", start, start + 1, "invalid GB18030 four-byte sequence", errors, output)
                continue
            pointer = ((first - 0x81) * 12600
                       + (second - 0x30) * 1260
                       + (third - 0x81) * 10
                       + byte - 0x30)
            cp = gb18030_range_codepoint(pointer, ranges)
            start = first_offset
            first = second = third = None
            first_offset = second_offset = third_offset = None
            offset += 1
            if cp is None:
                _decode_error(data, "gb18030", start, offset, "unmapped GB18030 four-byte pointer", errors, output)
            else:
                output.append(chr(cp))
            continue
        if second is not None:
            if 0x81 <= byte <= 0xFE:
                third, third_offset = byte, offset
                offset += 1
                continue
            start = first_offset
            offset = second_offset
            first = second = None
            first_offset = second_offset = third_offset = None
            _decode_error(data, "gb18030", start, start + 1, "invalid GB18030 four-byte sequence", errors, output)
            continue
        if first is not None:
            if 0x30 <= byte <= 0x39:
                second, second_offset = byte, offset
                offset += 1
                continue
            trail_offset = 0x40 if byte < 0x7F else 0x41
            pointer = ((first - 0x81) * 190 + byte - trail_offset
                       if 0x40 <= byte <= 0x7E or 0x80 <= byte <= 0xFE else None)
            cp = values[pointer] if pointer is not None and 0 <= pointer < len(values) else None
            start = first_offset
            first = None
            first_offset = None
            if cp is not None:
                output.append(chr(cp))
                offset += 1
                continue
            end = start + 1 if byte < 0x80 else offset + 1
            _decode_error(data, "gb18030", start, end, "invalid or unmapped GB18030 two-byte sequence", errors, output)
            if byte >= 0x80:
                offset += 1
            continue
        if byte < 0x80:
            output.append(chr(byte))
            offset += 1
        elif byte == 0x80:
            output.append(chr(0x20AC))
            offset += 1
        elif 0x81 <= byte <= 0xFE:
            first, first_offset = byte, offset
            offset += 1
        else:
            _decode_error(data, "gb18030", offset, offset + 1, "invalid GB18030 lead byte", errors, output)
            offset += 1
    if first is not None:
        _decode_error(data, "gb18030", first_offset, len(data), "incomplete GB18030 sequence", errors, output)
    elif second is not None or third is not None:
        _decode_error(data, "gb18030", first_offset, len(data), "incomplete GB18030 sequence", errors, output)
    return "".join(output)

def encode_gbk(text: str, indexes: dict) -> bytes:
    return _encode_gb18030(text, indexes, is_gbk=True)

def encode_gb18030(text: str, indexes: dict) -> bytes:
    return _encode_gb18030(text, indexes, is_gbk=False)

def _encode_gb18030(text: str, indexes: dict, is_gbk: bool) -> bytes:
    values = validate_index(indexes, "gb18030")
    ranges = validate_gb18030_ranges(indexes)
    reverse = build_reverse_index(values)
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("gbk" if is_gbk else "gb18030", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            output.append(cp)
            continue
        if cp == 0xE5E5:
            raise UnicodeEncodeError("gbk" if is_gbk else "gb18030", text, offset, offset + 1, "U+E5E5 is excluded by the WHATWG compatibility mapping")
        if is_gbk and cp == 0x20AC:
            output.append(0x80)
            continue
        special = GB18030_PUA_ENCODER.get(cp)
        if special is not None:
            output.extend(special)
            continue
        pointer = reverse.get(cp)
        if pointer is not None:
            trailing = pointer % 190
            trail_offset = 0x40 if trailing < 0x3F else 0x41
            output.extend((pointer // 190 + 0x81, trailing + trail_offset))
            continue
        if is_gbk:
            raise UnicodeEncodeError("gbk", text, offset, offset + 1, "character is not representable in GBK")
        pointer = gb18030_range_pointer(cp, ranges)
        if pointer < 0 or pointer > GB18030_RANGE_LIMITS[2]:
            raise UnicodeEncodeError("gb18030", text, offset, offset + 1, "GB18030 range pointer is out of bounds")
        byte1 = pointer // 12600
        pointer %= 12600
        byte2 = pointer // 1260
        pointer %= 1260
        byte3 = pointer // 10
        byte4 = pointer % 10
        output.extend((byte1 + 0x81, byte2 + 0x30, byte3 + 0x81, byte4 + 0x30))
    return bytes(output)


def decode_euc_jp(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    jis0208 = validate_index(indexes, "jis0208")
    jis0212 = validate_index(indexes, "jis0212")
    output = []
    leading = None
    leading_offset = None
    use_jis0212 = False
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if leading == 0x8E and 0xA1 <= byte <= 0xDF:
            output.append(chr(0xFF61 - 0xA1 + byte))
            leading = leading_offset = None
            offset += 1
            continue
        if leading == 0x8F and 0xA1 <= byte <= 0xFE:
            use_jis0212 = True
            leading, leading_offset = byte, leading_offset
            offset += 1
            continue
        if leading is not None:
            start = leading_offset
            cp = None
            if 0xA1 <= leading <= 0xFE and 0xA1 <= byte <= 0xFE:
                pointer = (leading - 0xA1) * 94 + byte - 0xA1
                table = jis0212 if use_jis0212 else jis0208
                cp = table[pointer] if pointer < len(table) else None
            leading = leading_offset = None
            use_jis0212 = False
            if cp is not None:
                output.append(chr(cp))
                offset += 1
                continue
            end = start + 1 if byte < 0x80 else offset + 1
            _decode_error(data, "euc_jp", start, end, "invalid or unmapped EUC-JP sequence", errors, output)
            if byte >= 0x80:
                offset += 1
            continue
        if byte < 0x80:
            output.append(chr(byte))
            offset += 1
        elif byte in (0x8E, 0x8F) or 0xA1 <= byte <= 0xFE:
            leading, leading_offset = byte, offset
            offset += 1
        else:
            _decode_error(data, "euc_jp", offset, offset + 1, "invalid EUC-JP lead byte", errors, output)
            offset += 1
    if leading is not None:
        _decode_error(data, "euc_jp", leading_offset, len(data), "incomplete EUC-JP sequence", errors, output)
    return "".join(output)

def encode_euc_jp(text: str, indexes: dict) -> bytes:
    jis0208 = validate_index(indexes, "jis0208")
    reverse = build_reverse_index(jis0208)
    output = bytearray()
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("euc_jp", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            output.append(cp)
            continue
        if cp == 0x00A5:
            output.append(0x5C)
            continue
        if cp == 0x203E:
            output.append(0x7E)
            continue
        if 0xFF61 <= cp <= 0xFF9F:
            output.extend((0x8E, cp - 0xFF61 + 0xA1))
            continue
        if cp == 0x2212:
            cp = 0xFF0D
        pointer = reverse.get(cp)
        if pointer is None:
            raise UnicodeEncodeError("euc_jp", text, offset, offset + 1, "character is not representable in EUC-JP encoder")
        output.extend((pointer // 94 + 0xA1, pointer % 94 + 0xA1))
    return bytes(output)


def decode_iso2022_jp(data: bytes, indexes: dict, errors: str = "strict") -> str:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    jis0208 = validate_index(indexes, "jis0208")
    output = []
    state = output_state = "ascii"
    output_flag = False
    pair_leading = None
    escape_leading = None
    escape_start_offset = None
    escape_leading_offset = None
    offset = 0
    while True:
        if offset >= len(data):
            if state == "escape_start":
                _decode_error(data, "iso2022_jp", escape_start_offset, len(data), "incomplete ISO-2022-JP escape", errors, output)
                state = output_state
                break
            if state == "escape":
                start = escape_start_offset
                offset = escape_leading_offset
                state = output_state
                output_flag = False
                _decode_error(data, "iso2022_jp", start, len(data), "incomplete ISO-2022-JP escape", errors, output)
                continue
            if state == "trailing":
                _decode_error(data, "iso2022_jp", len(data) - 1, len(data), "incomplete ISO-2022-JP character pair", errors, output)
                state = "leading"
            break
        byte = data[offset]
        if state == "ascii":
            if byte == 0x1B:
                escape_start_offset = offset
                state = "escape_start"
                offset += 1
            elif byte <= 0x7F and byte not in (0x0E, 0x0F):
                output.append(chr(byte))
                output_flag = False
                offset += 1
            else:
                _decode_error(data, "iso2022_jp", offset, offset + 1, "invalid byte in ASCII state", errors, output)
                output_flag = False
                offset += 1
        elif state == "roman":
            if byte == 0x1B:
                escape_start_offset = offset
                state = "escape_start"
                offset += 1
            elif byte == 0x5C:
                output.append("\u00A5")
                output_flag = False
                offset += 1
            elif byte == 0x7E:
                output.append("\u203E")
                output_flag = False
                offset += 1
            elif byte <= 0x7F and byte not in (0x0E, 0x0F):
                output.append(chr(byte))
                output_flag = False
                offset += 1
            else:
                _decode_error(data, "iso2022_jp", offset, offset + 1, "invalid byte in Roman state", errors, output)
                output_flag = False
                offset += 1
        elif state == "katakana":
            if byte == 0x1B:
                escape_start_offset = offset
                state = "escape_start"
                offset += 1
            elif 0x21 <= byte <= 0x5F:
                output.append(chr(0xFF61 - 0x21 + byte))
                output_flag = False
                offset += 1
            else:
                _decode_error(data, "iso2022_jp", offset, offset + 1, "invalid byte in Katakana state", errors, output)
                output_flag = False
                offset += 1
        elif state == "leading":
            if byte == 0x1B:
                escape_start_offset = offset
                state = "escape_start"
                offset += 1
            elif 0x21 <= byte <= 0x7E:
                pair_leading = byte
                state = "trailing"
                offset += 1
            else:
                _decode_error(data, "iso2022_jp", offset, offset + 1, "invalid JIS X 0208 leading byte", errors, output)
                output_flag = False
                offset += 1
        elif state == "trailing":
            if byte == 0x1B:
                escape_start_offset = offset
                state = "escape_start"
                offset += 1
                _decode_error(data, "iso2022_jp", escape_start_offset, offset, "escape interrupted a JIS X 0208 pair", errors, output)
                output_flag = False
            elif 0x21 <= byte <= 0x7E:
                pointer = (pair_leading - 0x21) * 94 + byte - 0x21
                cp = jis0208[pointer] if pointer < len(jis0208) else None
                state = "leading"
                offset += 1
                if cp is None:
                    _decode_error(data, "iso2022_jp", offset - 2, offset, "unmapped JIS X 0208 pointer", errors, output)
                    output_flag = False
                else:
                    output.append(chr(cp))
                    output_flag = False
            else:
                state = "leading"
                _decode_error(data, "iso2022_jp", offset, offset + 1, "invalid JIS X 0208 trailing byte", errors, output)
                output_flag = False
                offset += 1
        elif state == "escape_start":
            if byte in (0x24, 0x28):
                escape_leading = byte
                escape_leading_offset = offset
                state = "escape"
                offset += 1
            else:
                start = escape_start_offset
                state = output_state
                output_flag = False
                _decode_error(data, "iso2022_jp", start, start + 1, "invalid ISO-2022-JP escape start", errors, output)
        elif state == "escape":
            new_state = None
            if escape_leading == 0x28 and byte == 0x42:
                new_state = "ascii"
            elif escape_leading == 0x28 and byte == 0x4A:
                new_state = "roman"
            elif escape_leading == 0x28 and byte == 0x49:
                new_state = "katakana"
            elif escape_leading == 0x24 and byte in (0x40, 0x42):
                new_state = "leading"
            if new_state is not None:
                had_output = output_flag
                state = output_state = new_state
                output_flag = True
                offset += 1
                if had_output:
                    _decode_error(data, "iso2022_jp", escape_start_offset, offset, "state change occurred before output", errors, output)
            else:
                start = escape_start_offset
                offset = escape_leading_offset
                state = output_state
                output_flag = False
                _decode_error(data, "iso2022_jp", start, min(len(data), offset + 2), "invalid ISO-2022-JP escape sequence", errors, output)
    return "".join(output)

def encode_iso2022_jp(text: str, indexes: dict) -> bytes:
    jis0208 = validate_index(indexes, "jis0208")
    katakana = validate_index(indexes, "iso-2022-jp-katakana")
    reverse = build_reverse_index(jis0208)
    output = bytearray()
    state = "ascii"
    for offset, character in enumerate(text):
        cp = ord(character)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("iso2022_jp", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            if state == "roman" and cp not in (0x5C, 0x7E) and cp not in (0x0E, 0x0F, 0x1B):
                output.append(cp)
                continue
            if state == "ascii" and cp not in (0x0E, 0x0F, 0x1B):
                output.append(cp)
                continue
            if state != "ascii":
                output.extend(bytes.fromhex("1B 28 42"))
                state = "ascii"
            if cp in (0x0E, 0x0F, 0x1B):
                raise UnicodeEncodeError("iso2022_jp", text, offset, offset + 1, "control character is forbidden in ASCII/Roman state")
            output.append(cp)
            continue
        if cp in (0x00A5, 0x203E):
            if state != "roman":
                output.extend(bytes.fromhex("1B 28 4A"))
                state = "roman"
            output.append(0x5C if cp == 0x00A5 else 0x7E)
            continue
        if cp == 0x2212:
            cp = 0xFF0D
        if 0xFF61 <= cp <= 0xFF9F:
            mapped = katakana[cp - 0xFF61]
            if mapped is None:
                raise UnicodeEncodeError("iso2022_jp", text, offset, offset + 1, "halfwidth Katakana has no ISO-2022-JP mapping")
            cp = mapped
        pointer = reverse.get(cp)
        if pointer is None:
            if state == "leading":
                output.extend(bytes.fromhex("1B 28 42"))
                state = "ascii"
            raise UnicodeEncodeError("iso2022_jp", text, offset, offset + 1, "character is not representable in ISO-2022-JP")
        if state != "leading":
            output.extend(bytes.fromhex("1B 24 42"))
            state = "leading"
        output.extend((pointer // 94 + 0x21, pointer % 94 + 0x21))
    if state != "ascii":
        output.extend(bytes.fromhex("1B 28 42"))
    return bytes(output)

def load_indexes(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encode", "decode"))
    parser.add_argument("encoding", choices=("euc-kr", "big5", "shift_jis", "gbk", "gb18030", "euc-jp", "iso-2022-jp"))
    parser.add_argument("value", help="Unicode text for encode; space-separated hex bytes for decode")
    parser.add_argument("--indexes", type=Path, default=Path("data/source/whatwg-indexes.json"))
    parser.add_argument("--errors", choices=("strict", "replace"), default="strict")
    args = parser.parse_args()
    indexes = load_indexes(args.indexes)
    if args.encoding == "euc-kr":
        result = encode_euc_kr(args.value, indexes) if args.operation == "encode" else decode_euc_kr(bytes.fromhex(args.value), indexes, args.errors)
    elif args.encoding == "big5":
        result = encode_big5(args.value, indexes) if args.operation == "encode" else decode_big5(bytes.fromhex(args.value), indexes, args.errors)
    elif args.encoding == "shift_jis":
        result = encode_shift_jis(args.value, indexes) if args.operation == "encode" else decode_shift_jis(bytes.fromhex(args.value), indexes, args.errors)
    elif args.encoding == "euc-jp":
        result = encode_euc_jp(args.value, indexes) if args.operation == "encode" else decode_euc_jp(bytes.fromhex(args.value), indexes, args.errors)
    elif args.encoding == "iso-2022-jp":
        result = encode_iso2022_jp(args.value, indexes) if args.operation == "encode" else decode_iso2022_jp(bytes.fromhex(args.value), indexes, args.errors)
    elif args.encoding == "gbk":
        result = encode_gbk(args.value, indexes) if args.operation == "encode" else decode_gb18030(bytes.fromhex(args.value), indexes, args.errors)
    else:
        result = encode_gb18030(args.value, indexes) if args.operation == "encode" else decode_gb18030(bytes.fromhex(args.value), indexes, args.errors)
    if args.operation == "encode":
        print(" ".join(f"{byte:02X}" for byte in result))
    else:
        print(result)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
