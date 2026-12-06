// Spoken-corpus attestation for the formulaic-expression lists: genre frequency and "hear it" clip links.
// Corpus (local only, never shipped):
//   R:/mt_data/easy_ocr/out/<lang>/<id>.jsonl          burned-in subtitles read by OCR (Easy Languages street interviews)
//   R:/mt_data/captions/manifest.jsonl + <lang>/*.vtt   YouTube caption tracks (human, else auto)
// Every entry is matched with the extension's own matcher. What ships is derived numbers and video ids with timestamps;
// no caption text leaves R:.
//   extra.sp    = {pm: matches per million words (CJK: per million characters), ch: distinct channels, g: top genres}
//   extra.clips = up to 3 [videoId, seconds] from different channels, from human or OCR lines only (auto captions
//                 count toward pm but are not trusted as attestations)
// Usage:  node _dev/corpus_attest.js [langs=all] [--write]
//   writes R:/dict_src/attest/<lang>.json; --write also annotates ext/data/fe_<lang>.json in place.
// The euro builder calls apply() itself; after rebuilding any other fe_<lang>.json, rerun this with --write.
const fs = require('fs'), path = require('path'), vm = require('vm');
const EXT = path.join(__dirname, '..', 'ext'), DATA = path.join(EXT, 'data');
const OCR = 'R:/mt_data/easy_ocr/out/', CAP = 'R:/mt_data/captions/', OUT = 'R:/dict_src/attest/';
const ALL = ['en', 'ja', 'ko', 'zh', 'yue', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'tl'];
const CJK = /^(zh|yue|ja|ko)$/;
// caption track names that count as the video's own language
const OWN = { zh: /^zh(-(Hans|Hant|CN|TW|SG))?$/, yue: /^(yue|zh-HK)$/, tl: /^(fil|tl)$/ };
const own = (lang, t) => (OWN[lang] || new RegExp(`^${lang}(-[A-Za-z0-9]+)?$`)).test(t.replace(/-orig$/, ''));
const MIN_UNITS = 1e6, MIN_CHANNELS = 10; // below this, extra.sp (rates, genres) is not written
const OCR_GENRE = { JFFT: 'food vlog', '毛記電視': 'comedy talk' }; // single-layout OCR channels
const MIN_CLIP_GAP = 1; // seconds; clip start is the cue start minus this, so the phrase is heard from its beginning

function vttCues(file) {
  // returns [[seconds, text]]; auto captions repeat the previous line in each rolling cue, so drop repeats
  const out = [];
  let last = '';
  for (const block of fs.readFileSync(file, 'utf8').replace(/\r/g, '').split(/\n\n+/)) {
    const m = block.match(/(\d+):(\d\d):(\d\d)\.(\d+) -->/) || block.match(/(?:^|\n)()(\d\d):(\d\d)\.(\d+) -->/);
    if (!m) continue;
    const t = (+m[1] || 0) * 3600 + +m[2] * 60 + +m[3];
    const body = block.slice(block.indexOf('\n', block.indexOf('-->')) + 1);
    for (let l of body.split('\n')) {
      l = l.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
      if (!l || l === last) continue;
      last = l;
      out.push([t, l]);
    }
  }
  return out;
}

function* corpus(lang) {
  // yields {vid, t, text, src, ch, genre}
  const od = OCR + lang;
  if (fs.existsSync(od)) {
    for (const f of fs.readdirSync(od)) {
      if (!f.endsWith('.jsonl')) continue;
      const rows = fs.readFileSync(path.join(od, f), 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
      const m = rows[0].meta || {}, vid = m.id || f.slice(0, -6);
      // Easy Languages files predate meta.channel; single-layout files name their channel (JFFT, 毛記電視, ...)
      const ch = m.channel || `Easy Languages ${lang}`;
      const genre = m.layout === 'single' ? (OCR_GENRE[ch] || 'subtitled video') : 'street interview';
      for (const c of rows) {
        if (c.meta) continue;
        // Easy English and other one-line layouts have no 'native' field: the single line is the native line
        const text = c.native || (c.lines && c.lines.length === 1 && lang === 'en' ? c.lines[0].text : '');
        if (text) yield { vid, t: c.start, text: text.replace(/[（(][^）)]*[）)]\s*$/, ''), src: 'ocr', ch, genre };
      }
    }
  }
  const man = CAP + 'manifest.jsonl';
  if (!fs.existsSync(man)) return;
  for (const l of fs.readFileSync(man, 'utf8').split('\n')) {
    if (!l.trim()) continue;
    const r = JSON.parse(l);
    if (r.lang !== lang || r.error) continue;
    const human = (r.human || []).filter((t) => own(lang, t));
    const track = human[0] || (r.auto || []).find((t) => own(lang, t));
    if (!track) continue;
    const file = path.join(CAP, lang, `${r.id}.${track}.vtt`);
    if (!fs.existsSync(file)) continue;
    for (const [t, text] of vttCues(file)) {
      yield { vid: r.id, t, text, src: human.length ? 'human' : 'auto', ch: r.channel, genre: r.genre || 'other' };
    }
  }
}

