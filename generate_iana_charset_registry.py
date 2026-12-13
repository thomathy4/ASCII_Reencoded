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

SOURCE_URL = "https://www.iana.org/assignments/character-sets/character-sets-1.csv"
CSV_HEADER = [
    "Preferred MIME Name", "Name", "MIBenum", "Source",
    "Reference", "Aliases", "Note"
]


def read_registry(raw: bytes) -> list[list[str]]:
    import io
    text = raw.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration as exc:
        raise ValueError("IANA CSV is empty") from exc
    if header != CSV_HEADER:
        raise ValueError(f"IANA CSV header changed: expected {CSV_HEADER!r}, got {header!r}")
    rows = []
    for line_number, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"IANA CSV row {line_number} has {len(row)} fields, expected {len(CSV_HEADER)}")
        rows.append(row)
    if not rows:
        raise ValueError("IANA CSV contains no character-set records")
    return rows


def generate(source_path: Path, output_dir: Path) -> dict:
    raw = source_path.read_bytes()
    rows = read_registry(raw)
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "iana-character-sets.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        writer.writerows(rows)
    manifest = {
        "dataset": "IANA Character Sets registry inventory",
        "source_url": SOURCE_URL,
        "source_file": source_path.name,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "record_count": len(rows),
        "csv_file": csv_path.name,
        "csv_columns": CSV_HEADER,
        "interpretation": (
            "Registered charset names, MIBenum identifiers, sources, references, aliases, and notes "
            "are registry metadata. Registration does not assert that this project implements a codec "
            "or contains a mapping table."
        ),
        "normalization": "Field text and alias order are preserved; aliases are not case-folded, renamed, or deduplicated.",
    }
    (output_dir / "iana-character-sets.manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=True, sort_keys=True) + "\n",
        encoding="ascii",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/source/iana-character-sets.csv"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data/iana"))
    args = parser.parse_args()
    if args.download:
        args.source.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "ASCII_Reencoded/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            args.source.write_bytes(response.read())
    result = generate(args.source, args.output_dir)
    print(json.dumps(result, indent=2, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
