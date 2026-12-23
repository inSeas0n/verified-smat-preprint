# Bounded Self-Managing Agent Teams with Centralized Machine-Checked Verification (`v1.0.0`)

Self-contained archival preprint and SHA-256 receipt-verified reproducibility package for **Verified-SMAT**.

- **Author:** Jordan D. Endres (`Independent Researcher`, `Madison, WI`, `jdendres93@gmail.com`, ORCID [`0009-0007-1081-324X`](https://orcid.org/0009-0007-1081-324X), [`https://jordanendres.com`](https://jordanendres.com))
- **Date:** `2026-12-23` · **Version:** `1.0.0`
- **Licensing:** Technical report, LaTeX source, and figures **`CC-BY-4.0`** · Verification scripts and style code **`MIT`** · Archived JSON receipts and checksums **`CC0-1.0`** (see `LICENSE.md`)

## Archive Contents

| Path | Description |
| :--- | :--- |
| `verified_smat_preprint.pdf` | Compiled 2-column independent technical report (Tectonic `0.17.0` + TinyTeX `pdflatex` page-parity verified) |
| `verified_smat_preprint.tex` | Standalone LaTeX manuscript source (bundled with `jdendres-report.sty`) |
| `verified_smat_preprint_manifest.md` | Machine-parseable receipt-bound Markdown manifest (`6/6` required + `1` companion Dev-replay SHA-256 receipts) |
| `scripts/verify_preprint_receipts.py` | Zero-dependency Python stdlib fail-closed receipt & epistemic linter (`HN11`, `HN12`, `HN16`) |
| `receipts/*.json` | Verbatim SHA-256-pinned paired-control empirical receipts (`6` required + `1` companion Dev replay + `3` Palomar receipts) |
| `.zenodo.json`, `CITATION.cff`, `codemeta.json` | Canonical archival metadata (`affiliation: null`, bare ORCID `0009-0007-1081-324X`) |
| `SHA256SUMS.txt` | Deterministic SHA-256 checksums across all archival package files |

## Offline Verification (`0 B` GPU, Python Stdlib Only)

Verify every SHA-256 receipt binding, empirical table value, paired-control workstation profile, anti-cross-hardware non-comparability gate (`HN16`), and zero-autonomous-publish gate (`HN12`) directly from the unpacked archive:

```bash
python scripts/verify_preprint_receipts.py verified_smat_preprint_manifest.md --mode publish --json
```

Verify archive file integrity:

```bash
sha256sum -c SHA256SUMS.txt
```

## AI Assistance & Non-Affiliation Disclaimer

Prepared with AI assistance from **Gemini 4 Neon xHigh** (and **Gemini Helium (XHigh)** for Stage 1--2 OpenSSLCodeCert peer implementation) via Antigravity. All architectural specifications, formal proofs, verification harnesses, and publication gates were independently audited and executed locally by the author.

This work is independent research by Jordan D. Endres and is not affiliated with, endorsed by, sponsored by, or officially connected to Google LLC, Google DeepMind, Alphabet Inc., Microsoft Research, Kaggle, NVIDIA Corporation, AMD, or Springer Nature / Nature Portfolio. Preprints are self-published independent technical reports; any references to Gemini, Google, Microsoft, NVIDIA, or AMD products denote third-party tools or hardware used or evaluated, and all trademarks belong to their respective owners.
