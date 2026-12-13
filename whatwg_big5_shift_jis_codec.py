#!/usr/bin/env python3
"""WHATWG Big5 and Shift_JIS codecs using pinned WHATWG index data."""
from __future__ import annotations

BIG5_SPECIAL = {
    1133: (0x00CA, 0x0304),
    1135: (0x00CA, 0x030C),
    1164: (0x00EA, 0x0304),
    1166: (0x00EA, 0x030C),
}
BIG5_LAST_POINTER_CODEPOINTS = {0x2550, 0x255E, 0x2561, 0x256A, 0x5341, 0x5345}


def _index(indexes: dict, name: str) -> list[int | None]:
    if name not in indexes:
        raise ValueError(f"WHATWG index data does not contain {name}")
    values = indexes[name]
    if not isinstance(values, list) or not values:
        raise ValueError(f"WHATWG index {name} must be a non-empty list")
    return values


def _raise_decode(encoding: str, data: bytes, start: int, end: int, reason: str, errors: str) -> str:
    if errors == "strict":
        raise UnicodeDecodeError(encoding, data, start, end, reason)
    return "\uFFFD"


def decode_big5(data: bytes, indexes: dict, errors: str = "strict") -> str:
    """Decode WHATWG Big5, including its four two-code-point special pointers."""
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = _index(indexes, "big5")
    out: list[str] = []
    lead = None
    lead_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if lead is None:
            if byte < 0x80:
                out.append(chr(byte))
            elif 0x81 <= byte <= 0xFE:
                lead, lead_offset = byte, offset
            else:
                out.append(_raise_decode("big5", data, offset, offset + 1, "invalid lead byte", errors))
            offset += 1
            continue

        pointer = None
        trail_offset = 0x40 if byte < 0x7F else 0x62
        if 0x40 <= byte <= 0x7E or 0xA1 <= byte <= 0xFE:
            pointer = (lead - 0x81) * 157 + (byte - trail_offset)
        lead = None
        lead_offset = None
        if pointer in BIG5_SPECIAL:
            out.extend(chr(cp) for cp in BIG5_SPECIAL[pointer])
            offset += 1
            continue
        cp = values[pointer] if pointer is not None and pointer < len(values) else None
        if cp is not None:
            out.append(chr(cp))
            offset += 1
            continue
        if byte < 0x80:
            out.append(_raise_decode("big5", data, offset - 1, offset, "invalid or unmapped Big5 sequence", errors))
            # The ASCII trail byte is reprocessed as a new input byte.
            continue
        out.append(_raise_decode("big5", data, offset - 1, offset + 1, "invalid or unmapped Big5 sequence", errors))
        offset += 1
    if lead is not None:
        out.append(_raise_decode("big5", data, lead_offset, len(data), "incomplete Big5 sequence", errors))
    return "".join(out)


def _big5_reverse(values: list[int | None]) -> dict[int, int]:
    """Apply WHATWG Big5 encoder pointer rules, not merely first-duplicate wins."""
    minimum = (0xA1 - 0x81) * 157
    reverse: dict[int, int] = {}
    for pointer in range(minimum, len(values)):
        cp = values[pointer]
        if cp is not None and cp not in reverse:
            reverse[cp] = pointer
    for cp in BIG5_LAST_POINTER_CODEPOINTS:
        matches = [p for p in range(minimum, len(values)) if values[p] == cp]
        if matches:
            reverse[cp] = matches[-1]
    return reverse


