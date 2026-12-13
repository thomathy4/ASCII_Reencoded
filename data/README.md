# Catalogue data and provenance

The complete catalogue is generated from the version-pinned Unicode Character Database (UCD) `UnicodeData.txt` for Unicode 18.0.0.

Source: https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt

The generator records the downloaded source's SHA-256 digest in a sidecar manifest. Do not substitute the mutable `latest` endpoint for the versioned source. The generated CSV is deliberately not committed as a hand-maintained source file: it has 1,114,112 data rows and can be recreated exactly from the pinned source snapshot and generator.

The CSV has exactly three columns: Character, ASCII Re-encoding, Definition. Every field is ASCII-only. The catalogue covers all code-point positions, not only assigned characters.
