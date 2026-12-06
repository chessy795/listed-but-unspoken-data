"""v1.0.1: Cantonese units. Our extract of the alvanlii/cantonese-youtube machine transcripts kept no video ids, so
v1.0.0 pooled 10.0M characters under one pseudo-video. Here each transcript clip (one line, see yue_asr_clips.js) is its
own unit next to the 1,051 OCR videos; `videos` = units with a hit, `dp` = Gries DP over those units, `alive_3_videos`
= 3+ units. Counts, rates and intervals do not change.
usage: python -I -X utf8 code/analysis/yue_units_release.py   (rewrites data/yue.csv and data/yue.parquet)"""
import json, pathlib
import numpy as np, pandas as pd
t = json.loads(pathlib.Path('R:/dict_src/transfer/yue.json').read_text(encoding='utf-8'))
c = json.loads(pathlib.Path('R:/dict_src/transfer/yue_asr_clips.json').read_text(encoding='utf-8'))
units = [(t['yt'][v], t['ytUnits'][v]) for v in t['yt'] if v and t['ytUnits'].get(v, 0) > 0] + list(zip(c['hits'], c['units']))
S = sum(u for _, u in units); per = {}
for h, u in units:
    for e, n in h.items(): per.setdefault(e, []).append((n, u))
def dp(xs):
    tot = sum(n for n, _ in xs); seen = sum(abs(n / tot - u / S) for n, u in xs); unseen = 1 - sum(u for _, u in xs) / S
    return round(0.5 * (seen + unseen), 4)
D = pathlib.Path(__file__).resolve().parents[2] / 'data'
d = pd.read_csv(D / 'yue.csv'); heard = d.spoken_count.fillna(0) > 0
d['videos'] = [len(per.get(i, [])) if h else 0 for i, h in zip(d.item, heard)]
d['dp'] = [dp(per[i]) if h and i in per else np.nan for i, h in zip(d.item, heard)]
d['alive_3_videos'] = d.videos >= 3
miss = int((heard & ~d.item.isin(per)).sum()); print('heard rows', int(heard.sum()), 'without unit hits', miss)
d.to_csv(D / 'yue.csv', index=False); d.to_parquet(D / 'yue.parquet', index=False)
print(d[['item', 'spoken_count', 'videos', 'dp']].sort_values('spoken_count').tail(3).to_string())
