// Transcript sensitivity for Mandarin counts: on clips that have both the Emilia-supplied transcript and our
// SenseVoice-Small transcript, match the zh inventory in each and compare item hits clip by clip.
// in: A:/mandarin_asr/emilia/sv/*.jsonl ({id, sv, emilia, duration}); out: R:/dict_src/alive/zh_emilia/ASR_AGREE.json
// usage: node _dev/norms/asr_agree.js
const fs = require('fs'), path = require('path');
const { matcher } = require('../corpus_attest.js');
const M = matcher('zh');
const DIR = 'A:/mandarin_asr/emilia/sv';
let clips = 0, uE = 0, uS = 0;
const both = {}, onlyE = {}, onlyS = {};
const add = (o, k) => { o[k] = (o[k] || 0) + 1; };
for (const f of fs.readdirSync(DIR).filter(f => f.endsWith('.jsonl'))) {
  for (const l of fs.readFileSync(path.join(DIR, f), 'utf8').split('\n')) {
    if (!l.trim()) continue;
    const j = JSON.parse(l); clips++;
    uE += M.units(j.emilia || ''); uS += M.units(j.sv || '');
    const e = new Set([...M.match(j.emilia || '')].map(m => m.display));
    const s = new Set([...M.match(j.sv || '')].map(m => m.display));
    for (const k of e) (s.has(k) ? add(both, k) : add(onlyE, k));
    for (const k of s) if (!e.has(k)) add(onlyS, k);
  }
}
const sum = o => Object.values(o).reduce((a, b) => a + b, 0);
const items = new Set([...Object.keys(both), ...Object.keys(onlyE), ...Object.keys(onlyS)]);
const iE = new Set([...Object.keys(both), ...Object.keys(onlyE)]), iS = new Set([...Object.keys(both), ...Object.keys(onlyS)]);
const iBoth = [...iE].filter(k => iS.has(k)).length;
const res = { clips, units: { emilia: uE, sv: uS }, hits: { both: sum(both), only_emilia: sum(onlyE), only_sv: sum(onlyS) },
  items: { any: items.size, emilia: iE.size, sv: iS.size, both: iBoth },
  top_only_emilia: Object.entries(onlyE).sort((a, b) => b[1] - a[1]).slice(0, 25),
  top_only_sv: Object.entries(onlyS).sort((a, b) => b[1] - a[1]).slice(0, 25) };
fs.writeFileSync('R:/dict_src/alive/zh_emilia/ASR_AGREE.json', JSON.stringify(res, null, 1));
console.log(JSON.stringify({ clips, units: res.units, hits: res.hits, items: res.items }));
