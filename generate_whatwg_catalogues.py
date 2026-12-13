#!/usr/bin/env python3
"""Generate ASCII-reencoded tables for the pinned WHATWG Encoding Standard indexes."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import urllib.request

from generate_catalogue import UCD_VERSION, UCD_URL, UCD_SHA256, category_definition, parse_ucd, token

WHATWG_COMMIT = "45c90d7e46727d282aaf7794fbae60973831749b"
INDEX_URL = f"https://raw.githubusercontent.com/whatwg/encoding/{WHATWG_COMMIT}/indexes.json"
INDEX_NAMES = (
    "big5", "euc-kr", "gb18030", "gb18030-ranges", "jis0208", "jis0212",
    "ibm866", "iso-2022-jp-katakana", "iso-8859-2", "iso-8859-3",
    "iso-8859-4", "iso-8859-5", "iso-8859-6", "iso-8859-7", "iso-8859-8",
    "iso-8859-10", "iso-8859-13", "iso-8859-14", "iso-8859-15", "iso-8859-16",
    "koi8-r", "koi8-u", "macintosh", "windows-874", "windows-1250",
    "windows-1251", "windows-1252", "windows-1253", "windows-1254",
    "windows-1255", "windows-1256", "windows-1257", "windows-1258",
    "x-mac-cyrillic"
)
SINGLE_BYTE = {
    "ibm866", "iso-8859-2", "iso-8859-3", "iso-8859-4", "iso-8859-5",
    "iso-8859-6", "iso-8859-7", "iso-8859-8", "iso-8859-10",
    "iso-8859-13", "iso-8859-14", "iso-8859-15", "iso-8859-16",
    "koi8-r", "koi8-u", "macintosh", "windows-874", "windows-1250",
    "windows-1251", "windows-1252", "windows-1253", "windows-1254",
    "windows-1255", "windows-1256", "windows-1257", "windows-1258",
    "x-mac-cyrillic"
}
HEADER = ["Character", "ASCII Re-encoding", "Definition"]

def row_for(cp: int, records: dict[int, tuple[str, str]]) -> tuple[str, str]:
    name, category = records.get(cp, ("", "Cn"))
    return category_definition(cp, name, category)[0], token(cp)

def generate(index_path: Path, ucd_path: Path, output_dir: Path) -> dict:
    data = json.loads(index_path.read_text(encoding="utf-8"))
    if set(data) != set(INDEX_NAMES):
        raise ValueError("WHATWG index key set differs from the pinned expected inventory")
    records = parse_ucd(ucd_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    inventory = {}
    for index_name in INDEX_NAMES:
        values = data[index_name]
        output = output_dir / f"{index_name}.csv"
        mapped = 0
        unmapped = 0
        rows = 0
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\\n")
            writer.writerow(HEADER)
            if index_name in SINGLE_BYTE:
                for byte in range(0x80):
                    character, ascii_token = row_for(byte, records)
                    writer.writerow([character, ascii_token, f"WHATWG encoding={index_name}; byte=0x{byte:02X}; ASCII-compatible identity mapping; source revision={WHATWG_COMMIT}."])
                    rows += 1
            if index_name == "gb18030-ranges":
                for pointer, cp in values:
                    character, ascii_token = row_for(cp, records)
                    writer.writerow([character, ascii_token, f"WHATWG algorithm table=gb18030-ranges; range_pointer={pointer}; range_start=U+{cp:04X}; source revision={WHATWG_COMMIT}."])
                    mapped += 1
                    rows += 1
            else:
                for pointer, cp in enumerate(values):
                    if cp is None:
                        writer.writerow(["[UNMAPPED]", "N/A", f"WHATWG index={index_name}; pointer={pointer}; no Unicode mapping is defined at this pointer; source revision={WHATWG_COMMIT}."])
                        unmapped += 1
                    else:
                        character, ascii_token = row_for(cp, records)
                        writer.writerow([character, ascii_token, f"WHATWG index={index_name}; pointer={pointer}; Unicode code point=U+{cp:04X}; byte sequence is determined by the named encoding algorithm; source revision={WHATWG_COMMIT}."])
                        mapped += 1
                    rows += 1
        inventory[index_name] = {
            "file": output.name,
            "rows": rows,
            "mapped_entries": mapped,
            "unmapped_entries": unmapped,
            "kind": "single-byte encoding index" if index_name in SINGLE_BYTE else ("algorithmic range table" if index_name == "gb18030-ranges" else "multibyte decoder index or algorithm component"),
            "pointer_note": "A WHATWG index pointer is a logical table position, not itself a byte sequence."
        }
    import hashlib
    ucd_digest = hashlib.sha256(ucd_path.read_bytes()).hexdigest()
    if ucd_digest != UCD_SHA256:
        raise ValueError("Unicode 18.0.0 UnicodeData.txt checksum mismatch")
    manifest = {
        "project": "ASCII_Reencoded",
        "dataset": "WHATWG Encoding Standard index data",
        "whatwg_commit": WHATWG_COMMIT,
        "source_url": INDEX_URL,
        "source_file": index_path.name,
        "source_note": "Pinned immutable Git commit; index pointers are not conflated with byte sequences.",
        "unicode_version_for_character_names": UCD_VERSION,
        "unicode_data_sha256": ucd_digest,
        "columns": HEADER,
        "token_grammar": r"\\uXXXX (BMP); \\UXXXXXXXX (supplementary)",
        "indexes": inventory,
        "license": "WHATWG Encoding Standard repository: CC BY 4.0 for the work; source attribution is required."
    }
    (output_dir / "whatwg-indexes.manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n", encoding="ascii")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-file", type=Path, default=Path("data/source/whatwg-indexes.json"))
    parser.add_argument("--ucd", type=Path, default=Path("data/source/UnicodeData.txt"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data/whatwg"))
    args = parser.parse_args()
    if args.download:
        args.index_file.parent.mkdir(parents=True, exist_ok=True)
        import urllib.request
        urllib.request.urlretrieve(INDEX_URL, args.index_file)
        if not args.ucd.exists():
            urllib.request.urlretrieve(UCD_URL, args.ucd)
    result = generate(args.index_file, args.ucd, args.output_dir)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
