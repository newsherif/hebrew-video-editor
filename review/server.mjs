#!/usr/bin/env node
// Video review server: live HyperFrames preview + storyboard + per-scene comments + approve.
// Usage: node server.mjs <project-dir> [--port 4800] [--no-open] [--no-thumbs]
import http from 'node:http';
import net from 'node:net';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawn, execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const flag = (n) => argv.includes(n);
const opt = (n, d) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : d; };
const PROJECT = path.resolve(argv.find((a, i) => !a.startsWith('--') && argv[i - 1] !== '--port') || '.');
const HF = `hyperframes@${process.env.HF_VERSION || '0.10.61'}`;
const free = (p, host) => new Promise((ok) => { const s = net.createServer().once('error', () => ok(false)).once('listening', () => s.close(() => ok(true))).listen(p, host); });
let PORT = Number(opt('--port', 4800));   // first free pair (page, player) from here; 5060/5061 are blocked by Chrome
while (PORT === 5060 || !(await free(PORT, '127.0.0.1')) || !(await free(PORT + 1))) PORT += 10;
const HF_PORT = PORT + 1;
const REVIEW_DIR = path.join(PROJECT, 'review');
const REVIEW_FILE = path.join(REVIEW_DIR, 'review.json');
const CONFIG_FILE = path.join(REVIEW_DIR, 'config.json');
const THUMB_DIR = path.join(REVIEW_DIR, 'thumbs');
const IS_WIN = process.platform === 'win32';

if (!fs.existsSync(path.join(PROJECT, 'index.html'))) {
  console.error(`No index.html in ${PROJECT}`);
  process.exit(1);
}
fs.mkdirSync(THUMB_DIR, { recursive: true });

// ---------- review state ----------
const emptyReview = () => ({ round: 1, status: 'editing', general: '', comments: {}, textEdits: [], history: [] });
let lastWritten = '';
function readJSON(f, fallback) { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return fallback; } }
function readReview() { return { ...emptyReview(), ...readJSON(REVIEW_FILE, {}) }; }
function writeReview(r) {
  lastWritten = JSON.stringify(r, null, 2);
  fs.writeFileSync(REVIEW_FILE, lastWritten);
}
if (!fs.existsSync(REVIEW_FILE)) writeReview(emptyReview());
const config = () => readJSON(CONFIG_FILE, {});

// ---------- scene parsing ----------
const attrs = (s) => Object.fromEntries([...s.matchAll(/([\w-]+)="([^"]*)"/g)].map((m) => [m[1], m[2]]));
const sha = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 10);

function loadWords() {
  const c = config();
  if (!c.words) return [];
  const f = path.resolve(PROJECT, c.words);
  const raw = readJSON(f, []);
  return raw.map((w) => ({ w: w.w ?? w.word ?? w.text, t: +(w.t ?? w.start ?? w.s), e: +(w.e ?? w.end) })).filter((w) => w.w != null && !isNaN(w.t));
}

function textNodes(file) {
  let html;
  try { html = fs.readFileSync(file, 'utf8'); } catch { return []; }
  const body = html.replace(/<script[\s\S]*?<\/script>/gi, (m) => ' '.repeat(m.length)).replace(/<style[\s\S]*?<\/style>/gi, (m) => ' '.repeat(m.length));
  const out = [];
  const seen = {};
  for (const m of body.matchAll(/>([^<>]+)</g)) {
    const raw = m[1];
    seen[raw] = (seen[raw] || 0) + 1;
    if (!/[\p{L}\p{N}]/u.test(raw)) continue;
    out.push({ text: raw.trim(), raw, nth: seen[raw] - 1 });
  }
  return out;
}

