#!/usr/bin/env python3
"""Generate reproducible 256-byte catalogues for pinned ICU non-EBCDIC SBCS profiles."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from generate_catalogue import UCD_VERSION, UCD_URL, UCD_SHA256, category_definition, parse_ucd, token
from generate_ebcdic_catalogues import ICU_COMMIT, MAPPINGS_BASE, HEADER, parse_ucm

TREE_URL = f"https://api.github.com/repos/unicode-org/icu/git/trees/{ICU_COMMIT}?recursive=1"
MAPPINGS_PREFIX = "icu4c/source/data/mappings/"
USER_AGENT = "ASCII_Reencoded/1.0"


def request_bytes(url: str) -> bytes:
    """Fetch a pinned source, falling back to jsDelivr when GitHub rate-limits raw URLs."""
    candidates = [url]
    raw_prefix = "https://raw.githubusercontent.com/"
    if url.startswith(raw_prefix):
        parts = url[len(raw_prefix):].split("/", 3)
        if len(parts) == 4:
            owner, repository, commit, path = parts
            candidates.append(f"https://cdn.jsdelivr.net/gh/{owner}/{repository}@{commit}/{path}")
    last_error = None
    for candidate in candidates:
        for attempt in range(3):
            request = urllib.request.Request(
                candidate,
                headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    return response.read()
            except urllib.error.HTTPError as exc:
                last_error = exc
                if candidate == url and exc.code in (403, 429) and len(candidates) > 1:
                    break
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                    raise
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                try:
                    delay = min(float(retry_after), 30.0) if retry_after else float(2 ** attempt)
                except ValueError:
                    delay = float(2 ** attempt)
                time.sleep(delay)
    if last_error:
        raise last_error
    raise RuntimeError(f"No source URL candidates for {url}")


def discover_sources() -> tuple[list[str], str]:
    tree_bytes = request_bytes(TREE_URL)
    payload = json.loads(tree_bytes.decode("utf-8"))
    if payload.get("sha") != ICU_COMMIT:
        raise ValueError("ICU tree response did not match the pinned commit")
    if payload.get("truncated"):
        raise ValueError("ICU Git tree response was truncated; refusing an incomplete inventory")
    names = sorted(
        item["path"].split("/")[-1]
        for item in payload.get("tree", [])
        if item.get("type") == "blob"
        and item.get("path", "").startswith(MAPPINGS_PREFIX)
        and item.get("path", "").endswith(".ucm")
    )
    if not names:
        raise ValueError("No UCM mapping sources were found in the pinned ICU tree")
    return names, hashlib.sha256(tree_bytes).hexdigest()


def download_one(source_dir: Path, file_name: str) -> dict:
    destination = source_dir / file_name
    url = MAPPINGS_BASE + file_name
    if destination.exists():
        return {"file": file_name, "status": "cached"}
    try:
        content = request_bytes(url)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"file": file_name, "source_url": url, "http_status": 404, "status": "missing_at_pinned_commit"}
        raise
    destination.write_bytes(content)
    return {"file": file_name, "status": "downloaded"}


def download_sources(source_dir: Path, file_names: list[str]) -> list[dict]:
    source_dir.mkdir(parents=True, exist_ok=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(download_one, source_dir, name) for name in file_names]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    return sorted(results, key=lambda item: item["file"])


def profile_key(file_name: str) -> str:
    stem = Path(file_name).stem
    key = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_").lower()
    if not key:
        raise ValueError(f"Cannot form a stable profile key from {file_name!r}")
    return key


def generate(source_dir: Path, ucd_path: Path, output_dir: Path, file_names: list[str],
             inventory_sha256: str | None = None, source_status: list[dict] | None = None) -> dict:
    ucd_digest = hashlib.sha256(ucd_path.read_bytes()).hexdigest()
    if ucd_digest != UCD_SHA256:
        raise ValueError("Unicode 18.0.0 UnicodeData.txt checksum mismatch")
    records = parse_ucd(ucd_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    profiles = {}
    skipped = []
    missing = [item for item in (source_status or []) if item.get("http_status") == 404]
    for file_name in sorted(set(file_names)):
        source = source_dir / file_name
        if not source.is_file():
            missing.append({"file": file_name, "source_url": MAPPINGS_BASE + file_name, "status": "not present in downloaded pinned source set"})
            continue
        try:
            parsed = parse_ucm(source, required_family=None)
        except ValueError as exc:
            if "non-single-byte mapping encountered in SBCS profile" not in str(exc):
                raise
            skipped.append({
                "file": file_name,
                "reason": "contains multi-byte mapping entries despite mb_cur_max=1; not a 256-position single-byte profile",
            })
            continue
        if not parsed["eligible"]:
            skipped.append({"file": file_name, "reason": f"not single-byte (mb_cur_max={parsed['mb_cur_max']})"})
            continue
        if parsed["family"].upper() == "EBCDIC" or "EBCDIC" in file_name.upper() or "EBCDIC" in parsed["code_set_name"].upper():
            skipped.append({"file": file_name, "reason": "EBCDIC profile is catalogued separately"})
            continue
        key = profile_key(file_name)
        if key in profiles:
            raise ValueError(f"Profile key collision: {key}")
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        encoder_by_byte = {}
        for cp, byte in parsed["encode"].items():
            encoder_by_byte.setdefault(byte, []).append((cp, parsed["encode_flags"][cp]))
        for cp, byte in parsed["fallback"].items():
            encoder_by_byte.setdefault(byte, []).append((cp, 1))
        for cp, byte in parsed["always_fallback"].items():
            encoder_by_byte.setdefault(byte, []).append((cp, 1))
        csv_name = f"profile_{key}.csv"
        json_name = f"profile_{key}.json"
        with (output_dir / csv_name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(HEADER)
            for byte, cp in enumerate(parsed["decode"]):
                if cp is None:
                    character, ascii_token = f"[UNMAPPED BYTE 0x{byte:02X}]", "N/A"
                    extras = encoder_by_byte.get(byte, [])
                    extra_text = "; encoder-only mapping(s): " + ", ".join(f"U+{item:04X} flag={flag}" for item, flag in extras) if extras else ""
                    detail = f"ICU profile={parsed['code_set_name']}; family={parsed['family'] or 'unspecified'}; source byte=0x{byte:02X}; no decoder mapping{extra_text}."
                else:
                    name, category = records.get(cp, ("", "Cn"))
                    character, _ = category_definition(cp, name, category)
                    ascii_token = token(cp)
                    flag = parsed["decode_flags"][byte]
                    mapping_type = "roundtrip" if flag == 0 else "reverse-fallback"
                    extras = [item for item in encoder_by_byte.get(byte, []) if item[0] != cp]
                    extra_text = "; additional encoder mapping(s): " + ", ".join(f"U+{item:04X} flag={flag}" for item, flag in extras) if extras else ""
                    detail = f"ICU profile={parsed['code_set_name']}; family={parsed['family'] or 'unspecified'}; source byte=0x{byte:02X}; mapping={mapping_type}; Unicode=U+{cp:04X}{extra_text}."
                writer.writerow([character, ascii_token, detail.encode("ascii", "backslashreplace").decode("ascii")])
        profile_json = {
            "profile": parsed["code_set_name"],
            "family": parsed["family"],
            "icu_commit": ICU_COMMIT,
            "source_file": file_name,
            "source_url": MAPPINGS_BASE + file_name,
            "source_sha256": digest,
            "byte_to_unicode": parsed["decode"],
            "byte_mapping_flags": parsed["decode_flags"],
            "unicode_to_byte": {f"{cp:06X}": byte for cp, byte in sorted(parsed["encode"].items())},
            "unicode_to_byte_flags": {f"{cp:06X}": flag for cp, flag in sorted(parsed["encode_flags"].items())},
            "fallback_unicode_to_byte": {f"{cp:06X}": byte for cp, byte in sorted(parsed["fallback"].items())},
            "always_fallback_unicode_to_byte": {f"{cp:06X}": byte for cp, byte in sorted(parsed["always_fallback"].items())},
            "aliases": parsed["aliases"],
            "counts": parsed["counts"],
        }
        (output_dir / json_name).write_text(json.dumps(profile_json, indent=2, sort_keys=True) + "\n", encoding="ascii")
        profiles[key] = {
            "profile": parsed["code_set_name"],
            "family": parsed["family"],
            "source_file": file_name,
            "source_url": MAPPINGS_BASE + file_name,
            "source_sha256": digest,
            "csv_file": csv_name,
            "codec_file": json_name,
            "mapped_bytes": sum(cp is not None for cp in parsed["decode"]),
            "unmapped_bytes": sum(cp is None for cp in parsed["decode"]),
            "counts": parsed["counts"],
            "aliases": parsed["aliases"],
        }
    manifest = {
        "project": "ASCII_Reencoded",
        "dataset": "ICU non-EBCDIC single-byte UCM mapping profiles",
        "icu_commit": ICU_COMMIT,
        "icu_tree_url": TREE_URL,
        "icu_tree_sha256": inventory_sha256,
        "source_file_count": len(set(file_names)),
        "unicode_version_for_character_display": UCD_VERSION,
        "unicode_data_sha256": ucd_digest,
        "columns": HEADER,
        "data_rows_per_profile": 256,
        "mapping_policy": {
            "decoder": "UCM |0 roundtrip and |3 reverse-fallback mappings",
            "encoder": "UCM |0 roundtrip and |4 good one-way mappings",
            "optional_fallback": "UCM |1 non-private-use mappings are opt-in",
            "private_use_fallback": "UCM |1 private-use mappings are preserved separately",
            "subchar": "UCM |2 substitution mappings are excluded from character mappings",
        },
        "profiles": profiles,
        "skipped": skipped,
        "missing_sources": sorted(missing, key=lambda item: item["file"]),
    }
    (output_dir / "icu-single-byte-profiles.manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=Path("data/source/icu-single-byte"))
    parser.add_argument("--ucd", type=Path, default=Path("data/source/UnicodeData.txt"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data/icu-single-byte"))
    args = parser.parse_args()
    if args.download:
        names, inventory_digest = discover_sources()
        statuses = download_sources(args.source_dir, names)
        if not args.ucd.exists():
            args.ucd.parent.mkdir(parents=True, exist_ok=True)
            request = urllib.request.Request(UCD_URL, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=90) as response:
                args.ucd.write_bytes(response.read())
    else:
        names = sorted(path.name for path in args.source_dir.glob("*.ucm"))
        inventory_digest = None
        statuses = [{"file": name, "status": "local"} for name in names]
    if not args.ucd.exists():
        raise FileNotFoundError(f"UnicodeData.txt not found: {args.ucd}; use --download")
    manifest = generate(args.source_dir, args.ucd, args.output_dir, names, inventory_digest, statuses)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
