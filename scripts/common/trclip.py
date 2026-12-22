# Transcribe short stretches alone, without context - shows repeats and fragments that a full transcript hides.
# Usage: python trclip.py FILE 12.3:15.8 [40:44.2 ...]
import sys, subprocess, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel
m = WhisperModel("large-v3", device="cpu", compute_type="int8")
for c in sys.argv[2:]:
    s, e = c.split(":")
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", s, "-to", e, "-i", sys.argv[1], "-af", "apad=pad_dur=0.8", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    r, _ = m.transcribe(np.frombuffer(b, np.int16).astype(np.float32) / 32768, language="he", beam_size=5, condition_on_previous_text=False)
    print(c, " ".join(x.text.strip() for x in r), flush=True)
