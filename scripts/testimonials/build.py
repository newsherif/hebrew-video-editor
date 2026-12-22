# Build the HyperFrames project for one testimonial mix ad: aroll + per-source reframe (burned captions land under our band)
# + a fixed caption band + one-word captions (one sub-composition per sentence).
# Usage: python build.py 01   Inputs: project/NN/assets/aroll.mp4, work/NN/edl.json + words.json (cut.py), work/fix_words.json
import sys, json, os, re, shutil, subprocess, html
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
NN = sys.argv[1].zfill(2)
W, P = f"{ROOT}work/{NN}/", f"{ROOT}project/{NN}/"
FPS = 30
BAND_Y = 1370                 # screen y where every source's burned caption centre is placed, and our band's centre
BAND_H = 176
CAP_SIZE = 100
SOURCES = json.load(open(ROOT + "work/sources.json", encoding="utf8"))   # {key: {"box": [y0, y1] burned caption band, "top": bool, "thr": dB under speech that counts as quiet}}
SRC_BOX = {k: v["box"] for k, v in SOURCES.items()}; TOP = {k for k, v in SOURCES.items() if v.get("top")}   # captions at the top: the band moves up to them
PAD = 34
LEVELS = [0.0, 0.03, 0.01, 0.04]
yc = lambda k: sum(SRC_BOX[k]) / 2
dy = lambda k: 0 if k in TOP else BAND_Y - yc(k)

def smin(k):   # smallest scale (origin BAND_Y) that keeps the shifted frame covering the screen
    d = dy(k)
    top = BAND_Y / (BAND_Y - d) if d > 0 else 1.0
    bot = (1920 - BAND_Y) / (1920 + d - BAND_Y) if d < 0 else 1.0
    return max(1.0, top, bot) + 0.006

def band(k, s):   # our band centre + height on screen for source k at scale s
    return BAND_Y + s * (yc(k) + dy(k) - BAND_Y), max(BAND_H, (SRC_BOX[k][1] - SRC_BOX[k][0]) * s + 2 * PAD)

ads = json.load(open(ROOT + "work/ads.json", encoding="utf8"))
edl = json.load(open(W + "edl.json"))
fixw = json.load(open(ROOT + "work/fix_words.json", encoding="utf8")) if os.path.exists(ROOT + "work/fix_words.json") else {}
dur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0",
                            P + "assets/aroll.mp4"], capture_output=True, text=True).stdout)
os.makedirs(P + "compositions", exist_ok=True); os.makedirs(P + "assets/fonts", exist_ok=True)
if not os.path.exists(P + "assets/fonts/Rubik.ttf"): shutil.copy(ROOT + "tools/fonts/Rubik.ttf", P + "assets/fonts/Rubik.ttf")

# ---- words per segment, with per-source spelling fixes keyed by source word index ----
srcw = {}
clean = lambda s: re.sub(r"[.,?!:;\"״'`…]", "", s).strip()
sents = []
edl_idx = []
for x in edl:
    k = x["src"]
    if k not in srcw: srcw[k] = json.load(open(f"{ROOT}tr/{k}.json", encoding="utf8"))
    words = []
    for i in range(x["i0"], x["i1"] + 1):
        w = srcw[k][i]
        txt = fixw.get(k, {}).get(str(i), clean(w["text"]))
        punct = bool(re.search(r"[.,?!:;…]$", w["text"]))
        t = x["t"] + max(0.0, w["start"] - x["s"]); e = x["t"] + min(x["e"], w["end"]) - x["s"]
        if not txt:
            if words: words[-1]["punct"] = words[-1]["punct"] or punct
            continue
        if "@" in txt:   # one Whisper word that is really several: "word@source time|word@source time"
            parts = [q.split("@") for q in txt.split("|")]
            ts = [x["t"] + float(q[1]) - x["s"] for q in parts]
            for n_, q in enumerate(parts):
                words.append({"w": q[0], "t": ts[n_], "e": ts[n_ + 1] if n_ + 1 < len(parts) else x["t"] + x.get("b", x["e"]) - x["s"], "punct": False})
            continue
        words.append({"w": txt, "t": t, "e": e, "punct": punct})
    cur = []   # sentences: split at punctuation (>=3 words) or 9 words
    for j, w in enumerate(words):
        cur.append(w)
        if j + 1 < len(words) and ((w["punct"] and len(cur) >= 3) or len(cur) >= 9): sents.append((k, cur)); cur = []
    if cur: sents.append((k, cur))
    for q in range(len(sents)):
        if len(sents[q]) == 2: sents[q] = (sents[q][0], sents[q][1], len(edl_idx))
    edl_idx.append(1)