function scenes() {
  const html = fs.readFileSync(path.join(PROJECT, 'index.html'), 'utf8');
  let total = 0, width = 1920, height = 1080;
  const list = [];
  for (const m of html.matchAll(/<(\w+)\s([^>]*?)>/g)) {
    const a = attrs(m[2]);
    if (a['data-composition-id'] && !a['data-composition-src'] && a['data-duration'] && !total) {
      total = +a['data-duration']; width = +(a['data-width'] || width); height = +(a['data-height'] || height);
    }
    if (a['data-composition-src']) {
      const src = a['data-composition-src'];
      const file = path.join(PROJECT, src);
      let content = '';
      try { content = fs.readFileSync(file, 'utf8'); } catch {}
      list.push({
        key: a.id || a['data-composition-id'], kind: 'graphic', label: a['data-label'] || a.id || a['data-composition-id'], src,
        start: +a['data-start'] || 0, duration: +a['data-duration'] || 0, track: +(a['data-track-index'] || 0),
        hash: sha(content + a['data-start'] + a['data-duration']), texts: textNodes(file),
      });
    }
  }
  list.sort((x, y) => x.start - y.start || x.track - y.track);
  // camera-only stretches between graphics
  const all = [];
  let cursor = 0;
  for (const s of list) {
    if (s.start - cursor > 0.6) all.push(camera(cursor, s.start));
    all.push(s);
    cursor = Math.max(cursor, s.start + s.duration);
  }
  if (total - cursor > 0.6) all.push(camera(cursor, total));
  const words = loadWords();
  for (const s of all) {
    s.end = +(s.start + s.duration).toFixed(3);
    s.said = words.filter((w) => w.t >= s.start - 0.05 && w.t < s.end).map((w) => w.w).join(' ');
    s.thumbAt = +(s.start + Math.min(s.duration * 0.55, Math.max(1.2, s.duration * 0.4))).toFixed(3);
    s.thumb = fs.existsSync(path.join(THUMB_DIR, `${s.key}-${s.hash}.jpg`)) ? `/thumbs/${s.key}-${s.hash}.jpg` : null;
  }
  const bgm = html.match(/<audio[^>]*id="bgm"[^>]*>/);
  const music = { options: config().music || [], current: bgm ? attrs(bgm[0]).src : null, volume: bgm ? +(attrs(bgm[0])['data-volume'] ?? 1) : null };
  return { title: config().title || path.basename(PROJECT), total, width, height, music, scenes: all };
}
function camera(a, b) {
  const start = +a.toFixed(3);
  return { key: `cam-${start}`, kind: 'camera', label: 'מצלמה', start, duration: +(b - a).toFixed(3), track: 0, hash: sha('cam' + a + b), texts: [] };
}

// ---------- thumbnails (background, cached by content hash) ----------
let thumbBusy = false, thumbAgain = false;
const fmtAt = (t) => String(Number(t.toFixed(3)));
function makeThumbs() {
  if (flag('--no-thumbs')) return;
  if (thumbBusy) { thumbAgain = true; return; }
  const need = scenes().scenes.filter((s) => !s.thumb);
  if (!need.length) return;
  thumbBusy = true;
  const tmp = path.join(REVIEW_DIR, '.thumbs-tmp');
  fs.rmSync(tmp, { recursive: true, force: true });
  const batch = need.slice(0, 40);
  const at = [...new Set(batch.map((s) => s.thumbAt))];
  const p = spawn('npx', ['--yes', HF, 'snapshot', PROJECT, '--at', at.join(','), '--no-end', '--keep', '--output', tmp], { shell: IS_WIN, stdio: 'ignore' });
  p.on('exit', () => {
    for (const s of batch) {
      const png = path.join(tmp, `at-${fmtAt(s.thumbAt)}s.png`);
      if (!fs.existsSync(png)) continue;
      try { execSync(`ffmpeg -y -loglevel error -i "${png}" -vf scale=480:-2 -q:v 4 "${path.join(THUMB_DIR, `${s.key}-${s.hash}.jpg`)}"`); } catch {}
    }
    fs.rmSync(tmp, { recursive: true, force: true });
    thumbBusy = false;
    broadcast('thumbs');
    if (thumbAgain || need.length > batch.length) { thumbAgain = false; makeThumbs(); }
  });
}

