"""Checks on the norms table (R:/dict_src/norms_table/<lang>.parquet). Plan: _dev/PLAN_integration.md, step 2.
1. every inventory item (inventory.py: fe_<lang>.json plus the en core rows) has exactly one row, and no row without an item;
2. count keys with no inventory item (orphans) are listed;
3. split-half by video, 20 random splits (seeds 1-20): rates per half, Spearman rank correlation over displays
   with any YouTube hit, averaged over the splits, then Spearman-Brown corrected to full size (2r / (1 + r)), as the
   study plan specifies. Target corrected r >= 0.9, else "not yet stable". The seed-1 half-size r is kept as well;
4. mined items are flagged; every YouTube rate has an interval that contains it.
usage: python -I -X utf8 _dev/norms/check_table.py [LANGS]      exit code 1 if a hard check (1, 4) fails"""
import json, pathlib, random, sys
from collections import Counter
import pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from inventory import items

ROOT = pathlib.Path(__file__).resolve().parents[2]
TRANSFER, T = pathlib.Path('R:/dict_src/transfer'), pathlib.Path('R:/dict_src/norms_table')
bad = 0


def check(lang):
    global bad
    df = pd.read_parquet(T / f'{lang}.parquet'); meta = json.loads((T / f'{lang}.meta.json').read_text(encoding='utf-8'))
    fe = items(lang)
    ids = Counter(df.id[df.src != 'unlisted']); inv = [x[0] for x in fe]
    miss = [i for i in inv if ids[i] != 1]; extra = set(ids) - set(inv)
    ok1 = not miss and not extra and int((df.src != 'unlisted').sum()) == len(inv)
    print(f'{lang} 1. one row per item: {"PASS" if ok1 else "FAIL"} ({len(inv)} items, {len(df)} rows, {len(miss)} missing or doubled, {len(extra)} extra)')
    print(f'{lang} 2. count keys with no inventory item, kept as src=unlisted rows: {len(meta["orphans"])}', meta['orphan_counts'])
    t = json.loads((TRANSFER / f'{lang}.json').read_text(encoding='utf-8'))
    vids = sorted(v for v in t['yt'] if t['ytUnits'].get(v, 0) > 0)
    known = set(df.display); al = sorted(set(df.display[df.alive]))

    def split(seed):
        vs = vids[:]; random.Random(seed).shuffle(vs); h = len(vs) // 2; half = []
        for part in (vs[:h], vs[h:]):
            c = Counter(); u = 0
            for v in part:
                u += t['ytUnits'][v]
                for e, n in t['yt'][v].items():
                    if e in known:
                        c[e] += n
            half.append((c, u))
        keys = sorted(set(half[0][0]) | set(half[1][0]))
        sp = lambda ks: spearmanr([half[0][0][k] / half[0][1] for k in ks], [half[1][0][k] / half[1][1] for k in ks]).statistic
        return float(sp(keys)), float(sp(al)), len(keys)
    runs = [split(s) for s in range(1, 21)]
    r1, ra1, nk = runs[0]
    rh = sum(x[0] for x in runs) / len(runs); rah = sum(x[1] for x in runs) / len(runs)
    sb = lambda x: 2 * x / (1 + x)
    r, ra = sb(rh), sb(rah)
    print(f'{lang} 3. split-half by video ({len(vids)} videos, 20 splits): half-size r = {rh:.3f} (seed 1: {r1:.3f}) over about {nk} displays'
          f' with any hit; Spearman-Brown full-size r = {r:.3f} -> {"stable" if r >= .9 else "not yet stable"};'
          f' alive displays ({len(al)}): full-size r = {ra:.3f}')
    src_mined = sum(1 for x in fe if x[3] == 'mined')
    ci = ((df.ci_low <= df.yt_rate) & (df.yt_rate <= df.ci_high) & df.ci_high.notna()).all()
    ok4 = int(df.mined.sum()) == src_mined and bool(ci)
    print(f'{lang} 4. mined flagged: {int(df.mined.sum())} of {src_mined}; every rate inside its interval: {bool(ci)} -> {"PASS" if ok4 else "FAIL"}')
    bad += (not ok1) + (not ok4)
    (T / f'{lang}.check.json').write_text(json.dumps({'one_row_per_item': ok1, 'intervals_and_mined': ok4, 'split_half_r': round(r, 3), 'split_half_r_half': round(rh, 3), 'split_half_r_seed1': round(r1, 3), 'splits': 20,
        'split_half_r_alive': round(ra, 3), 'stable': bool(r >= .9), 'videos': len(vids), 'unlisted': len(meta['orphans'])}), encoding='utf-8')


for lang in (sys.argv[1].split(',') if len(sys.argv) > 1 else 'en,de,es,fr,it,ja,ko,pt,ru,tl,yue,zh'.split(',')):
    check(lang)
sys.exit(1 if bad else 0)
