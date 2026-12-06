"""G3 follow-up: extra checks on the human-norms validation, from files already on disk (no new counting).
Reads g3_<lang>.csv and counts_<lang>.json (corr_norms.py) plus the norm spreadsheets for their other variables.
1. Heard vs never heard on YouTube: familiarity gap (Cohen's d, AUC).
2. Dose-response: mean familiarity by YouTube rate band.
3. Pooled spoken (YouTube + film + TED) against news.
4. How much sparse counts limit r: split-half reliability of the counts, r on idioms with 5+ hits.
5. Other human measures: knowledge, subjective frequency, age of acquisition, meaningfulness, predictability, French response times.
6. The four languages pooled (Fisher z, weights n - 3).
usage: python -I -X utf8 _dev/g3/strengthen_norms.py     out: R:/dict_src/alive/norms/G3_STRENGTHEN.md"""
import json, pathlib
import numpy as np, pandas as pd
from scipy.stats import spearmanr, rankdata

D = pathlib.Path('R:/dict_src/alive/norms'); N = pathlib.Path('G:/dict_src/norms')
rng = np.random.default_rng(1)
NAMES = {'en': 'English', 'de': 'German', 'fr': 'French', 'it': 'Italian', 'es': 'Spanish'}


def sp(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); ok = ~(np.isnan(a) | np.isnan(b))
    return float(spearmanr(a[ok], b[ok]).statistic) if ok.sum() > 5 else float('nan')


def boot(f, n, B=2000):
    v = [f(rng.integers(0, n, n)) for _ in range(B)]
    return np.nanpercentile(v, [2.5, 97.5]), float(np.nanstd(v))


def partial(x, y, zs):
    """Spearman partial correlation of x and y given the columns in zs."""
    ok = ~np.isnan(np.column_stack([x, y] + zs)).any(axis=1)
    rx, ry = rankdata(np.asarray(x)[ok]), rankdata(np.asarray(y)[ok])
    Z = np.column_stack([np.ones(ok.sum())] + [rankdata(np.asarray(z)[ok]) for z in zs])
    res = lambda a: a - Z @ np.linalg.lstsq(Z, a, rcond=None)[0]
    return float(np.corrcoef(res(rx), res(ry))[0, 1]), int(ok.sum())


def extras(lang):
    """Other human measures from the norm file, keyed by the idiom string used in items_<lang>.json."""
    if lang == 'en':
        x = pd.ExcelFile(N / 'en_bulkes2017/norms.xlsx'); out = {}
        for sheet, name in [('MEANINGFULNESS', 'meaningfulness'), ('PREDICTABILITY', 'predictability (final word)')]:
            d = x.parse(sheet); out[name] = dict(zip(d.iloc[:, 0].astype(str).str.strip(), pd.to_numeric(d.iloc[:, 2], errors='coerce')))
        return out
    if lang == 'de':
        d = pd.read_excel(N / 'de_citron2016/norms.xls').iloc[1:]; k = d['German idioms'].astype(str).str.strip()
        col = [c for c in d.columns if str(c).startswith('Knowledge of the idiomatic')][0]
        return {'knows the meaning': dict(zip(k, pd.to_numeric(d[col], errors='coerce')))}
    if lang == 'fr':
        d = pd.read_excel(N / 'fr_bonin2013/norms.xls'); d.columns = [c.strip() for c in d.columns]; k = d['Idiomatic expression'].astype(str).str.strip()
        g = lambda c: dict(zip(k, pd.to_numeric(d[c], errors='coerce')))
        return {'knows the meaning': g('Knowledge'), 'subjective frequency': g('SubjFrq'), 'age of acquisition': g('AoA'),
                'response time (ms)': g('RT_Mean'), '_letters': g('N_Letters'), '_wordfreq': g('Frq.Mean')}
    d = pd.read_excel(N / 'it_tabossi2011/norms.xls'); k = d['IDIOM'].astype(str).str.strip()
    aoa = [c for c in d.columns if str(c).startswith('Age of Acquisition (')][0]
    return {'knows the meaning': dict(zip(k, pd.to_numeric(d['Meaning Knowledge'], errors='coerce'))),
            'age of acquisition': dict(zip(k, pd.to_numeric(d[aoa], errors='coerce')))}


out = ['# G3 follow-up: how solid is the link between spoken counts and what people know?', '',
       'Same items and counts as G3_REPORT.md. r = Spearman. Brackets are 95% bootstrap intervals over idioms (2,000 resamples).', '']
t1 = ['## 1. Idioms never heard on YouTube are the ones people rate as less familiar', '',
      '| Language | heard | never heard | familiarity, heard | familiarity, never heard | gap in SD (Cohen\'s d) | chance a heard idiom is rated above a never-heard one |', '|---|---|---|---|---|---|---|']
