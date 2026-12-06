"""One evidence table for the alive-idioms study, from the current tables only (R:/dict_src/norms_table/<lang>.csv).
One definition for every language:
  dictionary item = not mined, not a built-in/curated/frame/unlisted row, one row per display, and its display matches
  itself under the extension matcher (alive/canon/selfmatch_<lang>.json). Native speech = YouTube.
Outputs
  1. Never-heard share now, with interval, alive share (3+ videos), stability.
  2. Never-heard share at one common corpus size (5M units), by thinning videos: mean of (1 - f)^videos.
     Checked against the tables from before the full recount (R:/dict_src/_backup/2026-11-28_yodas_full).
  3. What a zero means: the 95% upper bound on the rate of a zero-hit item.
  4. Matcher recall samples (26 Nov) re-read against today's counts.
usage: python -I -X utf8 _dev/norms/evidence_table.py     out: R:/dict_src/alive/EVIDENCE.md"""
import json, pathlib
import numpy as np, pandas as pd
import sys; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import fp_correct

T = pathlib.Path('R:/dict_src/norms_table'); OLD = pathlib.Path('R:/dict_src/_backup/2026-11-28_yodas_full')
A = pathlib.Path('R:/dict_src/alive')
LANGS = 'en es fr de it pt ru tl ko ja yue zh'.split()
NAMES = dict(en='English', es='Spanish', fr='French', de='German', it='Italian', pt='Portuguese', ru='Russian', tl='Tagalog',
             ko='Korean', ja='Japanese', yue='Cantonese', zh='Mandarin')
DROP_SRC = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
COMMON = 5_000_000


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def load(folder, lang):
    d = pd.read_csv(folder / f'{lang}.csv', low_memory=False)
    if folder == T: d = fp_correct.apply(d, lang)   # false-hit correction, current tables only
    meta = json.loads((folder / f'{lang}.meta.json').read_text(encoding='utf-8'))
    chk = json.loads((folder / f'{lang}.check.json').read_text(encoding='utf-8'))
    rows = len(d); heard_all = int((d.yt_count > 0).sum())
    d = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP_SRC)].drop_duplicates('display')
    sm = json.loads((A / f'canon/selfmatch_{lang}.json').read_text(encoding='utf-8'))['self']
    ok = d.display.map(sm); unknown = int(ok.isna().sum()); struct = int((ok == False).sum())  # noqa: E712
    d = d[ok != False].reset_index(drop=True)  # noqa: E712
    return d, meta, chk, dict(rows=rows, heard_all=heard_all, struct=struct, unknown=unknown)


def thinned_zero(d, f):
    return float(np.mean((1 - f) ** d.yt_videos.values)) if f < 1 else float((d.yt_count == 0).mean())


out = ['# Alive idioms: evidence table', '',
       'Built by `_dev/norms/evidence_table.py` from the current tables. One definition for all 12 languages: dictionary items only '
       '(mined, built-in, curated, frame and unlisted rows dropped), one row per display, items whose display cannot match itself dropped. '
       'Native speech = YouTube. Units are words, or characters for Korean, Japanese, Cantonese and Mandarin, so compare within a script group.', '']
t1 = ['## 1. Never heard in native speech, today', '',
      '| Language | items | cannot match itself (dropped) | YouTube, million units | videos | never heard on YouTube (95% interval) | never heard in YouTube, film or TED | alive: 3+ videos | split-half r | label |', '|---|---|---|---|---|---|---|---|---|---|']
t2 = ['## 2. The same share at one corpus size', '',
      f'The never-heard share falls as the corpus grows, so the raw shares in table 1 are not comparable across languages. '
      f'Here every language is thinned to {COMMON / 1e6:.0f} million units of YouTube text: each video is kept with probability f, and an item stays unheard with probability (1 - f)^videos.', '',
      '| Language | never heard, today | at 5M units | corpus today, million units |', '|---|---|---|---|']
