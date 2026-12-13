#!/usr/bin/env python3
"""Create a provenance-preserving inventory of the IANA Character Sets registry."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

SOURCE_URL = "https://www.iana.org/assignments/character-sets/character-sets.xml"
CSV_HEADER = [
    "Preferred MIME Name", "Registered Name", "MIBenum", "Source",
    "References", "Aliases (JSON)", "Notes"
]
REPEATED_FIELDS = {"alias", "xref", "reference", "source", "note"}


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def text_content(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def records_from_xml(xml_bytes: bytes) -> tuple[dict, list[dict]]:
    root = ET.fromstring(xml_bytes)
    metadata = {}
    for child in root:
        key = local_name(child.tag)
        if key in {"title", "updated", "registration_rule", "expert"}:
            metadata[key] = text_content(child)

    records = []
    for record in root.iter():
        if local_name(record.tag) != "record":
            continue
        fields: dict[str, list[str]] = {}
        for child in record:
            key = local_name(child.tag)
            value = text_content(child)
            if value:
                fields.setdefault(key, []).append(value)
        # IANA XML versions use both <xref> and <reference> for citations.
        preferred = first(fields, "preferred_mime_name", "preferred-mime-name")
        name = first(fields, "name", "value")
        mibenum = first(fields, "value", "mibenum") if "preferred_mime_name" in fields else first(fields, "mibenum")
        # In the current registry, <value> is MIBenum and <name> is the registered name.
        if "preferred_mime_name" in fields and "value" in fields:
            mibenum = first(fields, "value")
        aliases = fields.get("alias", [])
        sources = fields.get("source", [])
        references = fields.get("xref", []) + fields.get("reference", [])
        notes = fields.get("note", [])
        if not any((preferred, name, mibenum, aliases, sources, references, notes)):
            continue
        records.append({
            "preferred_mime_name": preferred,
            "name": name,
            "mibenum": mibenum,
            "source": sources,
            "references": references,
            "aliases": aliases,
            "notes": notes,
        })
    return metadata, records


def first(fields: dict[str, list[str]], *keys: str) -> str:
    for key in keys:
        values = fields.get(key)
        if values:
            return values[0]
    return ""


def generate(xml_path: Path, output_dir: Path) -> dict:
    raw = xml_path.read_bytes()
    metadata, records = records_from_xml(raw)
    if not records:
        raise ValueError("IANA XML parsed successfully but contained no registry records")
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "iana-character-sets.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        for item in records:
            writer.writerow([
                item["preferred_mime_name"],
                item["name"],
                item["mibenum"],
                " | ".join(item["source"]),
                " | ".join(item["references"]),
                json.dumps(item["aliases"], ensure_ascii=True, separators=(",", ":")),
                " | ".join(item["notes"]),
            ])
    manifest = {
        "dataset": "IANA Character Sets registry inventory",
        "source_url": SOURCE_URL,
        "source_file": xml_path.name,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "registry_metadata": metadata,
        "record_count": len(records),
        "csv_file": csv_path.name,
        "csv_columns": CSV_HEADER,
        "interpretation": (
            "Registry names, aliases, and MIBenum identifiers are recorded as registry metadata. "
            "Registration does not assert that this project implements a codec or has a mapping table."
        ),
        "normalization": "No alias case-folding, renaming, or alias deduplication is performed.",
    }
    (output_dir / "iana-character-sets.manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=True, sort_keys=True) + "\n",
        encoding="ascii",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", type=Path, default=Path("data/source/iana-character-sets.xml"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data/iana"))
    args = parser.parse_args()
    if args.download:
        args.xml.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "ASCII_Reencoded/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            args.xml.write_bytes(response.read())
    result = generate(args.xml, args.output_dir)
    print(json.dumps(result, indent=2, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
