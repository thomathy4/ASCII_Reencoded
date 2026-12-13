# Third-party notices

## WHATWG Encoding Standard index data

This project includes generated catalogues derived from the index data in the WHATWG Encoding Standard repository:

- Project: https://github.com/whatwg/encoding
- Pinned source commit: 45c90d7e46727d282aaf7794fbae60973831749b
- Source file: indexes.json
- Source URL: https://raw.githubusercontent.com/whatwg/encoding/45c90d7e46727d282aaf7794fbae60973831749b/indexes.json
- License: Creative Commons Attribution 4.0 International for the WHATWG work. See https://github.com/whatwg/encoding/blob/main/LICENSE.

The generated tables retain attribution in their manifests. WHATWG index pointers are logical table positions; they are not presented as literal byte sequences. The corresponding encoding algorithm determines how pointers relate to bytes.

## ICU EBCDIC mapping data

Generated EBCDIC catalogues and executable profiles derive from ICU UCM mapping files:

- Project: https://github.com/unicode-org/icu
- Pinned source commit: 664a72ac0b2d9e2b7682781d339842fce6494fe3
- Source inventory: `icu4c/source/data/mappings/ucmebcdic.mk`
- Mapping files: `icu4c/source/data/mappings/ibm-*.ucm`
- License and terms: https://www.unicode.org/copyright.html
- UCM file format and mapping precision: https://unicode-org.github.io/icu/userguide/conversion/data.html

UCM mapping flags are retained and interpreted separately: |0 round-trip, |1 fallback, |2 substitution, |3 reverse fallback, and |4 good one-way. Private-use fallback mappings are enabled by default; other fallback mappings are opt-in. IBM CCSID identity and reference vectors are documented separately from the ICU converter profile name.

## IANA Character Sets registry

- Official registry: https://www.iana.org/assignments/character-sets
- CSV source: https://www.iana.org/assignments/character-sets/character-sets-1.csv

The registry inventory preserves the official fields and records its source URL, SHA-256, retrieval timestamp, and record count. The coverage cross-reference is a project-authored interpretation and is kept separate from the IANA source data.
