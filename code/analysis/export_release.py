"""Release export of the norms tables (STUDY_alive_idioms.md, "Release the norms"). Counts and item strings only,
never corpus text. Local build; nothing is uploaded here.
in:  R:/dict_src/norms_table/<lang>.parquet, .meta.json, .check.json
out: R:/dict_src/norms_release/<lang>.csv, <lang>.parquet, README.md
Left out of the release: rows with src 'unlisted' (no licensed inventory entry behind the string), and for yue every
row whose sources include CC-Canto or KFCD until their terms are checked.
usage: python -I -X utf8 _dev/norms/export_release.py [LANGS]"""
import datetime, json, pathlib, sys
import os
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import fp_correct

T, OUT = pathlib.Path('R:/dict_src/norms_table'), pathlib.Path(os.environ.get('OUT_DIR', 'R:/dict_src/norms_release'))
ALL = 'en,de,es,fr,it,ja,ko,pt,ru,tl,yue,zh'.split(',')
HOLD = ('cccanto', 'kfcd')
lines = []

HEAD = """# Spoken norms for multiword expressions, 12 languages (built {date})

One file per language (CSV and Parquet). One row per inventory item. Counts and item strings only; no corpus text.

| lang | rows | rows with spoken hits | spoken corpus | videos | detection floor (per million) | split-half r | reliability | written corpus | rows held back |
|---|---|---|---|---|---|---|---|---|---|
"""

TAIL = """

## Columns
- `id`, `item`, `type`, `sources` (inventory sources), `mined` (found by corpus mining, not from a dictionary),
  `shared_display` (the item shares its display string, and so its count, with another item).
- `spoken_count`, `spoken_units`, `spoken_rate_pm`: hits in YouTube speech, corpus size, hits per million units
  (words; characters for zh, yue, ja, ko). `ci_low`, `ci_high`: Garwood exact Poisson 95% interval, as a rate.
- `videos`: videos with at least one hit. `dp`: Gries DP over videos (0 = spread evenly, 1 = one video).
  `alive_3_videos`: heard in 3 or more videos. Channel ids are not known for most videos, so the unit is the video.
- `written_*`: Leipzig Corpora Collection news sentences (tl: Wikipedia). Empty where not counted.
- `street_*`: the subset of the spoken corpus that is street interviews (Easy Languages videos, subtitles read off the
  picture). Native and unscripted, but small. Already included in `spoken_*`. Only es, fr, de, it, pt, ru have enough.
- `forum_*`: forum posts. Only yue so far (LIHKG), where it stands in as the written side.
- `translated_*`: film/TV subtitles (OpenSubtitles) plus TED talks pooled. Outside English most of this is translated,
  not native speech. It is kept only to show the difference; use `spoken_*` for native rates.
- `false_match_zeroed`: True where every judged hit line of a rare item (1-3 videos) was a false match, so its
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
"""


def export(lang):
    df = pd.read_parquet(T / f'{lang}.parquet'); m = json.loads((T / f'{lang}.meta.json').read_text(encoding='utf-8'))
    ck = T / f'{lang}.check.json'; c = json.loads(ck.read_text(encoding='utf-8')) if ck.exists() else {}
    u = m['units']; n0 = len(df)
    raw = df.yt_count.copy(); df = fp_correct.apply(df, lang); fz = (raw > 0) & (df.yt_count == 0)
    df.loc[fz, 'ci_low'] = 0.0; df.loc[fz, 'ci_high'] = round(3.6889 / u['yt'] * 1e6, 4); df.loc[fz, 'dp'] = float('nan'); df.loc[fz, 'alive'] = False
    df = df[df.src != 'unlisted']
    held = df.src.str.contains('|'.join(HOLD)) if lang == 'yue' else pd.Series(False, index=df.index)
    df = df[~held]
    tu = u['film'] + u['ted']
    tc = df.film_count.fillna(0).astype(int) + df.ted_count.fillna(0).astype(int)
    out = pd.DataFrame({
        'id': df.id, 'item': df.display, 'type': df.type, 'sources': df.src, 'mined': df.mined, 'shared_display': df.shared_display,
        'spoken_count': df.yt_count, 'spoken_units': u['yt'], 'spoken_rate_pm': df.yt_rate, 'ci_low': df.ci_low, 'ci_high': df.ci_high,
        'videos': df.yt_videos, 'dp': df.dp, 'alive_3_videos': df.alive, 'false_match_zeroed': fz.loc[df.index],
        'written_count': df.written_count, 'written_units': u['written'] or pd.NA, 'written_rate_pm': df.written_rate,
        'street_count': df.ocr_count if u.get('ocr') else pd.NA, 'street_videos': df.ocr_videos if u.get('ocr') else pd.NA,
        'street_units': u.get('ocr') or pd.NA, 'street_rate_pm': df.ocr_rate if u.get('ocr') else pd.NA,
        'forum_count': df.forum_count, 'forum_units': u['forum'] or pd.NA, 'forum_rate_pm': df.forum_rate,
        'translated_count': tc if tu else pd.NA, 'translated_units': tu or pd.NA,
        'translated_rate_pm': (tc / tu * 1e6).round(4) if tu else pd.NA,
        'category': df.category, 'structural_zero': df.structural_zero})
    for col in ('written_units', 'forum_units', 'translated_count', 'translated_units', 'street_count', 'street_videos', 'street_units'):
        out[col] = out[col].astype('Int64')
    for col in ('translated_rate_pm', 'street_rate_pm'):
        out[col] = out[col].astype('Float64')
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / f'{lang}.csv', index=False, encoding='utf-8'); out.to_parquet(OUT / f'{lang}.parquet', index=False)
    lines.append(f"| {lang} | {len(out):,} | {int((out.spoken_count > 0).sum()):,} | {u['yt']:,} {m['unit']} | {m['videos']:,} | "
                 f"{1e6 / u['yt']:.3f} | {c.get('split_half_r', '')} | {'stable' if c.get('stable') else 'not yet stable'} | "
                 f"{(m.get('written_src') or 'not counted')} | {n0 - len(out)} |")
    print(f'{lang}: {len(out)} rows released, {n0 - len(out)} held back ({int(held.sum())} licence hold, {n0 - len(df) - int(held.sum())} unlisted)')


for lang in (sys.argv[1].split(',') if len(sys.argv) > 1 else ALL):
    export(lang)
(OUT / 'README.md').write_text(HEAD.format(date=datetime.date.today().isoformat()) + '\n'.join(lines) + TAIL, encoding='utf-8')
