"""Corpus hygiene audit of the YouTube (YODAS) speech: exact and near-exact duplicate videos (same normalised text, or
same first 40 lines), music/lyrics videos (30%+ lines with a music sign or a [Music] tag), and boilerplate lines
(same line in 50+ videos). Then the undetected share with flagged videos dropped, from per-video counts.
usage: python -I -X utf8 _dev/conv/hygiene.py LANGS     out: R:/dict_src/alive/HYGIENE_<lang>.json"""
import hashlib, json, pathlib, re, sys
from collections import Counter, defaultdict
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'norms')); import fp_correct
DROP = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
MUS = re.compile(r'[♪♫♬]|\[(music|música|musique|musik|musica|музыка|音楽|음악|音乐|musika)\]', re.I)
norm = lambda t: re.sub(r'[\W\d_]+', '', t.lower())
def audit(lang):
    lines = defaultdict(list)
    for l in open(f'R:/dict_src/bulk/{lang}/yodas.tsv', encoding='utf-8', errors='replace'):
        p = l.rstrip('\n').split('\t')
        if len(p) >= 3 and p[2]: lines[p[0]].append(p[2])
    full, head, mus, lc = {}, {}, set(), Counter()
    for v, ls in lines.items():
        full[v] = hashlib.md5(norm(' '.join(ls)).encode()).hexdigest(); head[v] = hashlib.md5(norm(' '.join(ls[:40])).encode()).hexdigest()
        if sum(bool(MUS.search(x)) for x in ls) >= .3 * len(ls): mus.add(v)
        for x in set(norm(x) for x in ls if len(norm(x)) > 8): lc[x] += 1
    seen, dup = set(), set()
    for v in sorted(lines):
        k = (full[v], head[v])
        if full[v] in seen or head[v] in seen: dup.add(v)
        seen.add(full[v]); seen.add(head[v])
    boiler = {x for x, n in lc.items() if n >= 50}
    nline = sum(len(ls) for ls in lines.values()); nb = sum(1 for ls in lines.values() for x in ls if norm(x) in boiler)
    t = json.loads(pathlib.Path(f'R:/dict_src/transfer/{lang}.json').read_text(encoding='utf-8'))
    d = fp_correct.apply(pd.read_csv(f'R:/dict_src/norms_table/{lang}.csv', low_memory=False), lang)
    d = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP)].drop_duplicates('display')
    sm = json.loads(pathlib.Path(f'R:/dict_src/alive/canon/selfmatch_{lang}.json').read_text(encoding='utf-8'))['self']
    d = d[d.display.map(sm) != False]  # noqa: E712
    heard = set(d.display[d.yt_count > 0]); flag = dup | mus
    keep = Counter()
    for v, bag in t['yt'].items():
        if v in flag: continue
        for e in bag: keep[e] += 1
    after = np.mean([not (e in heard and keep[e] > 0) for e in d.display])
    U = sum(t['ytUnits'].values()); Uk = sum(u for v, u in t['ytUnits'].items() if v not in flag)
    r = dict(lang=lang, videos=len(lines), dup_videos=len(dup), music_videos=len(mus), units_dropped_share=round(1 - Uk / U, 4),
             boilerplate_line_share=round(nb / nline, 4), undetected_before=round(float((d.yt_count == 0).mean()), 4), undetected_after=round(float(after), 4))
    pathlib.Path(f'R:/dict_src/alive/HYGIENE_{lang}.json').write_text(json.dumps(r)); print(r, flush=True)
for l in sys.argv[1].split(','): audit(l)
