"""Figures for preprint v0.2 from the corrected tables (evidence_table.py item definition).
Fig 1: never-heard share against corpus size, by thinning videos. Fig 2: token coverage by the most frequent items."""
import json, pathlib, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import fp_correct
T = pathlib.Path('R:/dict_src/norms_table'); A = pathlib.Path('R:/dict_src/alive'); OUT = pathlib.Path('F:/MovedFromC/claude/yt_lang_ext/paper/fig')
OUT.mkdir(exist_ok=True)
DROP = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
NAMES = dict(en='English', es='Spanish', fr='French', de='German', it='Italian', pt='Portuguese', ru='Russian', tl='Tagalog', ko='Korean', ja='Japanese', yue='Cantonese', zh='Mandarin')
def load(l):
    d = fp_correct.apply(pd.read_csv(T / f'{l}.csv', low_memory=False), l)
    d = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP)].drop_duplicates('display')
    sm = json.loads((A / f'canon/selfmatch_{l}.json').read_text(encoding='utf-8'))['self']
    return d[d.display.map(sm) != False]  # noqa: E712
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman'], 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
EU = ['en', 'es', 'fr', 'de', 'it', 'pt', 'ru']; EA = ['tl', 'ko', 'ja', 'yue', 'zh']
cols = dict(zip(EU + EA, plt.cm.tab20(np.linspace(0, 1, 12))))
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True); rows = []
for l in EU + EA:
    d = load(l); units = json.loads((T / f'{l}.meta.json').read_text(encoding='utf-8'))['units']['yt']
    sizes = np.geomspace(5e5, units, 30); v = d.yt_videos.fillna(0).values
    if l == 'yue':   # machine-transcript clips have no video id: count videos + clips with a hit (yue_units.py)
        t = json.loads(pathlib.Path('R:/dict_src/transfer/yue.json').read_text(encoding='utf-8'))
        c = json.loads(pathlib.Path('R:/dict_src/transfer/yue_asr_clips.json').read_text(encoding='utf-8'))
        from collections import Counter; nu = Counter()
        for h in [t['yt'][k] for k in t['yt'] if k] + c['hits']:
            for e in h: nu[e] += 1
        v = np.where(d.yt_count.values > 0, d.display.map(nu).fillna(0).values, 0)
    nh = [float(np.mean((1 - s / units) ** v)) * 100 if s < units else float((d.yt_count == 0).mean()) * 100 for s in sizes]
    a = ax[0] if l in EU else ax[1]
    a.plot(sizes / 1e6, nh, color=cols[l], lw=1.6, label=NAMES[l] + (' (YouTube)' if l == 'zh' else '')); a.plot(units / 1e6, nh[-1], 'o', color=cols[l], ms=3.5)
    rows.append((l, nh[-1]))
em = pd.read_csv('F:/MovedFromC/claude/listed-but-unspoken-data/data/zh_emilia_nc.csv'); em = em[em.id.isin(load('zh').id)]
U = 509.0e6; sizes = np.geomspace(5e5, U, 30); v = em.emilia_speakers.fillna(0).values
nh = [float(np.mean((1 - s / U) ** v)) * 100 for s in sizes]
ax[1].plot(sizes / 1e6, nh, color=cols['zh'], lw=1.6, ls='--', label='Mandarin (Emilia)'); ax[1].plot(U / 1e6, nh[-1], 'o', color=cols['zh'], ms=3.5)
for a, t in zip(ax, ['Alphabetic languages (words)', 'Tagalog and East Asian languages (words/characters)']):
    a.set_xscale('log'); a.set_xlabel('Speech corpus size (million units, log scale)'); a.set_title(t, fontsize=9); a.legend(frameon=False, fontsize=7.5); a.set_ylim(0, 100)
ax[0].set_ylabel('Dictionary items undetected (%)')
fig.tight_layout(); fig.savefig(OUT / 'fig1_corpus_size.png', dpi=300); plt.close(fig)
fig, a = plt.subplots(figsize=(4.6, 3.0)); half = {}
for l in EU:
    c = np.sort(load(l).yt_count.fillna(0).values)[::-1]; c = c[c > 0]; cum = np.cumsum(c) / c.sum() * 100
    a.plot(np.arange(1, len(c) + 1), cum, color=cols[l], lw=1.6, label=NAMES[l] + (' (YouTube)' if l == 'zh' else '')); half[l] = int(np.searchsorted(cum, 50) + 1)
a.axhline(50, color='#999', lw=.6, ls='--'); a.set_xscale('log'); a.set_xlabel('Most frequent dictionary items (rank, log scale)'); a.set_ylabel('Share of all phrase tokens in speech (%)')
a.legend(frameon=False, fontsize=7.5); fig.tight_layout(); fig.savefig(OUT / 'fig2_coverage.png', dpi=300); plt.close(fig)
print('never heard full', rows); print('items for half of tokens', half)
