import sys, json, re, subprocess, os, wave
sys.stdout.reconfigure(encoding="utf-8")
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"; W = P[:-1] + "-work/"
SRC = {int(os.path.splitext(f)[0]): P + "RAW/" + f for f in sorted(os.listdir(P + "RAW")) if os.path.splitext(f)[0].isdigit()}
TMAX = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9
# <project>-work/drops.json {"1": [[from, to], ...], "2": [...]} = retakes / chatter to remove; calm.json = same shape, passages whose pauses should breathe
load = lambda f: {int(k): v for k, v in json.load(open(W + f)).items()} if os.path.exists(W + f) else {}
DROPS, CALM = load("drops.json"), load("calm.json")
PRE, POST, GAP, GAP_CALM = 0.08, 0.12, 0.15, 0.45

def energy(src):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{W}s{src}.wav", "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    isl, t = [], 0.0
    for s, e in zip(st, en):
        if s > t: isl.append((t, s))
        t = e
    isl.append((t, 1e5))
    return isl

def sub(ranges, drops):
    out = []
    for s, e in ranges:
        segs = [(s, e)]
        for a, b in drops:
            nxt = []
            for x, y in segs:
                if b <= x or a >= y: nxt.append((x, y)); continue
                if x < a: nxt.append((x, a))
                if b < y: nxt.append((b, y))
            segs = nxt
        out += [(x, y) for x, y in segs if y - x > 0.12]
    return out

edl = []
for src in sorted(SRC):
    try: vad = json.load(open(f"{W}vad{src}.json"))
    except FileNotFoundError: continue
    eis = energy(src)
    with wave.open(f"{W}s{src}.wav") as wf: end = wf.getnframes() / wf.getframerate()
    keep = []
    for s0, e0 in vad:
        if e0 - s0 < 0.2: continue
        s, e = s0, e0
        for a, b in eis:
            if b > s0 and a < e0:
                s = min(s, max(a, s0 - 0.5)); e = max(e, min(b, e0 + 0.3))
        keep.append((s, e))
    keep = sub(keep, DROPS.get(src, []))
    segs = []
    for s, e in keep:
        g = GAP_CALM if any(a <= s <= b for a, b in CALM.get(src, [])) else GAP
        if segs and s - segs[-1][1] <= g + PRE + POST: segs[-1][1] = max(segs[-1][1], e)
        else: segs.append([s, e])
    for k, (s, e) in enumerate(segs):
        lo = segs[k - 1][1] if k else 0
        hi = segs[k + 1][0] if k + 1 < len(segs) else e + 1
        s2 = max(s - PRE, (lo + s) / 2) if k else max(0, s - 0.3)
        e2 = min(e + POST, (e + hi) / 2, end)
        edl.append({"src": src, "s": round(s2, 3), "e": round(e2, 3)})
t = 0
for x in edl:
    x["t"] = round(t, 3); t += x["e"] - x["s"]
edl = [x for x in edl if x["t"] < TMAX]
json.dump(edl, open(W + "edl.json", "w"), indent=0)
t = edl[-1]["t"] + edl[-1]["e"] - edl[-1]["s"]
print(len(edl), "segments", round(t, 1))
for x in edl: print(x)
