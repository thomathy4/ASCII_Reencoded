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

Generated EBCDIC catalogues are derived from ICU UCM mapping files in the Unicode/ICU repository:

- Project: https://github.com/unicode-org/icu
- Pinned source commit: 664a72ac0b2d9e2b7682781d339842fce6494fe3
- Source inventory: `icu4c/source/data/mappings/ucmebcdic.mk`
- Mapping files: `icu4c/source/data/mappings/ibm-*.ucm`
- License and terms: https://www.unicode.org/copyright.html
- UCM mapping semantics: https://unicode-org.github.io/icu/userguide/conversion/data.html#ucm-file-format

UCM flags are retained and interpreted according to the ICU format: |0 round-trip, |1 fallback, |2 substitution, |3 reverse fallback, and |4 good one-way. IBM CCSID descriptions and reference vectors are cross-checked against IBM documentation. ICU source files contain IBM copyright notices where applicable.

## IANA Character Set registry

- Official registry: https://www.iana.org/assignments/character-sets
- CSV source: https://www.iana.org/assignments/character-sets/character-sets-1.csv

The registry is reproduced with source URL, retrieval time, published update date, and SHA-256 in its generated manifest. Its registration metadata is not represented as a byte mapping.