snap = lambda t: round(round(t * FPS) / FPS, 4)
def seg_scale(j, t):
    x = edl[j]; t1 = edl[j + 1]["t"] if j + 1 < len(edl) else dur
    z = smin(x["src"]) + LEVELS[j % len(LEVELS)]
    return z + 0.03 * max(0, min(1, (t - x["t"]) / max(0.01, t1 - x["t"])))
units = []
for k, ws, _ in sents:   # one caption unit per word; a word shorter than 0.1s rides with the next one
    u = []
    for i, w in enumerate(ws):
        nxt = ws[i + 1]["t"] if i + 1 < len(ws) else None
        if u and u[-1].get("join"):
            u[-1]["w"] += " " + w["w"]; u[-1]["e"] = w["e"]; u[-1]["join"] = nxt is not None and nxt - w["t"] < 0.1; continue
        u.append({"w": w["w"], "t": w["t"], "e": w["e"], "join": nxt is not None and nxt - w["t"] < 0.1})
    units.append((k, _, u))

CSS_FONT = "@font-face{font-family:'Rubik';src:url('assets/fonts/Rubik.ttf');font-weight:300 900}"
clips, labels = [], []
for n, (k, j, u) in enumerate(units):
    cid = f"s{n + 1:02d}"
    start = snap(u[0]["t"]) if n else 0.0
    end = snap(units[n + 1][2][0]["t"]) if n + 1 < len(units) else snap(dur)
    d = round(end - start, 4)
    cap_y = band(k, seg_scale(j, (start + end) / 2))[0]
    spans, tl = [], []
    for i, w in enumerate(u):
        a = max(0.0, snap(w["t"]) - start)
        b = (snap(u[i + 1]["t"]) - start) if i + 1 < len(u) else min(d, snap(w["e"] + 0.35) - start)
        spans.append(f'<div class="cw c{i}">{html.escape(w["w"])}</div>')
        tl.append(f'tl.set("#root .c{i}",{{opacity:1}},{a:.4f});')
        tl.append(f'tl.fromTo("#root .c{i}",{{scale:.92}},{{scale:1,duration:.1,ease:"power2.out"}},{a:.4f});')
        tl.append(f'tl.set("#root .c{i}",{{opacity:0}},{max(a + 0.05, b):.4f});')
    text = " ".join(w["w"] for w in u)
    open(f"{P}compositions/{cid}.html", "w", encoding="utf8").write(f"""<template>
<style>{CSS_FONT}
#root{{position:absolute;inset:0;font-family:'Rubik',sans-serif;direction:rtl}}
#root .cw{{position:absolute;left:40px;right:40px;top:{cap_y - CAP_SIZE / 2 - 4:.0f}px;text-align:center;font-size:{CAP_SIZE}px;font-weight:800;line-height:1;
color:#fff;opacity:0;white-space:nowrap}}
</style>
<div id="root" data-composition-id="{cid}" data-width="1080" data-height="1920">
{chr(10).join(spans)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tl)}
tl.set({{}},{{}},{d:.4f});
window.__timelines["{cid}"] = tl;
</script>
</template>
""")
    clips.append(f'<div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{start:.4f}" '
                 f'data-duration="{d:.4f}" data-track-index="2" data-track-kind="graphics" data-label="{html.escape(text[:60])}" '
                 f'data-width="1080" data-height="1920" style="z-index:5"></div>')
    labels.append((start, text))

