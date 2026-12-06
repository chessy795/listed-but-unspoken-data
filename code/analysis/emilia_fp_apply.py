"""Never-heard shares for Mandarin in Emilia/ZH after the false-match check, beside the published (YODAS) figures.
- Riddle sayings (歇后语): every heard one was checked by rule (the riddle half must be in the line, xhy_rule_zh_emilia.json);
  heard only if at least one checked line passes.
- Other fragile items (1 to 3 speakers): a random 300-item sample was judged by Claude Haiku 5.5
  (labels_zh_emilia.sample.jsonl); the share with no real use (strict: only "yes" counts) is applied as an estimate.
- Robust items (4+ speakers) are not corrected, as in fp_apply.py.
Same item filter as fp_apply.py (dictionary rows, no mined/frame rows, self-match check).
out: R:/dict_src/alive/zh_emilia/FP_COMPARE.md"""
import json, math
from collections import defaultdict
import pandas as pd
FP = 'R:/dict_src/alive/fp/'
DROP = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
d = pd.read_csv('R:/dict_src/norms_table/zh.csv', low_memory=False)
d = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP)].drop_duplicates('display')
sm = json.load(open('R:/dict_src/alive/canon/selfmatch_zh.json', encoding='utf8'))['self']; d = d[d.display.map(sm) != False]  # noqa: E712
yt = json.load(open('R:/dict_src/transfer/zh_emilia.json', encoding='utf8'))['yt']
spk = defaultdict(int)
for v, bag in yt.items():
    for e in bag:
        spk[e] += 1
d['spk'] = d.display.map(lambda x: spk.get(x, 0))
old_bad = set(json.load(open(FP + 'verified_zh.json', encoding='utf8'))['no_real_use_strict'])
d['old_never'] = (d.yt_count == 0) | d.display.isin(old_bad)

xr = defaultdict(list)
for r in json.load(open(FP + 'xhy_rule_zh_emilia.json', encoding='utf8')):
    xr[r['display']].append(r['match'])
x_heard = {k for k, m in xr.items() if 'yes' in m}
d['never'] = (d.spk == 0) | ((d.type == 'xiehouyu') & ~d.display.isin(x_heard))

H = {json.loads(l)['id']: json.loads(l) for l in open(FP + 'hits_zh_emilia.jsonl', encoding='utf8')}
L = [json.loads(l) for l in open(FP + 'labels_zh_emilia.sample.jsonl', encoding='utf8') if l.strip()]
by = defaultdict(list)
for r in L:
    by[H[r['id']]['display']].append(r['match'])
item_bad = {k: ('yes' not in m) for k, m in by.items()}
n = len(item_bad); b = sum(item_bad.values()); p = b / n
z = 1.96; lo = (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n); hi = (p + z*z/(2*n) + z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
labs = pd.Series([r['match'] for r in L]).value_counts(normalize=True)
typ = {k: d.set_index('display').type.get(k) for k in item_bad}
p_type = {t: (sum(v for k, v in item_bad.items() if typ[k] == t), sum(1 for k in item_bad if typ[k] == t)) for t in set(typ.values())}

frag = (d.spk >= 1) & (d.spk <= 3) & (d.type != 'xiehouyu')
rows = []
for t in ['ALL', 'chengyu', 'idiom', 'proverb', 'xiehouyu']:
    s = d if t == 'ALL' else d[d.type == t]
    f = frag[s.index]
    if t in ('ALL', 'xiehouyu'):
        rate = p
    else:
        bt, nt = p_type.get(t, (0, 0)); rate = bt / nt if nt >= 30 else p
    raw = (s.spk == 0).mean(); est = s.never.mean() + rate * f.sum() / len(s)
    rows.append((t, len(s), s.old_never.mean(), raw, est, rate if t != 'xiehouyu' else None))
md = ['# Mandarin after the false-match check: published YouTube captions vs Emilia', '',
      f'Sample judged by Claude Haiku 5.5: {len(L)} lines from {n} fragile items; {b} items ({p:.0%}, 95% CI {lo:.0%}–{hi:.0%}) had no real use.',
      'Line labels: ' + ', '.join(f'{k} {v:.0%}' for k, v in labs.items()) + '.',
      f'Riddle sayings: {len(xr)} heard by the matcher, {len(x_heard)} with the riddle half in at least one checked line.', '',
      '| Type | Items | Published (5.1M chars, corrected) | Emilia 509M raw | Emilia 509M corrected (estimate) | false-match share used |', '|---|---|---|---|---|---|']
for t, nn, o, r, e, rt in rows:
    md.append(f'| {t} | {nn:,} | {o:.1%} | {r:.1%} | {e:.1%} | {"rule" if rt is None else f"{rt:.0%}"} |')
md += ['', 'Robust items (4+ speakers) are not corrected (as for the other languages), so these are floors on never-heard.']
open('R:/dict_src/alive/zh_emilia/FP_COMPARE.md', 'w', encoding='utf8').write('\n'.join(md) + '\n')
print('\n'.join(md))
