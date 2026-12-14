# Release history

## 1.1.0 · 14 December 2026

- Added an offline phrase explorer, Python API and command-line lookup. The browser edition includes the twelve main language tables and supports single-record JSON export.
- Grouped identical display forms while preserving the original IDs. A normalized query that matches several spellings leaves their counts separate.
- Distinguished missing entries from zero observations and from counts set to zero after review.
- Added checks for source IDs, shared counts, corpus denominators, rates, CSV and Parquet agreement and offline browser behavior.
- Restored notes about the public inventory and research selection. The research data and original analysis files are unchanged from the preceding source revision. The data citation remains separate from the software version.

## [1.0.2](https://github.com/chessy795/listed-but-unspoken-data/releases/tag/v1.0.2) · 6 December 2026

Added separate automatic-caption comparison files for Italian, Portuguese and Japanese, plus code for the conversation comparison and corpus checks.

## [1.0.1](https://github.com/chessy795/listed-but-unspoken-data/releases/tag/v1.0.1) · 6 December 2026

Corrected the Cantonese coverage and dispersion calculations. The extract lacked video identifiers, so the corrected analysis counted each of 101,233 transcript clips as one unit alongside 1,051 videos. Spoken hit counts and rates stayed the same. Added validation code for five languages.

## [1.0.0](https://github.com/chessy795/listed-but-unspoken-data/releases/tag/v1.0.0) · 6 December 2026

Released spoken frequency tables, matching code and analysis scripts.
