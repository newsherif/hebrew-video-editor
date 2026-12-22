# Cut one testimonial mix ad from word ranges: refine cut points on the audio envelope -> aroll.mp4 + words on the ad timeline.
# Usage: python cut.py 01   (reads work/ads.json, tr/<src>.json, src/<src>.mp4)
# Outputs: project/NN/assets/aroll.mp4, work/NN/edl.json [{src,s,e,t}], work/NN/words.json [{w,t,e,src}], work/NN/edl.txt
import sys, json, os, subprocess, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
NN = sys.argv[1].zfill(2)
W, P = f"{ROOT}work/{NN}/", f"{ROOT}project/{NN}/"
os.makedirs(W + "seg", exist_ok=True); os.makedirs(P + "assets", exist_ok=True)
FPS, SR = 30, 48000
CHAIN = ("highpass=f=75,afftdn=nf=-28:nr=8,equalizer=f=280:t=q:w=1.2:g=-2.5,equalizer=f=140:t=q:w=1:g=1.5,"
         "equalizer=f=4200:t=q:w=1.4:g=2.5,equalizer=f=11000:t=h:w=0.7:g=2,deesser=i=0.35,"
         "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=2")

def loudnorm(inp, out, pre, target=-16):
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", inp, "-af", pre + f",loudnorm=I={target}:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I={target}:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-vn", "-af", pre + "," + ln, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", out], check=True)

cache = {}
def source(k):   # processed + level-matched mono 48k source audio and its 10ms RMS envelope (dB)
    if k in cache: return cache[k]
    f = f"{ROOT}work/src_{k}.wav"
    if not os.path.exists(f): loudnorm(f"{ROOT}src/{k}.mp4", f, CHAIN)
    wf = wave.open(f); a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    n = len(a) // 480
    env = 20 * np.log10(np.sqrt((a[:n * 480].reshape(n, 480) ** 2).mean(1)) + 1e-9)
    thr = np.percentile(env, 15) + 10
    cache[k] = (a, env, thr, json.load(open(f"{ROOT}tr/{k}.json", encoding="utf8")))
    return cache[k]

def quiet_run(q, i, step, need):   # index where a run of `need` quiet frames starts, scanning from i in direction step
    run = 0
    while 0 <= i < len(q):
        run = run + 1 if q[i] else 0
        if run >= need: return i if step > 0 else i
        i += step
    return None

SOURCES = json.load(open(ROOT + "work/sources.json", encoding="utf8"))   # {key: {"box": [y0, y1] burned caption band, "top": bool, "thr": dB under speech that counts as quiet}}
ads = json.load(open(ROOT + "work/ads.json", encoding="utf8"))
edl, words_out, T = [], [], 0.0
PRE, TAIL, MINGAP, ENDHOLD = 0.12, 0.35, 0.24, 1.0
def room(env, thr, t, step):   # seconds of quiet from t in direction step, until 40ms of sound
    i0 = i = int(round(t * 100)) + (3 if step > 0 else -4); loud = 0
    while 0 <= i < len(env):
        loud = loud + 1 if env[i] >= thr else 0
        if loud >= 4: break
        i += step
    return max(0.0, (abs(i - i0) - (3 if loud >= 4 else 0) + 3) / 100)
