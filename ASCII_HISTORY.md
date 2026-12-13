# Historical ASCII baseline: X3.4-1963

## Why this is a separate profile

The first issued ASCII standard was American Standard X3.4-1963, approved June 17, 1963. It is not identical to the later X3.4-1967 / 1968 repertoire. The original 1963 chart has uppercase Latin letters but no lowercase alphabet; code positions in columns 6 and 7 were largely unassigned, and its control assignments differ substantially from the later version. The 1963 chart also assigns ACK at 7/12 and ESC at 7/14, while the later standard relocates/renames a number of control functions.

The Unicode block U+0000..U+007F is the later, familiar 128-position ASCII-compatible repertoire. It must not be represented as an exact transcription of X3.4-1963. This repository therefore keeps the 1963 historical code-position catalogue distinct from the full Unicode catalogue.

## Historical sources

- John L. Little, *Some Evolving Conventions and Standards for Character Information Coded in Six, Seven, and Eight Bits*, NBS Technical Note 478 (May 1969), section 12, “Three Evolutionary Forms of ASCII,” explains the 1963, 1965, and 1967 forms. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote478.pdf
- Burroughs B 2500/B 3500 Systems Reference Manual (1968/1969), Appendix D, Tables D-1 through D-3, reproduces X3.4-1963 and X3.4-1967 charts and compares their positions and control names. https://www.bitsavers.org/pdf/burroughs/MediumSystems/B2500_B3500/1025475_B2500_B3500_RefMan_Oct69.pdf
- Unicode Consortium, Glossary, “ASCII”: describes ASCII as a 7-bit coded character set, proposed in 1963 and finalized in 1968; also defines the Unicode ASCII block U+0000..U+007F. https://www.unicode.org/glossary/

## Representation in this repository

`generate_ascii_1963.py` generates a 128-row, three-column CSV:

- Character: the 1963 character/glyph, or a bracketed control/unassigned-position label.
- ASCII Re-encoding: `\\xNN`, the original 7-bit code position represented as printable ASCII.
- Definition: the historical control name/function or graphic character description.

The `\\xNN` token is a byte/code-position escape for the 1963 profile. It is deliberately distinct from the Unicode code-point tokens `\\uXXXX` and `\\UXXXXXXXX` used in the full Unicode catalogue.

This profile is a transcription of the reproduced chart, not a claim that the 1963 control functions have modern, universally identical device behavior. Exact operational semantics may depend on the system and communication protocol.
