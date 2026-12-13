# Specification

## 1. Objective

Represent each Unicode code point as an unambiguous ASCII-only token and provide an exact inverse. The mapping is code-point preserving, not a transliteration system.

## 2. Canonical token grammar

- BMP range U+0000..U+FFFF: `\\u` followed by exactly four uppercase hexadecimal digits.
- Supplementary range U+10000..U+10FFFF: `\\U` followed by exactly eight uppercase hexadecimal digits.
- Tokens are adjacent with no delimiter. Their distinct prefixes and fixed widths make concatenated streams uniquely decodable.
- Every input code point is escaped, including printable ASCII. Thus `A` is `\\u0041`, space is `\\u0020`, and line feed is `\\u000A`.
- The resulting stream contains only ASCII characters. The literal backslash is represented by its own code point token (`\\u005C`), so it cannot be confused with a token boundary.

## 3. Reversibility

For every Unicode scalar-value string s, decode(encode(s)) equals s exactly as a sequence of code points. No Unicode normalization is performed. Canonically equivalent but differently normalized strings remain different inputs and produce different streams.

A lone surrogate is not a Unicode scalar value and cannot be represented as a normal Unicode text character. The text API rejects lone surrogates. The catalogue nevertheless includes the 2,048 surrogate code-point positions as explicitly labeled abstract positions. Valid UTF-16 surrogate pairs supplied as two code units are outside Python's ordinary scalar-string model; callers should decode UTF-16 bytes to a scalar string before using this API.

## 4. Catalogue contract

CSV header, exactly three columns:

1. `Character`
2. `ASCII Re-encoding`
3. `Definition`

Exactly 1,114,112 data rows, in ascending code-point order, from U+0000 through U+10FFFF. Every field is ASCII-only. The Character field is a literal printable glyph only when the code point has a single safe printable representation; otherwise it is a bracketed identifier such as `[CONTROL U+0000]`, `[SURROGATE U+D800]`, `[UNASSIGNED U+0378]`, or `[NONCHARACTER U+FDD0]`. The ASCII Re-encoding field is always the canonical token. Definition is derived from the pinned UnicodeData record and explicit status classifications; no invented semantics are assigned to private-use or unassigned positions.

CSV quoting follows RFC 4180. Definitions are sanitized to ASCII with backslash escapes for any non-ASCII text; current UnicodeData character names and general-category tags are normally ASCII already.

## 5. Status classification

- surrogate: U+D800..U+DFFF; not a scalar value.
- noncharacter: U+FDD0..U+FDEF and every code point ending in FFFE or FFFF.
- private-use: U+E000..U+F8FF, U+F0000..U+FFFFD, U+100000..U+10FFFD.
- assigned: code point has a UnicodeData name, excluding the special classes above.
- control: general category Cc.
- unassigned: no UnicodeData assignment and not in another explicit class.

The generator expands UnicodeData First/Last ranges. The UCD version and source SHA-256 are recorded in a sidecar manifest; the three-column CSV itself remains exactly three columns.

## 6. ASCII baseline

The baseline is the 7-bit ASCII repertoire, code positions 0x00..0x7F. ASCII control positions are included, not dropped. The catalogue generator uses the same three-column structure for the complete Unicode space; a separate ASCII-only catalogue can be produced by filtering U+0000..U+007F.

Historical note: ASCII's development and standardization involved multiple revisions. This repository uses the stable 7-bit repertoire and does not claim that one historical draft is identical in every detail to later standardized ASCII. Historical comparisons must cite the specific edition and its code chart.

## 7. Non-goals

No glyph rendering guarantee, pronunciation, semantic equivalence, transliteration, compatibility normalization, or byte-level decoding of arbitrary legacy encodings is implied. UTF-8/16/32 are encoding forms; ISO-8859, Windows code pages, Mac encodings, and other legacy repertoires are separate standards and require separately versioned mapping tables.
