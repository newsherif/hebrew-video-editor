// One page for all ad review rooms: side menu (name, length, status) + the selected room in an iframe.
// Usage: node tools/hub.mjs [--port 4799]   (rooms: project/NN on port 4800 + 10*(NN-1))
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { exec } from 'node:child_process';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const PORT = process.argv.includes('--port') ? +process.argv[process.argv.indexOf('--port') + 1] : 4799;
const ads = JSON.parse(fs.readFileSync(path.join(ROOT, 'work/ads.json'), 'utf8'));

function list() {
  return Object.entries(ads).sort(([x], [y]) => x.localeCompare(y)).map(([nn, a]) => { const i = parseInt(nn, 10) - 1;
    let st = 'editing', notes = 0, dur = 0;
    try {
      const r = JSON.parse(fs.readFileSync(path.join(ROOT, 'project', nn, 'review/review.json'), 'utf8'));
      st = r.status; notes = Object.values(r.comments || {}).filter(c => c.text && c.state !== 'done').length + (r.general ? 1 : 0);
    } catch {}
    try {
      const e = JSON.parse(fs.readFileSync(path.join(ROOT, 'work', nn, 'edl.json'), 'utf8')).at(-1);
      dur = e.t + e.e - e.s;
    } catch {}
    return { nn, name: a.name, port: 4800 + i * 10, status: st, notes, dur: Math.round(dur) };
  });
}

const page = `<!doctype html><html dir="rtl"><head><meta charset="utf-8"><title>מודעות המלצות</title><style>
*{box-sizing:border-box}body{margin:0;display:flex;height:100vh;font-family:system-ui,Arial,sans-serif;background:#111;color:#eee}
nav{width:260px;flex:none;overflow:auto;background:#1a1816;border-left:1px solid #333}
h1{font-size:16px;margin:16px;color:#ffc23d}
a{display:flex;gap:8px;align-items:center;padding:10px 14px;color:#ddd;text-decoration:none;border-bottom:1px solid #262320;cursor:pointer}
a:hover{background:#26221d}a.on{background:#3a2f17;color:#fff}
.n{font-weight:700;color:#ffc23d;width:22px}.t{flex:1;font-size:14px}.d{font-size:12px;color:#999}
.s{font-size:11px;padding:2px 6px;border-radius:8px;background:#333;white-space:nowrap}
.s.submitted{background:#7a4b00}.s.approved{background:#1f6b2e}
iframe{flex:1;border:0;height:100vh;background:#000}
</style></head><body><nav><h1>מודעות המלצות</h1><div id="m"></div></nav><iframe id="f"></iframe><script>
const lab={editing:'בבדיקה',submitted:'הערות נשלחו',approved:'מאושר'};
let cur=location.hash.slice(1)||'';
async function load(){const l=await (await fetch('/api/list')).json();
 document.getElementById('m').innerHTML=l.map(a=>'<a data-nn="'+a.nn+'" data-port="'+a.port+'" class="'+(a.nn===cur?'on':'')+'"><span class="n">'+(+a.nn)+'</span><span class="t">'+a.name+'<br><span class="d">'+a.dur+' שנ\\''+(a.notes?' · '+a.notes+' הערות':'')+'</span></span><span class="s '+a.status+'">'+lab[a.status]+'</span></a>').join('');
 document.querySelectorAll('nav a').forEach(x=>x.onclick=()=>pick(x.dataset.nn,x.dataset.port));
 const f=document.getElementById('f'); if(!f.src){const a=l.find(a=>a.nn===cur)||l[0]; f.src='http://localhost:'+a.port+'/';}}
function pick(nn,port){cur=nn;location.hash=nn;document.getElementById('f').src='http://localhost:'+port+'/';
 document.querySelectorAll('nav a').forEach(x=>x.classList.toggle('on',x.dataset.nn===nn));}
load();setInterval(load,5000);
</script></body></html>`;

http.createServer((req, res) => {
  if (req.url.startsWith('/api/list')) { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify(list())); }
  res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); res.end(page);
}).listen(PORT, () => {
  console.log(`HUB_READY http://localhost:${PORT}/`);
  if (!process.argv.includes('--no-open')) exec(`${process.platform === 'win32' ? 'start' : process.platform === 'darwin' ? 'open' : 'xdg-open'} http://localhost:${PORT}/`);
});
