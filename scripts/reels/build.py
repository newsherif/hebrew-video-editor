# Build the HyperFrames project for one vertical reel: aroll + one-word captions (one clip per sentence) + subtle punch-ins.
# Usage: python build.py 01
# Inputs: project/<NN>/assets/aroll.mp4, work/<NN>/words_aroll.json + tr_out.txt (tr.py on the cut audio),
#         optional work/<NN>/fix.json {"wrong": "right"} on top of the shared tools/fix.json
import sys, json, os, re, shutil, subprocess, html
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
NN = sys.argv[1].zfill(2) if sys.argv[1].isdigit() else sys.argv[1]   # "01a" = variant of RAW/1.mp4
W, P = f"{ROOT}work/{NN}/", f"{ROOT}project/{NN}/"
FPS = 30
style = json.load(open(ROOT + "tools/style.json", encoding="utf8"))   # {"title", "zoom": "rhythmic" | "calm"}
CAP_Y = 1190          # caption centre line (px from top, 1920 tall)
CAP_SIZE = 118

fix = json.load(open(ROOT + "tools/fix.json", encoding="utf8"))
if os.path.exists(W + "style.json"): style.update(json.load(open(W + "style.json", encoding="utf8")))
if os.path.exists(W + "fix.json"): fix.update(json.load(open(W + "fix.json", encoding="utf8")))
dur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0",
                            P + "assets/aroll.mp4"], capture_output=True, text=True).stdout)
os.makedirs(P + "compositions", exist_ok=True); os.makedirs(P + "assets/fonts", exist_ok=True)
for f in ("Rubik.ttf",):
    if not os.path.exists(P + "assets/fonts/" + f):
        shutil.copy(ROOT + "tools/fonts/" + f, P + "assets/fonts/" + f)

# ---- words: merge split tokens, fix spellings, strip punctuation ----
raw = json.load(open(W + "words_aroll.json", encoding="utf8"))
words = []
for w in raw:
    t = w["text"].strip()
    if words and t.startswith("-"):                      # "All" "-in" -> "All in"
        words[-1]["w"] += " " + t.lstrip("-"); words[-1]["e"] = w["end"]; continue
    words.append({"w": t, "t": w["start"], "e": w["end"]})
clean = lambda s: re.sub(r"[.,?!:;\"״׳'`…]", "", s).strip()
for w in words:
    c = clean(w["w"])
    w["punct"] = bool(re.search(r"[.,?!:;…]$", w["w"]))
    w["w"] = fix.get(c, fix.get(c.lower(), c))
words = [w for w in words if w["w"]]
snap = lambda t: round(round(t * FPS) / FPS, 4)

# ---- sentences (storyboard cards): whisper segment ends, punctuation, pauses, max ~11 words ----
seg_ends = [float(m.group(1)) for m in re.finditer(r"^[\d.]+-([\d.]+)", open(W + "tr_out.txt", encoding="utf8").read(), re.M)]
sents, cur = [], []
for i, w in enumerate(words):
    cur.append(w)
    nxt = words[i + 1] if i + 1 < len(words) else None
    if nxt is None: break
    gap = nxt["t"] - w["e"]
    seg_end = any(abs(w["e"] - e) < 0.15 for e in seg_ends)
    if seg_end or (w["punct"] and len(cur) >= 3) or (gap >= 0.3 and len(cur) >= 3) or len(cur) >= 11:
        sents.append(cur); cur = []
if cur: sents.append(cur)
# preferred: work/NN/sents.txt, one sentence per line written by meaning (Whisper often gives no pauses or punctuation)
if os.path.exists(W + "sents.txt"):
    lines = [l.split() for l in open(W + "sents.txt", encoding="utf8").read().splitlines() if l.strip()]
    if sum(map(len, lines)) != sum(len(w["w"].split()) for w in words):
        sys.exit(f"sents.txt has {sum(map(len, lines))} words, transcript has {len(words)}: " + " ".join(w["w"] for w in words))
    sents, i = [], 0
    for l in lines:
        n, j = 0, i
        while j < len(words) and n < len(l): n += len(words[j]["w"].split()); j += 1
        if n != len(l): sys.exit(f"sents.txt line does not fit word boundaries: {' '.join(l)}")
        k = 0
        for w in words[i:j]:   # sents.txt spelling wins (per-occurrence fixes)
            c = len(w["w"].split()); w["w"] = " ".join(l[k:k + c]); k += c
        sents.append(words[i:j]); i = j

