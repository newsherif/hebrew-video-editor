# Silero VAD per source: <project>-work/s<n>.wav (16k mono) -> vad<n>.json
import sys,json,wave,os,re,numpy as np
from faster_whisper.vad import get_speech_timestamps, VadOptions
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"; W = P[:-1] + "-work/"
for k in sorted(int(m.group(1)) for f in os.listdir(W) if (m:=re.fullmatch(r"s(\d+)\.wav",f))):
    wf=wave.open(f"{W}s{k}.wav");a=np.frombuffer(wf.readframes(wf.getnframes()),np.int16).astype(np.float32)/32768
    ts=get_speech_timestamps(a,VadOptions(threshold=0.5,min_silence_duration_ms=150,speech_pad_ms=0,min_speech_duration_ms=120))
    sp=[(t["start"]/16000,t["end"]/16000) for t in ts]
    json.dump(sp,open(f"{W}vad{k}.json","w"))
    print(k,len(sp),round(sum(e-s for s,e in sp),1))
