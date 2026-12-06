# Listed but Unspoken: spoken frequency norms for dictionary phrases in 12 languages

**Version 1.0.2 (December 2026).** DOI (all versions): [10.5281/zenodo.24886482](https://doi.org/10.5281/zenodo.24886482). Accompanies the preprint *Listed but unspoken* (Pang, 2026; [10.5281/zenodo.24893396](https://doi.org/10.5281/zenodo.24893396)).

This dataset gives a spoken frequency for every multiword entry of phrase dictionaries in 12 languages. Entries include idioms, proverbs, phrasal verbs, collocations, social formulas, set phrases, and Chinese chengyu and xiehouyu. The frequencies come from human-uploaded YouTube captions.

| | |
|---|---|
| Languages | English, German, French, Spanish, Italian, Portuguese, Russian, Tagalog, Japanese, Korean, Mandarin, Cantonese |
| Dictionary items | 133,302 (paper definition), 138,498 rows released, including corpus-mined phrases (marked `mined`); see `data/README.md` |
| Speech | 528 million words or characters of uploaded (not automatic) YouTube captions, except Cantonese (machine transcripts of Hong Kong YouTube clips plus subtitles read off the picture); 5–282M per language |
| Comparison text | news (Leipzig Corpora Collection), film/TV subtitles and TED talks (pooled) |
| Per item | spoken count, rate per million, 95% interval, number of videos, dispersion (Gries DP), news count |

## Main numbers (from `HEADLINE_NUMBERS.md`)
- With Mandarin counted in the 509.0M-character Emilia corpus, an estimated 77,100 of 133,302 dictionary items (57.8%) never occur once in the speech counted. This is the headline figure of the preprint. It applies the sampled false-match correction described there to the raw Emilia counts in `data/zh_emilia_nc.csv`.
- With Mandarin counted only in its 5.1M characters of YouTube captions (`data/zh.csv`), the share is 88,269 (66.2%). Without Mandarin it is 50%.
- The never-heard share depends on corpus size. In English it is 68.5% in a 5-million-word sample and 29.4% in the full 282 million words.
- Korean, same 48 million characters: 53.9% of idioms in the learner dictionary (KRDict) are never heard, against 91.2% in the full dictionary (Urimalsaem).
- A zero means "not seen in this much speech", not "not used in the language".

## Changes in 1.0.2
- Second track with YouTube automatic captions (YODAS automatic-caption subsets, CC BY 3.0) for Italian, Portuguese and Japanese: `data/<lang>_auto_track.csv` (auto_count, auto_videos, auto_units, auto_rate_pm per item). Counted apart from the manual captions; no false-match check. Korean was tested and left out, because automatic captions lowered its reliability.
- Code for the conversation benchmark (Switchboard, AMI), the corpus hygiene audit and the automatic-caption track: `code/analysis/conv/`.

## Changes in 1.0.1
- Cantonese: our extract of the alvanlii/cantonese-youtube machine transcripts kept no video ids, so 1.0.0 counted its 10.0M characters as one video. Each of its 101,233 clips is now its own unit next to the 1,051 OCR videos. `videos`, `dp` and `alive_3_videos` in `data/yue.*` are recomputed over these units (`code/analysis/yue_units_release.py`); counts and rates are unchanged. With 100,000+ short units, DP runs high for every item, so compare Cantonese DP only within Cantonese.
- Validation code added (`code/analysis/validation/`): the Spanish idiom norms of Gavilán et al. (2021), counted like the other four norm sets, and a joint model of familiarity on YouTube, film and news rates.
- `code/analysis/yue_asr_clips.js`, `code/analysis/yue_units.py`: Cantonese clip-level counts, split-half and 5M thinning. Figure 1 script now draws the Emilia Mandarin curve.

## Files
- `data/<lang>.csv` and `data/<lang>.parquet`: one row per item. Columns are described in `data/README.md`.
- `HEADLINE_NUMBERS.md`: the summary numbers above, generated from these tables.

No corpus text is included. Only item strings and counts are released.

## How the counts were made
1. One phrase matcher for all 12 languages. It handles inflection and open slots ("stand in someone's shoes").
2. Rare hits (items heard in 1–3 videos) were read by a model judge. An item is set to zero when every judged line was a false match; the `false_match_zeroed` column marks these items.
3. Two different model judges agreed on 90% of 14,444 judged lines.

## Known limits
- **Small corpora:** Mandarin YouTube captions (5.1M characters), Cantonese and Japanese fall below a split-half reliability of 0.9, and Korean and Tagalog sit at it. Treat their rare-item rates as rough. The Emilia Mandarin counts are reliable (split-half .97 by speaker).
- **Licence of the Emilia file:** `data/zh_emilia_nc.csv` is CC BY-NC 4.0, following the Emilia corpus. See `data/zh_emilia_nc.LICENSE.md`.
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
See `CITATION.cff`. The preprint describing the method: https://doi.org/10.5281/zenodo.24893396
