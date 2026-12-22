# full-quality edited A-roll: 1080p25, keyframe every 1s, cleaned + normalized voice
import json, subprocess, os, sys
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"; W = P[:-1] + "-work/"
OUT = sys.argv[1]; TMAX = float(sys.argv[2]) if len(sys.argv) > 2 else 1e9
SRC = {int(os.path.splitext(f)[0]): P + "RAW/" + f for f in sorted(os.listdir(P + "RAW")) if os.path.splitext(f)[0].isdigit()}
edl = [x for x in json.load(open(W + "edl.json")) if x["t"] < TMAX]
d = W + os.environ.get("SEGDIR","hq") + "/"; os.makedirs(d, exist_ok=True)
lst = []; T = 0.0
for k, x in enumerate(edl):
    du = x["e"] - x["s"]; n = round((T + du) * 25) - round(T * 25); T += du
    f = f"{d}{x['src']}_{x['s']:.3f}_{x['e']:.3f}_{n}.mp4"
    if not os.path.exists(f):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{x["s"]:.3f}', "-i", SRC[x["src"]], "-t", f"{du + 0.2:.3f}",
            "-vf", os.environ.get("VF","fps=25"), "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", os.environ.get("CRF","18"), "-g", "25", "-pix_fmt", "yuv420p",
            "-an", f + ".tmp.mp4"], check=True)
        os.replace(f + ".tmp.mp4", f)
    a = f"{d}{x['src']}_{x['s']:.3f}_{x['e']:.3f}.wav"
    if not os.path.exists(a):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f'{x["s"]:.3f}', "-i", SRC[x["src"]], "-t", f"{du:.3f}", "-vn",
            "-af", f"afade=t=in:d=0.012,afade=t=out:st={max(0, du - 0.012):.3f}:d=0.012", "-c:a", "pcm_s16le", "-ar", "48000", a + ".tmp.wav"], check=True)
        os.replace(a + ".tmp.wav", a)
    lst.append((f, a))
open(d + "vlist.txt", "w").write(chr(10).join(f"file '{v}'" for v, _ in lst))
open(d + "alist.txt", "w").write(chr(10).join(f"file '{a}'" for _, a in lst))
cat = W + "cat_tmp.mov"; vcat = W + "vcat_tmp.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", d + "vlist.txt", "-c", "copy", vcat], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", d + "alist.txt", "-c", "copy", cat], check=True)
chain = ("highpass=f=75,afftdn=nf=-28:nr=8,equalizer=f=280:t=q:w=1.2:g=-2.5,equalizer=f=140:t=q:w=1:g=1.5,"
         "equalizer=f=4200:t=q:w=1.4:g=2.5,equalizer=f=11000:t=h:w=0.7:g=2,deesser=i=0.35,"
         "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=2")
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", cat, "-af", chain + ",loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vcat, "-i", cat, "-map", "0:v", "-map", "1:a", "-af", chain + "," + ln, "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", OUT], check=True)
os.remove(cat); os.remove(vcat)
print("done", OUT)
