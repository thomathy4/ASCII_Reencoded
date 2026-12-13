# Encoding coverage expansion plan

## Purpose

Extend ASCII_Reencoded from a Unicode code-point catalogue to a reproducible inventory of Unicode encoding forms and selected historical/legacy character-encoding mappings, without conflating code points, code units, byte sequences, encoding indexes, or labels.

## Existing baseline

- Original American Standard X3.4-1963: 128 historical code positions.
- Unicode 18.0.0: all 1,114,112 code-point positions, with 1,112,064 scalar values and 2,048 surrogate positions.
- Existing ASCII-only visible representation: `\\uXXXX` and `\\UXXXXXXXX`.
- Existing three-column table contract: `Character | ASCII Re-encoding | Definition`.

## Architecture and terminology

1. **Coded character repertoire / code positions:** the set of assigned and unassigned positions in a named standard edition.
2. **Unicode code point:** an integer in U+0000..U+10FFFF; not all positions are scalar values.
3. **Unicode scalar value:** a code point excluding U+D800..U+DFFF.
4. **Encoding form:** mapping scalar values to code units (UTF-8, UTF-16, UTF-32).
5. **Encoding scheme:** serialization of code units into bytes, including endianness and BOM rules (UTF-8, UTF-16BE/LE, UTF-32BE/LE and BOM-aware UTF-16/32 schemes).
6. **Legacy encoding index:** a decoder table or pointer map used by an encoding algorithm. A pointer is not automatically a byte sequence.
7. **Encoding label:** a registry or implementation alias; labels do not prove that two names have identical semantics in every historical environment.
8. **Encoder vs decoder mapping:** decoding may admit duplicate mappings or undefined byte positions; canonical encoding can choose one preferred byte sequence. Both directions and error behavior must be documented independently.

## Planned coverage stages

### Stage 1 — Unicode encoding forms and schemes

- Generate exhaustive per-scalar tables for UTF-8, UTF-16BE, UTF-16LE, UTF-32BE, UTF-32LE.
- Include every Unicode code-point position; mark surrogate positions as not encodable.
- Record BOM-aware UTF-8/16/32 scheme metadata separately from the five per-scalar tables.
- Preserve exact byte order as uppercase octets.
- Verify boundary vectors, all-scalar round trips, invalid surrogate rejection, and table row counts.

### Stage 2 — WHATWG Encoding Standard indexes

- Pin an immutable WHATWG repository commit and its index data.
- Generate one three-column catalogue per index, including null/unmapped pointer positions.
- Include the ASCII identity region in each single-byte index table.
- Include GB18030 range-start records separately.
- Keep logical pointers distinct from actual byte sequences; byte construction requires the relevant algorithm.
- Preserve attribution and source commit in each manifest.

### Stage 3 — Executable legacy codec profiles

- [x] Implement byte-level encode/decode for the WHATWG single-byte profiles from the pinned index values.
- [x] Use strict encoding, strict decoding, and explicit replacement decoding for undefined byte positions.
- [x] Choose the first pointer as the canonical encoder mapping when decoder indexes contain duplicates.
- [x] Implement the WHATWG EUC-KR two-byte pointer algorithm, including ASCII trail reprocessing and malformed/incomplete sequence handling.
- [x] Implement WHATWG Big5 including its four explicit two-scalar decoder mappings.
- [x] Implement WHATWG Shift_JIS including single-byte exceptions, EUDC private-use mappings, and compatibility encoder rules.
- [x] Implement WHATWG GBK and GB18030 with two-byte indexes, four-byte ranges, pointer gap limits, and private-use compatibility mappings.
- [x] Implement WHATWG EUC-JP, including JIS X 0208 and JIS X 0212 decode paths and encoder compatibility mappings.
- [x] Implement ISO-2022-JP stateful decode/encode, including escape transitions, output-state errors, Roman/Katakana/JIS X 0208 states, and final reset.
- Test duplicate decode mappings, undefined byte positions, replacement/error policies, and round-trip behavior separately.
- Do not silently use the host Python codec registry as the normative source.

