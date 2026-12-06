"""Final results file for the paper: paper/RESULTS_FINAL.md. Rerun after any recount; it reads only finished outputs.
Table 1: the database by language and kind. Table 2: idiom rows alone (and the other main kinds), heard or not.
Then the headline evidence table, the false-positive check, the ordinary-phrase baseline and the length result,
copied from their own reports so every number has one source.
usage: python -I -X utf8 _dev/norms/paper_tables.py"""
import json, os, re, datetime
import pandas as pd
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fp_correct

LANGS = 'en es fr de it pt ru tl ko ja yue zh'.split()
NAMES = dict(en='English', es='Spanish', fr='French', de='German', it='Italian', pt='Portuguese', ru='Russian',
             tl='Tagalog', ko='Korean', ja='Japanese', yue='Cantonese', zh='Mandarin')
DROP = {'mined', 'core', 'unlisted', 'curated_fe', 'jlpt_frame', 'frame'}
KINDS = ['idiom', 'proverb', 'chengyu', 'yojijukugo', 'phrasal', 'social', 'collocation', 'slang', 'xiehouyu']
A = 'R:/dict_src/alive/'


def table(lang):
    d = pd.read_csv(f'R:/dict_src/norms_table/{lang}.csv', low_memory=False)
    d = fp_correct.apply(d, lang)   # false-hit correction (FP_OFF=1 to skip)
    d['kind'] = d.type.fillna('other').str.replace('Cantonese ', '', regex=False).str.lower()
    return d


def dictionary_items(d, lang):
    dd = d[~d.mined.astype(bool) & ~d.src.fillna('').isin(DROP)].drop_duplicates('display')
    sm = f'{A}canon/selfmatch_{lang}.json'
    if os.path.exists(sm):
        ok = dd.display.map(json.load(open(sm, encoding='utf-8'))['self'])   # {display: True/False}
        dd = dd[ok != False]  # noqa: E712
    return dd


def section(path, start, stop=None):
    """Lines of a markdown report from the first line matching start up to (not including) stop."""
    if not os.path.exists(path):
        return [f'({path} not found)']
    lines = open(path, encoding='utf-8').read().splitlines()
    i = next((k for k, l in enumerate(lines) if re.search(start, l)), None)
    if i is None:
        return [f'(section "{start}" not found in {path})']
    j = next((k for k in range(i + 1, len(lines)) if stop and re.search(stop, lines[k])), len(lines))
    return lines[i:j]


out = [f'# Results for the paper (built {datetime.date.today().isoformat()} by `_dev/norms/paper_tables.py`)', '',
       'Every number below is copied from a script output; rerun this script after a recount. '
       '"Dictionary items": rows from published dictionaries (not mined by us), one per distinct string, '
       'excluding the few the matcher cannot find even in their own dictionary form.', '']

t1 = ['## Table 1. The database: formulaic expressions by language and kind', '',
      '| Language | all rows | from dictionaries | mined from speech | main kinds (dictionary rows) |', '|---|---|---|---|---|']
t2 = ['## Table 2. Idiom rows alone: heard in native YouTube speech', '',
      'The "idiom" label is the source dictionary\'s own (Wiktionary: "idiomatic"), so it also covers fixed phrases such as '
      '"kind of". Chengyu (zh) and yojijukugo (ja) are shown as their own kinds.', '',
      '| Language | kind | items | never heard | heard in 3+ videos | YouTube text, million units |', '|---|---|---|---|---|---|']
tot = [0, 0]
for lang in LANGS:
    d = table(lang); mined = d.mined.astype(bool); dd = d[~mined]
    vc = dd.kind.value_counts()
    t1.append(f'| {NAMES[lang]} | {len(d):,} | {len(dd):,} | {int(mined.sum()):,} | '
              + ', '.join(f'{k} {v:,}' for k, v in vc.head(6).items()) + ' |')
    tot[0] += len(d); tot[1] += len(dd)
    di = dictionary_items(d, lang)
    meta = json.load(open(f'R:/dict_src/norms_table/{lang}.meta.json', encoding='utf-8'))
    size = meta['units']['yt'] / 1e6
    for kind in ('idiom', 'chengyu', 'yojijukugo'):
        g = di[di.kind == kind]
        if len(g) < 50:
            continue
        t2.append(f'| {NAMES[lang]} | {kind} | {len(g):,} | {(g.yt_count.fillna(0) == 0).mean():.0%} | '
                  f'{(g.yt_videos.fillna(0) >= 3).mean():.0%} | {size:.1f} |')
t1.append(f'| **All** | **{tot[0]:,}** | **{tot[1]:,}** | **{tot[0] - tot[1]:,}** | |')