function matcher(lang) {
  const ctx = { window: {}, Intl, console };
  vm.createContext(ctx);
  for (const f of ['lang.js', 'idioms.js']) vm.runInContext(fs.readFileSync(path.join(EXT, f), 'utf8'), ctx);
  const W = ctx.window, I = W.SS_IDIOMS;
  const fe = JSON.parse(fs.readFileSync(path.join(DATA, `fe_${lang}.json`), 'utf8'));
  if (CJK.test(lang)) {
    const idx = I.buildCjkIndex([fe]);
    const sg = path.join(DATA, `seg_${lang}.json`);   // word-boundary check for zh / yue (2026-11-29)
    if (I.attachSegLexicon && fs.existsSync(sg)) I.attachSegLexicon(idx, lang, JSON.parse(fs.readFileSync(sg, 'utf8')));
    return { fe, units: (t) => (t.match(/[\p{L}\p{N}]/gu) || []).length, match: (t) => I.matchCjk(t, idx) };
  }
  const rk = path.join(DATA, `ranks_${lang}.json`), fm = path.join(DATA, `forms_${lang}.json`);
  const rj = fs.existsSync(rk) ? JSON.parse(fs.readFileSync(rk, 'utf8')) : null;
  const ranks = rj && rj.items && typeof rj.items === 'object' && !Array.isArray(rj.items) ? rj.items : rj;   // ranks_en has a word "items"
  if (lang === 'en' && ranks && W.SS_LANG.setLexicon) W.SS_LANG.setLexicon(ranks);
  if (lang !== 'en' && fs.existsSync(fm)) W.SS_LANG.setForms(lang, JSON.parse(fs.readFileSync(fm, 'utf8')));
  const L = W.SS_LANG.get(lang), idx = I.buildFeIndex(fe, ranks || null, lang);
  return { fe, units: (t) => L.split(t).filter((k) => k.word).length, match: (t) => I.matchTokens(L.split(t), L, idx) };
}

function attest(lang) {
  const M = matcher(lang);
  const items = {}, meta = { lang, lines: 0, units: 0, unit: CJK.test(lang) ? 'characters' : 'words', videos: 0, src: {}, genre: {} };
  const vids = new Set(), chans = new Set();
  for (const c of corpus(lang)) {
    chans.add(c.ch);
    const u = M.units(c.text);
    meta.lines++; meta.units += u;
    meta.src[c.src] = (meta.src[c.src] || 0) + u;
    meta.genre[c.genre] = (meta.genre[c.genre] || 0) + u;
    vids.add(c.vid);
    const seen = new Set();
    for (const m of M.match(c.text)) {
      if (seen.has(m.display)) continue;
      seen.add(m.display);
      const a = items[m.display] || (items[m.display] = { n: 0, chs: {}, g: {}, s: {}, clips: [] });
      a.n++;
      a.chs[c.ch] = 1;
      a.g[c.genre] = (a.g[c.genre] || 0) + 1;
      a.s[c.src] = (a.s[c.src] || 0) + 1;
      // one clip per channel, trusted lines only; keep the first 3 channels met
      if (c.src !== 'auto' && a.clips.length < 3 && !a.clips.some((x) => x[2] === c.ch)) {
        a.clips.push([c.vid, Math.max(0, Math.floor(c.t - MIN_CLIP_GAP)), c.ch]);
      }
    }
  }
  meta.videos = vids.size;
  meta.channels = chans.size;
  for (const a of Object.values(items)) {
    a.ch = Object.keys(a.chs).length;
    delete a.chs;
    a.pm = meta.units ? +(1e6 * a.n / meta.units).toFixed(1) : 0;
  }
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(OUT + `${lang}.json`, JSON.stringify({ meta, items }));
  return { meta, items };
}