### Stage 4 — Broader registry and historical standards

- Inventory IANA registered charset names and aliases as a registry dataset, not as proof of mapping availability.
- Add IBM CCSID/EBCDIC families from authoritative IBM or standards sources with exact edition/CCSID identity.
- Add ISO/IEC 8859 variants, KOI8, DOS/OEM, Macintosh, national and historical standards as source material is verified.
- Include stateful encodings, escape-shifted encodings, and vendor variants only with explicit state-machine specifications and provenance.
- Record unsupported, obsolete, ambiguous, private, and proprietary profiles without inventing mappings.

## Acceptance criteria

- Each table retains exactly the three titled columns.
- Every mapping row has an ASCII-only re-encoding field and ASCII-only definition.
- Every dataset records standard/profile name, edition or pinned revision, source URL, source checksum or immutable commit, license/attribution, mapping direction, and known limitations.
- Null, undefined, duplicate, and algorithmic ranges remain explicit.
- Executable codecs have independent encode/decode tests, malformed-input tests, and reference vectors.
- No dataset is described as "all character sets" unless its source registry and coverage boundary are stated.

## Source references

- Unicode 18.0.0, Chapter 2: https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-2/
- Unicode 18.0.0, Chapter 3: https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-3/
- WHATWG Encoding Standard: https://encoding.spec.whatwg.org/
- WHATWG encoding source repository: https://github.com/whatwg/encoding
- IANA Character Set Registrations: https://www.iana.org/assignments/charset-reg
- IBM supported CCSIDs: https://www.ibm.com/docs/en/developer-for-zos/17.0.x?topic=codegenproperty-supported-code-pages-ccsids


### Stage 4 — Registry inventory implementation

- [x] Add an on-demand IANA Character Sets registry inventory using the official CSV source.
- [x] Preserve the seven registry fields, aliases and source notes without case-folding or deduplication.
- [x] Record source URL, SHA-256, retrieval timestamp and record count in a manifest.
- [x] Explicitly distinguish registry names/aliases from implemented codecs and mapping tables.
- [x] Generate a separate implementation-coverage cross-reference without changing the official seven-column IANA registry data.
- [x] Generate pinned ICU UCM single-byte EBCDIC catalogues and executable encoder/decoder profiles, with all mapping directions and UCM precision flags preserved.
- [ ] Add multibyte/stateful EBCDIC profiles using their full state-machine definitions and byte-sequence mappings.

- [x] Record UCM source filenames listed by the pinned ICU inventory but absent from that exact commit; do not silently substitute a newer converter revision.


### ICU mapping-directory single-byte catalogue

- [x] Inventory the pinned ICU mapping directory by immutable Git commit and discover its complete `.ucm` filename set from the Git tree.
- [x] Add a separate non-EBCDIC single-byte catalogue generator, reusing the established UCM flag and mapping-direction parser while keeping the EBCDIC dataset separate.
- [x] Preserve converter profile names, source filenames, aliases, exact source hashes, ICU commit identity, missing-source records, and skipped multibyte profiles.
- [x] Keep each 256-byte profile as a separate three-column CSV plus a JSON mapping record; use filename-derived keys so profile revisions do not collide.
- [x] Verify the generated profile count and artifact against the pinned ICU tree in GitHub Actions; the main-branch run generated and validated 81 eligible profiles.
- [x] Reject and record as skipped any nominal SBCS UCM profile containing multi-byte mapping entries (observed in the GSM 03.38 source); never flatten those sequences into a byte-position table.
- [x] Add a generic executable ICU single-byte encoder/decoder for generated JSON profiles; retain the existing EBCDIC command-line entry point as a compatibility wrapper.


- [x] Extend the IANA implementation-coverage cross-reference to include pinned ICU non-EBCDIC single-byte profile names and aliases; preserve ambiguous matches instead of silently selecting one.
