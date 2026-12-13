# ASCII_Reencoded

A reproducible, reversible ASCII-only representation and catalogue of the complete Unicode code-point space, including the original ASCII repertoire.

## Core contract

- Every encoded code point is represented using printable ASCII bytes only.
- Encoding is explicit even for ordinary ASCII: `A` (U+0041) becomes `\\u0041`.
- BMP code points use `\\uXXXX`; supplementary-plane code points use `\\UXXXXXXXX`.
- No normalization, transliteration, glyph substitution, or semantic inference occurs.
- The complete catalogue has exactly three columns, in this order: **Character | ASCII Re-encoding | Definition**.
- The catalogue includes every code point from U+0000 through U+10FFFF. Surrogate code points, noncharacters, private-use positions, controls, and unassigned positions are identified rather than silently omitted.

## Important distinctions

A Unicode code point is a number in the range U+0000..U+10FFFF. A Unicode scalar value is any code point except U+D800..U+DFFF. A character, glyph, grapheme cluster, and encoded byte sequence are not interchangeable concepts. This project catalogs code points; it does not claim that every code point is an assigned character or a single visible glyph.

ASCII is the 7-bit character encoding standardized in the 1960s. The project treats the stable 7-bit ASCII repertoire (0x00..0x7F) as its ASCII baseline. Historical revisions and control-function naming are documented separately; the 1963 proposal and later standardized revisions should not be conflated.

## Quick start

Python 3.10+; standard library only.

```sh
python encoder.py encode "ASCII: A -> é -> 😀"
python encoder.py decode "\\u0041"
python encoder.py encode-file input.txt output.ascii
python encoder.py decode-file output.ascii recovered.txt
```

Generate the complete three-column catalogue from the pinned Unicode Character Database source:

```sh
python generate_catalogue.py --download --output data/unicode_catalogue.csv
```

To use an already downloaded source snapshot:

```sh
python generate_catalogue.py --ucd UnicodeData.txt --output data/unicode_catalogue.csv
```

The generator writes UTF-8 CSV so the Character column can show actual Unicode glyphs where printable. The ASCII Re-encoding column and Definition column are ASCII-only. It streams rows and does not hold the million-row catalogue in memory.

## Files

- `encoder.py` — reversible text and file encoder/decoder.
- `generate_catalogue.py` — streaming generator for all 1,114,112 code-point rows.
- `tests/test_encoder.py` — round-trip, malformed-input, and ASCII-output tests.
- `SPEC.md` — normative encoding and catalogue specification.
- `data/README.md` — data provenance and reproducibility.
- `.github/workflows/tests.yml` — automated test workflow.

## Scope and honest limits

“Every Unicode character set” is not a finite, well-defined synonym for Unicode: Unicode is a coded character set and encoding standard, while UTF-8, UTF-16, and UTF-32 are encoding forms and legacy encodings are separate mappings. This repository's exhaustive table is the Unicode code-point space, with the Unicode Character Database supplying names and properties. Separate legacy character encodings can be added as separately identified mapping datasets; they must not be mislabeled as Unicode characters.

The generated catalogue is large (over one million data rows). It is generated reproducibly rather than committed as a manually authored chat-sized file. The catalogue is an output artifact, not the source of truth: the pinned UCD snapshot and generator define it.
