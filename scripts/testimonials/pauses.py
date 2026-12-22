# Map the real pauses (audio level, not Whisper times) of each source and print the words between them.
# Usage: python pauses.py [src...]  -> work/pauses.json {src: [[start, end], ...]}
import sys, json, wave, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
SOURCES = json.load(open("work/sources.json", encoding="utf8"))
fx = json.load(open("work/fix_words.json", encoding="utf8"))
keys = sys.argv[1:] or list(SOURCES)
out = {}
for k in keys:
    w = wave.open(f"work/src_{k}.wav"); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    n = len(x) // 480; env = 20 * np.log10(np.sqrt((x[:n*480].reshape(n, 480) ** 2).mean(1)) + 1e-9)
    sp = np.percentile(env, 75); thr = sp - SOURCES[k].get("thr", 17)
    q = env < thr; P = []; i = 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if j - i >= 11: P.append([round(i/100, 2), round(j/100, 2)])
            i = j
        else: i += 1
    out[k] = P
    d = json.load(open(f"tr/{k}.json", encoding="utf8"))
    print(f"\n### {k} speech {sp:.0f} dB, floor {np.percentile(env,3):.0f}")
    pi = 0; line = []; st = 0
    for i, q_ in enumerate(d):
        mid = (q_["start"] + q_["end"]) / 2
        while pi < len(P) and P[pi][1] <= mid + .02:
            if line: print(f"{line[0][0]}-{line[-1][0]}", " ".join(t for _, t in line), f"  || {P[pi][0]}-{P[pi][1]} ({P[pi][1]-P[pi][0]:.2f})")
            else: print(f"      || {P[pi][0]}-{P[pi][1]} ({P[pi][1]-P[pi][0]:.2f})")
            line = []; pi += 1
        line.append((i, fx.get(k, {}).get(str(i), q_["text"])))
    print(f"{line[0][0]}-{line[-1][0]}", " ".join(t for _, t in line), "|| END", d[-1]["end"], "file", round(n/100, 2))
json.dump(out, open("work/pauses.json", "w"))
