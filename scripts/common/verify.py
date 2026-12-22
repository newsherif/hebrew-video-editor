# Check a finished render against its aroll: lengths, loudness, music level, A/V lag at 5 points, 6-frame contact sheet.
# Usage: python verify.py RENDER.mp4 AROLL.mp4 [SHEET.jpg]   (exit code 1 = something is off)
import sys, re, subprocess, numpy as np
R, A = sys.argv[1], sys.argv[2]; SHEET = sys.argv[3] if len(sys.argv) > 3 else R.rsplit(".", 1)[0] + "_sheet.jpg"
SR = 8000; bad = []
def dur(f, s): return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", "stream=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(float)
def lufs(args, fc): return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args + fc + ["-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
v, a = dur(R, "v:0"), dur(R, "a:0"); print(f"video {v:.2f}s  audio {a:.2f}s  aroll {dur(A, 'v:0'):.2f}s")
if abs(v - a) > .12 or abs(v - dur(A, "v:0")) > .12: bad.append("length")
lr, la = lufs(["-i", R], ["-vn", "-af", "ebur128"]), lufs(["-i", A], ["-vn", "-af", "ebur128"]); print(f"loudness {lr} LUFS (aroll {la})")
if abs(lr - la) > 1: bad.append("loudness")
m = lufs(["-i", R, "-i", A], ["-filter_complex", "[1:a]aresample=48000,volume=-1[n];[0:a]aresample=48000[x];[x][n]amix=inputs=2:normalize=0,ebur128"])
print(f"music / everything that is not the voice: {m} LUFS")
x, y = pcm(R), pcm(A); lags = []
for f in (.05, .27, .5, .73, .93):
    s = int(f * v * SR); p = 1600; q = y[s:s + 4 * SR]
    if s < p: s = p; q = y[s:s + 4 * SR]
    z = x[s - p:s + len(q) + p]; q = q[:max(0, len(z) - 2 * p)]
    if len(q) < SR: continue
    n = len(z) + len(q); c = np.fft.irfft(np.fft.rfft(z, n) * np.conj(np.fft.rfft(q, n)), n)[:2 * p + 1]
    lags.append(round((int(np.argmax(c)) - p) / SR * 1000, 1))
print("A/V lag ms:", lags)
if any(abs(l) > 20 for l in lags): bad.append("sync")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", R, "-vf", f"fps={6 / v:.6f},scale=270:-2,tile=6x1", "-frames:v", "1", SHEET], check=True)
print("sheet:", SHEET); print("PROBLEMS: " + ", ".join(bad) if bad else "OK"); sys.exit(bool(bad))