t2b = ['', '**Other kinds, same measure** (never heard / heard in 3+ videos; kinds with 100+ items).', '',
       '| Language | ' + ' | '.join(KINDS) + ' |', '|---|' + '---|' * len(KINDS)]
for lang in LANGS:
    di = dictionary_items(table(lang), lang); cells = []
    for kind in KINDS:
        g = di[di.kind == kind]
        cells.append(f'{(g.yt_count.fillna(0) == 0).mean():.0%} / {(g.yt_videos.fillna(0) >= 3).mean():.0%}' if len(g) >= 100 else '')
    t2b.append(f'| {NAMES[lang]} | ' + ' | '.join(cells) + ' |')

out += t1 + [''] + t2 + t2b + ['']
out += ['## Table 3. Headline: never heard, all dictionary items', '',
        'From `R:/dict_src/alive/EVIDENCE.md` (evidence_table.py). "At 5M" = the same measure on a random 5 million-unit '
        'subsample, so languages compare at equal corpus size.', '']
out += section(A + 'EVIDENCE.md', r'^\| Language \| never heard, today', r'^\s*$') + ['']
out += ['## Table 4. False-positive check, Codex judge (the paper tables use Haiku lists for de, en, es, fr, it, ja, pt, ru, tl and these Codex lists for ko, yue, zh; the two judges agree on 90% of shared lines)', '']
out += section(A + 'fp/FP_REPORT.md', r'^Judge:', None) + ['']
out += ['## Table 5. Idioms against ordinary word strings of the same length and news frequency', '']
out += section(A + 'NGRAM_BASELINE.md', r'^\| Language \|', r'^\s*$') + ['']
out += ['## Length', '',
        'Heard share falls with length in every language. Per extra word, the odds of being heard multiply by x0.57 (pt) '
        'to x0.73 (de) after the false-hit check, with the rarest word\'s frequency rank controlled (`_dev/norms/length_controls.py`). News text shows '
        'the same drop at equal corpus size, so the drop is not a speech effect. Table 5 shows ordinary word strings lose far '
        'more per extra word than idioms do.', '',
        '## Limits to state', '',
        '- The "idiom" label covers fixed phrases as well as figurative idioms. Table 6 splits it with a model label, which agrees with human decomposability (en, 34 fixed against 312 figurative rows) and figurativeness and transparency (de, 11 against 180) ratings; fr and it have too few fixed rows to test (`R:/dict_src/alive/norms/FIG_VS_HUMAN.md`).',
        '- Zero means "not seen in this corpus", not "not used". Rankings below split-half r 0.9 (ko at the line; ja, yue, zh, tl) are rough.',
        '- False positives: every fragile item (heard in 1-3 videos) was read by the judge; items heard in 4+ videos were sampled '
        '(150 per language), so some false "heard" remain there (Table 4, last column).',
        '- False negatives were measured before the 29 November matcher fixes: en 5%, es 8%, ko 1-8%, ja 2%, zh 3% of sampled '
        'never-heard items had a missed real use (minimums). To be re-measured.',
        '- One model judges the hits; no human coding (by design: solo study, model agreement reported where available).']
# ---- figurative vs fixed (labels from _dev/fig/fig_label.py), density, genre, concentration ----
import numpy as np
FIG = A + 'fig/'


def jl(path):
    return [json.loads(x) for x in open(path, encoding='utf-8') if x.strip()] if os.path.exists(path) else []


def kappa(a, b):
    cats = sorted(set(a) | set(b)); n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else float('nan')


t6 = ['## Table 6. Rows tagged "idiom", split into figurative and fixed (label by Claude Haiku 5.5)', '',
      'Label from the phrase and its dictionary gloss: figurative (the whole means something the words do not literally say), '
      'fixed (meaning follows from the words) or unclear. Agreement = the same model labelling a random 300 per language a '
      'second time in new batches. "Heard" is a raw matcher count and includes literal uses of the same words.', '',
      '| Language | idiom rows | figurative | fixed | unclear | never heard: figurative | fixed | heard in 3+ videos: figurative | fixed | agreement | kappa |',
      '|---|---|---|---|---|---|---|---|---|---|---|']
