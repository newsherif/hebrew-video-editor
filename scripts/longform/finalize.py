import subprocess, sys, os, numpy as np
# usage: python finalize.py OUT.mp4 AROLL.mp4 BED.wav PART0.mp4 PART1.mp4 ...
# joins chunk renders (video stream copy), patches 0.2s of voice at every join from the aroll (removes AAC-boundary clicks),
# mixes the music bed (even level), prints duration / loudness / join check.
OUT, AROLL, BED, PARTS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
SR = 48000; TMP = os.path.dirname(os.path.abspath(OUT)) + "/_fin_"


def run(a): subprocess.run(["ffmpeg", "-v", "error", "-y"] + a, check=True)


def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)


def pcm(f, t=None, d=None):
    a = ["ffmpeg", "-v", "error"] + (["-ss", str(t)] if t is not None else []) + ["-i", f] + (["-t", str(d)] if d else []) + ["-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(a, capture_output=True).stdout, np.float32).reshape(-1, 2)


D = [dur(p) for p in PARTS]; J = list(np.cumsum(D)[:-1])
open(TMP + "list.txt", "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in PARTS))
run(["-f", "concat", "-safe", "0", "-i", TMP + "list.txt", "-an", "-c:v", "copy", TMP + "v.mp4"])
c = np.concatenate([pcm(p)[:round(d * SR)] for p, d in zip(PARTS, D)]).copy()
a = pcm(AROLL)
for b in J:
    s, e, f = int((b - .05) * SR), int((b + .15) * SR), int(.01 * SR)
    g = np.sqrt((c[s - SR // 2:s] ** 2).sum() / max((a[s - SR // 2:s] ** 2).sum(), 1e-9))
    w = np.ones(e - s); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f); w = w[:, None]
    c[s:e] = c[s:e] * (1 - w) + a[s:e] * g * w
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", TMP + "a.wav"], stdin=subprocess.PIPE); p.communicate(c.tobytes())
VOL = os.environ.get("VOICE_DB", "0")  # set VOICE_DB=2.8 only if the rendered voice came out ~3dB under the aroll
MDB = os.environ.get("MUSIC_DB", "-9")   # bed is about -29 LUFS -> -38 under a -14 voice, even level; DUCK=1 = the older ducked mix
mus = (f"[2:a]volume=-4dB[m];[m][k]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=400[d]" if os.environ.get("DUCK") else f"[2:a]volume={MDB}dB[d];[k]anullsink")
run(["-i", TMP + "v.mp4", "-i", TMP + "a.wav", "-i", BED, "-filter_complex",
     f"[1:a]aresample=48000,volume={VOL}dB,asplit=2[v][k];{mus};[v][d]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false[a]",
     "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT])
for f in ["list.txt", "v.mp4", "a.wav"]: os.remove(TMP + f)
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", OUT], capture_output=True, text=True).stdout)
print([l for l in subprocess.run(["ffmpeg", "-nostats", "-i", OUT, "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.splitlines() if "I:" in l][-1])
for b in J:
    y, x = pcm(OUT, b - .06, .22).mean(1), pcm(AROLL, b - .06, .22).mean(1)
    print(f"join {b:.2f}: max jump {np.abs(np.diff(y)).max():.3f} (source {np.abs(np.diff(x)).max():.3f})")
