# Re-transcribe cut ads (one model load) and compare with the intended words around every join.
# Usage: python trcheck.py 01 02 ...  -> work/NN/tr_cut.json + tr_cut.txt, prints the text at each join
import sys, json, os, subprocess, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
m = WhisperModel("large-v3", device="cpu", compute_type="int8")
for NN in sys.argv[1:]:
    W = f"{ROOT}work/{NN}/"
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{ROOT}project/{NN}/assets/aroll.mp4", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language="he", word_timestamps=True, vad_filter=False, beam_size=5)
    out, txt = [], []
    for s in segs:
        txt.append(f"{s.start:.2f}-{s.end:.2f} {s.text}")
        for w in s.words: out.append({"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3), "p": round(w.probability, 2)})
    json.dump(out, open(W + "tr_cut.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    open(W + "tr_cut.txt", "w", encoding="utf8").write("\n".join(txt))
    edl = json.load(open(W + "edl.json"))
    print(f"===== {NN}")
    for x in edl[1:]:
        t = x["t"]
        near = [w for w in out if t - 1.2 < w["start"] < t + 1.2]
        print(f"{t:6.2f} " + " ".join(("| " if w["start"] >= t and (not near or near[near.index(w) - 1]["start"] < t) else "") + w["text"] for w in near))
    print("FULL:", " ".join(w["text"] for w in out))
