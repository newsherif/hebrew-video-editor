# Transcribe a 16k mono wav with word times. Usage: python tr.py in.wav out.json > lines.txt
import sys;sys.stdout.reconfigure(encoding="utf-8")
import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("large-v3",device="cpu",compute_type="int8")
import wave,numpy as np
wf=wave.open(sys.argv[1]);a=np.frombuffer(wf.readframes(wf.getnframes()),np.int16).astype(np.float32)/32768
segs,_=m.transcribe(a,language="he",word_timestamps=True,vad_filter=True,beam_size=5)
out=[]
for s in segs:
    print(f"{s.start:.2f}-{s.end:.2f} {s.text}",flush=True)
    for w in s.words: out.append({"text":w.word.strip(),"start":round(w.start,3),"end":round(w.end,3),"p":round(w.probability,2)})
json.dump(out,open(sys.argv[2],"w",encoding="utf8"),ensure_ascii=False,indent=0)
