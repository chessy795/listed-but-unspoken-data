"""Cantonese reliability without the pooled machine-transcript pseudo-video (see yue_asr_clips.js).
Units: the 1,051 OCR videos, plus each machine-transcript clip as its own unit. Reports
  split-half (20 splits, Spearman-Brown) on OCR videos only (independent videos, conservative) and on videos + clips
  (clips from one video can fall in both halves, so an upper bound); 5M thinning with units = videos + clips.
usage: python -I -X utf8 _dev/norms/yue_units.py   out: R:/dict_src/alive/yue_units.json"""
import json, pathlib, random, sys
from collections import Counter
import numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import fp_correct
T, A = pathlib.Path('R:/dict_src/norms_table'), pathlib.Path('R:/dict_src/alive')
DROP_SRC = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
t = json.loads(pathlib.Path('R:/dict_src/transfer/yue.json').read_text(encoding='utf-8'))
c = json.loads(pathlib.Path('R:/dict_src/transfer/yue_asr_clips.json').read_text(encoding='utf-8'))
units = [(t['yt'][v], t['ytUnits'][v]) for v in t['yt'] if v and t['ytUnits'].get(v, 0) > 0]
nvid = len(units); units += list(zip(c['hits'], c['units']))
d = fp_correct.apply(pd.read_csv(T / 'yue.csv', low_memory=False), 'yue')
d = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP_SRC)].drop_duplicates('display')
sm = json.loads((A / 'canon/selfmatch_yue.json').read_text(encoding='utf-8'))['self']
d = d[d.display.map(sm) != False].reset_index(drop=True)  # noqa: E712
known = set(d.display)
nunits = Counter()
for h, _ in units:
    for e in h: nunits[e] += 1
heard = d.yt_count > 0   # after false-match correction
k = np.where(heard, d.display.map(nunits).fillna(0).values, 0)
U = sum(u for _, u in units); f = 5e6 / U
res = dict(items=len(d), videos=nvid, clips=len(c['units']), units_total=U, undetected_full=float((~heard).mean()),
           undetected_5M=float(np.mean((1 - f) ** k)), undetected_5M_old=float(np.mean((1 - f) ** d.yt_videos.values)))
def sh(us):
    rs = []
    for s in range(1, 21):
        vs = us[:]; random.Random(s).shuffle(vs); h = len(vs) // 2; half = []
        for part in (vs[:h], vs[h:]):
            cc = Counter(); uu = 0
            for hh, u in part:
                uu += u
                for e, n in hh.items():
                    if e in known: cc[e] += n
            half.append((cc, uu))
        ks = sorted(set(half[0][0]) | set(half[1][0]))
        rs.append(spearmanr([half[0][0][x] / half[0][1] for x in ks], [half[1][0][x] / half[1][1] for x in ks]).statistic)
    r = float(np.mean(rs)); return round(2 * r / (1 + r), 3)
res['split_half_ocr_videos'] = sh(units[:nvid]); res['split_half_videos_plus_clips'] = sh(units)
(A / 'yue_units.json').write_text(json.dumps(res, indent=1)); print(res)
