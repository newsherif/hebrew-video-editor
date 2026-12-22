# Faster-speech version of a cut reel (pitch kept, picture + voice + captions in sync).
# Usage: python speed.py 01 1.2 [s12]   -> project/s12 + work/s12; then music.py s12 ... and build.py s12
import sys, os, json, re, shutil, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
NN = sys.argv[1].zfill(2) if sys.argv[1].isdigit() else sys.argv[1]
S = float(sys.argv[2]); ID = sys.argv[3] if len(sys.argv) > 3 else ("" if NN == "01" else NN) + "s" + sys.argv[2].replace(".", "")
A, B, P = f"{ROOT}work/{NN}/", f"{ROOT}work/{ID}/", f"{ROOT}project/{ID}/"
os.makedirs(B, exist_ok=True); os.makedirs(P + "assets", exist_ok=True)
for f in ("sents.txt", "fix.json", "zoom.json", "style.json"):
    if os.path.exists(A + f): shutil.copy(A + f, B + f)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{ROOT}project/{NN}/assets/aroll.mp4", "-filter_complex", f"[0:v]setpts=PTS/{S},fps=30[v];[0:a]atempo={S}[a]",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-g", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", P + "assets/aroll.mp4"], check=True)
w = json.load(open(A + "words_aroll.json", encoding="utf8"))
for x in w: x["start"] /= S; x["end"] /= S
json.dump(w, open(B + "words_aroll.json", "w", encoding="utf8"), ensure_ascii=False)
t = re.sub(r"^([\d.]+)-([\d.]+)", lambda m: f"{float(m[1]) / S:.2f}-{float(m[2]) / S:.2f}", open(A + "tr_out.txt", encoding="utf8").read(), flags=re.M)
open(B + "tr_out.txt", "w", encoding="utf8").write(t)
print("ready:", ID)
