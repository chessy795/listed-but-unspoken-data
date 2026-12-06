"""Joint model per language: familiarity ~ YouTube + film + news log rates together (ranks, standardised), so each beta is
the source's unique share. Also Spanish knowledge (Gavilan et al., 2021) against YouTube and news.
usage: python -I -X utf8 _dev/g3/joint_model.py    out: R:/dict_src/alive/norms/JOINT.md"""
import pathlib, numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
D = pathlib.Path('R:/dict_src/alive/norms'); rng = np.random.default_rng(1)
z = lambda v: (rankdata(v) - rankdata(v).mean()) / rankdata(v).std()
def fit(d):
    X = np.column_stack([np.ones(len(d)), z(d.lyt), z(d.lfilm), z(d.lwritten)]); y = z(d.fam)
    return np.linalg.lstsq(X, y, rcond=None)[0][1:]
out = ['| Language | n | beta YouTube | beta film | beta news |', '|---|---|---|---|---|']
for l in ['en', 'de', 'fr', 'it', 'es']:
    d = pd.read_csv(D / f'g3_{l}.csv'); b = fit(d)
    bs = np.array([fit(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(1000)]); lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    out.append(f'| {l} | {len(d)} | ' + ' | '.join(f'{b[i]:.2f} [{lo[i]:.2f}, {hi[i]:.2f}]' for i in range(3)) + ' |')
d = pd.read_csv(D / 'g3_es.csv'); n = pd.read_excel('G:/dict_src/norms/es_gavilan2021/norms.xlsx')
m = d.merge(n[['idiom', 'knowledge', 'literality']], on='idiom', how='left')
for c in ['knowledge', 'literality']:
    ok = m[c].notna(); out.append(f'\nSpanish {c}: n={ok.sum()}, r YouTube {spearmanr(m[c][ok], m.lyt[ok]).statistic:.2f}, r news {spearmanr(m[c][ok], m.lwritten[ok]).statistic:.2f}')
(D / 'JOINT.md').write_text('\n'.join(out), encoding='utf-8'); print('\n'.join(out))
