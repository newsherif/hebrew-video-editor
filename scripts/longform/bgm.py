import subprocess, os, itertools, json
# <project>-work/bgm/sections.json {"dur": film seconds, "sections": [[from, to, ["track file name", ...]], ...]}; tracks sit next to it
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"; W = P[:-1] + "-work/bgm/"; T = W + "tmp/"; os.makedirs(T, exist_ok=True)
J = json.load(open(W + "sections.json", encoding="utf8")); DUR, XF, SECS = J["dur"], 3.0, J["sections"]


def run(a): subprocess.run(["ffmpeg", "-v", "error", "-y"] + a, check=True)


def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)


def chain(files, out):
    if len(files) == 1: run(["-i", files[0], out]); return
    ins = sum([["-i", f] for f in files], []); fc = ""; prev = "0:a"
    for i in range(1, len(files)):
        o = f"x{i}"; fc += f"[{prev}][{i}:a]acrossfade=d={XF}:c1=tri:c2=tri[{o}];"; prev = o
    run(ins + ["-filter_complex", fc.rstrip(";"), "-map", f"[{prev}]", out])


norm = {}
for i in {x for s in SECS for x in s[2]}:
    f = f"{T}n_{os.path.splitext(i)[0]}.wav"; run(["-i", W + i, "-af", "acompressor=threshold=-30dB:ratio=4:attack=50:release=500,loudnorm=I=-29:TP=-9:LRA=3,aresample=48000", "-ac", "2", f]); norm[i] = (f, dur(f))
parts = []
for k, (s, e, ids) in enumerate(SECS):
    need = (e - s) + (XF if k < len(SECS) - 1 else 0)
    fs, tot = [], 0
    for i in itertools.cycle(ids):
        fs.append(norm[i][0]); tot += norm[i][1] - (XF if fs[1:] else 0)
        if tot >= need + 1: break
    c = f"{T}c{k}.wav"; chain(fs, c)
    last = k == len(SECS) - 1
    p = f"{T}p{k}.wav"
    run(["-i", c, "-af", f"atrim=0:{need:.3f},afade=t=in:d={1.5 if k == 0 else 0.01},afade=t=out:st={need - (4 if last else 0.01):.3f}:d={4 if last else 0.01}", p]); parts.append(p)
chain(parts, W + "bed.wav")
print("bed", dur(W + "bed.wav"))
