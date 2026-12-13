#!/usr/bin/env python3
"""Generate exhaustive UTF-8/16/32 byte-sequence catalogues for Unicode scalars."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

from generate_catalogue import UCD_VERSION, UCD_URL, UCD_SHA256, category_definition, parse_ucd, token

ENCODINGS = {
    "utf-8": "utf-8",
    "utf-16be": "utf-16-be",
    "utf-16le": "utf-16-le",
    "utf-32be": "utf-32-be",
    "utf-32le": "utf-32-le",
}
HEADER = ["Character", "ASCII Re-encoding", "Definition"]
SCALAR_COUNT = 1_112_064
CODE_POINT_COUNT = 1_114_112

def byte_sequence(cp: int, encoding: str) -> bytes:
    if encoding not in ENCODINGS:
        raise ValueError(f"unsupported encoding: {encoding}")
    if not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
        raise ValueError(f"U+{cp:04X} is not a Unicode scalar value")
    return chr(cp).encode(ENCODINGS[encoding], errors="strict")

def scheme_metadata() -> dict:
    return {
        "unicode_version": UCD_VERSION,
        "encoding_forms": ["UTF-8", "UTF-16", "UTF-32"],
        "encoding_schemes": {
            "UTF-8": {"byte_order": "not applicable", "bom_prefix": "EF BB BF (optional signature; not part of UTF-8 encoding form)"},
            "UTF-16": {"byte_order": "identified by BOM when present; otherwise external convention required", "bom_prefixes": {"BE": "FE FF", "LE": "FF FE"}},
            "UTF-16BE": {"byte_order": "big-endian", "bom": "not part of scheme"},
            "UTF-16LE": {"byte_order": "little-endian", "bom": "not part of scheme"},
            "UTF-32": {"byte_order": "identified by BOM when present; otherwise external convention required", "bom_prefixes": {"BE": "00 00 FE FF", "LE": "FF FE 00 00"}},
            "UTF-32BE": {"byte_order": "big-endian", "bom": "not part of scheme"},
            "UTF-32LE": {"byte_order": "little-endian", "bom": "not part of scheme"}
        },
        "catalogue_files": {name: f"{name}.csv" for name in ENCODINGS},
        "data_rows_per_file": CODE_POINT_COUNT,
        "scalar_rows_per_file": SCALAR_COUNT,
        "surrogate_rows_per_file": 2048,
        "columns": HEADER,
        "token_grammar": r"\\uXXXX (BMP); \\UXXXXXXXX (supplementary)",
        "byte_representation": "uppercase hexadecimal octets separated by single spaces",
        "invalid_positions": "surrogate code points are listed but explicitly marked NOT ENCODABLE"
    }

def generate(ucd_path: Path, output_dir: Path) -> dict:
    records = parse_ucd(ucd_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    handles = {}
    writers = {}
    try:
        for name in ENCODINGS:
            path = output_dir / f"{name}.csv"
            handle = path.open("w", encoding="utf-8", newline="")
            handles[name] = handle
            writers[name] = csv.writer(handle, lineterminator="\\n")
            writers[name].writerow(HEADER)
            counts[name] = {"rows": 0, "encodable": 0, "surrogate": 0}
        for cp in range(CODE_POINT_COUNT):
            name, category = records.get(cp, ("", "Cn"))
            character, definition = category_definition(cp, name, category)
            encoded = not (0xD800 <= cp <= 0xDFFF)
            for encoding, writer in writers.items():
                if encoded:
                    octets = " ".join(f"{byte:02X}" for byte in byte_sequence(cp, encoding))
                    detail = f"{encoding.upper()} octets={octets}; {definition}"
                    counts[encoding]["encodable"] += 1
                else:
                    detail = f"{encoding.upper()} octets=NOT ENCODABLE; surrogate code point is not a Unicode scalar value."
                    counts[encoding]["surrogate"] += 1
                writer.writerow([character, token(cp), detail.encode("ascii", "backslashreplace").decode("ascii")])
                counts[encoding]["rows"] += 1
    finally:
        for handle in handles.values():
            handle.close()
    manifest = scheme_metadata()
    manifest.update({
        "source_url": UCD_URL,
        "source_file": ucd_path.name,
        "source_sha256": __import__("hashlib").sha256(ucd_path.read_bytes()).hexdigest(),
        "source_sha256_expected": UCD_SHA256,
        "source_integrity": "verified" if __import__("hashlib").sha256(ucd_path.read_bytes()).hexdigest() == UCD_SHA256 else "mismatch",
        "counts": counts
    })
    if manifest["source_integrity"] != "verified":
        raise ValueError("Unicode 18.0.0 source checksum mismatch")
    (output_dir / "utf-schemes.manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n", encoding="ascii")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucd", type=Path, default=Path("data/source/UnicodeData.txt"))
    parser.add_argument("--download-ucd", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data/utf"))
    args = parser.parse_args()
    if args.download_ucd:
        args.ucd.parent.mkdir(parents=True, exist_ok=True)
        import urllib.request
        urllib.request.urlretrieve(UCD_URL, args.ucd)
    result = generate(args.ucd, args.output_dir)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
