#!/usr/bin/env python3
"""Stream a three-column catalogue for every Unicode code point."""
from __future__ import annotations
import argparse, csv, hashlib, json
from pathlib import Path
import urllib.request

UCD_VERSION = "18.0.0"
UCD_URL = f"https://www.unicode.org/Public/{UCD_VERSION}/ucd/UnicodeData.txt"
UCD_SHA256 = "0736451de439ae7baf1425136617da495e09ee5afbe6e394374db7009ea08950"

def token(cp: int) -> str:
    return f"\\u{cp:04X}" if cp <= 0xFFFF else f"\\U{cp:08X}"

def noncharacter(cp: int) -> bool:
    return 0xFDD0 <= cp <= 0xFDEF or (cp & 0xFFFE) == 0xFFFE

def private_use(cp: int) -> bool:
    return (0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0xFFFFD or 0x100000 <= cp <= 0x10FFFD)

def category_definition(cp: int, name: str, category: str) -> tuple[str, str]:
    if 0xD800 <= cp <= 0xDFFF:
        return f"[SURROGATE U+{cp:04X}]", "Surrogate code point; not a Unicode scalar value or character in well-formed Unicode text."
    if noncharacter(cp):
        return f"[NONCHARACTER U+{cp:04X}]", "Unicode noncharacter; valid scalar value, permanently reserved, and not an assigned abstract character."
    if private_use(cp):
        return f"[PRIVATE-USE U+{cp:04X}]", "Private-use code point; interpretation is defined by private agreement, not by Unicode."
    if name:
        if category == "Cc":
            return f"[CONTROL U+{cp:04X}]", f"Unicode control character; name: {name}."
        # Use the pinned UCD category, not str.isprintable(), because the
        # Python runtime's Unicode database can lag behind the catalogue version.
        # Control/format/separator/mark categories are labeled; graphic categories
        # are shown as their code point's actual Unicode character.
        if category.startswith(("C", "Z", "M")):
            return f"[U+{cp:04X} {name}]", f"{name}; general category {category}."
        return chr(cp), f"{name}; general category {category}."
    return f"[UNASSIGNED U+{cp:04X}]", "Unassigned code point in the pinned Unicode Character Database version."

def parse_ucd(path: Path) -> dict[int, tuple[str, str]]:
    records = {}
    pending = None
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = line.split(";")
        cp, name, category = int(fields[0], 16), fields[1], fields[2]
        if name == "<control>" and len(fields) > 10 and fields[10]:
            name = f"<control> ({fields[10]})"
        if name.endswith(", First>"):
            pending = (cp, name, category)
            continue
        if name.endswith(", Last>") and pending:
            start, first_name, first_category = pending
            base = first_name[1:-8]
            for value in range(start, cp + 1):
                records[value] = (f"{base}-{value:04X}", first_category)
            pending = None
            continue
        records[cp] = (name, category)
    if pending:
        raise ValueError(f"unterminated UnicodeData range beginning at U+{pending[0]:04X}")
    return records

def ascii_safe(value: str) -> str:
    return value.encode("ascii", "backslashreplace").decode("ascii")

def generate(ucd: Path, output: Path, version: str = UCD_VERSION) -> dict:
    digest = hashlib.sha256(ucd.read_bytes()).hexdigest()
    if version == UCD_VERSION and digest != UCD_SHA256:
        raise ValueError(
            f"Unicode {UCD_VERSION} UnicodeData.txt SHA-256 mismatch: "
            f"expected {UCD_SHA256}, received {digest}"
        )
    records = parse_ucd(ucd)
    output.parent.mkdir(parents=True, exist_ok=True)
    counts = {}
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Character", "ASCII Re-encoding", "Definition"])
        for cp in range(0x110000):
            name, category = records.get(cp, ("", "Cn"))
            character, definition = category_definition(cp, name, category)
            if 0xD800 <= cp <= 0xDFFF: status = "surrogate"
            elif noncharacter(cp): status = "noncharacter"
            elif private_use(cp): status = "private-use"
            elif name: status = "control" if category == "Cc" else "assigned"
            else: status = "unassigned"
            counts[status] = counts.get(status, 0) + 1
            writer.writerow([character, token(cp), ascii_safe(definition)])
    manifest = {
        "project": "ASCII_Reencoded", "unicode_version": version,
        "source_url": UCD_URL if version == UCD_VERSION else "user-supplied UnicodeData.txt",
        "source_file": ucd.name, "source_sha256": digest,
        "source_sha256_expected": UCD_SHA256 if version == UCD_VERSION else None,
        "source_integrity": "verified" if version == UCD_VERSION else "not pinned",
        "catalogue_file": output.name,
        "columns": ["Character", "ASCII Re-encoding", "Definition"],
        "data_rows": 0x110000, "code_point_range": "U+0000..U+10FFFF",
        "status_counts": counts,
        "csv_encoding": "UTF-8; glyph display selected from pinned UnicodeData general categories",
        "ascii_reencoding_field": "ASCII-only",
        "token_grammar": r"\\uXXXX (BMP); \\UXXXXXXXX (supplementary)"
    }
    output.with_suffix(output.suffix + ".manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucd", type=Path, help="local UnicodeData.txt snapshot")
    parser.add_argument("--download", action="store_true", help="download pinned UnicodeData.txt")
    parser.add_argument("--output", type=Path, default=Path("data/unicode_catalogue.csv"))
    args = parser.parse_args()
    if args.download:
        source = Path("data/source/UnicodeData.txt")
        source.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(UCD_URL, source)
    elif args.ucd:
        source = args.ucd
    else:
        parser.error("choose --download or --ucd PATH")
    manifest = generate(source, args.output)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