t7 = ['## Table 7. How often each kind is used: matches per million units', '',
      'Sum of matcher counts over all dictionary items of the kind, per million words (characters for ko, ja, yue, zh). '
      'YouTube = native speech. Film and TED are native only in English. Ratio = YouTube rate over news rate.', '',
      '| Language | figurative: YouTube | news | film | ratio | fixed: YouTube | news | ratio | social formulas: YouTube | news | ratio | proverbs: YouTube | news | film | ratio |',
      '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
t8 = ['## Table 8. Concentration and where figurative idioms are found', '',
      'Concentration: share of all figurative-idiom matches on YouTube carried by the most frequent 1% and 10% of figurative '
      'idioms, and how many idioms make up half of all matches. Found in: share of figurative idioms found in speech and news, '
      'speech only, news only, neither (languages with a news count).', '',
      '| Language | figurative idioms | top 1% carry | top 10% carry | idioms for half of all matches | heard in exactly 1 video | speech and news | speech only | news only | neither |',
      '|---|---|---|---|---|---|---|---|---|---|']
pm = lambda c, u: f'{c / u * 1e6:,.0f}' if u else ''
rt = lambda a, ua, b, ub: f'x{(a / ua) / (b / ub):.1f}' if ua and ub and b else ''
for lang in LANGS:
    d = dictionary_items(table(lang), lang).copy()
    lab = {o['display']: o['fig'] for o in jl(f'{FIG}labels_{lang}.jsonl')}
    d['grp'] = d.kind.where(d.kind != 'idiom', d.display.map(lab).fillna('unlabelled'))
    for c in ('yt_count', 'yt_videos', 'film_count', 'ted_count', 'written_count'):
        d[c] = d[c].fillna(0)
    U = json.load(open(f'R:/dict_src/norms_table/{lang}.meta.json', encoding='utf-8'))['units']
    idi = d[d.kind == 'idiom']; f, x, u = (d[d.grp == g] for g in ('figurative', 'fixed', 'unclear'))
    if len(f) < 50:
        continue
    first = {o['id']: o['fig'] for o in jl(f'{FIG}labels_{lang}.jsonl')}
    pairs = [(first[o['id']], o['fig']) for o in jl(f'{FIG}recheck_{lang}.jsonl') if o['id'] in first]
    po, k = kappa([p[0] for p in pairs], [p[1] for p in pairs]) if pairs else (float('nan'), float('nan'))
    nv = lambda g: f'{(g.yt_count == 0).mean():.0%}'; al = lambda g: f'{(g.yt_videos >= 3).mean():.0%}'
    t6.append(f'| {NAMES[lang]} | {len(idi):,} | {len(f):,} ({len(f) / len(idi):.0%}) | {len(x):,} ({len(x) / len(idi):.0%}) | '
              f'{len(u):,} | {nv(f)} | {nv(x)} | {al(f)} | {al(x)} | {po:.0%} (n {len(pairs)}) | {k:.2f} |')
    so, pr = d[d.grp == 'social'], d[d.grp == 'proverb']
    cell = lambda g, film=False: (f'{pm(g.yt_count.sum(), U["yt"])} | {pm(g.written_count.sum(), U.get("written"))} | '
                                  + (f'{pm(g.film_count.sum(), U.get("film")) if lang != "yue" else ""} | ' if film else '')
                                  + rt(g.yt_count.sum(), U['yt'], g.written_count.sum(), U.get('written'))) if len(g) >= 100 else ('| ' * (3 if film else 2))
    t7.append(f'| {NAMES[lang]} | {cell(f, True)} | {cell(x)} | {cell(so)} | {cell(pr, True)} |')
    v = np.sort(f.yt_count.values)[::-1]; cs = np.cumsum(v) / v.sum() if v.sum() else None
    cat = f.category.value_counts(normalize=True) if U.get('written') and lang != 'yue' else {}
    g4 = ' | '.join(f'{cat.get(c, 0):.0%}' for c in ('both', 'spoken_only', 'written_only', 'neither')) if len(cat) else ' | | | '
    t8.append(f'| {NAMES[lang]} | {len(f):,} | {cs[max(int(len(v) * .01) - 1, 0)]:.0%} | {cs[int(len(v) * .1) - 1]:.0%} | '
              f'{int(np.searchsorted(cs, .5) + 1):,} | {(f.yt_videos == 1).mean():.0%} | {g4} |')
out += [''] + t6 + [''] + t7 + [''] + t8 + ['']
out += ['## Table 9. Dictionary source inside one language (Korean, Japanese, Cantonese, Mandarin)', '']
out += section(A + 'EVIDENCE.md', r'^\| Language \| source \| items', r'^\s*$') + ['']
out += ['## Table 10. Human norms: heard against never heard, other measures, four languages pooled', '']
out += section(A + 'norms/G3_STRENGTHEN.md', r'^\| Language \| heard \| never heard', r'^\s*$') + ['']
out += section(A + 'norms/G3_STRENGTHEN.md', r'^\| Language \| measure', r'^## Limits') + ['']
out += ['## Table 11. Items heard only in translated film or TED text (G1, run of 28 November). Withdrawn claim, kept for the record only; not used in the paper', '']
out += section(A + 'native/REPORT.md', r'^\| lang \| items heard anywhere', r'^\s*$') + ['']
os.makedirs('paper', exist_ok=True)
open('paper/RESULTS_FINAL.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(t1 + [''] + t2))
