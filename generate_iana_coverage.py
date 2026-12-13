#!/usr/bin/env python3
"""Classify IANA charset registrations against implemented codec profiles."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ASCII_LABELS = {"us-ascii", "ascii", "csascii", "ansi_x3.4-1968", "iso646-us"}
WHATWG_LABEL_ALIASES = {
    "iso-8859-1": "windows-1252", "iso_8859-1:1987": "windows-1252",
    "latin1": "windows-1252", "l1": "windows-1252",
    "iso-8859-9": "windows-1254", "iso_8859-9:1989": "windows-1254",
    "latin5": "windows-1254", "l5": "windows-1254",
    "iso-8859-11": "windows-874", "iso_8859-11:2001": "windows-874",
    "tis-620": "windows-874",
}
WHATWG_LABELS = {
    "windows-1252", "windows-874", "windows-1250", "windows-1251",
    "windows-1253", "windows-1254", "windows-1255", "windows-1256",
    "windows-1257", "windows-1258", "iso-8859-2", "iso-8859-3",
    "iso-8859-4", "iso-8859-5", "iso-8859-6", "iso-8859-7",
    "iso-8859-8", "iso-8859-10", "iso-8859-13", "iso-8859-14",
    "iso-8859-15", "iso-8859-16", "koi8-r", "koi8-u", "macintosh",
    "x-mac-cyrillic", "ibm866", "shift_jis", "euc-jp",
    "iso-2022-jp", "euc-kr", "big5", "gbk", "gb18030"
}
EBCDIC_CCSIDS = {
    37, 38, 273, 274, 275, 277, 278, 280, 281, 284, 285, 290, 297,
    420, 423, 424, 500, 838, 870, 871, 880, 891, 903, 904, 905, 918,
    924, 1025, 1026, 1047, 1097, 1112, 1122, 1123, 1130, 1132, 1137,
    1140, 1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1149,
    1153, 1154, 1155, 1156, 1157, 1158, 1160, 1164
}
REGISTRY_COLUMNS = ["Preferred MIME Name", "Name", "MIBenum", "Source", "Reference", "Aliases", "Note"]
OUTPUT_COLUMNS = ["Preferred MIME Name", "Name", "MIBenum", "Coverage Status", "Implemented Profile"]

def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())

def profile_aliases(ccsid: int) -> set[str]:
    values = {
        f"ibm{ccsid}", f"ibm{ccsid:03d}", f"cp{ccsid}", f"cp{ccsid:03d}",
        f"csibm{ccsid}", f"csibm{ccsid:03d}", f"ibm{ccsid}p1001995",
        f"ibm{ccsid}p1001997", f"ibm{ccsid}p1001999"
    }
    if ccsid >= 1000:
        values.update({f"ibm0{ccsid}", f"cp0{ccsid}", f"csibm0{ccsid}"})
    if ccsid == 838:
        values.update({"ibm-thai", "csibmthai"})
    return {normalize(value) for value in values}

def classify_row(row: dict[str, str], ebcdic_profiles: dict | None = None, icu_profiles: dict | None = None) -> tuple[str, str]:
    names = [row.get("Preferred MIME Name", ""), row.get("Name", "")]
    names.extend(row.get("Aliases", "").splitlines())
    normalized = {normalize(name.strip()) for name in names if name.strip()}
    if any(normalize(label) in normalized for label in ASCII_LABELS):
        return "ASCII core profile present", "US-ASCII / historical ASCII"
    for alias, target in WHATWG_LABEL_ALIASES.items():
        if normalize(alias) in normalized:
            return "WHATWG alias to another implemented profile", target
    for label in WHATWG_LABELS:
        if normalize(label) in normalized:
            return "WHATWG mapping/profile present", label
    profiles = ebcdic_profiles or {}
    for profile in profiles.values():
        ccsid = profile.get("ccsid")
        if ccsid is not None and normalized.intersection(profile_aliases(int(ccsid))):
            return "ICU EBCDIC single-byte profile present", profile.get("profile", f"CCSID {ccsid}")
    non_ebcdic_matches = []
    for profile in (icu_profiles or {}).values():
        labels = [profile.get("profile", "")]
        labels.extend(profile.get("aliases", []))
        if normalized.intersection({normalize(label) for label in labels if label}):
            non_ebcdic_matches.append(profile.get("profile", "unnamed ICU profile"))
    non_ebcdic_matches = sorted(set(non_ebcdic_matches))
    if len(non_ebcdic_matches) == 1:
        return "ICU non-EBCDIC single-byte profile present", non_ebcdic_matches[0]
    if len(non_ebcdic_matches) > 1:
        return "multiple ICU non-EBCDIC single-byte profiles match", "; ".join(non_ebcdic_matches)
    for ccsid in EBCDIC_CCSIDS:
        if normalized.intersection(profile_aliases(ccsid)):
            return "IBM EBCDIC candidate; exact mapping not included", f"CCSID {ccsid}"
    return "registry entry only; mapping not yet implemented", ""

def generate(registry_path: Path, output_dir: Path, ebcdic_manifest_path: Path | None = None, icu_manifest_path: Path | None = None) -> dict:
    profiles = {}
    if ebcdic_manifest_path and ebcdic_manifest_path.exists():
        profiles = json.loads(ebcdic_manifest_path.read_text(encoding="utf-8")).get("profiles", {})
    icu_profiles = {}
    if icu_manifest_path and icu_manifest_path.exists():
        icu_profiles = json.loads(icu_manifest_path.read_text(encoding="utf-8")).get("profiles", {})
    rows = []
    with registry_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != REGISTRY_COLUMNS:
            raise ValueError(f"IANA registry columns changed: {reader.fieldnames!r}")
        for row in reader:
            status, profile = classify_row(row, profiles, icu_profiles)
            rows.append({
                "Preferred MIME Name": row.get("Preferred MIME Name", ""),
                "Name": row.get("Name", ""),
                "MIBenum": row.get("MIBenum", ""),
                "Coverage Status": status,
                "Implemented Profile": profile,
            })
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "iana-coverage.csv"
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    status_counts = {}
    for row in rows:
        status_counts[row["Coverage Status"]] = status_counts.get(row["Coverage Status"], 0) + 1
    manifest = {
        "dataset": "IANA charset implementation coverage cross-reference",
        "registry_file": registry_path.name,
        "registry_sha256": hashlib.sha256(registry_path.read_bytes()).hexdigest(),
        "ebcdic_manifest": str(ebcdic_manifest_path) if ebcdic_manifest_path else None,
        "ebcdic_manifest_sha256": hashlib.sha256(ebcdic_manifest_path.read_bytes()).hexdigest() if ebcdic_manifest_path and ebcdic_manifest_path.exists() else None,
        "icu_single_byte_manifest": str(icu_manifest_path) if icu_manifest_path else None,
        "icu_single_byte_manifest_sha256": hashlib.sha256(icu_manifest_path.read_bytes()).hexdigest() if icu_manifest_path and icu_manifest_path.exists() else None,
        "output_file": output.name,
        "output_columns": OUTPUT_COLUMNS,
        "record_count": len(rows),
        "coverage_counts": status_counts,
        "policy": "Registry registration and alias do not establish mapping equivalence; statuses report only explicit project implementations or candidates."
    }
    (output_dir / "iana-coverage.manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=Path("data/iana/iana-character-sets.csv"))
    parser.add_argument("--ebcdic-manifest", type=Path, default=Path("data/ebcdic/ebcdic-profiles.manifest.json"))
    parser.add_argument("--icu-manifest", type=Path, default=Path("data/icu-single-byte/icu-single-byte-profiles.manifest.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/iana"))
    args = parser.parse_args()
    manifest = generate(args.registry, args.output_dir, args.ebcdic_manifest, args.icu_manifest)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
