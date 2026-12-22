# Cut one vertical reel: VAD + energy islands -> EDL (minus drops) -> vertical aroll + words on the output timeline.
# Usage: python cut.py 01 [--edl-only]
# Inputs:  RAW/<n>.mp4, work/<NN>/a.wav + words.json (from tr.py), optional work/<NN>/drops.json [[s,e],...]
# Outputs: work/<NN>/edl.json, edl.txt, project/<NN>/assets/aroll.mp4, work/<NN>/words_out.json
import sys, json, re, os, subprocess, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper.vad import get_speech_timestamps, VadOptions

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
NN = sys.argv[1].zfill(2) if sys.argv[1].isdigit() else sys.argv[1]   # "01a" = variant of RAW/1.mp4
W = f"{ROOT}work/{NN}/"
n0 = str(int(re.match(r"\d+", NN).group()))
SRC = next((f"{ROOT}RAW/{f}" for f in sorted(os.listdir(ROOT + "RAW")) if os.path.splitext(f)[0] == n0), None) or sys.exit(f"no RAW/{n0}.*")
P = f"{ROOT}project/{NN}/"
FPS = 30
PRE, POST, GAP = 0.08, 0.12, 0.15

wf = wave.open(W + "a.wav")
a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
vad = [(t["start"] / 16000, t["end"] / 16000) for t in get_speech_timestamps(
    a, VadOptions(threshold=0.5, min_silence_duration_ms=150, speech_pad_ms=0, min_speech_duration_ms=120))]
log = subprocess.run(["ffmpeg", "-hide_banner", "-i", W + "a.wav", "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
eis, t = [], 0.0
for s, e in zip(st, en):
    if s > t: eis.append((t, s))
    t = e
eis.append((t, 1e5))
drops = json.load(open(W + "drops.json")) if os.path.exists(W + "drops.json") else []

def sub(ranges):
    out = []
    for s, e in ranges:
        segs = [(s, e)]
        for x0, y0 in drops:
            nxt = []
            for x, y in segs:
                if y0 <= x or x0 >= y: nxt.append((x, y)); continue
                if x < x0: nxt.append((x, x0))
                if y0 < y: nxt.append((y0, y))
            segs = nxt
        out += [(x, y) for x, y in segs if y - x > 0.12]
    return out

keep = []
for s0, e0 in vad:
    if e0 - s0 < 0.2: continue
    s, e = s0, e0
    for x, y in eis:
        if y > s0 and x < e0: s = min(s, max(x, s0 - 0.5)); e = max(e, min(y, e0 + 0.3))
    keep.append((s, e))
keep = sub(keep)
segs = []
for s, e in keep:
    if segs and s - segs[-1][1] <= GAP + PRE + POST: segs[-1][1] = max(segs[-1][1], e)
    else: segs.append([s, e])
edl = []
for k, (s, e) in enumerate(segs):
    lo = segs[k - 1][1] if k else 0
    hi = segs[k + 1][0] if k + 1 < len(segs) else e + 1
    s2 = max(s - PRE, (lo + s) / 2) if k else max(0, s - 0.3)
    e2 = min(e + POST, (e + hi) / 2, len(a) / 16000)
    edl.append({"s": round(s2, 3), "e": round(e2, 3)})
T = 0
for x in edl: x["t"] = round(T, 3); T += x["e"] - x["s"]
json.dump(edl, open(W + "edl.json", "w"), indent=0)

words = json.load(open(W + "words.json", encoding="utf8"))
out = []
for x in edl:
    for w in words:
        m = (w["start"] + w["end"]) / 2
        if x["s"] <= m < x["e"]:
            out.append({"w": w["text"], "t": round(x["t"] + max(0, w["start"] - x["s"]), 3), "e": round(x["t"] + min(x["e"], w["end"]) - x["s"], 3)})
json.dump(out, open(W + "words_out.json", "w", encoding="utf8"), ensure_ascii=False)
with open(W + "edl.txt", "w", encoding="utf8") as f:
    for x in edl:
        ws = " ".join(w["text"] for w in words if x["s"] <= (w["start"] + w["end"]) / 2 < x["e"])
        f.write(f'{x["t"]:6.2f} | src {x["s"]:6.2f}-{x["e"]:6.2f} | {ws}\n')
print(len(edl), "segments", round(T, 2), "s")
if "--edl-only" in sys.argv: sys.exit()

# vertical aroll: video-only segments with cumulative frame counts + exact wav segments, concat separately, mux
os.makedirs(P + "assets", exist_ok=True)
d = W + "seg/"; os.makedirs(d, exist_ok=True)
lst = []; T = 0.0
for x in edl:
    du = x["e"] - x["s"]; n = round((T + du) * FPS) - round(T * FPS); T += du
    f = f"{d}{x['s']:.3f}_{x['e']:.3f}_{n}.mp4"
    if not os.path.exists(f):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{x["s"]:.3f}', "-i", SRC, "-t", f"{du + 0.2:.3f}",
            "-vf", f"fps={FPS},scale=1080:1920", "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-g", str(FPS),
            "-pix_fmt", "yuv420p", "-an", f + ".tmp.mp4"], check=True)
        os.replace(f + ".tmp.mp4", f)
    wv = f"{d}{x['s']:.3f}_{x['e']:.3f}.wav"
    if not os.path.exists(wv):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{x["s"]:.3f}', "-i", SRC, "-t", f"{du:.3f}", "-vn",
            "-af", f"afade=t=in:d=0.012,afade=t=out:st={max(0, du - 0.012):.3f}:d=0.012", "-c:a", "pcm_s16le", "-ar", "48000", wv + ".tmp.wav"], check=True)
        os.replace(wv + ".tmp.wav", wv)
    lst.append((f, wv))
open(d + "vlist.txt", "w").write("\n".join(f"file '{v}'" for v, _ in lst))
open(d + "alist.txt", "w").write("\n".join(f"file '{w}'" for _, w in lst))
vcat, acat = W + "vcat.mp4", W + "acat.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", d + "vlist.txt", "-c", "copy", vcat], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", d + "alist.txt", "-c", "copy", acat], check=True)
chain = ("highpass=f=75,afftdn=nf=-28:nr=8,equalizer=f=280:t=q:w=1.2:g=-2.5,equalizer=f=140:t=q:w=1:g=1.5,"
         "equalizer=f=4200:t=q:w=1.4:g=2.5,equalizer=f=11000:t=h:w=0.7:g=2,deesser=i=0.35,"
         "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=2")
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", acat, "-af", chain + ",loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vcat, "-i", acat, "-map", "0:v", "-map", "1:a", "-af", chain + "," + ln,
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", P + "assets/aroll.mp4"], check=True)
os.remove(vcat); os.remove(acat)
pr = lambda s: subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", "stream=duration", "-of", "csv=p=0", P + "assets/aroll.mp4"], capture_output=True, text=True).stdout.strip()
print("aroll video", pr("v:0"), "audio", pr("a:0"))
