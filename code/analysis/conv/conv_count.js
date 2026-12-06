// Count the English inventory in the conversation benchmarks, per unit (conversation or meeting).
// usage: node _dev/conv/conv_count.js     out: R:/dict_src/transfer/en_conv.json {units:{src:n}, conv:{unit:{display:n}}, convUnits:{unit:n}}
const fs = require('fs'), readline = require('readline');
const { matcher } = require('../corpus_attest.js');
(async () => {
  const M = matcher('en'), out = { units: {}, conv: {}, convUnits: {} };
  for (const src of ['conv_swb', 'conv_ami']) {
    let u = 0;
    for await (const line of readline.createInterface({ input: fs.createReadStream(`R:/dict_src/bulk/en/${src}.tsv`, 'utf8'), crlfDelay: Infinity })) {
      const [vid, , text] = line.split('\t'); if (!text) continue;
      const k = M.units(text); u += k; const id = src + ':' + vid;
      out.convUnits[id] = (out.convUnits[id] || 0) + k; const bag = out.conv[id] || (out.conv[id] = {});
      for (const m of M.match(text)) bag[m.display] = (bag[m.display] || 0) + 1;
    }
    out.units[src] = u; console.log(src, u);
  }
  fs.writeFileSync('R:/dict_src/transfer/en_conv.json', JSON.stringify(out));
})();
