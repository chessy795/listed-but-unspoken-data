"""G3: do spoken rates predict human familiarity better than written (news) or translated/film rates?
Reads counts_<lang>.json (norms_count.js) and items_<lang>.json. Log rate = log((count + 0.5) / units).
Spearman r with 95% bootstrap CI (2,000 resamples of idioms), partial Spearman, and an equal-size rerun where the
larger of spoken/written is thinned (binomial) to the smaller one's units, 200 draws averaged.
usage: python -I -X utf8 _dev/g3/corr_norms.py     out: R:/dict_src/alive/norms/G3_REPORT.md, g3_<lang>.csv"""
import json, os, pathlib, re, sys, unicodedata
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'norms')); import fp_correct
nz = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFC', str(s)).lower().replace('’', "'")).strip()
from scipy.stats import spearmanr, rankdata
D = pathlib.Path('R:/dict_src/alive/norms'); rng = np.random.default_rng(1)
sp = lambda a, b: float(spearmanr(a, b).statistic)
def ci(a, b, f=sp, n=2000):
    a, b = np.asarray(a), np.asarray(b); v = []
    for _ in range(n):
        i = rng.integers(0, len(a), len(a)); v.append(f(a[i], b[i]))
    return np.nanpercentile(v, [2.5, 97.5])
def partial(x, y, z):
    rx, ry, rz = (rankdata(v) for v in (x, y, z))
    res = lambda a: a - np.polyval(np.polyfit(rz, a, 1), rz)
    return float(np.corrcoef(res(rx), res(ry))[0, 1])
out = ['# G3: spoken rates against human familiarity ratings', '',
       'Idioms from published norms, counted directly with the extension matcher. r = Spearman with familiarity, 95% bootstrap CI.',
       'Native spoken = YouTube. For en, film and TED are native too. "Equal size" thins the larger corpus to the smaller.', '',
       '| lang | rated | heard on YouTube | r YouTube | r film/TV | r TED | r news | r YouTube, equal size | r news, equal size | partial YouTube given news | partial news given YouTube | YouTube minus news (CI) |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
for lang in ['en', 'de', 'fr', 'it', 'es']:
    f = D / f'counts_{lang}.json'
    if not f.exists(): continue
    c = json.loads(f.read_text(encoding='utf-8')); it = pd.DataFrame(json.loads((D / f'items_{lang}.json').read_text(encoding='utf-8')))
    it = it[~it.item.isin(c.get('noTemplate', []))].drop_duplicates('item').reset_index(drop=True)
    for k in ['yt', 'film', 'ted', 'written']:
        it[k] = [c['counts'].get(k, {}).get(x, 0) for x in it.item]; it['l' + k] = np.log((it[k] + .5) / max(c['units'].get(k, 1), 1))
    if not os.environ.get('FP_OFF'):  # false-hit check: judged items with no real use count as not heard on YouTube
        bad = {nz(x) for x in fp_correct.bad(lang)[0]}; m = it.item.map(nz).isin(bad) & (it.yt > 0)
        it.loc[m, 'yt'] = 0; it.loc[m, 'lyt'] = np.log(.5 / c['units']['yt']); print(lang, 'false hits zeroed:', list(it.item[m]))
    it.to_csv(D / f'g3_{lang}.csv', index=False)
    cell = lambda k: (lambda r, q: f'{r:.2f} [{q[0]:.2f}, {q[1]:.2f}]')(sp(it.fam, it['l' + k]), ci(it.fam, it['l' + k])) if c['units'].get(k) else ''
    has_w = bool(c['units'].get('written'))
    eq_y = eq_w = py = pw = diff = ''
    if has_w:
        uy, uw = c['units']['yt'], c['units']['written']; m = min(uy, uw); ry, rw = [], []
        for _ in range(200):
            y = rng.binomial(it.yt.values, m / uy); w = rng.binomial(it.written.values, m / uw)
            ry.append(sp(it.fam, np.log(y + .5))); rw.append(sp(it.fam, np.log(w + .5)))
        eq_y, eq_w = f'{np.mean(ry):.2f}', f'{np.mean(rw):.2f}'
        py, pw = f'{partial(it.lyt, it.fam, it.lwritten):.2f}', f'{partial(it.lwritten, it.fam, it.lyt):.2f}'
        a = it[['fam', 'lyt', 'lwritten']].values; v = []
        for _ in range(2000):
            b = a[rng.integers(0, len(a), len(a))]; v.append(sp(b[:, 0], b[:, 1]) - sp(b[:, 0], b[:, 2]))
        q = np.percentile(v, [2.5, 97.5]); diff = f'{sp(it.fam, it.lyt) - sp(it.fam, it.lwritten):+.2f} [{q[0]:+.2f}, {q[1]:+.2f}]'
    out.append(f"| {lang} | {len(it)} | {int((it.yt > 0).sum())} ({(it.yt > 0).mean():.0%}) | {cell('yt')} | {cell('film')} | {cell('ted')} | {cell('written') if has_w else ''} | {eq_y} | {eq_w} | {py} | {pw} | {diff} |")
    out.append(f"<!-- {lang} units M: " + ', '.join(f'{k} {v/1e6:.1f}' for k, v in c['units'].items()) + (f"; en YouTube read every {c['stride']}th line" if lang == 'en' else '') + ' -->')
(D / 'G3_REPORT.md').write_text('\n'.join(out), encoding='utf-8'); print('\n'.join(out))
