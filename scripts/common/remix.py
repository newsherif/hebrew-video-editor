# Only the music track or volume changed after a render: new mix without rendering again (picture stream copy + aroll voice + bed at the reviewer's level).
# Usage: python remix.py project/01 OLD_RENDER.mp4 NEW.mp4
import sys, json, subprocess
P, OLD, NEW = sys.argv[1].rstrip("/\\") + "/", sys.argv[2], sys.argv[3]
if OLD == NEW: sys.exit("write to a new file, never over the old render")
c = json.load(open(P + "review/config.json", encoding="utf8"))
src = c.get("musicPick") or c["music"][0]["src"]; vol = c.get("musicVolume", 0.794)
dur = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", OLD], capture_output=True, text=True).stdout.strip()
subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", OLD, "-i", P + "assets/aroll.mp4", "-i", P + src, "-filter_complex",
                f"[1:a]aresample=48000,apad[v];[2:a]aresample=48000,volume={vol}[m];[v][m]amix=inputs=2:normalize=0:duration=first[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", dur, "-movflags", "+faststart", NEW], check=True)
print("mixed", src, "at", vol, "->", NEW)
