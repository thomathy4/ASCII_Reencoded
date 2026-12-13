#!/usr/bin/env python3
"""Generate a provenance-preserving inventory of IANA charset registrations."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import urllib.request

IANA_CSV_URL = "https://www.iana.org/assignments/character-sets/character-sets-1.csv"
IANA_PAGE_URL = "https://www.iana.org/assignments/character-sets"
IANA_LAST_UPDATED = "2026-10-02"
COLUMNS = ["Preferred MIME Name", "Name", "MIBenum", "Source", "Reference", "Aliases", "Note"]
ASCII_LABELS = {"us-ascii", "ascii", "csascii", "ansi_x3.4-1968", "iso646-us"}
WHATWG_LABEL_ALIASES = {
    "iso-8859-1": "windows-1252", "iso_8859-1:1987": "windows-1252", "latin1": "windows-1252", "l1": "windows-1252",
    "iso-8859-9": "windows-1254", "iso_8859-9:1989": "windows-1254", "latin5": "windows-1254", "l5": "windows-1254",
    "iso-8859-11": "windows-874", "iso_8859-11:2001": "windows-874", "tis-620": "windows-874"
}
WHATWG_LABELS = {
    "windows-1252",
    "windows-874", "windows-1250", "windows-1251", "windows-1253",
    "windows-1254", "windows-1255", "windows-1256", "windows-1257",
    "windows-1258", "iso-8859-2", "iso-8859-3", "iso-8859-4",
    "iso-8859-5", "iso-8859-6", "iso-8859-7", "iso-8859-8",
    "iso-8859-10", "iso-8859-13", "iso-8859-14", "iso-8859-15",
    "iso-8859-16", "koi8-r", "koi8-u", "macintosh", "x-mac-cyrillic",
    "ibm866", "shift_jis", "euc-jp", "iso-2022-jp", "euc-kr",
    "big5", "gbk", "gb18030"
}
EBCDIC_CCSIDS = {
    37, 38, 273, 274, 275, 277, 278, 280, 281, 284, 285, 290, 297,
    420, 423, 424, 500, 838, 870, 871, 880, 891, 903, 904, 905, 918,
    1025, 1026, 1047, 1097, 1112, 1122, 1123, 1130, 1132, 1137, 1140, 1141, 1142, 1143,
    1144, 1145, 1146, 1147, 1148, 1149, 1154, 1155, 1156, 1157, 1158, 1160
}

def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())

def profile_aliases(ccsid: int) -> set[str]:
    values = {
        f"ibm{ccsid}", f"ibm{ccsid:03d}", f"cp{ccsid}", f"cp{ccsid:03d}",
        f"csibm{ccsid}", f"csibm{ccsid:03d}", f"ibm{ccsid}p1001995",
        f"ibm{ccsid}p1001997", f"ibm{ccsid}p1001999"
    }
    if ccsid == 838:
        values.update({"ibm-thai", "csibmthai"})
    if ccsid >= 1000:
        values.update({f"ibm0{ccsid}", f"cp0{ccsid}", f"csibm0{ccsid}"})
    return {normalize(value) for value in values}

def classify_row(row: dict[str, str], ebcdic_profiles: dict | None = None) -> tuple[str, str]:
    names = [row.get("Preferred MIME Name", ""), row.get("Name", "")]
    names.extend(row.get("Aliases", "").splitlines())
    normalized = {normalize(name.strip()) for name in names if name.strip()}
    if any(normalize(label) in normalized for label in ASCII_LABELS):
        return "ASCII core profile present", "US-ASCII / historical ASCII"
    for alias, target in WHATWG_LABEL_ALIASES.items():
        if normalize(alias) in normalized:
            return "WHATWG alias to windows-1252; not a separate ISO-8859-1 mapping", target
    for label in WHATWG_LABELS:
        if normalize(label) in normalized:
            return "WHATWG mapping/profile present", label
    profiles = ebcdic_profiles or {}
    for key, profile in profiles.items():
        ccsid = profile.get("ccsid")
        if ccsid is None:
            continue
        if normalized.intersection(profile_aliases(int(ccsid))):
            return "ICU EBCDIC single-byte profile present", profile.get("profile", f"CCSID {ccsid}")
    for ccsid in EBCDIC_CCSIDS:
        if normalized.intersection(profile_aliases(ccsid)):
            return "IBM EBCDIC profile candidate; compare exact ICU edition", f"CCSID {ccsid}"
    return "registry entry only; mapping not yet implemented", ""

def generate(csv_path: Path, output_dir: Path, ebcdic_manifest_path: Path | None = None) -> dict:
    ebcdic_profiles = {}
    if ebcdic_manifest_path and ebcdic_manifest_path.exists():
        ebcdic_profiles = json.loads(ebcdic_manifest_path.read_text(encoding="utf-8")).get("profiles", {})
    rows = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("IANA CSV has no header")
        missing = set(COLUMNS) - set(reader.fieldnames)
        if missing:
            raise ValueError(f"IANA CSV missing columns: {sorted(missing)}")
        for row in reader:
            status, profile = classify_row(row, ebcdic_profiles)
            item = {column: row.get(column, "") for column in COLUMNS}
            item["Coverage Status"] = status
            item["Implemented Profile"] = profile
            rows.append(item)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_csv = output_dir / "iana_charset_registry.csv"
    output_columns = COLUMNS + ["Coverage Status", "Implemented Profile"]
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=output_columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    status_counts = {}
    for row in rows:
        status_counts[row["Coverage Status"]] = status_counts.get(row["Coverage Status"], 0) + 1
    manifest = {
        "project": "ASCII_Reencoded",
        "dataset": "IANA Character Set Registrations",
        "source_url": IANA_CSV_URL,
        "registry_page": IANA_PAGE_URL,
        "registry_last_updated": IANA_LAST_UPDATED,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": csv_path.name,
        "source_sha256": digest,
        "output_file": output_csv.name,
        "source_columns": COLUMNS,
        "output_columns": output_columns,
        "data_rows": len(rows),
        "coverage_counts": status_counts,
        "interpretation": "IANA names, MIBenum values, sources, references, and aliases are registry metadata; a registration does not itself supply a complete byte mapping or executable codec."
    }
    (output_dir / "iana-registry.manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path("data/source/character-sets-1.csv"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--ebcdic-manifest", type=Path, default=Path("data/ebcdic/ebcdic-profiles.manifest.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/iana"))
    args = parser.parse_args()
    if args.download:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(IANA_CSV_URL, args.csv)
    manifest = generate(args.csv, args.output_dir, args.ebcdic_manifest)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
