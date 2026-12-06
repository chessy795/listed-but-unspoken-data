"""Second track: YouTube automatic captions (YODAS xx1NN subsets, CC BY 3.0) for it, pt, ja, counted apart from the manual
captions (videos in both kept only in the manual corpus). One row per released item: auto_count, auto_videos, auto_units,
auto_rate_pm. No false-match check on this track. usage: python -I -X utf8 code/analysis/export_auto_track.py"""
import json, pathlib
import pandas as pd
D = pathlib.Path(__file__).resolve().parents[2] / 'data'
for lang in ['it', 'pt', 'ja']:
    m = json.loads(pathlib.Path(f'R:/dict_src/transfer/{lang}.json').read_text(encoding='utf-8'))
    a = json.loads(pathlib.Path(f'R:/dict_src/transfer/{lang}_auto.json').read_text(encoding='utf-8'))
    c, v, U = {}, {}, 0
    for vid, bag in a['yt'].items():
        if vid in m['yt']: continue
        U += a['ytUnits'].get(vid, 0)
        for e, n in bag.items(): c[e] = c.get(e, 0) + n; v[e] = v.get(e, 0) + 1
    d = pd.read_csv(D / f'{lang}.csv', usecols=['id', 'item'])
    d['auto_count'] = d.item.map(c).fillna(0).astype(int); d['auto_videos'] = d.item.map(v).fillna(0).astype(int)
    d['auto_units'] = U; d['auto_rate_pm'] = (d.auto_count / U * 1e6).round(4)
    d.to_csv(D / f'{lang}_auto_track.csv', index=False); print(lang, len(d), U, int((d.auto_count > 0).sum()))
