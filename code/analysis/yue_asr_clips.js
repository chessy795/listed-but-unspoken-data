// Cantonese ASR lines (alvanlii/cantonese-youtube, one line per clip) carry no video id, so transfer_count.js pooled
// them under one empty id. Here each line is its own unit: per-line hits and units, for clip-level thinning and split-half.
// in: R:/dict_src/bulk/yue/yt_asr.tsv   out: R:/dict_src/transfer/yue_asr_clips.json {units:[...], hits:[{display:n}...]}
const fs = require('fs'), readline = require('readline');
const { matcher } = require('../corpus_attest.js');
(async () => {
  const M = matcher('yue'), units = [], hits = [];
  for await (const line of readline.createInterface({ input: fs.createReadStream('R:/dict_src/bulk/yue/yt_asr.tsv', 'utf8'), crlfDelay: Infinity })) {
    const text = line.split('\t')[2]; if (!text) continue;
    units.push(M.units(text)); const h = {};
    for (const m of M.match(text)) h[m.display] = (h[m.display] || 0) + 1;
    hits.push(h);
  }
  fs.writeFileSync('R:/dict_src/transfer/yue_asr_clips.json', JSON.stringify({ units, hits }));
  console.log(units.length, units.reduce((a, b) => a + b, 0));
})();
