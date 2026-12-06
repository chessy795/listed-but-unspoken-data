// G3: count the human-rated idioms (items_<lang>.json) with the extension matcher over the spoken and written files.
// usage: node _dev/g3/norms_count.js LANGS [EN_STRIDE=5]     out: R:/dict_src/alive/norms/counts_<lang>.json
// en YouTube is read every EN_STRIDE-th line (282M words otherwise); units are counted on the lines read.
const fs = require('fs'), path = require('path'), vm = require('vm'), readline = require('readline');
const EXT = path.join(__dirname, '..', '..', 'ext'), DATA = path.join(EXT, 'data'), D = 'R:/dict_src/alive/norms/';
const SRC = { yodas: 'yt', ocr: 'yt', captions: 'yt', opensubs: 'film', ted: 'ted' };
const POSS = new Set(["one's", "someone's", "somebody's", "something's"]), REFL = new Set(['oneself']);
const PERSON = new Set(['someone', 'somebody', 'sb']), OBJ = new Set(['something', 'sth', 'someplace', 'somewhere']);
function template(L, display) {   // same rules as _dev/build_en_fe.js template(), non-exact branch
  const d = display.replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim();
  if (!d || /[\/()\[\]…]|\.\.\./.test(d) || /\d/.test(d)) return null;
  const parts = [];
  for (const tk of L.split(d)) {
    if (!tk.word) continue;
    const low = tk.w.toLowerCase(); let p;
    if (POSS.has(low)) p = '<poss>'; else if (REFL.has(low)) p = '<refl>'; else if (PERSON.has(low)) p = '<person>';
    else if (OBJ.has(low)) p = '<obj>'; else if (/'/.test(low)) p = '=' + low; else p = L.lemma(tk.w);
    if (!p || p === '=') continue;
    const last = parts[parts.length - 1];
    if (p[0] === '<' && last && last[0] === '<') continue;
    parts.push(p);
  }
  if (parts.length && (parts[0] === '<obj>' || parts[0] === '<person>') && parts.length > 2) parts.shift();
  const fixed = parts.filter((x) => x[0] !== '<');
  if (fixed.length < 2 || parts[0][0] === '<') return null;
  return parts.join(' ');
}
async function run(lang, stride) {
  const ctx = { window: {}, Intl, console }; vm.createContext(ctx);
  for (const f of ['lang.js', 'idioms.js']) vm.runInContext(fs.readFileSync(path.join(EXT, f), 'utf8'), ctx);
  const W = ctx.window, I = W.SS_IDIOMS;
  const rk = path.join(DATA, `ranks_${lang}.json`), fm = path.join(DATA, `forms_${lang}.json`);
  const rj = fs.existsSync(rk) ? JSON.parse(fs.readFileSync(rk, 'utf8')) : null;
  const ranks = rj && rj.items && typeof rj.items === 'object' && !Array.isArray(rj.items) ? rj.items : rj;   // ranks_en has a word "items"
  if (lang === 'en' && ranks && W.SS_LANG.setLexicon) W.SS_LANG.setLexicon(ranks);
  if (lang !== 'en' && fs.existsSync(fm)) W.SS_LANG.setForms(lang, JSON.parse(fs.readFileSync(fm, 'utf8')));
  const L = W.SS_LANG.get(lang), rows = JSON.parse(fs.readFileSync(`${D}items_${lang}.json`, 'utf8'));
  const items = [], noTemplate = [];
  for (const r of rows) {
    if (lang === 'en') { const p = template(L, r.item); if (p) items.push([p, r.item, 'idiom', 18, 5, {}]); else noTemplate.push(r.item); }
    else items.push([r.item, 'idiom', 18, '', '', '', [r.item], { layer: 'idiom', src: 'norm' }]);
  }
  const idx = I.buildFeIndex({ meta: { lang }, items }, ranks || null, lang);
  const out = { units: {}, counts: {}, noTemplate, stride };
  const feed = async (file, key, step, col) => {
    if (!fs.existsSync(file)) return;
    let i = 0, u = 0; const t0 = Date.now(), c = out.counts[key] || (out.counts[key] = {});
    for await (const line of readline.createInterface({ input: fs.createReadStream(file, 'utf8'), crlfDelay: Infinity })) {
      if (i++ % step) continue;
      const text = col ? line.split('\t')[2] : line.slice(line.indexOf('\t') + 1);
      if (!text) continue;
      const toks = L.split(text); u += toks.filter((k) => k.word).length;
      for (const m of I.matchTokens(toks, L, idx)) if (!/^core:/.test(m.id || '') ) c[m.display] = (c[m.display] || 0) + 1;
    }
    out.units[key] = (out.units[key] || 0) + u;
    console.log(lang, path.basename(file), key, (u / 1e6).toFixed(1) + 'M', ((Date.now() - t0) / 1000).toFixed(0) + 's');
  };
  for (const [s, k] of Object.entries(SRC)) await feed(`R:/dict_src/bulk/${lang}/${s}.tsv`, k, lang === 'en' && s === 'yodas' ? stride : 1, true);
  const wd = `G:/dict_src/written/${lang}`, wf = fs.existsSync(wd) && fs.readdirSync(wd).find((f) => f.endsWith('-sentences.txt'));
  if (wf) await feed(path.join(wd, wf), 'written', 1, false);
  fs.writeFileSync(`${D}counts_${lang}.json`, JSON.stringify(out));
  console.log(lang, 'items', items.length, 'no template', noTemplate.length, 'heard yt', Object.keys(out.counts.yt || {}).length);
}
(async () => { for (const l of process.argv[2].split(',')) await run(l, +(process.argv[3] || 5)); console.log('G3_COUNT_DONE'); })();
