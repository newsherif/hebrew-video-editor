# Generates index.html + compositions/*.html of a long-form film. Scenes live in tools/scenes.py; colours in the palette line below.
import os, json, html, sys, re, subprocess
sys.stdout.reconfigure(encoding="utf-8")
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
os.makedirs(P + "compositions", exist_ok=True)
for f in os.listdir(P + "compositions"): os.remove(P + "compositions/" + f)

DUR = float(os.environ.get("DUR") or subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", P + "assets/aroll.mp4"], capture_output=True, text=True).stdout)
GOLD, RED, INK = "#FFC83D", "#FF4B3E", "#0E1013"
FONTS = """@font-face{font-family:'Rubik';src:url('assets/fonts/Rubik.ttf');font-weight:300 900}
@font-face{font-family:'Frank Ruhl Libre';src:url('assets/fonts/FrankRuhlLibre.ttf');font-weight:300 900}"""
BASE = FONTS + """
#root{position:absolute;inset:0;direction:rtl;font-family:'Rubik',sans-serif;color:#FFFFFF;overflow:hidden}
.w{display:inline-block;white-space:nowrap}
.card{position:absolute;background:rgba(14,16,19,.84);border-radius:26px;padding:28px 40px;box-shadow:0 20px 60px rgba(0,0,0,.45);border:1px solid rgba(255,255,255,.08)}
.bar{position:absolute;right:0;top:18px;bottom:18px;width:8px;border-radius:4px;background:%s}
.gold{color:%s}.red{color:%s}
.s0{font-size:34px}.s1{font-size:46px}.s2{font-size:60px}.s3{font-size:78px}.s4{font-size:104px}.s5{font-size:150px}
.b{font-weight:800}.m{font-weight:500}
.serif{font-family:'Frank Ruhl Libre',serif}
.bg{position:absolute;inset:0;background:radial-gradient(ellipse at 50%% 40%%,#23262D 0%%,#0B0C0F 70%%)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:80px 80px}
.frame{position:absolute;border:3px solid %s;border-radius:34px;box-shadow:0 0 40px rgba(255,200,61,.25)}
""" % (GOLD, GOLD, RED, GOLD)

hosts, cam, sfx = [], [], []


def words(t):
    return " ".join(f'<span class="w">{html.escape(x)}</span>' for x in t.split())


WO = json.load(open(P[:-1] + "-work/words_out.json", encoding="utf8"))
STOP = {"של", "את", "על", "זה", "מה", "אני", "הוא", "היא", "לא", "כל", "עם", "גם", "רק", "אם", "או", "אז", "שלי", "שלו", "שלכם", "לכם", "אתם", "אנחנו"}


def _n(w):
    return re.sub(r"[^\w]", "", w)


def _m(a, b):
    if a == b: return True
    if len(a) >= 3 and len(b) >= 3:
        if a.endswith(b) and len(a) - len(b) <= 2: return True
        if b.endswith(a) and len(b) - len(a) <= 2: return True
    return False


def align(text, t, back=1.5, fwd=6.0):
    """time (s) the phrase starts being spoken near t, or None"""
    toks = [x for x in (_n(w) for w in text.split()) if len(x) >= 2 and x not in STOP][:4]
    if not toks: return None
    cand = [w for w in WO if t - back <= w["t"] <= t + fwd]
    best = None
    for i, w in enumerate(cand):
        if not any(_m(_n(w["w"]), k) for k in toks): continue
        win = [_n(x["w"]) for x in cand[i:i + len(toks) + 3]]
        sc = sum(1 for k in toks if any(_m(x, k) for x in win))
        key = (sc, -abs(w["t"] - (t + .8)))
        if best is None or key > best[0]: best = (key, w["t"])
    if best is None or best[0][0] < min(2, len(toks)): return None
    return best[1] - .12


PEND = {}


def _resolve(js, body, t0, t1):
    for k in re.findall(r"__A\d+__", js):
        sel, t, si = PEND[k]
        tt = t
        m = re.fullmatch(r"#root \.([\w-]+)", sel)
        if m:
            mm = re.search(r'<(?:div|span)[^>]*class="[^"]*(?<![\w-])' + re.escape(m.group(1)) + r'(?![\w-])[^"]*"[^>]*>(.*?)</div>', body, re.S)
            if mm:
                a = align(html.unescape(re.sub(r"<[^>]+>", " ", mm.group(1))), t)
                if a is not None and a >= t - .5: tt = a
        tt = min(max(tt, t0 + .02), t1 - .5)
        if os.environ.get("DBG"): print(f"E {sel[:28]:28s} {t:8.2f} -> {tt:8.2f} {tt - t:+.2f}")
        if si is not None: sfx[si] = (tt,) + tuple(sfx[si][1:])
        js = js.replace(k, f"{tt - t0:.3f}")
    return js


def scene(sid, t0, t1, body, js, css="", z=5):
    d = round(t1 - t0, 3)
    js = _resolve(js, body, t0, t1)
    open(f"{P}compositions/{sid}.html", "w", encoding="utf8", newline="\n").write(f"""<template>
<style>{BASE}{css}</style>
<div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
{body}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{js}
window.__timelines["{sid}"] = tl;
</script>
</template>
""")
    hosts.append(f'<div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{t0:.3f}" '
                 f'data-duration="{d}" data-track-index="{2 if z < 5 else 3 if z < 9 else 4}" data-track-kind="graphics" data-width="1920" data-height="1080" style="z-index:{z}"></div>')


ENT = {
    "flip": ('{opacity:0,rotationX:-95,transformPerspective:900,transformOrigin:"50% 100%"}', '{opacity:1,rotationX:0,duration:.7,ease:"back.out(1.6)"}'),
    "zoom": ('{opacity:0,scale:1.8,filter:"blur(14px)"}', '{opacity:1,scale:1,filter:"blur(0px)",duration:.55,ease:"expo.out"}'),
    "skew": ('{opacity:0,x:-260,skewX:-25}', '{opacity:1,x:0,skewX:0,duration:.6,ease:"expo.out"}'),
    "skewL": ('{opacity:0,x:260,skewX:25}', '{opacity:1,x:0,skewX:0,duration:.6,ease:"expo.out"}'),
    "drop": ('{opacity:0,y:-260,rotation:-9}', '{opacity:1,y:0,rotation:0,duration:.8,ease:"bounce.out"}'),
    "spin": ('{opacity:0,rotationY:120,scale:.6,transformPerspective:900}', '{opacity:1,rotationY:0,scale:1,duration:.75,ease:"power4.out"}'),
    "wipe": ('{clipPath:"inset(0% 0% 0% 100%)"}', '{clipPath:"inset(0% 0% 0% 0%)",duration:.6,ease:"power3.inOut"}'),
    "pop": ('{opacity:0,scale:.3}', '{opacity:1,scale:1,duration:.5,ease:"back.out(2.2)"}'),
    "up": ('{opacity:0,y:70}', '{opacity:1,y:0,duration:.55,ease:"power3.out"}'),
}


def ent(sel, kind, t):
    a, b = ENT[kind]
    return f'tl.fromTo("{sel}",{a},{b},{t:.3f});\n'


def out(sel, t, kind="fade"):
    if kind == "fade":
        return f'tl.to("{sel}",{{opacity:0,y:-30,duration:.3,ease:"power2.in"}},{t:.3f});\n'
    return f'tl.to("{sel}",{{opacity:0,scale:.85,filter:"blur(10px)",duration:.3,ease:"power2.in"}},{t:.3f});\n'


def rise(sel, t, stagger=.07):
    return f'tl.fromTo("{sel} .w",{{opacity:0,y:60,rotationX:-60}},{{opacity:1,y:0,rotationX:0,duration:.5,stagger:{stagger},ease:"back.out(1.8)"}},{t:.3f});\n'


POS = {
    "R": "right:80px;top:300px",
    "L": "left:80px;top:300px",
    "B": "left:50%;bottom:90px;transform:translateX(-50%);white-space:nowrap",
    "T": "left:50%;top:70px;transform:translateX(-50%);white-space:nowrap",
}


def kw(sid, t0, t1, lines, side="R", kind="flip", sfxn="whoosh-short", accent=True):
    """keyword card. lines = [(text, classes), ...]"""
    # B/T cards are centered with a CSS transform -> animate an inner wrapper
    inner = "".join(f'<div class="ln ln{i} {c}">{words(t)}</div>' for i, (t, c) in enumerate(lines))
    bar = '<div class="bar"></div>' if accent else ""
    body = f'<div class="pos" style="position:absolute;{POS[side]}"><div class="card k" style="position:relative">{bar}{inner}</div></div>'
    d = t1 - t0
    ts, prev = [], t0
    for i, (tx, _) in enumerate(lines):
        a = align(tx, prev, back=1.0 if i == 0 else .3, fwd=6)
        if a is None or a < prev - .3: a = prev + (0 if i == 0 else .6)
        a = min(max(a, t0 + .05), t1 - .9)
        ts.append(a); prev = a
    js = ent("#root .k", kind, ts[0] - t0)
    for i in range(1, len(lines)):
        js += rise(f"#root .ln{i}", ts[i] - t0)
    js += f'tl.fromTo("#root .k",{{y:0}},{{y:-10,duration:{max(.1, d - (ts[0] - t0) - 1.1):.2f},ease:"sine.inOut"}},{ts[0] - t0 + .7:.2f});\n'
    js += out("#root .k", d - .35)
    css = ".ln{line-height:1.15;white-space:nowrap}.ln+.ln{margin-top:10px}"
    scene(sid, t0, t1, body, js, css, z=6)
    if sfxn: sfx.append((ts[0], sfxn, .35))


def behind(sid, t0, t1, text, cut, cut_t0, size=330, color=GOLD, top=120):
    """huge text between the A-roll and a cutout of the speaker"""
    d = t1 - t0
    body = (f'<div class="bt" data-layout-allow-overlap style="position:absolute;left:0;right:0;top:{top}px;text-align:center;font-size:{size}px;font-weight:900;'
            f'color:{color};letter-spacing:-4px;line-height:1;text-shadow:0 10px 50px rgba(0,0,0,.5)">{"<br>".join(words(x) for x in text.split("|"))}</div>'
            f'<video id="{sid}-cut" class="clip" data-start="0" data-duration="{d:.3f}" data-media-start="{t0 - cut_t0:.3f}" '
            f'src="assets/{cut}" muted playsinline style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>')
    js = (f'tl.fromTo("#root .bt .w",{{opacity:0,scale:2.4,y:80}},{{opacity:1,scale:1,y:0,duration:.6,stagger:.12,ease:"expo.out"}},.02);\n'
          f'tl.fromTo("#root .bt",{{scale:1}},{{scale:1.08,duration:{d:.2f},ease:"none"}},0);\n'
          + out("#root .bt", d - .35, "blur"))
    scene(sid, t0, t1, body, js, z=7)
    sfx.append((t0, "impact-bass-1", .45))
    sfx.append((t0 - .3, "whoosh-cinematic", .3))


# camera -------------------------------------------------------------------
WIN = {"R": (458, 40), "L": (-458, 40)}


def punch(t, s=1.12, d=.45):
    cam.append(f'tl.to("#cam",{{scale:{s},y:{(s - 1) * 280:.0f},x:0,duration:{d},ease:"power2.inOut"}},{t:.3f});')


def push(t, d, s=1.14):
    cam.append(f'tl.to("#cam",{{scale:{s},y:{(s - 1) * 280:.0f},x:0,duration:{d},ease:"sine.inOut"}},{t:.3f});')


def window(t0, t1, side="R", back=1.0):
    x, y = WIN[side]
    cam.append(f'tl.to("#cam",{{scale:.46,x:{x},y:{y},clipPath:"inset(0% 0% 0% 0% round 70px)",duration:.65,ease:"power3.inOut"}},{t0:.3f});')
    if t1:
        cam.append(f'tl.to("#cam",{{scale:{back},x:0,y:{(back - 1) * 280:.0f},clipPath:"inset(0% 0% 0% 0% round 0px)",duration:.6,ease:"power3.inOut"}},{t1 - .6:.3f});')
    sfx.append((t0, "whoosh", .3))


def frame_html(side):
    # gold outline where the speaker window lands
    x, y = WIN[side]
    w, h = 1920 * .46, 1080 * .46
    cx, cy = 960 + x, 540 + y
    return f'<div class="frame fr" style="left:{cx - w / 2 - 12:.0f}px;top:{cy - h / 2 - 12:.0f}px;width:{w + 24:.0f}px;height:{h + 24:.0f}px"></div>'


def frame_js(t=.45):
    return f'tl.fromTo("#root .fr",{{opacity:0,scale:.9}},{{opacity:1,scale:1,duration:.5,ease:"power3.out"}},{t});\n'


# scene kit: S/at/E = element timed to its spoken word, full = speaker in a window, card, chap = chapter card, bh, kw2, rows ----
busy = []
_t0 = [0]


def S(t0):
    _t0[0] = t0


def at(t):
    return round(t - _t0[0], 3)


def E(sel, kind, t, snd="pop", v=.3):
    k = f"__A{len(PEND)}__"
    si = None
    if snd: sfx.append((t, snd, v)); si = len(sfx) - 1
    PEND[k] = (sel, t, si)
    a, b = ENT[kind]
    return f'tl.fromTo("{sel}",{a},{b},{k});\n'


FCSS = """
#root .f-t{font-size:64px;font-weight:800;white-space:nowrap;line-height:1.1}
#root .f-s{font-size:40px;font-weight:500;color:#C9CDD3;white-space:nowrap}
#root .f-pl{background:#FFC83D;color:#0E1013;font-weight:800;font-size:44px;padding:10px 34px;border-radius:40px;white-space:nowrap}
#root .f-pc{background:#FF4B3E;color:#FFFFFF;font-weight:800;font-size:44px;padding:10px 34px;border-radius:40px;white-space:nowrap}
#root .f-row{display:flex;align-items:center;gap:22px;width:760px;box-sizing:border-box;background:rgba(255,255,255,.05);border-radius:22px;padding:20px 30px;font-size:44px;font-weight:600;text-align:right;border-right:8px solid #FFC83D;white-space:nowrap}
#root .f-row.f-x{border-right-color:#FF4B3E}
#root .f-n{color:#FFC83D;font-weight:900;font-size:52px;min-width:44px;text-align:center}
#root .f-x .f-n{color:#FF4B3E}
#root .f-big{font-weight:900;color:#FFC83D;line-height:1;white-space:nowrap}
#root .f-card{background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.1);border-radius:26px;padding:24px 34px;font-size:46px;font-weight:700;white-space:nowrap}
#root .f-strike{position:relative;display:inline-block}
#root .f-strike i{position:absolute;left:-12px;right:-12px;top:52%;height:9px;border-radius:5px;background:#FF4B3E;transform-origin:100% 50%}
#root .f-q{font-family:'Frank Ruhl Libre',serif;font-weight:700}
"""


def W(t0, t1, side, back=1.0):
    window(t0, t1, side, back)
    busy.append((t0 - 1, t1 + .6))


def full(sid, t0, t1, side, body, js, css=""):
    area = "left:50px;width:860px" if side == "R" else "left:1010px;width:860px"
    b = ('<div class="bg"></div><div class="grid"></div>' + frame_html(side) +
         f'<div class="cb" style="position:absolute;{area};top:50px;bottom:50px;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:26px;text-align:center">'
         + body + '</div>')
    scene(sid, t0, t1, b, frame_js() + js, FCSS + css, z=0)
    W(t0, t1, side)


def card(sid, t0, t1, body, js, side="R", css="", w=760):
    pos = "right:80px" if side == "R" else "left:80px"
    b = (f'<div class="cd" style="position:absolute;{pos};top:50%;width:{w}px;display:flex;flex-direction:column;align-items:center;gap:22px;text-align:center">'
         f'<div class="cdi" style="position:relative;width:100%;transform:translateY(-50%);display:flex;flex-direction:column;align-items:center;gap:22px;'
         f'background:rgba(14,16,19,.86);border-radius:30px;padding:34px 30px;box-shadow:0 20px 60px rgba(0,0,0,.45);border:1px solid rgba(255,255,255,.08)">{body}</div></div>')
    js += out("#root .cd", t1 - t0 - .35)
    scene(sid, t0, t1, b, js, FCSS + css, z=6)


def chap(sid, t0, top, title, d=2.6, num=None):
    numh = f'<div class="cn f-big" style="font-size:260px">{num}</div>' if num else ""
    body = (f'<div class="bg"></div><div class="grid"></div><div class="ch" style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px">'
            f'<div class="s1 m gold">{words(top)}</div>{numh}<div class="ct b serif" style="font-size:110px;white-space:nowrap">{words(title)}</div></div>')
    js = 'tl.fromTo("#root .bg,#root .grid",{opacity:0},{opacity:1,duration:.25},0);\n'
    if num: js += 'tl.fromTo("#root .cn",{opacity:0,scale:2.6,rotation:-8},{opacity:1,scale:1,rotation:0,duration:.6,ease:"expo.out"},.12);\n'
    ta = align(title, t0, back=.3, fwd=d)
    ta = min(max((ta - t0) if ta else .35, .35), d - .9)
    js += rise("#root .ch .s1", .2, .1) + rise("#root .ct", ta, .1)
    js += f'tl.to("#root",{{opacity:0,duration:.3}},{d - .3:.2f});\n'
    scene(sid, t0, t0 + d, body, js, z=10)
    sfx.append((t0 - .25, "whoosh-cinematic", .35))
    sfx.append((t0 + .15, "impact-bass-2", .3))
    punch(t0 + .2, 1.0, .05)
    busy.append((t0 - .8, t0 + d + .6))


def bh(sid, t0, t1, text, cut, cut_t0, **k):
    punch(t0 - .04, 1.0, .04)
    behind(sid, t0, t1, text, cut, cut_t0, **k)
    busy.append((t0 - 1, t1 + .8))


def kw2(sid, t0, t1, lines, side="R", kind="flip"):
    kw(sid, t0, t1, lines, side, kind)


def rows(items, cls="f-row"):
    h = ""
    for i, (n, t, x) in enumerate(items):
        h += f'<div class="{cls} r{i}{" f-x" if x else ""}"><span class="f-n">{n}</span><span>{words(t)}</span></div>'
    return h


exec(open(P + "tools/scenes.py", encoding="utf8").read())

# automatic punch-ins on stretches without graphics (line starts from mapw.py -> out_lines.txt)
last, n = 0.0, 0
for l in open(P[:-1] + "-work/out_lines.txt", encoding="utf8") if os.path.exists(P[:-1] + "-work/out_lines.txt") else []:
    try: s = float(l.split()[0])
    except (ValueError, IndexError): continue
    if s - last < 7.5 or s > DUR - 4 or any(x - .3 <= s <= y for x, y in busy): continue
    punch(s - .05, 1.11 if n % 2 == 0 else 1.0, .45); last, n = s, n + 1

# root ---------------------------------------------------------------------
# CHUNK="a:b" -> the A-roll comes from assets/aroll_c.mp4, trimmed to [a,b] (keeps frame extraction small)
CA, CB, CSRC = 0.0, DUR, "assets/aroll.mp4"
if os.environ.get("CHUNK"): CA, CB = map(float, os.environ["CHUNK"].split(":")); CSRC = "assets/aroll_c.mp4"
aud = []
for i, (t, n, v) in enumerate(sorted(sfx)):
    if t >= DUR - .1: continue
    md = ""
    if n == "riser":  # only the last 2.2s of the 10s riser, crest on t+2.2
        md = ' data-media-start="2.8"'; dd = 2.2
    else:
        dd = {"chime": 2.5, "impact-bass-1": 2.1, "impact-bass-2": 2.5, "sparkle": 1.8, "whoosh-cinematic": 2.0, "typing": 1.5, "ping": 1.3,
              "notification": 2.4}.get(n, .7)
    dd = min(dd, DUR - t)
    aud.append(f'<audio id="sfx{i}" class="clip" data-start="{max(0, t):.3f}" data-duration="{dd:.2f}"{md} data-volume="{v}" data-track-index="{10 + i % 3}" src="assets/sfx/{n}.mp3"></audio>')

open(P + "index.html", "w", encoding="utf8", newline="\n").write(f"""<!doctype html>
<html>
<head><meta charset="utf-8"><script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script><style>
{FONTS}
html,body{{margin:0;background:#000}}
#main-root{{position:absolute;inset:0;overflow:hidden;background:#0B0C0F}}
#cam{{position:absolute;inset:0;z-index:1;transform-origin:50% 50%;overflow:hidden}}
#aroll{{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover}}
#vig{{position:absolute;inset:0;z-index:2;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,transparent 55%,rgba(0,0,0,.45) 100%)}}
</style></head>
<body>
<div id="main-root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="1920" data-height="1080" data-fps="25">
<div id="cam"><video id="aroll" class="clip" data-start="{CA:.3f}" data-duration="{CB - CA:.3f}" data-track-index="0" src="{CSRC}" data-has-audio="true" playsinline></video></div>
<div id="vig"></div>
{chr(10).join(hosts)}
{chr(10).join(aud)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
tl.set("#cam",{{scale:1,x:0,y:0,clipPath:"inset(0% 0% 0% 0% round 0px)"}},0);
{chr(10).join(cam)}
tl.set({{}},{{}},{DUR:.3f});
window.__timelines["main"] = tl;
</script>
</body>
</html>
""")
print(len(hosts), "scenes", len(aud), "sfx")
