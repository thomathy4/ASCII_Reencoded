# Specification

## 1. Objective

Represent every Unicode code point as an unambiguous ASCII-only token and provide an exact inverse. Preserve the original X3.4-1963 ASCII code-position repertoire as a separate historical profile. Neither profile transliterates or normalizes.

## 2. Unicode canonical token grammar

- BMP range U+0000..U+FFFF: \`\\u\` followed by exactly four uppercase hexadecimal digits.
- Supplementary range U+10000..U+10FFFF: \`\\U\` followed by exactly eight uppercase hexadecimal digits.
- Tokens are adjacent with no delimiter. Their distinct prefixes and fixed widths make concatenated streams uniquely decodable.
- Every input code point is escaped, including printable ASCII. Thus \`A\` is \`\\u0041\`, space is \`\\u0020\`, and line feed is \`\\u000A\`.
- The resulting stream contains only ASCII characters. A literal backslash is represented by its own code-point token (\`\\u005C\`).

## 3. Reversibility

For every Unicode scalar-value string s, decode(encode(s)) equals s exactly as a sequence of code points. No Unicode normalization is performed. Canonically equivalent but differently normalized strings remain different inputs and produce different streams.

A lone surrogate is not a Unicode scalar value and cannot be represented as a normal Unicode text character. The text API rejects lone surrogates. The catalogue nevertheless includes the 2,048 surrogate code-point positions as explicitly labeled abstract positions. Decode UTF-16 byte streams to scalar strings before using this API.

## 4. Unicode catalogue contract

CSV header, exactly three columns:

1. \`Character\`
2. \`ASCII Re-encoding\`
3. \`Definition\`

Exactly 1,114,112 data rows, ascending from U+0000 through U+10FFFF. CSV is UTF-8 so the Character field can contain actual Unicode glyphs where printable. The ASCII Re-encoding field is always ASCII-only. The Definition field is ASCII-only and is derived from UnicodeData plus explicit status classifications. Non-graphic positions use bracketed labels such as \`[CONTROL U+0000]\`, \`[SURROGATE U+D800]\`, \`[UNASSIGNED U+0378]\`, or \`[NONCHARACTER U+FDD0]\`. No invented semantics are assigned to private-use or unassigned positions.

CSV quoting follows RFC 4180. The Unicode 18.0.0 source file is checked against a pinned SHA-256 before generation, and the source URL, actual digest, expected digest, and integrity status are recorded in a sidecar manifest; the CSV itself remains exactly three columns. Glyph-versus-label display is selected from the pinned UnicodeData general category, not the Python runtime's potentially older Unicode database. Graphic categories are shown as glyphs; control, format, separator, mark, private-use, surrogate, noncharacter, and unassigned positions are labeled explicitly.

## 5. Status classification

- surrogate: U+D800..U+DFFF; not a scalar value.
- noncharacter: U+FDD0..U+FDEF and every code point ending in FFFE or FFFF.
- private-use: U+E000..U+F8FF, U+F0000..U+FFFFD, U+100000..U+10FFFD.
- assigned: code point has a UnicodeData name, excluding the special classes above.
- control: general category Cc.
- unassigned: no UnicodeData assignment and not in another explicit class.

The generator expands UnicodeData First/Last ranges.

## 6. Original ASCII profile — X3.4-1963

The original issued ASCII standard was American Standard X3.4-1963, approved June 17, 1963. It is not identical to later X3.4-1967 / 1968 ASCII. Its code chart has uppercase Latin letters but no lowercase letters; positions in columns 6 and 7 are largely unassigned, and control names/positions differ from the later standard. The separate 1963 generator transcribes all 128 code positions and emits exactly three columns: Character, ASCII Re-encoding, Definition.

For this profile, \`\\xNN\` represents the historical 7-bit code position NN as printable ASCII. This is a code-position escape, not a Unicode escape. The source chart and its limitations are documented in \`ASCII_HISTORY.md\`.

## 7. Later ASCII-compatible Unicode block

The Unicode block U+0000..U+007F is the later, familiar 128-position ASCII-compatible repertoire. It is included in the complete Unicode catalogue using Unicode code-point tokens. It must not be mislabeled as a byte-for-byte historical transcription of X3.4-1963.

## 8. Non-goals

No glyph rendering guarantee, pronunciation, semantic equivalence, transliteration, compatibility normalization, or byte-level decoding of arbitrary legacy encodings is implied. UTF-8/16/32 are encoding forms; ISO-8859, Windows code pages, Mac encodings, and other legacy repertoires are separate standards and require separately versioned mapping tables.

## 9. Unicode encoding forms and schemes

The UTF catalogue family enumerates all 1,114,112 Unicode code-point positions in separate UTF-8, UTF-16BE, UTF-16LE, UTF-32BE, and UTF-32LE tables. The 2,048 surrogate positions remain visible in each table but are marked not encodable because they are not Unicode scalar values. Noncharacters are scalar values and remain encodable.

Each row preserves the three-column header. The Character column is a glyph or explicit label, ASCII Re-encoding is the Unicode code-point token, and Definition records the exact uppercase byte sequence for that encoding form. BOM-aware UTF-8/16/32 schemes are described separately in the manifest; BOM bytes are not prepended to each character mapping.

## 10. WHATWG index and single-byte codec profile

The WHATWG dataset is pinned to repository commit `45c90d7e46727d282aaf7794fbae60973831749b`. Its index CSVs preserve each pointer, mapped code point, and null pointer. For single-byte profiles, the ASCII identity region (bytes 0x00..0x7F) is listed explicitly and the index pointers 0..127 represent bytes 0x80..0xFF.

The executable single-byte codec uses the same pinned index values:
- Bytes 0x00..0x7F decode as their ASCII code points.
- Bytes 0x80..0xFF decode through the named 128-entry index.
- An undefined high-byte entry raises UnicodeDecodeError in strict mode or produces U+FFFD in replacement mode.
- Encoding uses the first pointer for a code point when duplicate decode mappings exist; unrepresentable characters and surrogate values raise UnicodeEncodeError.
- The supported profile names are the WHATWG single-byte index names, not all IANA charset labels.

Multibyte index pointers remain logical indexes until their encoding-specific byte algorithm is implemented. No pointer is falsely described as a literal byte sequence. The WHATWG Encoding Standard's canonical labels and algorithms are a browser-oriented legacy compatibility subset, not a complete historical encoding registry.

## 11. WHATWG EUC-KR codec

The EUC-KR profile uses the pinned WHATWG `euc-kr` decoder index of 23,940 pointers. ASCII bytes 0x00..0x7F map identically. A lead byte is 0x81..0xFE; a trail byte is 0x41..0xFE. For a valid pair, the pointer is:

`(lead - 0x81) * 190 + (trail - 0x41)`

The decoder preserves an ASCII trail byte for reprocessing when the lead/trail pair is invalid or unmapped, so the ASCII byte is not swallowed by the error. Strict mode raises UnicodeDecodeError; replacement mode emits U+FFFD. An incomplete final lead byte is an error. The encoder uses the first pointer for duplicate mappings, converts the pointer to its lead/trail pair, and rejects unrepresentable characters and surrogate values.

## 12. WHATWG Big5 codec

The Big5 decoder uses the pinned `big5` index (19,782 pointers). Lead bytes are 0x81..0xFE. Valid trails are 0x40..0x7E and 0xA1..0xFE. The pointer is `(lead - 0x81) * 157 + (trail - offset)`, where offset is 0x40 below 0x7F and 0x62 otherwise. Pointers 1133, 1135, 1164, and 1166 decode to the standard's explicit two-scalar sequences rather than a single index value. The encoder uses the first index pointer for each scalar and the corresponding 157-column byte formula. Consequently, those four two-scalar decoder exceptions are not assumed to be encoder round trips.

## 13. WHATWG Shift_JIS codec

The Shift_JIS decoder uses the pinned `jis0208` index (11,280 pointers), plus the standard's single-byte mappings and EUDC private-use area. ASCII and byte 0x80 map directly; 0xA1..0xDF map to halfwidth katakana; lead bytes are 0x81..0x9F or 0xE0..0xFC. Two-byte pointers use 188 columns with the specified lead/trail offsets. Pointers 8836..10715 map algorithmically to U+E000 onward (EUDC). The encoder also implements the U+00A5, U+203E, and U+2212 compatibility rules; these rules are intentionally not claimed to be symmetric decoder round trips.

## 14. WHATWG GBK and GB18030 codecs

Both decoders use the pinned `gb18030` two-byte index and the 207-entry `gb18030-ranges` table. The WHATWG GBK decoder is the GB18030 decoder; the encoders differ. GBK encoding is limited to one- and two-byte output, with the Euro special case at 0x80. GB18030 additionally encodes four-byte sequences.

For two-byte mappings, the pointer is `(lead - 0x81) * 190 + (trail - offset)`, with offset 0x40 below 0x7F and 0x41 otherwise. Four-byte pointers use the mixed-radix 126 × 10 × 126 × 10 formula specified by WHATWG. The range algorithms preserve the special pointer 7457 to U+E7C7 and reject pointer gaps and out-of-range values. U+E5E5 is explicitly rejected by the encoder, and the specified private-use compatibility mappings are retained.

The GBK and GB18030 encoders are deliberately distinct: GBK refuses characters that require four bytes, whereas GB18030 falls back to the range mapping. The GBK decoder still accepts the four-byte decoder sequences because that is the WHATWG compatibility algorithm.

## 15. WHATWG EUC-JP codec

The EUC-JP decoder uses the pinned `jis0208` and `jis0212` indexes. ASCII bytes map identically. The 0x8E prefix selects halfwidth Katakana bytes 0xA1..0xDF. The 0x8F prefix selects the JIS X 0212 three-byte path; ordinary two-byte sequences use JIS X 0208. Two-byte pointers use 94 columns: `(lead - 0xA1) * 94 + trail - 0xA1`. The encoder uses JIS X 0208 only, with explicit U+00A5, U+203E, halfwidth Katakana, and U+2212 compatibility rules. A character present only in JIS X 0212 is therefore decodable but not encodable by this WHATWG encoder.

## 16. WHATWG ISO-2022-JP codec

ISO-2022-JP is stateful rather than a simple independent byte-pair table. The decoder implements ASCII, Roman, Katakana, JIS X 0208 leading/trailing, escape-start, and escape states, including the output-state rule that rejects consecutive state changes without intervening text. It preserves the specified escape-byte restoration behavior and malformed-sequence replacement.

The encoder tracks ASCII, Roman, and JIS X 0208 output states; emits the corresponding escape sequences; resets to ASCII at end of input; uses the pinned JIS X 0208 index; and applies the ISO-2022-JP Katakana index for halfwidth Katakana. U+00A5, U+203E, U+2212, and control-character restrictions follow the WHATWG encoder algorithm. The stateful format is not assumed to be concatenation-safe across separately encoded chunks.

## 12. WHATWG Big5 and Shift_JIS codec profiles

The executable `whatwg_big5_shift_jis_codec.py` uses the pinned WHATWG `big5` and `jis0208` index arrays. Big5 decoding implements the four special two-code-point mappings at pointers 1133, 1135, 1164, and 1166. Big5 encoding excludes pointers below 5024 and applies the WHATWG last-pointer exception for U+2550, U+255E, U+2561, U+256A, U+5341, and U+5345; other duplicate mappings use the first eligible pointer. The special two-code-point decode outputs are intentionally not claimed to round-trip as one encoded scalar.

Shift_JIS decoding implements ASCII and U+0080 identity bytes, half-width katakana, JIS0208 pointer arithmetic, and the EUDC range (pointers 8836..10715 mapped to U+E000..U+E757). Its encoder implements the U+00A5 and U+203E aliases, half-width katakana, U+2212 to U+FF0D mapping, the EUDC private-use range, and excludes JIS0208 pointers 8272..8835 when constructing the encoder reverse index. Both decoders reject malformed/incomplete input in strict mode or emit U+FFFD in replacement mode, preserving an ASCII trail byte for reprocessing where the WHATWG algorithm requires it.

## 13. IANA Character Sets registry inventory

The IANA registry is a naming and registration inventory, not a universal encoding-mapping database. The project preserves its official seven-column CSV structure: Preferred MIME Name, Name, MIBenum, Source, Reference, Aliases, and Note. Alias spelling, case, order, and multiline field content are preserved. The manifest records the source URL, downloaded file SHA-256, retrieval timestamp, record count, and output columns. No codec implementation, mapping coverage, equivalence, or browser support is inferred from a registered name or alias.

## 14. IBM EBCDIC single-byte mapping profiles

The EBCDIC generator consumes UCM files from ICU commit `664a72ac0b2d9e2b7682781d339842fce6494fe3`, including the pinned `ucmebcdic.mk` source inventory and separately pinned IBM converter files for CCSID 37 and 1047. It includes only files whose UCM headers identify the EBCDIC family and `mb_cur_max=1`. Multibyte EBCDIC profiles are not represented as single-byte tables.

Each included profile produces exactly 256 byte-position rows with the required three columns. Decoder and encoder mappings are distinct:
- Decoder: UCM `|0` round-trip and `|3` reverse-fallback mappings.
- Encoder: UCM `|0` round-trip and `|4` good one-way mappings.
- Optional fallback: UCM `|1` non-private-use mappings, opt-in.
- Private-use fallback: UCM `|1` mappings for private-use code points, enabled by default.
- UCM `|2` substitution markers are recorded but are not character mappings.

Unmapped byte positions remain explicit. Encoder-only mappings are described in the Definition column even when no decoder character is assigned to that byte. Profile JSON preserves the 256-position byte-to-Unicode table and the independent Unicode-to-byte maps.

## 15. IANA implementation coverage cross-reference

The original IANA seven-column registry CSV is preserved unchanged. A separate five-column coverage CSV classifies each registration as ASCII core, WHATWG profile, WHATWG alias to another profile, implemented ICU EBCDIC profile, IBM EBCDIC candidate, or registry-only. Alias classification does not assert byte-level equivalence with an identically named historical standard; in particular, ISO-8859-1 web labels are identified as WHATWG aliases to windows-1252, not as an exact ISO-8859-1 mapping.
