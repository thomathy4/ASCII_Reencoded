---
name: ascii-reencoded
description: Use when you need reversible ASCII-only Unicode representations, code-point catalogues, or the codec implementations in this repository.
---

# ASCII Reencoded

This skill documents the repository's reversible ASCII-only representations, Unicode catalogues, and codec implementations.

## Scope

- Work with the explicit encoding and decoding contracts documented in `SPEC.md`.
- Use `encoder.py` for reversible text and file transformations.
- Use the catalogue generators only after reviewing their documented inputs and outputs.
- Treat generated catalogue data and external Unicode indexes as source-controlled artifacts whose provenance must be checked.

## Limitations

This skill describes the checked-in source project. Do not assume that every optional generator or external-data workflow has been executed or that generated artifacts are current. Review scripts before running them.
