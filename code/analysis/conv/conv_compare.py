"""Held-out replication of the English norms in conversation (Switchboard + AMI, 4.1M words).
1. Undetected share in conversation vs YouTube and news thinned to the same size (YouTube by videos, news by tokens).
2. Spearman of conversation rate with YouTube rate and with news rate, over items heard in conversation.
3. Figurative vs fixed idioms: undetected in conversation.
4. Items frequent in conversation but undetected on YouTube (sanity list).
YouTube side uses raw counts (no false-match correction), like conversation. usage: python -I -X utf8 _dev/conv/conv_compare.py
out: R:/dict_src/alive/CONV_REPLICATION.md"""
import json, os, pathlib, sys
os.environ['FP_OFF'] = '1'
import numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'norms')); import fp_correct  # noqa: E402
DROP = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}; F = 'R:/dict_src/alive/fig/'
d = pd.read_csv('R:/dict_src/norms_table/en.csv', low_memory=False)
d['kind'] = d.type.fillna('other').str.lower()
d = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP)].drop_duplicates('display')
sm = json.load(open('R:/dict_src/alive/canon/selfmatch_en.json', encoding='utf8'))['self']; d = d[d.display.map(sm) != False].copy()  # noqa: E712
lab = {json.loads(x)['display']: json.loads(x)['fig'] for x in open(F + 'labels_en.jsonl', encoding='utf8')}
d['fig'] = np.where(d.kind == 'idiom', d.display.map(lab), None)
for c in ['yt_count', 'yt_videos', 'written_count']: d[c] = d[c].fillna(0)
d = fp_correct.apply(d, 'en').reset_index(drop=True)
U = json.load(open('R:/dict_src/norms_table/en.meta.json', encoding='utf8'))['units']
c = json.load(open('R:/dict_src/transfer/en_conv.json', encoding='utf8'))
cc, cu = {}, {}
for unit, bag in c['conv'].items():
    for e, n in bag.items(): cc[e] = cc.get(e, 0) + n; cu[e] = cu.get(e, 0) + 1
S = sum(c['units'].values()); d['conv'] = d.display.map(cc).fillna(0); d['conv_units'] = d.display.map(cu).fillna(0)
uy, uw = U['yt'], U['written']
p_yt = 1 - (1 - S / uy) ** d.yt_videos        # chance seen in YouTube thinned to S (by videos)
p_nw = 1 - (1 - min(1, S / uw)) ** d.written_count
O = ['# English norms against conversation (Switchboard + AMI)', '', f'Conversation: {S / 1e6:.2f}M words in {len(c["convUnits"])} conversations and meetings. YouTube {uy / 1e6:.0f}M, news {uw / 1e6:.1f}M. {len(d):,} dictionary items. No false-match correction on any side.', '',
     '## 1. Undetected at the conversation size', '',
     f'- conversation: {(d.conv == 0).mean():.1%}', f'- YouTube thinned to {S / 1e6:.1f}M: {1 - p_yt.mean():.1%}', f'- news thinned to {S / 1e6:.1f}M: {1 - p_nw.mean():.1%}', '']
h = d[d.conv > 0]; ry = np.log((h.yt_count + .5) / uy); rw = np.log((h.written_count + .5) / uw); rc = np.log((h.conv + .5) / S)
rng = np.random.default_rng(1); bs = []
for _ in range(2000):
    i = rng.integers(0, len(h), len(h)); bs.append(spearmanr(rc.values[i], ry.values[i]).statistic - spearmanr(rc.values[i], rw.values[i]).statistic)
lo, hi = np.percentile(bs, [2.5, 97.5])
O += ['## 2. Rank agreement over items heard in conversation', '', f'- items: {len(h):,}', f'- conversation vs YouTube: r = {spearmanr(rc, ry).statistic:.2f}', f'- conversation vs news: r = {spearmanr(rc, rw).statistic:.2f}', f'- difference: {np.mean(bs):+.2f} [{lo:+.2f}, {hi:+.2f}]']
h5 = d[d.conv >= 5]; O.append(f'- items with 5+ conversation hits ({len(h5):,}): YouTube r = {spearmanr(h5.conv, h5.yt_count).statistic:.2f}, news r = {spearmanr(h5.conv, h5.written_count).statistic:.2f}')
# detection agreement: AUC of YouTube rate (and news rate) for heard-in-conversation
from scipy.stats import mannwhitneyu
for nm, v in [('YouTube', d.yt_count / uy), ('news', d.written_count / uw)]:
    a = v[d.conv > 0]; b = v[d.conv == 0]; O.append(f'- {nm} rate separates items heard / not heard in conversation: AUC = {mannwhitneyu(a, b).statistic / (len(a) * len(b)):.2f}')
O += ['', '## 3. Figurative against fixed idioms in conversation', '']
for k in ['figurative', 'fixed']:
    g = d[d.fig == k]; O.append(f'- {k}: {len(g):,} items, undetected in conversation {(g.conv == 0).mean():.1%}; YouTube thinned to same size {1 - (1 - (1 - S / uy) ** g.yt_videos).mean():.1%}')
O += ['', '## 4. Most frequent in conversation, undetected on YouTube', '']
z = d[(d.yt_count == 0) & (d.conv > 0)].sort_values('conv', ascending=False).head(15)
O.append(', '.join(f'{a} ({int(b)})' for a, b in zip(z.display, z.conv)) or 'none')
pathlib.Path('R:/dict_src/alive/CONV_REPLICATION.md').write_text(chr(10).join(O), encoding='utf-8'); print(chr(10).join(O))