t2 = ['## 2. More often heard, more familiar (mean familiarity by YouTube rate band, number of idioms in brackets; ties make the bands unequal)', '',
      '| Language | scale | never heard | heard, lowest third | middle third | highest third |', '|---|---|---|---|---|---|']
t3 = ['## 3. Spoken against news (pooling is a follow-up choice made after seeing G3; YouTube alone is kept beside it)', '',
      'Pooled spoken = YouTube + film + TED. "Same size" thins all three to the smallest of them (binomial, 200 draws averaged), so a bigger corpus gets no credit for having fewer zeros.', '',
      '| Language | million lines: pooled / YouTube / news | r pooled | r YouTube | r news | pooled minus news | YouTube minus news | same size: pooled / YouTube / news | same size, pooled minus news | same size, YouTube minus news |', '|---|---|---|---|---|---|---|---|---|---|']
t4 = ['## 4. Where the link sits: mostly in heard against never heard and in the low counts', '',
      'Count noise is not what keeps r modest. The split-half figure is an upper bound (it splits hits, not videos, and shared zeros raise it), and correcting for it moves r little. Among idioms with 5 or more hits the link is weak in three of four languages.', '',
      '| Language | reliability of the YouTube counts (split-half, upper bound) | r, all rated idioms | r, idioms with 5+ hits (n) | r, idioms with 1+ hits (n) | r corrected for count noise |', '|---|---|---|---|---|---|']
t5 = ['## 5. Other human measures', '',
      '| Language | measure | n | r YouTube | r news | YouTube given news |', '|---|---|---|---|---|---|']
meta = {'yt': [], 'spoken': [], 'news': [], 'diff': []}
notes = []
for lang in ['en', 'de', 'fr', 'it', 'es']:
    it = pd.read_csv(D / f'g3_{lang}.csv'); c = json.loads((D / f'counts_{lang}.json').read_text(encoding='utf-8')); u = c['units']
    n = len(it); fam = it.fam.values
    # 1
    h, z = fam[it.yt.values > 0], fam[it.yt.values == 0]
    def dfun(i):
        f, y = fam[i], it.yt.values[i]; a, b = f[y > 0], f[y == 0]
        s = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
        return (a.mean() - b.mean()) / s
    d0 = dfun(np.arange(n)); (lo, hi), _ = boot(dfun, n)
    r = rankdata(np.concatenate([h, z])); auc = (r[:len(h)].sum() - len(h) * (len(h) + 1) / 2) / (len(h) * len(z))
    t1.append(f'| {NAMES[lang]} | {len(h)} | {len(z)} | {h.mean():.2f} | {z.mean():.2f} | {d0:.2f} [{lo:.2f}, {hi:.2f}] | {auc:.0%} |')
    # 2
    heard = it[it.yt > 0]; q = heard.lyt.quantile([1 / 3, 2 / 3]).values
    bands = [heard[heard.lyt <= q[0]], heard[(heard.lyt > q[0]) & (heard.lyt <= q[1])], heard[heard.lyt > q[1]]]
    t2.append(f'| {NAMES[lang]} | {fam.min():.1f} to {fam.max():.1f} | {z.mean():.2f} ({len(z)}) | ' + ' | '.join(f'{x.fam.mean():.2f} ({len(x)})' for x in bands) + ' |')
    # 3
    ks = [k for k in ['yt', 'film', 'ted'] if u.get(k)]
    it['lspoken'] = np.log((it[ks].sum(axis=1) + .5) / sum(u[k] for k in ks))
    rs, rw, ry = sp(fam, it.lspoken), sp(fam, it.lwritten), sp(fam, it.lyt)
    dif = lambda i: sp(fam[i], it.lspoken.values[i]) - sp(fam[i], it.lwritten.values[i])
    (lo, hi), se = boot(dif, n)
    us, uw = sum(u[k] for k in ks), u['written']; m = min(us, uw, u['yt']); tot = it[ks].sum(axis=1).values; e = {'s': [], 'y': [], 'w': []}
    for _ in range(200):
        e['s'].append(sp(fam, np.log(rng.binomial(tot, m / us) + .5))); e['y'].append(sp(fam, np.log(rng.binomial(it.yt.values, m / u['yt']) + .5)))
        e['w'].append(sp(fam, np.log(rng.binomial(it.written.values, m / uw) + .5)))
    es, ey, ew = (float(np.mean(e[k])) for k in 'syw')
    dy = lambda i: sp(fam[i], it.lyt.values[i]) - sp(fam[i], it.lwritten.values[i]); (ylo, yhi), _ = boot(dy, n)
    t3.append(f'| {NAMES[lang]} | {us / 1e6:.0f} / {u["yt"] / 1e6:.0f} / {uw / 1e6:.0f} | {rs:.2f} | {ry:.2f} | {rw:.2f} | {rs - rw:+.2f} [{lo:+.2f}, {hi:+.2f}] | {ry - rw:+.2f} [{ylo:+.2f}, {yhi:+.2f}] | {es:.2f} / {ey:.2f} / {ew:.2f} | {es - ew:+.2f} | {ey - ew:+.2f} |')
    meta['yt'].append((ry, n)); meta['spoken'].append((rs, n)); meta['news'].append((rw, n)); meta['diff'].append((rs - rw, se))
    # 4: split every YouTube hit at random into two halves, correlate the halves, Spearman-Brown
    rel = []
    for _ in range(200):
        a = rng.binomial(it.yt.values, .5); hh = sp(np.log(a + .5), np.log(it.yt.values - a + .5)); rel.append(2 * hh / (1 + hh))
    rel = float(np.mean(rel)); m5 = it.yt.values >= 5
    t4.append(f'| {NAMES[lang]} | {rel:.2f} | {ry:.2f} | {sp(fam[m5], it.lyt.values[m5]):.2f} ({int(m5.sum())}) | {sp(fam[it.yt.values > 0], it.lyt.values[it.yt.values > 0]):.2f} ({int((it.yt.values > 0).sum())}) | {ry / np.sqrt(rel):.2f} |')
    # 5
    ex = extras(lang)
    for name, mp in ex.items():
        if name.startswith('_'): continue
        v = it.idiom.astype(str).str.strip().map(mp).astype(float).values
        ok = ~np.isnan(v)
        p, _ = partial(it.lyt.values, v, [it.lwritten.values])
        t5.append(f'| {NAMES[lang]} | {name} | {int(ok.sum())} | {sp(v, it.lyt):.2f} | {sp(v, it.lwritten):.2f} | {p:.2f} |')
    if lang == 'fr':
        rt = it.idiom.astype(str).str.strip().map(ex['response time (ms)']).astype(float).values
        le = it.idiom.astype(str).str.strip().map(ex['_letters']).astype(float).values
        wf = it.idiom.astype(str).str.strip().map(ex['_wordfreq']).astype(float).values
        p1, n1 = partial(it.lyt.values, rt, [le]); p2, _ = partial(it.lyt.values, rt, [le, wf]); p3, _ = partial(it.lwritten.values, rt, [le, wf])
        p4, _ = partial(it.lyt.values, rt, [le, wf, it.lwritten.values])
        notes.append(f'- French response times (Bonin et al., n = {n1}): idioms heard more often on YouTube were answered faster. '
                     f'Partial r given length {p1:.2f}; given length and the frequency of the words inside the idiom {p2:.2f}; '
                     f'news with the same controls {p3:.2f}; YouTube with news also controlled {p4:.2f}.')

