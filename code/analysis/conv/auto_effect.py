"""What automatic captions add for the smaller corpora. Per language:
manual (current norms, false-match corrected) vs auto-only vs manual + auto (videos in both kept once, from manual).
- rank agreement of manual and auto rates (items heard in both), a check of auto-caption quality;
- undetected share at full size; split-half (20 splits by video, Spearman-Brown); 5M thinning by videos.
Items heard only in auto captions have no false-match check, so combined undetected shares are lower bounds.
usage: python -I -X utf8 _dev/conv/auto_effect.py LANGS     out: R:/dict_src/alive/AUTO_<lang>.json"""
import json, pathlib, random, sys
from collections import Counter
import numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'norms')); import fp_correct
DROP = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
def sh(units, known):
    rs = []
    for s in range(1, 21):
        vs = units[:]; random.Random(s).shuffle(vs); h = len(vs) // 2; half = []
        for part in (vs[:h], vs[h:]):
            c = Counter(); u = 0
            for bag, n in part:
                u += n
                for e, k in bag.items():
                    if e in known: c[e] += k
            half.append((c, u))
        ks = sorted(set(half[0][0]) | set(half[1][0]))
        rs.append(spearmanr([half[0][0][x] / half[0][1] for x in ks], [half[1][0][x] / half[1][1] for x in ks]).statistic)
    r = float(np.mean(rs)); return round(2 * r / (1 + r), 3)
for lang in sys.argv[1].split(','):
    raw = pd.read_csv(f'R:/dict_src/norms_table/{lang}.csv', low_memory=False)
    d = fp_correct.apply(raw.copy(), lang)
    keep = ~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP)
    zeroed = (raw.yt_count.fillna(0) > 0) & (d.yt_count.fillna(0) == 0)
    d = d.assign(zeroed=zeroed)[keep].drop_duplicates('display')
    sm = json.loads(pathlib.Path(f'R:/dict_src/alive/canon/selfmatch_{lang}.json').read_text(encoding='utf-8'))['self']
    d = d[d.display.map(sm) != False].reset_index(drop=True)  # noqa: E712
    known = set(d.display)
    m = json.loads(pathlib.Path(f'R:/dict_src/transfer/{lang}.json').read_text(encoding='utf-8'))
    a = json.loads(pathlib.Path(f'R:/dict_src/transfer/{lang}_auto.json').read_text(encoding='utf-8'))
    mu = [(m['yt'][v], m['ytUnits'][v]) for v in m['yt'] if m['ytUnits'].get(v, 0) > 0]
    au = [(a['yt'][v], a['ytUnits'][v]) for v in a['yt'] if v not in m['yt'] and a['ytUnits'].get(v, 0) > 0]
    U_m, U_a = sum(n for _, n in mu), sum(n for _, n in au)
    cm, ca, vm, va = Counter(), Counter(), Counter(), Counter()
    for bag, _ in mu:
        for e, k in bag.items(): cm[e] += k; vm[e] += 1
    for bag, _ in au:
        for e, k in bag.items(): ca[e] += k; va[e] += 1
    heard_m = d.yt_count.fillna(0) > 0
    a_hit = d.display.map(ca).fillna(0) > 0
    heard_c = heard_m | (a_hit & ~d.zeroed)
    both = d[(d.display.map(cm).fillna(0) > 0) & a_hit].display
    r_ma = spearmanr([cm[x] / U_m for x in both], [ca[x] / U_a for x in both]).statistic
    vids_c = np.where(heard_c, d.display.map(vm).fillna(0) + d.display.map(va).fillna(0), 0)
    U = U_m + U_a
    res = dict(lang=lang, items=len(d), manual_M=round(U_m / 1e6, 1), auto_M=round(U_a / 1e6, 1), manual_videos=len(mu), auto_videos=len(au),
               rank_agreement_manual_auto=round(float(r_ma), 3), items_in_both=len(both),
               undetected_manual=round(float((~heard_m).mean()), 4), undetected_auto_only=round(float((~(a_hit & ~d.zeroed)).mean()), 4),
               undetected_combined=round(float((~heard_c).mean()), 4),
               undetected_combined_5M=round(float(np.mean((1 - min(1, 5e6 / U)) ** vids_c)), 4),
               split_half_manual=json.loads(pathlib.Path(f'R:/dict_src/norms_table/{lang}.check.json').read_text())['split_half_r'],
               split_half_auto=sh(au, known), split_half_combined=sh(mu + au, known))
    pathlib.Path(f'R:/dict_src/alive/AUTO_{lang}.json').write_text(json.dumps(res, indent=1)); print(res, flush=True)
