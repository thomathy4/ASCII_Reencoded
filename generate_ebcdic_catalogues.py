#!/usr/bin/env python3
"""Generate per-byte EBCDIC catalogues from pinned ICU UCM single-byte profiles."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
import time
from pathlib import Path
import urllib.error
import urllib.request

from generate_catalogue import UCD_VERSION, UCD_URL, UCD_SHA256, category_definition, parse_ucd, token

ICU_COMMIT = "664a72ac0b2d9e2b7682781d339842fce6494fe3"
MAPPINGS_BASE = f"https://raw.githubusercontent.com/unicode-org/icu/{ICU_COMMIT}/icu4c/source/data/mappings/"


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
            request = urllib.request.Request(candidate, headers={"User-Agent": "ASCII_Reencoded/1.0"})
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
UCM_LIST_URL = MAPPINGS_BASE + "ucmebcdic.mk"
UCM_PATTERN = re.compile(r"ibm-[0-9]+_[A-Z0-9-]+\.ucm")
CHARMAP_PATTERN = re.compile(r"^<U([0-9A-Fa-f]{1,6})>\s+((?:\\x[0-9A-Fa-f]{2})+)\s+\|([0-4])\s*$")
HEADER = ["Character", "ASCII Re-encoding", "Definition"]
IBM_DESCRIPTIONS = {
    37: "USA, Canada and related Latin EBCDIC",
    273: "Austria and Germany EBCDIC",
    277: "Denmark and Norway EBCDIC",
    278: "Finland and Sweden EBCDIC",
    280: "Italy EBCDIC",
    284: "Spain and Latin America EBCDIC",
    285: "United Kingdom EBCDIC",
    297: "France EBCDIC",
    420: "Arabic EBCDIC",
    424: "Hebrew EBCDIC",
    500: "International EBCDIC",
    838: "Thai host EBCDIC",
    870: "Latin-2 multilingual EBCDIC",
    871: "Iceland EBCDIC",
    1025: "Cyrillic multilingual EBCDIC",
    1026: "Turkish Latin-5 EBCDIC",
    1047: "Latin-1 Open Systems EBCDIC",
    1112: "Baltic multilingual EBCDIC",
    1122: "Estonian EBCDIC",
    1123: "Ukrainian Cyrillic EBCDIC",
    1140: "USA and Canada EBCDIC with Euro",
    1141: "Austria and Germany EBCDIC with Euro",
    1142: "Denmark and Norway EBCDIC with Euro",
    1143: "Finland and Sweden EBCDIC with Euro",
    1144: "Italy EBCDIC with Euro",
    1145: "Spain and Latin America EBCDIC with Euro",
    1146: "United Kingdom EBCDIC with Euro",
    1147: "France EBCDIC with Euro",
    1148: "International EBCDIC with Euro",
    1149: "Iceland EBCDIC with Euro",
    1154: "Cyrillic multilingual EBCDIC with Euro",
    1155: "Turkish Latin-5 EBCDIC with Euro",
    1156: "Baltic multilingual EBCDIC with Euro",
    1157: "Estonian EBCDIC with Euro",
    1158: "Ukrainian Cyrillic EBCDIC with Euro",
    1160: "Thai host EBCDIC with Euro",
}

def get_header(text: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}\s+(.+?)\s*$", text, re.MULTILINE)
    if not match:
        return None
    value = match.group(1).strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value

def parse_ucm(path: Path, required_family: str | None = "EBCDIC") -> dict:
    text = path.read_text(encoding="ascii")
    code_set_name = get_header(text, "<code_set_name>") or path.stem
    mb_cur_max = int(get_header(text, "<mb_cur_max>") or "0")
    family = get_header(text, "<icu:charsetFamily>") or ""
    aliases = re.findall(r'^<icu:alias>\s+"([^"]+)"', text, re.MULTILINE)
    if mb_cur_max != 1 or (required_family is not None and family.strip('"') != required_family):
        return {"eligible": False, "code_set_name": code_set_name, "mb_cur_max": mb_cur_max, "family": family}
    decode = [None] * 256
    decode_flags = [None] * 256
    encode = {}
    encode_flags = {}
    fallback = {}
    always_fallback = {}
    counts = {"roundtrip": 0, "fallback": 0, "subchar": 0, "reverse_fallback": 0, "good_one_way": 0, "duplicate_encode": 0}
    in_charmap = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "CHARMAP":
            in_charmap = True
            continue
        if stripped == "END CHARMAP":
            break
        if not in_charmap:
            continue
        match = CHARMAP_PATTERN.match(stripped)
        if not match:
            continue
        cp = int(match.group(1), 16)
        byte_values = bytes(int(value, 16) for value in re.findall(r"\\x([0-9A-Fa-f]{2})", match.group(2)))
        flag = int(match.group(3))
        if len(byte_values) != 1:
            raise ValueError(f"{path.name}: non-single-byte mapping encountered in SBCS profile")
        byte = byte_values[0]
        if flag == 0:
            counts["roundtrip"] += 1
        elif flag == 1:
            counts["fallback"] += 1
        elif flag == 2:
            counts["subchar"] += 1
        elif flag == 3:
            counts["reverse_fallback"] += 1
        elif flag == 4:
            counts["good_one_way"] += 1
        if flag in (0, 3):
            if decode[byte] is not None and decode[byte] != cp:
                raise ValueError(f"{path.name}: conflicting decoder mappings for byte 0x{byte:02X}")
            if decode[byte] is None or (decode_flags[byte] == 3 and flag == 0):
                decode[byte] = cp
                decode_flags[byte] = flag
        if flag in (0, 4):
            if cp in encode:
                counts["duplicate_encode"] += 1
                if encode_flags[cp] == 4 and flag == 0:
                    encode[cp] = byte
                    encode_flags[cp] = flag
            else:
                encode[cp] = byte
                encode_flags[cp] = flag
        elif flag == 1:
            if (0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0xFFFFD or 0x100000 <= cp <= 0x10FFFD):
                if cp not in always_fallback:
                    always_fallback[cp] = byte
            elif cp not in fallback:
                fallback[cp] = byte
    return {
        "eligible": True,
        "code_set_name": code_set_name,
        "mb_cur_max": mb_cur_max,
        "family": family.strip('"'),
        "aliases": aliases,
        "decode": decode,
        "decode_flags": decode_flags,
        "encode": encode,
        "encode_flags": encode_flags,
        "fallback": fallback,
        "always_fallback": always_fallback,
        "counts": counts,
    }

def partition_sources(source_dir: Path, file_names: list[str]) -> tuple[list[str], list[dict]]:
    """Separate available pinned source files from names absent at that commit."""
    available = []
    missing = []
    for file_name in sorted(set(file_names)):
        if (source_dir / file_name).is_file():
            available.append(file_name)
        else:
            missing.append({
                "file": file_name,
                "source_url": MAPPINGS_BASE + file_name,
                "status": "not present in the pinned ICU source tree",
            })
    return available, missing


def download_sources(source_dir: Path, file_names: list[str]) -> tuple[list[str], list[dict]]:
    """Download available pinned UCM files; record HTTP 404s instead of aborting."""
    source_dir.mkdir(parents=True, exist_ok=True)
    missing = []
    for file_name in sorted(set(file_names)):
        destination = source_dir / file_name
        if destination.exists():
            continue
        url = MAPPINGS_BASE + file_name
        try:
            destination.write_bytes(request_bytes(url))
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
            missing.append({
                "file": file_name,
                "source_url": url,
                "http_status": exc.code,
                "status": "not present in the pinned ICU source tree",
            })
    available, absent = partition_sources(source_dir, file_names)
    by_name = {item["file"]: item for item in missing}
    for item in absent:
        by_name.setdefault(item["file"], item)
    return available, list(by_name.values())


def generate(source_dir: Path, ucd_path: Path, output_dir: Path, file_names: list[str], missing_sources: list[dict] | None = None) -> dict:
    ucd_digest = hashlib.sha256(ucd_path.read_bytes()).hexdigest()
    if ucd_digest != UCD_SHA256:
        raise ValueError("Unicode 18.0.0 UnicodeData.txt checksum mismatch")
    records = parse_ucd(ucd_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    profiles = {}
    skipped = []
    for file_name in sorted(set(file_names)):
        source = source_dir / file_name
        parsed = parse_ucm(source)
        if not parsed["eligible"]:
            skipped.append({"file": file_name, "reason": f"not single-byte EBCDIC (mb_cur_max={parsed['mb_cur_max']}, family={parsed['family']})"})
            continue
        match = re.match(r"ibm-(\d+)_", parsed["code_set_name"], re.IGNORECASE)
        ccsid = int(match.group(1)) if match else None
        profile_key = f"{ccsid:04d}" if ccsid is not None else re.sub(r"[^A-Za-z0-9]+", "_", parsed["code_set_name"]).strip("_")
        ucm_digest = hashlib.sha256(source.read_bytes()).hexdigest()
        encoder_by_byte = {}
        for cp, byte in parsed["encode"].items():
            encoder_by_byte.setdefault(byte, []).append((cp, parsed["encode_flags"][cp]))
        for cp, byte in parsed["fallback"].items():
            encoder_by_byte.setdefault(byte, []).append((cp, 1))
        for cp, byte in parsed["always_fallback"].items():
            encoder_by_byte.setdefault(byte, []).append((cp, 1))
        csv_path = output_dir / f"ccsid_{profile_key}.csv"
        json_path = output_dir / f"ccsid_{profile_key}.json"
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(HEADER)
            for byte, cp in enumerate(parsed["decode"]):
                if cp is None:
                    character = f"[UNMAPPED BYTE 0x{byte:02X}]"
                    ascii_token = "N/A"
                    extra = encoder_by_byte.get(byte, [])
                    extra_text = "; encoder-only mapping(s): " + ", ".join(f"U+{cp:04X} flag={flag}" for cp, flag in extra) if extra else ""
                    detail = f"ICU profile={parsed['code_set_name']}; CCSID={ccsid if ccsid is not None else 'not assigned'}; source byte=0x{byte:02X}; no decoder mapping{extra_text}."
                else:
                    name, category = records.get(cp, ("", "Cn"))
                    character, _ = category_definition(cp, name, category)
                    ascii_token = token(cp)
                    flag = parsed["decode_flags"][byte]
                    mapping_type = "roundtrip" if flag == 0 else "reverse-fallback"
                    extra = [item for item in encoder_by_byte.get(byte, []) if item[0] != cp]
                    extra_text = "; additional encoder mapping(s): " + ", ".join(f"U+{extra_cp:04X} flag={flag}" for extra_cp, flag in extra) if extra else ""
                    detail = f"ICU profile={parsed['code_set_name']}; CCSID={ccsid if ccsid is not None else 'not assigned'}; source byte=0x{byte:02X}; mapping={mapping_type}; Unicode=U+{cp:04X}{extra_text}."
                writer.writerow([character, ascii_token, detail.encode("ascii", "backslashreplace").decode("ascii")])
        profile_json = {
            "profile": parsed["code_set_name"],
            "ccsid": ccsid,
            "description": IBM_DESCRIPTIONS.get(ccsid, "ICU EBCDIC single-byte profile"),
            "icu_commit": ICU_COMMIT,
            "source_file": file_name,
            "source_url": MAPPINGS_BASE + file_name,
            "source_sha256": ucm_digest,
            "byte_to_unicode": parsed["decode"],
            "byte_mapping_flags": parsed["decode_flags"],
            "unicode_to_byte": {f"{cp:06X}": byte for cp, byte in sorted(parsed["encode"].items())},
            "unicode_to_byte_flags": {f"{cp:06X}": flag for cp, flag in sorted(parsed["encode_flags"].items())},
            "fallback_unicode_to_byte": {f"{cp:06X}": byte for cp, byte in sorted(parsed["fallback"].items())},
            "always_fallback_unicode_to_byte": {f"{cp:06X}": byte for cp, byte in sorted(parsed["always_fallback"].items())},
            "aliases": parsed["aliases"],
            "counts": parsed["counts"],
        }
        json_path.write_text(json.dumps(profile_json, indent=2, sort_keys=True) + "\n", encoding="ascii")
        profiles[profile_key] = {
            "profile": parsed["code_set_name"],
            "ccsid": ccsid,
            "description": profile_json["description"],
            "source_file": file_name,
            "source_url": MAPPINGS_BASE + file_name,
            "source_sha256": ucm_digest,
            "csv_file": csv_path.name,
            "codec_file": json_path.name,
            "mapped_bytes": sum(cp is not None for cp in parsed["decode"]),
            "unmapped_bytes": sum(cp is None for cp in parsed["decode"]),
            "counts": parsed["counts"],
            "aliases": parsed["aliases"],
        }
    ucm_list_path = source_dir / "ucmebcdic.mk"
    ucm_list_digest = hashlib.sha256(ucm_list_path.read_bytes()).hexdigest() if ucm_list_path.exists() else None
    manifest = {
        "project": "ASCII_Reencoded",
        "dataset": "ICU EBCDIC single-byte mapping profiles",
        "icu_commit": ICU_COMMIT,
        "ucm_list_url": UCM_LIST_URL,
        "ucm_list_sha256": ucm_list_digest,
        "unicode_version_for_character_display": UCD_VERSION,
        "unicode_data_sha256": ucd_digest,
        "columns": HEADER,
        "data_rows_per_profile": 256,
        "mapping_policy": {
            "decoder": "UCM |0 roundtrip and |3 reverse-fallback mappings",
            "encoder": "UCM |0 roundtrip and |4 good one-way mappings",
            "optional_fallback": "UCM |1 non-private-use mappings are opt-in",
            "private_use_fallback": "UCM |1 mappings from Unicode private-use code points are enabled by default, following ICU UCM semantics",
            "subchar": "UCM |2 mappings are not character mappings and are excluded",
        },
        "profiles": profiles,
        "skipped": skipped,
        "missing_sources": missing_sources or [],
    }
    (output_dir / "ebcdic-profiles.manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=Path("data/source/icu"))
    parser.add_argument("--ucd", type=Path, default=Path("data/source/UnicodeData.txt"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data/ebcdic"))
    args = parser.parse_args()
    if args.download:
        args.source_dir.mkdir(parents=True, exist_ok=True)
        ucm_list = args.source_dir / "ucmebcdic.mk"
        urllib.request.urlretrieve(UCM_LIST_URL, ucm_list)
        if not args.ucd.exists():
            urllib.request.urlretrieve(UCD_URL, args.ucd)
        file_names = sorted(set(UCM_PATTERN.findall(ucm_list.read_text(encoding="ascii"))))
        file_names.extend(["ibm-37_P100-1995.ucm", "ibm-1047_P100-1995.ucm"])
        file_names, missing_sources = download_sources(args.source_dir, file_names)
    else:
        ucm_list = args.source_dir / "ucmebcdic.mk"
        file_names = sorted(set(UCM_PATTERN.findall(ucm_list.read_text(encoding="ascii"))))
        file_names.extend(["ibm-37_P100-1995.ucm", "ibm-1047_P100-1995.ucm"])
        file_names, missing_sources = partition_sources(args.source_dir, file_names)
    manifest = generate(args.source_dir, args.ucd, args.output_dir, file_names, missing_sources)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
