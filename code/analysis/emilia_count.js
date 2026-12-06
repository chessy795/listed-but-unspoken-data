// Count the Mandarin inventory in Emilia/ZH machine transcripts (mainland speech), same matcher as transfer_count.js.
// Separate output so the published zh counts (YODAS, mostly Taiwanese captions) stay untouched.
// "video" = Emilia speaker id (one speaker in one source recording).
// usage: node _dev/emilia_count.js [maxLines] [shard nShards]   (shard: lines i with i % nShards == shard)      in: R:/dict_src/bulk/zh_emilia/emilia.tsv
// out: R:/dict_src/transfer/zh_emilia.json  {units: {yt}, lines: {yt}, yt: {speaker: {entry: n}}, ytUnits: {speaker: n}}
const fs = require('fs');
const readline = require('readline');
const { matcher } = require('./corpus_attest.js');

const IN = 'R:/dict_src/bulk/zh_emilia/emilia.tsv', OUT = 'R:/dict_src/transfer/zh_emilia.json';
const MAX = +(process.argv[2] || 0), SH = +(process.argv[3] || 0), NSH = +(process.argv[4] || 1);

(async () => {
  const M = matcher('zh'), out = { units: {}, lines: {}, film: {}, ted: {}, yt: {}, ytUnits: {} };
  let n = 0, u = 0, i = -1; const t0 = Date.now();
  for await (const line of readline.createInterface({ input: fs.createReadStream(IN, 'utf8'), crlfDelay: Infinity })) {
    i++; if (i % NSH !== SH) continue;
    const [vid, , text] = line.split('\t');
    if (!text) continue;
    const k = M.units(text); n++; u += k;
    const bag = out.yt[vid] || (out.yt[vid] = {}); out.ytUnits[vid] = (out.ytUnits[vid] || 0) + k;
    for (const m of M.match(text)) bag[m.display] = (bag[m.display] || 0) + 1;
    if (n % 1e6 === 0) console.log(`${n / 1e6}M lines, ${(u / 1e6).toFixed(0)}M chars, ${((Date.now() - t0) / 60000).toFixed(1)} min`);
    if (MAX && n >= MAX) break;
  }
  out.units.yt = u; out.lines.yt = n;
  // speakers with no hits are kept in ytUnits only; drop empty bags to save space
  for (const v of Object.keys(out.yt)) if (!Object.keys(out.yt[v]).length) delete out.yt[v];
  const dest = MAX ? OUT.replace('.json', '.test.json') : NSH > 1 ? OUT.replace('.json', `.part${SH}.json`) : OUT;
  fs.writeFileSync(dest, JSON.stringify(out));
  console.log(`done: ${n} lines, ${(u / 1e6).toFixed(1)}M chars, ${((Date.now() - t0) / 60000).toFixed(1)} min`);
})();