def pool(rs):
    zs = np.array([np.arctanh(r) for r, _ in rs]); w = np.array([n - 3 for _, n in rs]); zb = (zs * w).sum() / w.sum(); se = np.sqrt(1.06 / w.sum())
    return np.tanh(zb), np.tanh(zb - 1.96 * se), np.tanh(zb + 1.96 * se)
t6 = ['## 6. The four languages together', '']
for k, lab in [('yt', 'YouTube'), ('spoken', 'pooled spoken'), ('news', 'news')]:
    r, lo, hi = pool(meta[k]); t6.append(f'- {lab}: r = {r:.2f} [{lo:.2f}, {hi:.2f}] over {sum(n for _, n in meta[k])} rated idioms.')
dv = np.array([d for d, _ in meta['diff']]); w = 1 / np.array([s for _, s in meta['diff']]) ** 2; db = (dv * w).sum() / w.sum(); se = 1 / np.sqrt(w.sum())
t6.append(f'- Pooled spoken minus news: {db:+.2f} [{db - 1.96 * se:+.2f}, {db + 1.96 * se:+.2f}] (inverse-variance weights from the bootstrap).')
for t in (t1, t2, t3, t4, t5):
    out += t + ['']
out += notes + [''] + t6 + ['',
    '## Limits', '',
    '- Norm sets hold idioms the authors expected people to know, so the range of familiarity is narrow. That holds every r down.',
    '- The pooled-spoken comparison was added after the first report. With corpus size equalised, read the "same size" columns.',
    '- "Knows the meaning" has r near zero in German and Italian. A ceiling in those ratings is the likely reason but was not checked. French is the only language with response times.',
    '- English predictability is the share of raters who completed the idiom with its last word. Its small negative r is not explained here.',
    '- Age of acquisition: a negative r means idioms heard more often are learned earlier.',
    '- Published norms are probably in the training data of language models. That does not touch these numbers, which use no model.']
(D / 'G3_STRENGTHEN.md').write_text('\n'.join(out), encoding='utf-8'); print('\n'.join(out))