t2b = ['### Check of the thinning', '', 'The column controls corpus size only. The lists still differ in length and source, and characters are not words. Thinning ran 0.2 to 1.7 points high in every check, so differences of a point or two are ties.', '',
       'For languages recounted on 28 November, the old smaller table is the test: thin today\'s counts to the old size and compare with what the old table really showed (same items).', '',
       '| Language | old size, million units | predicted by thinning | old table | difference, points |', '|---|---|---|---|---|']
t3 = ['## 3. What a zero means', '',
      'An item with zero hits is below the detection floor, not dead. The bound is the 95% upper limit for one item (3 / units). Across thousands of zero-hit items some will sit above it.', '',
      '| Language | zero-hit items | each is rarer than one per ... million units | never heard on YouTube but heard in film or TED | never heard in speech but found in news |', '|---|---|---|---|---|']
t4 = ['## 4. Matcher recall, re-read against today\'s counts', '',
      'On 26 November, 100 zero-hit items per language were searched loosely in the raw text and each snippet judged (one model judge). '
      'Those samples came from the older, smaller corpus. This table shows how many are still zero today and how many of those had a judged real use the matcher missed.', '',
      '| Sample | sampled | found in today\'s tables | still never heard today | of those, real use the matcher missed | 95% interval | real use counted under a sibling entry |', '|---|---|---|---|---|---|---|']
checks = []
for lang in LANGS:
    d, meta, chk, info = load(T, lang); u = meta['units']; n = len(d); uy = u['yt']
    z = int((d.yt_count == 0).sum()); lo, hi = wilson(z, n)
    spoken = d.yt_count + d.film_count.fillna(0) + d.ted_count.fillna(0); z_any = int((spoken == 0).sum())
    has_other = (u.get('film', 0) + u.get('ted', 0)) > 0
    t1.append(f"| {NAMES[lang]} | {n:,} | {info['struct']:,} | {uy / 1e6:.1f} | {chk['videos']:,} | {z / n:.1%} [{lo:.1%}, {hi:.1%}] | "
              f"{(f'{z_any / n:.1%}' if has_other else 'no film or TED text')} | {d.alive.astype(bool).mean():.1%} | {chk['split_half_r']:.2f} | {'stable' if chk['stable'] else 'not yet stable'} |")
    t2.append(f'| {NAMES[lang]} | {z / n:.1%} | {thinned_zero(d, min(1, COMMON / uy)):.1%} | {uy / 1e6:.1f} |')
    if (OLD / f'{lang}.csv').exists():
        o, ometa, _, _ = load(OLD, lang); ou = ometa['units']['yt']
        if ou < uy * 0.9:
            m = d.merge(o[['display', 'yt_count']], on='display', suffixes=('', '_old'))
            pred = thinned_zero(m, ou / uy); act = float((m.yt_count_old == 0).mean())
            t2b.append(f'| {NAMES[lang]} | {ou / 1e6:.1f} | {pred:.1%} | {act:.1%} | {(pred - act) * 100:+.1f} |')
    only_tr = int(((d.yt_count == 0) & (spoken > 0)).sum())
    wr = int(((spoken == 0) & (d.written_count.fillna(0) > 0)).sum()) if u.get('written') else None
    t3.append(f"| {NAMES[lang]} | {z:,} | {uy / 3e6:.0f} | {(f'{only_tr:,} ({only_tr / z:.0%})' if has_other else 'no film or TED text')} | {(f'{wr:,} ({wr / max(z_any, 1):.0%})' if wr is not None else 'news not in table')} |")
    checks.append(f"{lang}: table rows {info['rows']:,}, heard on YouTube among all rows {info['heard_all']:,}, items with no self-match record {info['unknown']}")
    for key in ([lang, lang + '_krdict'] if lang == 'ko' else [lang]):
        sp = A / f'recall/audit/sample_{key}.json'
        if not sp.exists(): continue
        items = json.loads(sp.read_text(encoding='utf-8'))['items']
        lab = {}
        for line in (A / f'recall/audit/{key}_labels.jsonl').read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line); lab.setdefault(r['item'], set()).add(r['label'])
        full = fp_correct.apply(pd.read_csv(T / f'{lang}.csv', low_memory=False), lang).drop_duplicates('display').set_index('display')
        names = [it['display'] for it in items]; found = [x for x in names if x in full.index]
        tot = full.loc[found, 'yt_count'] + full.loc[found, 'film_count'].fillna(0) + full.loc[found, 'ted_count'].fillna(0)
        still = [x for x in found if tot[x] == 0]
        miss = sum('miss' in lab.get(x, ()) for x in still); dup = sum('dup' in lab.get(x, ()) and 'miss' not in lab.get(x, ()) for x in still)
        lo, hi = wilson(miss, len(still)) if still else (0, 0)
        t4.append(f"| {NAMES[lang]}{' (KRDict)' if key.endswith('krdict') else ''} | {len(names)} | {len(found)} | {len(still)} | {miss} ({miss / max(len(still), 1):.0%}) | {lo:.0%} to {hi:.0%} | {dup} |")