def encode_big5(text: str, indexes: dict) -> bytes:
    values = _index(indexes, "big5")
    reverse = _big5_reverse(values)
    out = bytearray()
    for offset, char in enumerate(text):
        cp = ord(char)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("big5", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80:
            out.append(cp)
            continue
        pointer = reverse.get(cp)
        if pointer is None:
            raise UnicodeEncodeError("big5", text, offset, offset + 1, "character is not representable")
        lead = pointer // 157 + 0x81
        trail = pointer % 157
        trail_offset = 0x40 if trail < 0x3F else 0x62
        out.extend((lead, trail + trail_offset))
    return bytes(out)


def decode_shift_jis(data: bytes, indexes: dict, errors: str = "strict") -> str:
    """Decode WHATWG Shift_JIS, including EUDC and half-width katakana."""
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")
    values = _index(indexes, "jis0208")
    out: list[str] = []
    lead = None
    lead_offset = None
    offset = 0
    while offset < len(data):
        byte = data[offset]
        if lead is None:
            if byte < 0x80 or byte == 0x80:
                out.append(chr(byte))
            elif 0xA1 <= byte <= 0xDF:
                out.append(chr(0xFF61 + byte - 0xA1))
            elif 0x81 <= byte <= 0x9F or 0xE0 <= byte <= 0xFC:
                lead, lead_offset = byte, offset
            else:
                out.append(_raise_decode("shift_jis", data, offset, offset + 1, "invalid lead byte", errors))
            offset += 1
            continue

        trail_offset = 0x40 if byte < 0x7F else 0x41
        leading_offset = 0x81 if lead < 0xA0 else 0xC1
        pointer = None
        if 0x40 <= byte <= 0x7E or 0x80 <= byte <= 0xFC:
            pointer = (lead - leading_offset) * 188 + byte - trail_offset
        lead = None
        lead_offset = None
        if pointer is not None and 8836 <= pointer <= 10715:
            out.append(chr(0xE000 - 8836 + pointer))
            offset += 1
            continue
        cp = values[pointer] if pointer is not None and pointer < len(values) else None
        if cp is not None:
            out.append(chr(cp))
            offset += 1
            continue
        if byte < 0x80:
            out.append(_raise_decode("shift_jis", data, offset - 1, offset, "invalid or unmapped Shift_JIS sequence", errors))
            continue
        out.append(_raise_decode("shift_jis", data, offset - 1, offset + 1, "invalid or unmapped Shift_JIS sequence", errors))
        offset += 1
    if lead is not None:
        out.append(_raise_decode("shift_jis", data, lead_offset, len(data), "incomplete Shift_JIS sequence", errors))
    return "".join(out)


def _shift_jis_reverse(values: list[int | None]) -> dict[int, int]:
    reverse: dict[int, int] = {}
    for pointer, cp in enumerate(values):
        if 8272 <= pointer <= 8835:
            continue
        if cp is not None and cp not in reverse:
            reverse[cp] = pointer
    return reverse


def encode_shift_jis(text: str, indexes: dict) -> bytes:
    values = _index(indexes, "jis0208")
    reverse = _shift_jis_reverse(values)
    out = bytearray()
    for offset, char in enumerate(text):
        cp = ord(char)
        if 0xD800 <= cp <= 0xDFFF:
            raise UnicodeEncodeError("shift_jis", text, offset, offset + 1, "surrogate is not a Unicode scalar value")
        if cp < 0x80 or cp == 0x80:
            out.append(cp)
        elif cp == 0x00A5:
            out.append(0x5C)
        elif cp == 0x203E:
            out.append(0x7E)
        elif 0xFF61 <= cp <= 0xFF9F:
            out.append(cp - 0xFF61 + 0xA1)
        elif 0xE000 <= cp <= 0xE757:
            pointer = cp - 0xE000 + 8836
            lead = pointer // 188
            leading_offset = 0x81 if lead < 0x1F else 0xC1
            trail = pointer % 188
            trail_offset = 0x40 if trail < 0x3F else 0x41
            out.extend((lead + leading_offset, trail + trail_offset))
        else:
            if cp == 0x2212:
                cp = 0xFF0D
            pointer = reverse.get(cp)
            if pointer is None:
                raise UnicodeEncodeError("shift_jis", text, offset, offset + 1, "character is not representable")
            lead = pointer // 188
            leading_offset = 0x81 if lead < 0x1F else 0xC1
            trail = pointer % 188
            trail_offset = 0x40 if trail < 0x3F else 0x41
            out.extend((lead + leading_offset, trail + trail_offset))
    return bytes(out)
