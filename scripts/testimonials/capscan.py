# Find the burned-in caption band per source: frames at 4fps, white pixels with a dark pixel nearby, per-frame bbox.
# Usage: python capscan.py <key> [--top]  -> work/capscan_<key>.json [{t, x0, x1, y0, y1}] (full-res px), prints a summary
import sys, json, subprocess, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
k = sys.argv[1]
W, H, FPS = 540, 960, 4
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"src/{k}.mp4", "-vf", f"fps={FPS},scale={W}:{H}", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                     capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
out = []
for i, g in enumerate(fr):
    white = g > 225
    dark = g < 50
    d = dark.copy()
    for s in (1, 2, 3):  # dilate dark by 3px
        d |= np.roll(dark, s, 0) | np.roll(dark, -s, 0) | np.roll(dark, s, 1) | np.roll(dark, -s, 1)
    m = white & d
    if "--top" not in sys.argv: m[:H // 3] = False
    m[int(H * .92):] = False; m[:int(H * .05)] = False
    rows = m.sum(1)
    ys = np.where(rows >= 6)[0]
    if len(ys) == 0: out.append({"t": i / FPS}); continue
    # densest contiguous band
    best, cur = None, [ys[0], ys[0]]
    for y in ys[1:]:
        if y - cur[1] <= 4: cur[1] = y
        else:
            if best is None or rows[cur[0]:cur[1] + 1].sum() > rows[best[0]:best[1] + 1].sum(): best = cur[:]
            cur = [y, y]
    if best is None or rows[cur[0]:cur[1] + 1].sum() > rows[best[0]:best[1] + 1].sum(): best = cur
    y0, y1 = best
    if y1 - y0 < 12 or rows[y0:y1 + 1].sum() < 150: out.append({"t": i / FPS}); continue
    xs = np.where(m[y0:y1 + 1].sum(0) > 0)[0]
    out.append({"t": i / FPS, "x0": int(xs[0]) * 2, "x1": int(xs[-1]) * 2, "y0": int(y0) * 2, "y1": int(y1) * 2})
json.dump(out, open(f"work/capscan_{k}.json", "w"))
hit = [o for o in out if "y0" in o]
if hit:
    a = np.array([[o["x0"], o["x1"], o["y0"], o["y1"]] for o in hit])
    print(k, f"{len(hit)}/{len(out)} frames with caption",
          "x0 min", a[:, 0].min(), "x1 max", a[:, 1].max(), "y0 p5/med/min", np.percentile(a[:, 2], 5), np.median(a[:, 2]), a[:, 2].min(),
          "y1 med/p95/max", np.median(a[:, 3]), np.percentile(a[:, 3], 95), a[:, 3].max())