t5 = ['## 5. By dictionary source (Korean, Japanese, Cantonese, Mandarin)', '',
      'The European rows of tables 1 and 2 are Wiktionary lists. These four languages mix several dictionaries, so they are split here. A Cantonese item listed in several dictionaries counts in each.', '',
      '| Language | source | items | never heard today | at 5M units |', '|---|---|---|---|---|']
LAB = {'ko': {'': 'Wiktionary', 'urimalsaem': 'Urimalsaem (full dictionary)', 'krdict': 'KRDict (learner dictionary)', 'sajaseongeo': 'four-character idiom list'},
       'ja': {'': 'JMdict set', 'jawikt': 'Japanese Wiktionary'}}
for lang in ['ko', 'ja', 'yue', 'zh']:
    d, meta, _, _ = load(T, lang); f = min(1, COMMON / meta['units']['yt'])
    if lang == 'yue':
        groups = {k: d[d.src.fillna('').str.split('+').apply(lambda x: k in x)] for k in ['enwikt', 'kfcd', 'cccanto', 'rime', 'hkcancor']}
    elif lang == 'zh':
        groups = {k: g for k, g in d.groupby(d.type.fillna('other')) if len(g) >= 500}
    else:
        groups = {LAB[lang].get(k, k): g for k, g in d.groupby(d.src.fillna(''))}
    for k, g in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        t5.append(f'| {NAMES[lang]} | {k} | {len(g):,} | {(g.yt_count == 0).mean():.1%} | {thinned_zero(g, f):.1%} |')
dd = fp_correct.apply(pd.read_csv(T / 'de.csv', low_memory=False), 'de'); dd = dd[~dd.mined.astype(bool) & ~dd.src.fillna('').isin(DROP_SRC)].drop_duplicates('display')
smd = json.loads((A / 'canon/selfmatch_de.json').read_text(encoding='utf-8'))['self']; dz = dd[dd.display.map(smd) == False]  # noqa: E712
t5 += ['', f'German: of the {len(dz):,} items dropped because their display cannot match itself, {int((dz.yt_count > 0).sum()):,} have YouTube hits and {int((dz.yt_count == 0).sum()):,} have none. By type: ' + ', '.join(f'{k} {v:,}' for k, v in dz.type.value_counts().head(4).items()) + '.']
t4 += ['', 'These are floors for English, Spanish, Korean and Japanese: the loose search ran on the older text only, and the text added on 28 November was never searched. Mandarin text did not change.',
       'Recall was not measured for French, German, Italian, Portuguese, Russian, Tagalog or Cantonese. No correction is applied to them.']
for t in (t1, t2, t2b, t3, t4, t5):
    out += t + ['']
out += ['## Reproduction checks', ''] + ['- ' + c for c in checks] + ['',
        '## Not on disk', '',
        '- An established spoken corpus to compare the English YouTube rates against (Spoken BNC2014 needs a sign-up).',
        '- The old growth-curve fit (`alive/core/alive_curve_summary.csv`) put the English floor near 62%. The full recount is far below that, so no extrapolated floor is reported.']
(A / 'EVIDENCE.md').write_text('\n'.join(out), encoding='utf-8'); print('\n'.join(out))
