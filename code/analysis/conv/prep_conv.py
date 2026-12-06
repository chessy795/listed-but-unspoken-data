"""Conversation benchmarks for English, to the bulk tsv format (unit id, blank, text):
Switchboard (ISIP ms98 hand-corrected transcripts; unit = conversation) and AMI meetings (manual words; unit = meeting).
out: R:/dict_src/bulk/en/conv_swb.tsv, conv_ami.tsv     usage: python -I -X utf8 _dev/conv/prep_conv.py"""
import pathlib, re, xml.etree.ElementTree as ET
C = pathlib.Path('R:/dict_src/conv'); O = pathlib.Path('R:/dict_src/bulk/en')
n = 0
with open(O / 'conv_swb.tsv', 'w', encoding='utf-8') as f:
    for p in sorted(C.glob('swb/**/*-trans.text')):
        conv = p.name[:6]
        for l in p.read_text(encoding='utf-8', errors='replace').splitlines():
            t = l.split(' ', 3)[3] if l.count(' ') >= 3 else ''
            t = re.sub(r'\[[^\]]*\]', ' ', t); t = re.sub(r'\b\w*-(?=\s|$)|(?<=\s)-\w*', ' ', t)   # noise tags, partial words
            t = re.sub(r'[{}_]', '', t); t = re.sub(r'\s+', ' ', t).strip()
            if t: f.write(f'{conv}\t\t{t}\n'); n += len(t.split())
print('swb words', n); n = 0
with open(O / 'conv_ami.tsv', 'w', encoding='utf-8') as f:
    for p in sorted((C / 'ami/words').glob('*.words.xml')):
        meet = p.name.split('.')[0]; buf = []
        for w in ET.parse(p).getroot():
            if w.tag.endswith('w') and w.text:
                if w.get('punc') == 'true':
                    if w.text in '.?!' and buf: f.write(f'{meet}\t\t{" ".join(buf)}{w.text}\n'); n += len(buf); buf = []
                    elif buf: buf[-1] += w.text
                else: buf.append(w.text)
        if buf: f.write(f'{meet}\t\t{" ".join(buf)}\n'); n += len(buf)
print('ami words', n)