// Borrowed corpora (R:/dict_src/bulk/<lang>/<source>.tsv from prep_bulk.py): per-source match counts for rates and
// genre profiles. Only sources marked clip (YODAS, CC BY) contribute clips.
const BULK = 'R:/dict_src/bulk/';
async function bulk(lang) {
  const dir = BULK + lang, mf = dir + '/sources.json';
  if (!fs.existsSync(mf)) return null;
  const srcs = JSON.parse(fs.readFileSync(mf, 'utf8')), M = matcher(lang), items = {}, meta = {};
  const rl = require('readline');
  for (const [name, s] of Object.entries(srcs)) {
    const f = `${dir}/${name}.tsv`;
    if (!fs.existsSync(f)) continue;
    let lines = 0, units = 0;
    const t0 = Date.now();
    for await (const line of rl.createInterface({ input: fs.createReadStream(f, 'utf8'), crlfDelay: Infinity })) {
      const [vid, sec, text] = line.split('\t');
      if (!text) continue;
      lines++; units += M.units(text);
      const seen = new Set();
      for (const m of M.match(text)) {
        if (seen.has(m.display)) continue;
        seen.add(m.display);
        const a = items[m.display] || (items[m.display] = { n: {}, clips: [] });
        a.n[name] = (a.n[name] || 0) + 1;
        if (s.clip && vid && a.clips.length < 3 && !a.clips.some((c) => c[0] === vid)) a.clips.push([vid, Math.max(0, Math.floor(+sec - MIN_CLIP_GAP))]);
      }
    }
    meta[name] = { genre: s.genre, licence: s.licence, clip: !!s.clip, lines, units };
    console.log(`  ${lang} ${name}: ${lines} lines, ${(units / 1e6).toFixed(1)}M units, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  const out = { meta, items };
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(OUT + `bulk_${lang}.json`, JSON.stringify(out));
  return out;
}

// annotate rows of an fe object ({meta, items: [8-tuples]}) from an attestation result
function apply(lang, fe, att, bk) {
  att = att || (fs.existsSync(OUT + `${lang}.json`) ? JSON.parse(fs.readFileSync(OUT + `${lang}.json`, 'utf8')) : null);
  bk = bk || (fs.existsSync(OUT + `bulk_${lang}.json`) ? JSON.parse(fs.readFileSync(OUT + `bulk_${lang}.json`, 'utf8')) : null);
  if (bk && Object.keys(bk.meta).length) return applyPooled(lang, fe, att, bk);
  if (!att || !att.meta.lines) return 0;
  let n = 0;
  // fe_en uses [pattern, display, type, priority, maxBand, extra]; the rest use the 8-tuple [display, ..., extra]
  const sch = (fe.meta && fe.meta.schema) || [];
  const di = Math.max(0, sch.indexOf('display')), xi = sch.indexOf('extra') >= 0 ? sch.indexOf('extra') : 7;
  for (const r of fe.items) {
    if (!Array.isArray(r)) continue;
    const x = r[xi] && typeof r[xi] === 'object' ? r[xi] : (r[xi] = {});
    delete x.sp; delete x.clips;
    const a = att.items[r[di]];
    if (!a) continue;
    // rates only once the language corpus is big and varied enough to mean something; clips are real attestations either way
    if (att.meta.units >= MIN_UNITS && (att.meta.channels || 0) >= MIN_CHANNELS) {
      const g = Object.entries(a.g).sort((p, q) => q[1] - p[1]).slice(0, 2).map(([k]) => k);
      x.sp = { pm: a.pm, ch: a.ch, g };
    }
    if (a.clips.length) x.clips = a.clips.map(([v, t]) => [v, t]);
    n++;
  }
  fe.meta.spoken = { lines: att.meta.lines, [att.meta.unit]: att.meta.units, videos: att.meta.videos,
    note: 'sp.pm = matches per million spoken units in a local YouTube caption and burned-in subtitle corpus; clips = [videoId, seconds]' };
  return n;
}

// Own corpus + borrowed corpora. Genre rates come from every genre with at least MIN_UNITS units.
//   extra.sp = {pm: pooled matches per million units, ch: own-corpus channels, g: [2 genres where it is most
//               over-represented], r: {genre: pm}}
//   extra.clips = own human/OCR clips only (YODAS ids are dead), 3 at most
function applyPooled(lang, fe, att, bk) {
  const gu = {}; // genre -> units
  const add = (g, u) => { gu[g] = (gu[g] || 0) + u; };
  if (att) for (const [g, u] of Object.entries(att.meta.genre || {})) add(g, u);
  for (const s of Object.values(bk.meta)) add(s.genre, s.units);
  const genres = Object.keys(gu).filter((g) => gu[g] >= MIN_UNITS);
  const total = genres.reduce((t, g) => t + gu[g], 0);
  const sch = (fe.meta && fe.meta.schema) || [];
  const di = Math.max(0, sch.indexOf('display')), xi = sch.indexOf('extra') >= 0 ? sch.indexOf('extra') : 7;
  let n = 0;
  for (const r of fe.items) {
    if (!Array.isArray(r)) continue;
    const x = r[xi] && typeof r[xi] === 'object' ? r[xi] : (r[xi] = {});
    delete x.sp; delete x.clips;
    const a = att && att.items[r[di]], b = bk.items[r[di]];
    if (!a && !b) continue;
    const cnt = {};
    if (a) for (const [g, k] of Object.entries(a.g)) cnt[g] = (cnt[g] || 0) + k;
    if (b) for (const [s, k] of Object.entries(b.n)) { const g = bk.meta[s].genre; cnt[g] = (cnt[g] || 0) + k; }
    const rates = {};
    let hits = 0;
    for (const g of genres) if (cnt[g]) { rates[g] = +(1e6 * cnt[g] / gu[g]).toFixed(1); hits += cnt[g]; }
    if (hits && total) {
      const pm = +(1e6 * hits / total).toFixed(2);
      const g = Object.entries(rates).sort((p, q) => q[1] - p[1]).slice(0, 2).map(([k]) => k);
      x.sp = { pm, g, r: rates };
      if (a) x.sp.ch = a.ch;
    }
    // own clips only: YODAS video ids do not resolve on YouTube, so borrowed corpora give counts, never clips
    const clips = (a ? a.clips.map(([v, t]) => [v, t]) : []);
    if (clips.length) x.clips = clips;
    if (x.sp || x.clips) n++;
  }
  fe.meta.spoken = {
    units: total, unit: CJK.test(lang) ? 'characters' : 'words',
    genres: Object.fromEntries(genres.map((g) => [g, gu[g]])),
    sources: Object.fromEntries(Object.entries(bk.meta).map(([k, s]) => [k, { genre: s.genre, units: s.units, licence: s.licence }])),
    note: 'sp.pm = matches per million units pooled over a local spoken corpus (own YouTube captions and burned-in subtitles) and borrowed corpora; sp.r = per-genre rates; clips = [videoId, seconds]',
  };
  return n;
}

module.exports = { attest, apply, bulk, matcher };

if (require.main === module) (async () => {
  const args = process.argv.slice(2), write = args.includes('--write'), useBulk = args.includes('--bulk');
  const langs = (args.find((a) => !a.startsWith('--')) || ALL.join(',')).split(',');
  for (const lang of langs) {
    if (!fs.existsSync(path.join(DATA, `fe_${lang}.json`))) { console.log(lang, 'no fe file'); continue; }
    const bk = useBulk ? await bulk(lang) : null;
    if (bk) console.log(`${lang} bulk: ${Object.keys(bk.items).length} entries matched, ${Object.values(bk.items).filter((b) => b.clips.length).length} with YODAS clips`);
    const att = attest(lang);
    const m = att.meta, top = Object.entries(att.items).sort((a, b) => b[1].n - a[1].n).slice(0, 8);
    let line = `${lang}: ${m.lines} lines, ${m.units} ${m.unit}, ${m.videos} videos ${JSON.stringify(m.src)}; ` +
      `${Object.keys(att.items).length} entries attested, ${Object.values(att.items).filter((a) => a.clips.length).length} with clips; ` +
      `top: ${top.map(([d, a]) => `${d} ${a.n}`).join(', ')}`;
    if (write) {
      const f = path.join(DATA, `fe_${lang}.json`), fe = JSON.parse(fs.readFileSync(f, 'utf8'));
      line += `; annotated ${apply(lang, fe, att)} rows`;
      fs.writeFileSync(f, JSON.stringify(fe));
    }
    console.log(line);
  }
})();
