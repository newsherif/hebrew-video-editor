# Transcribe short source clips to test a cut point. Usage: python trclip.py <key>:64.5:69.13 ...
import sys, subprocess, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cpu", compute_type="int8")
for c in sys.argv[1:]:
    k, s, e = c.split(":")
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", s, "-to", e, "-i", f"work/src_{k}.wav", "-af", "apad=pad_dur=0.8", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    r, _ = m.transcribe(np.frombuffer(b, np.int16).astype(np.float32) / 32768, language="he", beam_size=5, condition_on_previous_text=False)
    print(c, " ".join(x.text.strip() for x in r), flush=True)