SEGS = ads[NN]["segs"]
for n_seg, seg in enumerate(SEGS):   # [src, first word, last word, {"a": speech start, "b": speech end}] - a/b sit on real pauses (tools/pauses.py)
    k, i0, i1, ab = seg
    a, env, _, ws = source(k)
    thr = np.percentile(env, 75) - SOURCES[k].get("thr", 17)
    ra, rb = room(env, thr, ab["a"], -1), room(env, thr, ab["b"], 1)
    last = n_seg == len(SEGS) - 1
    s = max(0.0, ab["a"] - min(PRE, max(0.02, ra - 0.05)))
    tail = max(0.04, min(0.7 if last else TAIL, rb - 0.1 if rb > 0.2 else rb - 0.02))
    e = min(ab["b"] + tail, len(a) / SR)
    s, e = np.floor(s * FPS) / FPS, np.floor(e * FPS) / FPS
    hold = int(round(max(0.0, (ENDHOLD if last else MINGAP) - (e - ab["b"])) * FPS))   # freeze frames after a short tail
    print(f"   {k:7s} {ab['a']:.2f}-{ab['b']:.2f} quiet before {ra:.2f} after {rb:.2f} hold {hold}" + ("   <-- SHORT" if rb < 0.15 else ""))
    e += hold / FPS
    edl.append({"src": k, "s": round(s, 4), "e": round(e, 4), "t": round(T, 4), "i0": i0, "i1": i1, "hold": hold, "b": ab["b"]})
    for w in ws[i0:i1 + 1]:
        words_out.append({"w": w["text"], "t": round(T + max(0, w["start"] - s), 3), "e": round(T + min(e, w["end"]) - s, 3), "src": k})
    T += e - s
json.dump(edl, open(W + "edl.json", "w"), indent=0)
json.dump(words_out, open(W + "words.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
with open(W + "edl.txt", "w", encoding="utf8") as f:
    for x in edl:
        ws = cache[x["src"]][3]
        f.write(f'{x["t"]:6.2f} | {x["src"]:6s} {x["s"]:7.2f}-{x["e"]:7.2f} | ' + " ".join(w["text"] for w in ws[x["i0"]:x["i1"] + 1]) + "\n")

# video: frame-exact segments (re-encoded), audio: slices of the processed sources with 12ms fades; concat + final loudnorm -14
vl, chunks = [], []
for x in edl:
    n = round((x["e"] - x["s"]) * FPS)
    last = x is edl[-1]
    nr = n - x["hold"]
    f = f'{W}seg/{x["src"]}_{x["s"]:.3f}_{n}_{x["hold"]}{"_end" if last else ""}_v2.mp4'
    if not os.path.exists(f):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{x["s"]:.4f}', "-i", f'{ROOT}src/{x["src"]}.mp4', "-t", f"{n / FPS + 0.2:.3f}",
                        "-vf", f"fps={FPS},trim=end_frame={nr},tpad=stop_mode=clone:stop={x['hold'] + 2}" + (f",fade=t=out:st={n / FPS - 0.5:.3f}:d=0.5" if last else ""), "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-g", str(FPS),
                        "-pix_fmt", "yuv420p", "-an", f + ".tmp.mp4"], check=True)
        os.replace(f + ".tmp.mp4", f)
    vl.append(f)
    a = cache[x["src"]][0]
    c = a[round(x["s"] * SR):round(x["s"] * SR) + round(nr / FPS * SR)].copy()
    fi = int(0.03 * SR); fo = int(min(0.15, max(0.03, x["e"] - x["hold"] / FPS - x["b"])) * SR)
    c[:fi] *= np.linspace(0, 1, fi); c[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    c = np.concatenate([c, np.zeros(round(n / FPS * SR) - len(c), np.float32)])
    chunks.append(c)
open(W + "seg/vlist.txt", "w").write("\n".join(f"file '{v}'" for v in vl))
au = np.concatenate(chunks)
with wave.open(W + "acat.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(au, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", W + "seg/vlist.txt", "-c", "copy", W + "vcat.mp4"], check=True)
loudnorm(W + "acat.wav", W + "anorm.wav", "anull", -14)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", W + "vcat.mp4", "-i", W + "anorm.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-ac", "2", P + "assets/aroll.mp4"], check=True)
for f in ("vcat.mp4", "anorm.wav"): os.remove(W + f)
pr = lambda s: subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", "stream=duration", "-of", "csv=p=0", P + "assets/aroll.mp4"],
                              capture_output=True, text=True).stdout.strip()
print(NN, ads[NN]["name"], len(edl), "segments", round(T, 2), "s | video", pr("v:0"), "audio", pr("a:0"))
