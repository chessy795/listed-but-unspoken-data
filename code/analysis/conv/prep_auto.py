"""YODAS automatic-caption subsets (xx1NN, CC BY 3.0) to R:/dict_src/bulk/<lang>/yodas_auto.tsv (video, start, text).
Kept apart from the manual captions. Filters: drop tag-only lines ([音楽], [Music]...); drop a video when under 60% of its
letters are in the language's script (kana/kanji for ja, hangul for ko, Latin for it/pt), or when it has under 20 lines.
usage: python -I -X utf8 _dev/conv/prep_auto.py LANGS"""
import pathlib, re, sys
from collections import defaultdict
SCRIPT = {'ja': r'[\u3040-\u30ff\u4e00-\u9fff]', 'ko': r'[\uac00-\ud7af]', 'it': r'[A-Za-zÀ-ÿ]', 'pt': r'[A-Za-zÀ-ÿ]'}
TAG = re.compile(r'^\s*(\[[^\]]*\]\s*)+$')
for lang in sys.argv[1].split(','):
    sc = re.compile(SCRIPT[lang]); vids = defaultdict(list); kept = dropped = 0
    for d in sorted(pathlib.Path('R:/dict_src/yodas/data').glob(f'{lang}1*')):
        for f in sorted((d / 'text').glob('*.txt')):
            for l in f.open(encoding='utf-8', errors='replace'):
                k, _, t = l.rstrip('\n').partition(' ')
                if not t or TAG.match(t): continue
                vids[k[:11]].append((int(k.split('-')[-2]) / 100 if k.count('-') >= 3 else 0, re.sub(r'\[[^\]]*\]', ' ', t).strip()))
    with open(f'R:/dict_src/bulk/{lang}/yodas_auto.tsv', 'w', encoding='utf-8') as o:
        for v, ls in vids.items():
            txt = ''.join(t for _, t in ls); letters = [c for c in txt if c.isalpha()]
            if len(ls) < 20 or not letters or sum(bool(sc.match(c)) for c in letters) < .6 * len(letters): dropped += 1; continue
            kept += 1
            for st, t in ls:
                if t: o.write(f'{v}\t{st}\t{t}\n')
    print(lang, 'videos kept', kept, 'dropped', dropped, flush=True)