// ---------- text edits (written straight into the composition, logged for Claude) ----------
function applyTextEdit({ key, src, raw, nth, to }) {
  const file = path.join(PROJECT, src);
  if (!file.startsWith(path.join(PROJECT, path.sep)) || !fs.existsSync(file)) throw new Error('bad file');
  const html = fs.readFileSync(file, 'utf8');
  const needle = `>${raw}<`;
  let idx = -1;
  for (let i = 0; i <= nth; i++) { idx = html.indexOf(needle, idx + 1); if (idx < 0) throw new Error('text not found'); }
  const lead = raw.match(/^\s*/)[0], trail = raw.match(/\s*$/)[0];
  const clean = String(to).replace(/[<>]/g, '');
  fs.writeFileSync(file, html.slice(0, idx) + `>${lead}${clean}${trail}<` + html.slice(idx + needle.length));
  const r = readReview();
  r.textEdits.push({ key, file: src, from: raw.trim(), to: clean, at: new Date().toISOString(), round: r.round, ported: false });
  writeReview(r);
}

// ---------- SSE + file watching ----------
const clients = new Set();
function broadcast(type) { for (const c of clients) c.write(`data: ${type}\n\n`); }
let reloadTimer;
fs.watch(PROJECT, { recursive: true }, (_e, name) => {
  if (!name) return;
  const n = name.replace(/\\/g, '/');
  if (n === 'review/review.json') {
    let cur = ''; try { cur = fs.readFileSync(REVIEW_FILE, 'utf8'); } catch {}
    if (cur !== lastWritten) { lastWritten = cur; broadcast('review'); }
    return;
  }
  if (/^(review|renders|\.hyperframes|node_modules|\.git)\//.test(n) || n.includes('.hf-')) return;
  clearTimeout(reloadTimer);
  reloadTimer = setTimeout(() => { broadcast('reload'); makeThumbs(); }, 500);
});

// ---------- hyperframes play child (player + runtime + composition) ----------
const hf = spawn('npx', ['--yes', HF, 'play', PROJECT, '--port', String(HF_PORT), '--no-open'], { shell: IS_WIN, stdio: ['ignore', 'pipe', 'pipe'] });
hf.stdout.on('data', (d) => process.env.REVIEW_DEBUG && process.stdout.write(d));
hf.stderr.on('data', (d) => process.env.REVIEW_DEBUG && process.stderr.write(d));
function shutdown() {
  try { if (IS_WIN) execSync(`taskkill /PID ${hf.pid} /T /F`, { stdio: 'ignore' }); else hf.kill(); } catch {}
  process.exit(0);
}
process.on('SIGINT', shutdown); process.on('SIGTERM', shutdown);

function proxy(req, res) {
  const headers = { ...req.headers, host: `localhost:${HF_PORT}` };
  for (const h of ['origin', 'referer']) if (headers[h]) headers[h] = headers[h].replace(`:${PORT}`, `:${HF_PORT}`);
  const p = http.request({ host: '127.0.0.1', port: HF_PORT, path: req.url, method: req.method, headers }, (r) => {
    res.writeHead(r.statusCode, r.headers); r.pipe(res);
  });
  p.on('error', () => { res.writeHead(502); res.end('preview server not ready'); });
  req.pipe(p);
}

// ---------- http ----------
const body = (req) => new Promise((ok) => { let s = ''; req.on('data', (d) => (s += d)); req.on('end', () => { try { ok(JSON.parse(s || '{}')); } catch { ok({}); } }); });
const send = (res, code, obj, type = 'application/json') => { res.writeHead(code, { 'content-type': type, 'cache-control': 'no-store' }); res.end(type === 'application/json' ? JSON.stringify(obj) : obj); };

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  const p = url.pathname;
  try {
    if (p === '/' || p === '/index.html') return send(res, 200, fs.readFileSync(path.join(HERE, 'ui.html'), 'utf8'), 'text/html; charset=utf-8');
    if (p === '/api/scenes') return send(res, 200, scenes());
    if (p === '/api/review' && req.method === 'GET') return send(res, 200, readReview());
    if (p === '/api/comment' && req.method === 'POST') {
      const b = await body(req); const r = readReview();
      if (b.key === '__general') r.general = String(b.text || '');
      else if (!b.text?.trim()) delete r.comments[b.key];
      else r.comments[b.key] = { ...(r.comments[b.key] || {}), text: String(b.text), label: b.label, start: b.start, end: b.end, round: r.round, state: 'open', updated: new Date().toISOString() };
      if (r.status === 'approved') r.status = 'editing';
      writeReview(r); return send(res, 200, { ok: true });
    }
    if (p === '/api/text' && req.method === 'POST') { applyTextEdit(await body(req)); return send(res, 200, { ok: true }); }
    if (p === '/api/music' && req.method === 'POST') {
      const b = await body(req); const c = config();
      const f = path.join(PROJECT, 'index.html');
      const html = fs.readFileSync(f, 'utf8');
      const tag = html.match(/<audio[^>]*id="bgm"[^>]*>/);
      if (!tag) return send(res, 400, { error: 'no <audio id="bgm"> in index.html' });
      let t = tag[0];
      if (b.src !== undefined) {
        if (!(c.music || []).some((m) => m.src === b.src)) return send(res, 400, { error: 'unknown track' });
        t = t.replace(/src="[^"]*"/, `src="${b.src}"`); c.musicPick = b.src;
      }
      if (b.volume !== undefined) {
        const v = Math.min(3.98, Math.max(0, Number(b.volume) || 0)).toFixed(3);
        t = /data-volume="/.test(t) ? t.replace(/data-volume="[^"]*"/, `data-volume="${v}"`) : t.replace('<audio', `<audio data-volume="${v}"`);
        c.musicVolume = +v;
      }
      fs.writeFileSync(f, html.replace(tag[0], t));
      fs.writeFileSync(CONFIG_FILE, JSON.stringify(c, null, 2));
      const r = readReview(); if (r.status === 'approved') { r.status = 'editing'; writeReview(r); }
      return send(res, 200, { ok: true });
    }
    if (p === '/api/status' && req.method === 'POST') {
      const b = await body(req); const r = readReview();
      if (!['submitted', 'approved', 'editing'].includes(b.status)) return send(res, 400, { error: 'bad status' });
      r.status = b.status; r.history.push({ status: b.status, round: r.round, at: new Date().toISOString() });
      writeReview(r); return send(res, 200, { ok: true });
    }
    if (p === '/api/events') {
      res.writeHead(200, { 'content-type': 'text/event-stream', 'cache-control': 'no-store', connection: 'keep-alive' });
      res.write('data: hello\n\n'); clients.add(res); req.on('close', () => clients.delete(res)); return;
    }
    if (p.startsWith('/thumbs/')) {
      const f = path.join(THUMB_DIR, path.basename(p));
      if (!fs.existsSync(f)) return send(res, 404, 'no', 'text/plain');
      res.writeHead(200, { 'content-type': 'image/jpeg', 'cache-control': 'max-age=31536000' }); return fs.createReadStream(f).pipe(res);
    }
    return proxy(req, res);
  } catch (e) { return send(res, 500, { error: e.message }); }
}).listen(PORT, '127.0.0.1', async () => {
  // wait for the player server
  for (let i = 0; i < 240; i++) {
    const ok = await new Promise((r) => http.get({ host: '127.0.0.1', port: HF_PORT, path: '/player.js', headers: { host: `localhost:${HF_PORT}` } }, (x) => { x.resume(); r(x.statusCode === 200); }).on('error', () => r(false)));
    if (ok) break;
    await new Promise((r) => setTimeout(r, 500));
  }
  const u = `http://localhost:${PORT}/`;
  console.log(`REVIEW_READY ${u}`);
  if (!flag('--no-open')) { try { execSync(IS_WIN ? `start "" "${u}"` : process.platform === 'darwin' ? `open "${u}"` : `xdg-open "${u}"`, { stdio: 'ignore' }); } catch {} }
  makeThumbs();
});
