# Code

Scripts as used for the preprint "Listed but unspoken" (Pang, 2026). They are published for transparency and reuse.
They read the author's local corpora (YouTube captions, OpenSubtitles, TED, Leipzig news, Emilia transcripts), which are not redistributed, so they will not run end to end without those inputs. Paths in the scripts point to the author's local drives.

- `matcher/lang.js`, `matcher/idioms.js`: the phrase matcher of the Phrasebound browser extension (tokenising and matching per language).
- `matcher/corpus_attest.js`: loads the matcher in Node and counts dictionary items in corpus lines.
- `analysis/emilia_count.js`: counts the Mandarin list in the Emilia transcripts.
- `analysis/fp_correct.py`, `analysis/emilia_fp_apply.py`: false-match correction (item level; sampled estimate for Emilia).
- `analysis/export_release.py`: builds the released `data/*.csv` and `*.parquet` files.
- `analysis/check_table.py`: table checks and split-half reliability.
- `analysis/evidence_table.py`, `analysis/headline_numbers.py`, `analysis/paper_tables.py`, `analysis/paper_figures_v02.py`: numbers, tables and figures in the paper.
- `analysis/emilia_compare.py`, `analysis/asr_agree.js`: Mandarin corpus comparison and the transcript-agreement check.
- `analysis/yue_asr_clips.js`, `analysis/yue_units.py`, `analysis/yue_units_release.py`: Cantonese machine-transcript clips as units (counts, split-half, thinning, released columns).
- `analysis/export_auto_track.py`, `analysis/conv/`: automatic-caption track (it, pt, ja), conversation benchmark (Switchboard, AMI) and corpus hygiene audit.
- `analysis/validation/`: human-norms validation (item lists, counting, correlations, Fisher-z pooling, joint YouTube/film/news model) for English, German, French, Italian and Spanish norm sets.

The dictionary inventories match the `item` column of each `data/<lang>.csv`.
