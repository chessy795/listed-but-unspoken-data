"""Mandarin never-heard shares: published YouTube captions (YODAS, mostly Taiwanese, 5.1M chars) vs Emilia/ZH
(mainland machine transcripts), full size and thinned to the YODAS size (random speakers, 5 seeds).
Raw matcher counts on both sides (no false-match correction), one row per display string as in the zh table.
in:  R:/dict_src/norms_table/zh.csv, R:/dict_src/transfer/zh_emilia.part*.json
out: R:/dict_src/alive/zh_emilia/COMPARE.md + compare.json; merged counts R:/dict_src/transfer/zh_emilia.json
usage: python -I -X utf8 _dev/norms/emilia_compare.py"""
import glob, json, pathlib, random
from collections import Counter, defaultdict
import pandas as pd

T = pathlib.Path('R:/dict_src/transfer')
OUT = pathlib.Path('R:/dict_src/alive/zh_emilia'); OUT.mkdir(parents=True, exist_ok=True)

parts = sorted(glob.glob(str(T / 'zh_emilia.part*.json')))
yt, units, lines = defaultdict(Counter), Counter(), 0
for p in parts:
    d = json.load(open(p, encoding='utf-8'))
    for v, bag in d['yt'].items():
        yt[v].update(bag)
    units.update(d['ytUnits']); lines += d['lines']['yt']
json.dump({'units': {'yt': sum(units.values())}, 'lines': {'yt': lines}, 'yt': yt, 'ytUnits': units},
          open(T / 'zh_emilia.json', 'w', encoding='utf-8'))
total = sum(units.values())

tab = pd.read_csv('R:/dict_src/norms_table/zh.csv').drop_duplicates('display')
old_units = json.load(open('R:/dict_src/norms_table/zh.meta.json', encoding='utf-8'))['units']['yt']


def counts(speakers):
    c, s = Counter(), Counter()
    for v in speakers:
        for e, n in yt.get(v, {}).items():
            c[e] += n; s[e] += 1
    return c, s


full_c, full_s = counts(units)
rows = {}
types = ['ALL'] + [t for t in tab['type'].value_counts().index if (tab['type'] == t).sum() >= 40]
for t in types:
    sub = tab if t == 'ALL' else tab[tab['type'] == t]
    rows[t] = {'items': len(sub), 'old_never': round((sub.yt_count == 0).mean() * 100, 1),
               'emilia_full_never': round(sub.display.map(lambda x: full_c.get(x, 0) == 0).mean() * 100, 1),
               'emilia_full_alive3': round(sub.display.map(lambda x: full_s.get(x, 0) >= 3).mean() * 100, 1)}
thin = defaultdict(list)
spk = list(units)
for seed in range(5):
    random.Random(seed).shuffle(spk); pick, u = [], 0
    for v in spk:
        if u >= old_units:
            break
        pick.append(v); u += units[v]
    c, _ = counts(pick)
    for t in types:
        sub = tab if t == 'ALL' else tab[tab['type'] == t]
        thin[t].append((sub.display.map(lambda x: c.get(x, 0) == 0)).mean() * 100)
for t in types:
    v = thin[t]; rows[t]['emilia_thin_never'] = round(sum(v) / len(v), 1); rows[t]['thin_range'] = [round(min(v), 1), round(max(v), 1)]

top = sorted(((full_c[d], d) for d in tab.display), reverse=True)[:30]
res = {'emilia_chars': total, 'emilia_lines': lines, 'emilia_speakers': len(units), 'old_chars': old_units,
       'by_type': rows, 'top30': top, 'parts': parts}
json.dump(res, open(OUT / 'compare.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

md = [f'# Mandarin: never-heard shares, old YouTube captions vs Emilia (raw matcher counts)', '',
      f'Emilia: {total/1e6:.1f}M characters, {lines:,} clips, {len(units):,} speakers. Old: {old_units/1e6:.2f}M characters (YODAS captions, mostly Taiwanese).',
      'Thinned = random Emilia speakers up to the old size, mean of 5 seeds (range in brackets). No false-match correction on either side.', '',
      '| Type | Items | Old never heard | Emilia thinned to old size | Emilia full | Emilia full: in 3+ speakers |', '|---|---|---|---|---|---|']
for t, r in rows.items():
    md.append(f"| {t} | {r['items']:,} | {r['old_never']}% | {r['emilia_thin_never']}% [{r['thin_range'][0]}–{r['thin_range'][1]}] | {r['emilia_full_never']}% | {r['emilia_full_alive3']}% |")
md += ['', 'Most frequent items in Emilia (raw count): ' + ', '.join(f'{d} {n:,}' for n, d in top)]
open(OUT / 'COMPARE.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print('\n'.join(md))