# one caption unit per word; a word shorter than 0.1s rides with the next one
units = []
for ws in sents:
    u = []
    for i, w in enumerate(ws):
        nxt = ws[i + 1]["t"] if i + 1 < len(ws) else None
        if u and u[-1].get("join"):
            u[-1]["w"] += " " + w["w"]; u[-1]["e"] = w["e"]; u[-1]["join"] = nxt is not None and nxt - w["t"] < 0.1; continue
        u.append({"w": w["w"], "t": w["t"], "e": w["e"], "join": nxt is not None and nxt - w["t"] < 0.1})
    units.append(u)

is_latin = lambda s: bool(re.search(r"[A-Za-z]", s)) and not re.search(r"[֐-׿]", s)
CSS_FONT = "@font-face{font-family:'Rubik';src:url('assets/fonts/Rubik.ttf');font-weight:300 900}"
# optional work/NN/split.json {"end": s, "src": "compositions/x.html", "videoTop": px, "capY": px}:
# animation in the top half, video in the bottom half until "end", then the video opens to full screen
split = json.load(open(W + "split.json")) if os.path.exists(W + "split.json") else None
clips, labels = [], []
for k, u in enumerate(units):
    cid = f"s{k + 1:02d}"
    start = snap(u[0]["t"])
    end = snap(units[k + 1][0]["t"]) if k + 1 < len(units) else snap(dur)
    d = round(end - start, 4)
    spans, tl = [], []
    for i, w in enumerate(u):
        a = snap(w["t"]) - start
        nxt = (snap(u[i + 1]["t"]) - start) if i + 1 < len(u) else d
        b = min(nxt, snap(w["e"] + 0.35) - start) if i + 1 == len(u) else nxt
        attr = ' dir="ltr"' if is_latin(w["w"]) else ""
        spans.append(f'<div class="cw c{i}"{attr}>{html.escape(w["w"])}</div>')
        tl.append(f'tl.set("#root .c{i}",{{opacity:1}},{a:.4f});')
        tl.append(f'tl.fromTo("#root .c{i}",{{scale:.94}},{{scale:1,duration:.1,ease:"power2.out"}},{a:.4f});')
        tl.append(f'tl.set("#root .c{i}",{{opacity:0}},{max(a + 0.05, b):.4f});')
    text = " ".join(w["w"] for w in u)
    open(f"{P}compositions/{cid}.html", "w", encoding="utf8").write(f"""<template>
<style>{CSS_FONT}
#root{{position:absolute;inset:0;font-family:'Rubik',sans-serif;direction:rtl}}
#root .cw{{position:absolute;left:60px;right:60px;top:{(split["capY"] if split and start < split["end"] else CAP_Y) - CAP_SIZE // 2}px;text-align:center;font-size:{CAP_SIZE}px;font-weight:800;line-height:1;
color:#fff;-webkit-text-stroke:7px #000;paint-order:stroke fill;opacity:0;white-space:nowrap}}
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

# ---- camera: "rhythmic" = a zoom change at every sentence; "calm" = only at the sentences in zoom.json, or every >= 8s ----
# optional work/NN/zoom.json {"<sentence no>": scale}: rhythmic = overrides that level; calm = the full list of zoom changes
over = json.load(open(W + "zoom.json")) if os.path.exists(W + "zoom.json") else {}
calm = style["zoom"] == "calm"
LEVELS = [1.0, 1.07, 1.02, 1.1] if calm else [1.0, 1.08, 1.02, 1.12, 1.0, 1.06, 1.1, 1.03]
MOVE, PUSH, MIN_GAP = (0.4, 0.015, 8.0) if calm else (0.3, 0.025, 0.0)
pts = [(0.0, "1")]
for k, (st, _) in enumerate(labels):
    if not k: continue
    if not calm or (str(k + 1) in over if over else st - pts[-1][0] >= MIN_GAP and dur - st > 3): pts.append((st, str(k + 1)))
cam = []
for k, (st, no) in enumerate(pts):
    z = float(over.get(no, LEVELS[k % len(LEVELS)]))
    nxt = pts[k + 1][0] if k + 1 < len(pts) else dur
    t0 = max(0, st - 0.05)
    cam.append(f'tl.to("#cam",{{scale:{z},duration:{MOVE},ease:"power2.inOut"}},{t0:.3f});' if k else f'tl.set("#cam",{{scale:{z}}},0);')
    drift = nxt - t0 - MOVE - 0.05
    if drift > 1: cam.append(f'tl.to("#cam",{{scale:{z + PUSH:.3f},duration:{drift:.3f},ease:"sine.inOut"}},{t0 + MOVE + 0.02:.3f});')
split_css = split_div = ""
if split:
    se = split["end"]
    split_css = f"#cam{{top:960px;height:960px;bottom:auto}} #aroll{{top:{split['videoTop']}px}}"
    split_div = (f'<video id="anim" class="clip" data-start="0" data-duration="{se + 0.7:.4f}" data-track-index="3" src="{split["src"]}" muted playsinline '
                 f'style="position:absolute;left:0;top:0;width:1080px;height:960px;z-index:0"></video>' if split["src"].endswith(".mp4") else
                 f'<div id="anim" data-composition-id="anim" data-composition-src="{split["src"]}" data-start="0" data-duration="{se + 0.7:.4f}" '
                 f'data-track-index="3" data-track-kind="graphics" data-label="אנימציה" data-width="1080" data-height="1920" style="z-index:0"></div>')
    cam.append(f'tl.to("#cam",{{top:0,height:1920,duration:.6,ease:"power2.inOut"}},{se:.3f});')
    cam.append(f'tl.to("#aroll",{{top:0,duration:.6,ease:"power2.inOut"}},{se:.3f});')
# ---- music bed (even level, from music.py); the reviewer's pick lives in review/config.json ----
cfg_f = P + "review/config.json"
cfg = json.load(open(cfg_f, encoding="utf8")) if os.path.exists(cfg_f) else {}
beds = sorted(f for f in os.listdir(P + "assets/music") if f.endswith(".wav")) if os.path.isdir(P + "assets/music") else []
cfg["music"] = [{"name": f"מוזיקה {chr(0x05D0 + i)}", "src": f"assets/music/{f}"} for i, f in enumerate(beds)]
pick = cfg.get("musicPick") if cfg.get("musicPick") in [m["src"] for m in cfg["music"]] else (cfg["music"][0]["src"] if beds else None)
music = (f'<audio id="bgm" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="1" data-volume="{cfg.get('musicVolume', 0.794)}" src="{pick}"></audio>'
         if pick else "")
open(P + "index.html", "w", encoding="utf8").write(f"""<!doctype html>
<html>
<head><meta charset="utf-8"><script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script><style>
{CSS_FONT}
html,body{{margin:0;background:#000}}
#main-root{{position:absolute;inset:0;overflow:hidden;background:#000}}
#cam{{position:absolute;inset:0;z-index:1;transform-origin:50% 32%;overflow:hidden}}
#aroll{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}}
{split_css}
</style></head>
<body>
<div id="main-root" data-composition-id="main" data-start="0" data-duration="{dur:.4f}" data-width="1080" data-height="1920" data-fps="{FPS}">
<div id="cam"><video id="aroll" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="0" src="assets/aroll.mp4" data-has-audio="true" playsinline></video></div>
{music}
{split_div}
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
os.makedirs(P + "review", exist_ok=True)
cfg.update({"title": cfg.get("title") or f"{style['title']} {NN.lstrip('0')}", "words": "review/words.json"})
json.dump(cfg, open(cfg_f, "w", encoding="utf8"), ensure_ascii=False)
json.dump([{"w": w["w"], "t": w["t"], "e": w["e"]} for w in words], open(P + "review/words.json", "w", encoding="utf8"), ensure_ascii=False)
print(len(units), "sentences,", sum(len(u) for u in units), "caption units,", round(dur, 2), "s")
for k, (st, tx) in enumerate(labels): print(f"{k + 1:2d} {st:6.2f} {tx}")
