// Count a language's inventory in its automatic-caption file, per video (same matcher as transfer_count.js).
// usage: node _dev/conv/auto_count.js LANGS     out: R:/dict_src/transfer/<lang>_auto.json {yt:{vid:{display:n}}, ytUnits:{vid:n}}
const fs = require('fs'), readline = require('readline');
const { matcher } = require('../corpus_attest.js');
(async () => {
  for (const lang of process.argv[2].split(',')) {
    const M = matcher(lang), out = { yt: {}, ytUnits: {} }, cache = new Map(); let u = 0;
    for await (const line of readline.createInterface({ input: fs.createReadStream(`R:/dict_src/bulk/${lang}/yodas_auto.tsv`, 'utf8'), crlfDelay: Infinity })) {
      const [vid, , text] = line.split('\t'); if (!text) continue;
      const k = M.units(text); u += k; out.ytUnits[vid] = (out.ytUnits[vid] || 0) + k;
      const bag = out.yt[vid] || (out.yt[vid] = {});
      let ms = text.length < 60 ? cache.get(text) : undefined;
      if (!ms) { ms = M.match(text).map((m) => m.display); if (text.length < 60 && cache.size < 1e6) cache.set(text, ms); }
      for (const e of ms) bag[e] = (bag[e] || 0) + 1;
    }
    fs.writeFileSync(`R:/dict_src/transfer/${lang}_auto.json`, JSON.stringify(out)); console.log(lang, (u / 1e6).toFixed(1) + 'M units');
  }
})();
