# Spoken norms for multiword expressions, 12 languages (built 2026-12-06)

One file per language (CSV and Parquet). One row per inventory item. Counts and item strings only; no corpus text.

| lang | rows | rows with spoken hits | spoken corpus | videos | detection floor (per million) | split-half r | reliability | written corpus | rows held back |
|---|---|---|---|---|---|---|---|---|---|
| en | 24,350 | 17,070 | 281,983,450 words | 245,906 | 0.004 | 0.976 | stable | eng_news_2024_1M-sentences.txt | 0 |
| de | 7,204 | 5,103 | 24,799,455 words | 19,787 | 0.040 | 0.96 | stable | deu_news_2024_1M-sentences.txt | 2 |
| es | 6,120 | 4,113 | 32,314,755 words | 32,427 | 0.031 | 0.955 | stable | spa_news_2024_1M-sentences.txt | 1 |
| fr | 9,475 | 6,094 | 26,282,373 words | 22,150 | 0.038 | 0.921 | stable | fra_news_2024_1M-sentences.txt | 1 |
| it | 3,766 | 2,770 | 11,498,691 words | 13,903 | 0.087 | 0.952 | stable | ita_news_2024_1M-sentences.txt | 0 |
| ja | 11,984 | 4,425 | 19,853,088 characters | 14,486 | 0.050 | 0.755 | not yet stable | jpn_news_2011_1M-sentences.txt | 0 |
| ko | 15,401 | 2,811 | 48,305,244 characters | 29,919 | 0.021 | 0.895 | not yet stable | kor_news_2022_1M-sentences.txt | 7 |
| pt | 3,195 | 2,150 | 14,413,094 words | 14,067 | 0.069 | 0.952 | stable | por_news_2024_1M-sentences.txt | 1 |
| ru | 3,150 | 2,516 | 38,793,516 words | 50,320 | 0.026 | 0.982 | stable | rus_news_2024_1M-sentences.txt | 0 |
| tl | 515 | 238 | 11,524,836 words | 6,804 | 0.087 | 0.896 | not yet stable | tgl_wikipedia_2021_100K-sentences.txt | 8 |
| yue | 2,283 | 937 | 13,503,201 characters | 102,284 | 0.074 | 0.716 | not yet stable | not counted | 6947 |
| zh | 51,055 | 4,503 | 5,118,080 characters | 2,096 | 0.195 | 0.459 | not yet stable | zho_news_2020_300K-sentences.txt | 1 |

## Columns
- `id`, `item`, `type`, `sources` (inventory sources), `mined` (found by corpus mining, not from a dictionary),
  `shared_display` (the item shares its display string, and so its count, with another item).
- `spoken_count`, `spoken_units`, `spoken_rate_pm`: hits in YouTube speech, corpus size, hits per million units
  (words; characters for zh, yue, ja, ko). `ci_low`, `ci_high`: Garwood exact Poisson 95% interval, as a rate.
- `videos`: videos with at least one hit. `dp`: Gries DP over videos (0 = spread evenly, 1 = one video).
  `alive_3_videos`: heard in 3 or more videos. Channel ids are not known for most videos, so the unit is the video.
  For yue the unit is a video or a machine-transcript clip (no video ids in that source); see the top README, 1.0.1.
- `written_*`: Leipzig Corpora Collection news sentences (tl: Wikipedia). Empty where not counted.
- `street_*`: the subset of the spoken corpus that is street interviews (Easy Languages videos, subtitles read off the
  picture). Native and unscripted, but small. Already included in `spoken_*`. Only es, fr, de, it, pt, ru have enough.
- `forum_*`: forum posts. Only yue so far (LIHKG), where it stands in as the written side.
- `translated_*`: film/TV subtitles (OpenSubtitles) plus TED talks pooled. Outside English most of this is translated,
  not native speech. It is kept only to show the difference; use `spoken_*` for native rates.
- `false_match_zeroed`: True where every judged line of a rare item (1-3 videos; the first matched line per video, up to 300 characters) was a false match, so its
  spoken counts were set to 0. Judges: Claude Haiku 5.5, or Codex gpt-6.2-sol where Haiku did not run.
- `category`: spoken_only, written_only, both, neither (spoken hits vs written hits). Empty where no written count.
- `structural_zero`: not assigned yet.

## Reliability
Split-half r: the videos are cut into two random halves, rates computed per half, Spearman correlation over items
with any hit, averaged over 20 random splits (seeds 1-20) and Spearman-Brown corrected to the full corpus
(2r / (1 + r)). Below 0.9 the ranking is labelled "not yet stable"; rates of rare items there are rough.
The detection floor is one hit in the spoken corpus. A zero count means "not seen", not "not used".

## Not included yet
The norms-matched flag, the coverage curve, the matcher version and the measured recall loss.

## Licence
CC BY-SA 4.0. Item strings come from Wiktionary, Urimalsaem and KRDict (CC BY-SA) and other inventories listed in
`sources`. Written counts derive from the Leipzig Corpora Collection (CC BY). YouTube speech counts derive from YODAS
(CC BY) plus subtitles read locally. yue speech: YouTube machine transcripts plus Hong Kong subtitles read off the
picture (Emilia was dropped on 2026-11-29: most of its transcripts are standard written Chinese). Rows held back: strings with no inventory entry, and for yue the CC-Canto and
KFCD items until their terms are checked.
