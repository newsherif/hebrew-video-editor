# Objective join check on the finished cut: level right before/after each join and at the very end (dB). LOUD = somebody is still speaking at the cut.
import sys, json, subprocess, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
bad = 0
for n in sys.argv[1:]:
    b = subprocess.run(["ffmpeg","-v","error","-i",f"project/{n}/assets/aroll.mp4","-ac","1","-ar","48000","-f","s16le","-"],capture_output=True).stdout
    x = np.frombuffer(b, np.int16).astype(float) / 32768; edl = json.load(open(f"work/{n}/edl.json"))
    lv = lambda a, b: 20*np.log10(np.sqrt((x[max(0,int(a*48000)):int(b*48000)]**2).mean())+1e-9)
    for i, e in enumerate(edl):
        end = e["t"] + e["e"] - e["s"]; sp = e["t"] + e["b"] - e["s"]
        l1 = lv(end-.1, end-.005); gap = (edl[i+1]["t"] + .0 if i+1 < len(edl) else len(x)/48000) - sp
        f = "LOUD" if l1 > -32 else ""; bad += bool(f)
        print(n, f'{end:6.2f} {e["src"]:7s} level at cut {l1:6.1f}  air after last word {gap:.2f}s', f)
print("problems:", bad)
