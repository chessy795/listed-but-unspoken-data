# Listed but Unspoken: spoken frequency norms for dictionary phrases in 12 languages

**Version 0.1 (December 2026), preliminary.** Counts may change as the false-match check is completed.

This dataset gives a spoken frequency for every multiword entry of phrase dictionaries in 12 languages. Entries include idioms, proverbs, phrasal verbs, collocations, social formulas, set phrases, and Chinese chengyu and xiehouyu. The frequencies come from human-uploaded YouTube captions.

| | |
|---|---|
| Languages | English, German, French, Spanish, Italian, Portuguese, Russian, Tagalog, Japanese, Korean, Mandarin, Cantonese |
| Dictionary items | 133,302 (paper definition), 138,498 rows released, including corpus-mined phrases (marked `mined`); see `data/README.md` |
| Speech | 528 million words or characters of uploaded (not automatic) YouTube captions; 5–282M per language |
| Comparison text | news (Leipzig Corpora Collection), film/TV subtitles and TED talks (pooled) |
| Per item | spoken count, rate per million, 95% interval, number of videos, dispersion (Gries DP), news count |

## Main numbers (from `HEADLINE_NUMBERS.md`)
- 88,269 of 133,302 dictionary items (66.2%) never occur once in the speech counted. Mandarin has the most items; without Mandarin the share is still 50%.
- The never-heard share depends on corpus size. In English it is 68.5% in a 5-million-word sample and 29.4% in the full 282 million words.
- Korean, same 48 million characters: 53.9% of idioms in the learner dictionary (KRDict) are never heard, against 91.2% in the full dictionary (Urimalsaem).
- A zero means "not seen in this much speech", not "not used in the language".

## Files
- `data/<lang>.csv` and `data/<lang>.parquet`: one row per item. Columns are described in `data/README.md`.
- `HEADLINE_NUMBERS.md`: the summary numbers above, generated from these tables.

No corpus text is included. Only item strings and counts are released.

## How the counts were made
1. One phrase matcher for all 12 languages. It handles inflection and open slots ("stand in someone's shoes").
2. Rare hits (items heard in 1–3 videos) were read by a model judge. An item is set to zero when every judged line was a false match; the `false_match_zeroed` column marks these items.
3. Two different model judges agreed on 90% of 14,444 judged lines.

## Known limits
- **Small corpora:** Mandarin (5.1M characters), Cantonese, Japanese, Korean and Tagalog fall below a split-half reliability of 0.9. Treat their rare-item rates as rough.
- **Missed uses:** the matcher misses some modified idioms ("the beans got spilled"). In checked samples, 1–8% of never-heard items had a missed real use. Zeros are therefore a ceiling on the never-heard share and counts are a floor.
- **Kind of speech:** YouTube captions are mostly planned talk to camera, not casual conversation.
- **Cantonese:** items from CC-Canto and KFCD are held back until their terms are checked.

## Sources and licences
| Part | Source | Licence |
|---|---|---|
| en, de, fr, es, it, pt, ru, tl items; parts of ko, ja, yue | Wiktionary via Wiktextract / kaikki.org | CC BY-SA 4.0 |
| ko items | Urimalsaem and KRDict, National Institute of Korean Language | CC BY-SA 2.0 KR |
| ko four-character idioms | LiF-Lee/idioms (GitHub) | MIT |
| ja items | JMdict (EDRDG) | CC BY-SA 4.0 |
| zh items | chinese-xinhua chengyu and xiehouyu (pwxcoo), THUOCL | MIT, as declared by those repositories |
| yue items | rime-cantonese, HKCanCor | CC BY 4.0 (to confirm) |
| Speech counts | YODAS manual-caption subsets (Li et al., 2023) | CC BY 3.0 |
| News counts | Leipzig Corpora Collection (Goldhahn et al., 2012) | CC BY 4.0 |
| Film/TV counts | OpenSubtitles (Lison & Tiedemann, 2016) | counts only |

This dataset is released under **CC BY-SA 4.0** (see `LICENSE`), because most item strings come from CC BY-SA sources.

## Citation
See `CITATION.cff`. A preprint describing the method is in preparation.
