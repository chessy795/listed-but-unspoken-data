"""False-hit correction shared by the paper scripts.
A fragile item (heard in 1 to 3 videos) whose every judged line was not a real use (strict: only "yes" counts) is set to
never heard: yt_count, yt_videos and yt_rate become 0. Lists come from _dev/fp/fp_apply.py.
Judge per language: Haiku 5.5 (verified_<lang>.haiku.json) where it exists, else Codex gpt-6.2-sol (verified_<lang>.json).
Set FP_OFF=1 to get the uncorrected tables."""
import json, os

FP = 'R:/dict_src/alive/fp/'


def bad(lang):
    for f in (f'{FP}verified_{lang}.haiku.json', f'{FP}verified_{lang}.json'):
        if os.path.exists(f):
            return set(json.load(open(f, encoding='utf8'))['no_real_use_strict']), ('haiku' if 'haiku' in f else 'codex')
    return set(), None


def apply(d, lang):
    if os.environ.get('FP_OFF'):
        return d
    b, _ = bad(lang)
    m = d.display.isin(b)
    d = d.copy()
    for c in ('yt_count', 'yt_videos', 'yt_rate'):
        if c in d:
            d.loc[m, c] = 0
    return d
