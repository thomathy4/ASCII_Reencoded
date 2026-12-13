# ASCII_Reencoded

A reproducible, reversible ASCII-only representation and catalogue of the complete Unicode code-point space, with a separately documented historical transcription of the original 1963 ASCII standard.

## Core contract

- Every encoded code point is represented using printable ASCII bytes only.
- Encoding is explicit even for ordinary ASCII: \`A\` (U+0041) becomes \`\\u0041\`.
- BMP code points use \`\\uXXXX\`; supplementary-plane code points use \`\\UXXXXXXXX\`.
- No normalization, transliteration, glyph substitution, or semantic inference occurs.
- The complete Unicode catalogue has exactly three columns: **Character | ASCII Re-encoding | Definition**.
- It covers every code point from U+0000 through U+10FFFF, including explicitly classified surrogate positions, noncharacters, private-use positions, controls, and unassigned positions.

## The two inventories

**Original ASCII — X3.4-1963:** the first issued ASCII standard, with its own historical control assignments, uppercase-only graphic alphabet, and unassigned positions. It is transcribed separately; it is not silently replaced with the later ASCII-compatible Unicode block.

**Unicode:** the complete code-point space, using the Unicode 18.0.0 Character Database for names and properties. This includes the later 128-position ASCII-compatible block U+0000..U+007F.

The historical profile uses \`\\xNN\` to encode each original 7-bit code position as printable ASCII. The Unicode profile uses \`\\uXXXX\` / \`\\UXXXXXXXX\` to encode Unicode code points. These are intentionally distinct namespaces.

## Important distinctions

A Unicode code point is a number in U+0000..U+10FFFF. A Unicode scalar value is any code point except U+D800..U+DFFF. A character, glyph, grapheme cluster, code position, and encoded byte sequence are not interchangeable concepts. Not every Unicode code point is an assigned character or a single visible glyph.

## Quick start

Python 3.10+; standard library only.

\`\`\`sh
python encoder.py encode "ASCII: A -> é -> 😀"
python encoder.py decode "\\u0041"
python encoder.py encode-file input.txt output.ascii
python encoder.py decode-file output.ascii recovered.txt
python generate_ascii_1963.py
python generate_catalogue.py --download --output data/unicode_catalogue.csv
\`\`\`

To use an already downloaded Unicode 18.0.0 snapshot:

\`\`\`sh
python generate_catalogue.py --ucd UnicodeData.txt --output data/unicode_catalogue.csv
\`\`\`

The Unicode CSV is UTF-8 so its Character column can show actual glyphs where printable. The ASCII Re-encoding and Definition columns are ASCII-only. The generator streams all 1,114,112 code-point rows.

## Files

- \`encoder.py\` — reversible text and file encoder/decoder.
- \`generate_ascii_1963.py\` — 128-position historical X3.4-1963 catalogue generator.
- \`generate_catalogue.py\` — streaming Unicode catalogue generator.
- \`ASCII_HISTORY.md\` — historical evidence and edition distinctions.
- \`SPEC.md\` — normative encoding and catalogue specification.
- \`tests/\` — round-trip, malformed-input, historical inventory, and catalogue tests.
- \`.github/workflows/tests.yml\` — automated test workflow.
- \`.github/workflows/generate-catalogues.yml\` — on-demand full catalogue generation and artifact upload.

## Full catalogue artifact

The million-row Unicode CSV is generated on demand rather than stored as a manually maintained source file. In GitHub, open **Actions → Generate catalogues → Run workflow**. The workflow generates both the 128-row 1963 table and the full Unicode catalogue, checks the three-column structure and row counts, then uploads them as a downloadable artifact (90-day retention).

## UTF byte-sequence catalogues

Run the on-demand **Generate UTF catalogues** workflow to produce exhaustive per-scalar byte tables for UTF-8, UTF-16BE/LE, and UTF-32BE/LE. Each table retains the three-column contract and includes the exact octets in its Definition field. Surrogate code-point positions remain visible but are marked not encodable. The manifest separately documents BOM-aware encoding schemes; a BOM is not incorrectly folded into each character's byte sequence.

## Executable WHATWG single-byte codecs

The `whatwg_single_byte_codec.py` module implements strict encoding and decoding for the single-byte profiles represented in the pinned WHATWG indexes. It uses the index tables directly, not the host Python codec registry. Decoding can either reject undefined byte positions or replace them with U+FFFD. Encoding is strict and selects the first (canonical) pointer when an index contains duplicate mappings.

First generate the pinned source indexes:

```sh
python generate_whatwg_catalogues.py --download
python whatwg_single_byte_codec.py decode windows-1252 "80 82"
python whatwg_single_byte_codec.py encode windows-1252 "€"
```

The `whatwg_multibyte_codec.py` module implements the WHATWG EUC-KR, Big5, and Shift_JIS algorithms using pinned indexes. It handles algorithm-specific lead/trail ranges, ASCII reprocessing after invalid pairs, undefined mappings, the Big5 four two-scalar decode exceptions, and Shift_JIS private-use EUDC positions and single-byte exceptions. Decoding supports strict or replacement mode; encoding is strict. The same module also implements GBK and GB18030, including GB18030's two-byte and four-byte forms, 207 pinned range starts, range gap limits, and its explicit private-use compatibility table. The module also implements EUC-JP, including the JIS X 0208 two-byte table, JIS X 0212 three-byte decoder path, halfwidth Katakana path, and encoder compatibility rules. The module also implements ISO-2022-JP as a stateful encoder/decoder, with ASCII, Roman, Katakana, JIS X 0208, and escape-transition handling.

## WHATWG legacy index catalogues

Run **Generate WHATWG index catalogues** to produce one three-column CSV for each pinned index in the WHATWG Encoding Standard source. These include single-byte mappings, multibyte decoder indexes, null/unmapped pointers, and GB18030 range starts. Logical index pointers are explicitly not represented as byte sequences; the corresponding encoding algorithm is required to derive actual bytes. Source revision and attribution are included in the manifest.

## Scope and honest limits

Unicode is a coded character set and encoding standard; UTF-8, UTF-16, and UTF-32 are encoding forms. Legacy character encodings such as ISO-8859 and Windows code pages are separate mappings and can be added as separately versioned datasets. The full Unicode catalogue is exhaustive over code-point positions; it does not pretend that each position is an assigned character.


## Executable WHATWG Big5 and Shift_JIS codecs

The `whatwg_big5_shift_jis_codec.py` module adds byte-level Big5 and Shift_JIS encoding/decoding using the pinned WHATWG `big5` and `jis0208` indexes. It implements Big5's four two-code-point decoder exceptions and specified duplicate-pointer choices, plus Shift_JIS half-width katakana, EUDC private-use mappings, and its encoder aliases. Both profiles provide strict and replacement decoding; encoding is strict. Tests cover malformed/incomplete sequences and ASCII trail-byte reprocessing.

## IANA charset registry inventory

Run **Generate IANA charset registry** to retrieve the current official IANA Character Sets CSV and produce a provenance manifest with its SHA-256, retrieval timestamp, record count, and source URL. The inventory preserves registered names, MIBenum values, sources, references, aliases and notes. It is registry metadata only: an IANA registration or alias is not evidence that a codec is implemented or that a mapping table exists. The artifact is generated on demand and is retained for 90 days.

## Generic ICU single-byte codec

The generated non-EBCDIC and EBCDIC JSON profiles share a common mapping-field contract. Use `icu_single_byte_codec.py` to encode/decode either family without depending on the host Python codec registry:

```sh
python icu_single_byte_codec.py decode data/icu-single-byte/profile_ibm_1252_p100_2000.json "41 80"
python icu_single_byte_codec.py encode data/icu-single-byte/profile_ibm_1252_p100_2000.json "A€"
python icu_single_byte_codec.py encode data/icu-single-byte/profile_ibm_1252_p100_2000.json "Ω" --allow-fallback
```

Decoding is strict by default, with explicit replacement mode for undefined bytes. UCM private-use fallback mappings remain available by default; other fallback mappings require `--allow-fallback`. The existing `ebcdic_single_byte_codec.py` command remains as a backward-compatible EBCDIC-specific entry point.

## ICU non-EBCDIC single-byte profiles

Run **Generate ICU non-EBCDIC single-byte catalogues** to inventory every `.ucm` mapping file in the pinned ICU mappings tree, select profiles whose headers declare `mb_cur_max=1`, verify that every mapping entry is exactly one byte, and exclude EBCDIC profiles (catalogued separately). Profiles with contradictory multi-byte mapping entries are recorded as skipped. Each eligible profile receives a 256-position three-column CSV and a JSON mapping record with independent decoder/encoder mappings, UCM flags, aliases, source filename, source URL, SHA-256 and pinned ICU commit. Profile keys derive from source filenames, so different revisions of a converter remain distinct. Multibyte profiles are recorded as skipped; missing pinned source files are recorded rather than silently substituted. This is an ICU mapping-directory subset, not a claim to cover every historical or registered encoding.

The generated JSON uses the same mapping-field contract as the EBCDIC profile JSON. The IANA registry remains separate metadata and does not establish implementation coverage.

## IBM EBCDIC single-byte profiles

The EBCDIC workflow downloads pinned ICU UCM mapping sources and generates a 256-position, three-column catalogue for each single-byte EBCDIC profile. It includes the IBM CCSID/profile identity, source URL and SHA-256, and separate decoder and encoder mappings. Multibyte EBCDIC profiles are recorded as out of scope for this single-byte generator rather than flattened.

The executable `ebcdic_single_byte_codec.py` uses the generated profile JSON:

```sh
python ebcdic_single_byte_codec.py decode data/ebcdic/ccsid_0037.json "C1 F0"
python ebcdic_single_byte_codec.py encode data/ebcdic/ccsid_0037.json "A0"
python ebcdic_single_byte_codec.py encode data/ebcdic/ccsid_0037.json "Ａ" --allow-fallback
```

UCM round-trip, reverse-fallback, good one-way, optional fallback, and private-use fallback mappings are preserved separately. Private-use fallback mappings are enabled by default; other fallback mappings require explicit opt-in.

The IANA implementation-coverage cross-reference now compares registry labels against the WHATWG profiles, pinned ICU EBCDIC profiles, and pinned ICU non-EBCDIC single-byte profiles. It records the manifest checksums used for the comparison and reports ambiguous aliases when more than one ICU profile matches; it does not infer equivalence from a registry label alone.

The IANA registry CSV remains an exact seven-field registry inventory. A separate `iana-coverage.csv` classifies entries against project implementations without altering registered names, aliases, or source metadata.

The generator records any UCM filename listed by the pinned ICU inventory but absent from that exact Git commit in `missing_sources` in the manifest. A missing historical file is not silently substituted with a newer profile or treated as a completed mapping.


The public multibyte codec module exposes Big5 and Shift_JIS through the shared implementation in `whatwg_big5_shift_jis_codec.py`, so command-line and imported API calls use the same normative pointer-selection and EUDC behavior.
