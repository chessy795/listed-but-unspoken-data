"""G3: write the human-rated idioms as plain item lists for norms_count.js.  out: R:/dict_src/alive/norms/items_<lang>.json"""
import json, re, pathlib
import pandas as pd
N = pathlib.Path('G:/dict_src/norms'); OUT = pathlib.Path('R:/dict_src/alive/norms')
def load(lang):
    if lang == 'en':
        d = pd.read_excel(N / 'en_bulkes2017/norms.xlsx', sheet_name='FAMILIARITY'); return d.iloc[:, 0], d.iloc[:, 2]
    if lang == 'de':
        d = pd.read_excel(N / 'de_citron2016/norms.xls').iloc[1:]; return d['German idioms'], pd.to_numeric(d['Familiarity'], errors='coerce')
    if lang == 'fr':
        d = pd.read_excel(N / 'fr_bonin2013/norms.xls'); d.columns = [c.strip() for c in d.columns]; return d['Idiomatic expression'], d['Familiarity']
    if lang == 'es':
        d = pd.read_excel(N / 'es_gavilan2021/norms.xlsx'); return d['idiom'], d['familiarity']
    d = pd.read_excel(N / 'it_tabossi2011/norms.xls'); return d['IDIOM'], d.iloc[:, 3]
for lang in ['en', 'de', 'fr', 'it', 'es']:
    a, b = load(lang); rows = []
    for s, f in zip(a, b):
        if not isinstance(s, str) or pd.isna(f): continue
        t = re.sub(r'\s+', ' ', re.sub(r'\(.*?\)|[!?.…"]', ' ', s)).strip()
        if lang == 'en': t = re.sub(r'^(Be|To be|To) ', '', t)
        t = t[0].lower() + t[1:] if lang != 'de' else t
        if lang == 'fr': t = re.sub(r'^a ', 'à ', t)
        if lang == 'es': t = re.sub(r'^(a alguien|alguien) ', '', re.sub(r'[,;:¡¿]', ' ', t)).strip(); t = re.sub(r'\s+', ' ', t)   # the norm file drops the accent on capital À
        rows.append({'idiom': s.strip(), 'item': t, 'fam': float(f)})
    (OUT / f'items_{lang}.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8'); print(lang, len(rows), rows[:3])