# ---- reframe per segment: #shift moves the source caption to BAND_Y, #cam scales around BAND_Y (punch at every cut + slow push) ----
cam = []
for j, x in enumerate(edl):
    t0 = x["t"]; t1 = edl[j + 1]["t"] if j + 1 < len(edl) else dur
    z = smin(x["src"]) + LEVELS[j % len(LEVELS)]
    k = x["src"]; (c0, h0), (c1, h1) = band(k, z), band(k, z + 0.03)
    cam.append(f'tl.set("#shift",{{y:{dy(k):.1f}}},{t0:.4f});')
    cam.append(f'tl.set("#cam",{{scale:{z:.4f}}},{t0:.4f});')
    cam.append(f'tl.set("#band",{{top:{c0 - h0 / 2:.1f},height:{h0:.1f}}},{t0:.4f});')
    if t1 - t0 > 0.5:
        cam.append(f'tl.to("#cam",{{scale:{z + 0.03:.4f},duration:{t1 - t0:.4f},ease:"none"}},{t0:.4f});')
        cam.append(f'tl.to("#band",{{top:{c1 - h1 / 2:.1f},height:{h1:.1f},duration:{t1 - t0:.4f},ease:"none"}},{t0:.4f});')

# background music (tools/music.py beds in assets/music); keeps the reviewer's track + volume (default -2 dB)
os.makedirs(P + "review", exist_ok=True)
cfg_f = P + "review/config.json"
cfg = json.load(open(cfg_f, encoding="utf8")) if os.path.exists(cfg_f) else {}
beds = sorted(f for f in os.listdir(P + "assets/music") if f.endswith(".wav")) if os.path.isdir(P + "assets/music") else []
music = [{"name": f"מוזיקה {i + 1}", "src": "assets/music/" + f} for i, f in enumerate(beds)]
pick = cfg.get("musicPick") if cfg.get("musicPick") in [m["src"] for m in music] else (music[0]["src"] if music else None)
bgm = (f'<audio id="bgm" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="1" data-volume="{cfg.get("musicVolume", 0.794)}" src="{pick}"></audio>'
       if pick else "")
open(P + "index.html", "w", encoding="utf8").write(f"""<!doctype html>
<html>
<head><meta charset="utf-8"><script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script><style>
{CSS_FONT}
html,body{{margin:0;background:#000}}
#main-root{{position:absolute;inset:0;overflow:hidden;background:#000}}
#cam{{position:absolute;inset:0;z-index:1;transform-origin:540px {BAND_Y}px}}
#shift{{position:absolute;inset:0}}
#aroll{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}}
#band{{position:absolute;left:0;right:0;top:{BAND_Y - BAND_H // 2}px;height:{BAND_H}px;z-index:4;
background:rgba(14,12,10,.9);backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px);
box-shadow:0 0 40px 10px rgba(14,12,10,.35)}}
</style></head>
<body>
<div id="main-root" data-composition-id="main" data-start="0" data-duration="{dur:.4f}" data-width="1080" data-height="1920" data-fps="{FPS}">
<div id="cam"><div id="shift"><video id="aroll" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="0" src="assets/aroll.mp4" data-has-audio="true" playsinline></video></div></div>
{bgm}
<div id="band"></div>
{chr(10).join(clips)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(cam)}
tl.set({{}},{{}},{dur:.4f});
window.__timelines["main"] = tl;
</script>
</body>
</html>
""")
cfg.update({"title": f"המלצות {int(NN)} - {ads[NN]['name']}", "words": "review/words.json", "music": music})
if pick: cfg.update({"musicPick": pick, "musicVolume": cfg.get("musicVolume", 0.794)})
json.dump(cfg, open(cfg_f, "w", encoding="utf8"), ensure_ascii=False)
json.dump([{"w": w["w"], "t": w["t"], "e": w["e"]} for _, ws, _j in sents for w in ws], open(P + "review/words.json", "w", encoding="utf8"), ensure_ascii=False)
print(NN, len(units), "sentences,", round(dur, 2), "s")
for n, (st, tx) in enumerate(labels): print(f"{n + 1:2d} {st:6.2f} {tx}")
