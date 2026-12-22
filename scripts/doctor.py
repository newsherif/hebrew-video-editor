# Is this computer ready to edit? Usage: python doctor.py
import sys, os, shutil, subprocess, importlib.util as iu
sys.stdout.reconfigure(encoding="utf-8")
ok = True
def row(name, good, fix=""):
    global ok; ok &= bool(good); print(("OK      " if good else "MISSING ") + name + ("" if good else "  ->  " + fix))
def ver(cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    except OSError: return ""
row(f"Python 3.12+ ({sys.version.split()[0]})", sys.version_info >= (3, 12), "install Python 3.12 or newer")
for p in ("faster_whisper", "numpy"): row("python package " + p, iu.find_spec(p), f'"{sys.executable}" -m pip install {p.replace("_", "-")}')
n = ver(["node", "-v"]); row(f"Node 22+ ({n})", n and int(n[1:].split(".")[0]) >= 22, "install Node.js LTS from nodejs.org")
row("npx", shutil.which("npx"), "comes with Node.js")
f = ver(["ffmpeg", "-hide_banner", "-filters"])
row("ffmpeg + ffprobe", f and shutil.which("ffprobe"), "Windows: winget install Gyan.FFmpeg   Mac: brew install ffmpeg")
if f: row("ffmpeg audio filters", all(f" {x} " in f for x in ("loudnorm", "afftdn", "deesser", "acompressor", "atempo", "ebur128")), "install a full ffmpeg build")
sk = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
homes = [sk, os.path.expanduser("~/.claude/skills"), os.path.join(os.getcwd(), ".claude", "skills")]
row("HyperFrames skills", any(os.path.exists(os.path.join(h, "hyperframes", "SKILL.md")) for h in homes), "npx skills add heygen-com/hyperframes")
g = shutil.disk_usage(os.path.expanduser("~")).free / 1e9; row(f"free disk ({g:.0f} GB)", g > 20, "free at least 20 GB")
print("\nREADY" if ok else "\nNOT READY - fix the lines marked MISSING"); sys.exit(not ok)
