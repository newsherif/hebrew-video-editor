# Music beds for one video: the LAST <video length> seconds of each track (its natural ending lands on the last frame), about -38 LUFS, even level (no ducking), well under the voice, faded.
# Usage: python music.py 01 <track> [<track> ...]; <track>@<sec> = section ending at <sec> (not the natural ending: 1s fade-out)   -> project/<NN>/assets/music/<name>.wav
import sys, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"
NN = sys.argv[1].zfill(2) if sys.argv[1].isdigit() else sys.argv[1]
P = f"{ROOT}project/{NN}/"
AROLL = P + "assets/aroll.mp4"
os.makedirs(P + "assets/music", exist_ok=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AROLL], capture_output=True, text=True).stdout)
import re, numpy as np
def sound_end(src):   # end of audible sound (skip trailing silence)
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    db = 20 * np.log10(np.sqrt(np.convolve(a ** 2, np.ones(800) / 800, "valid")[::800]) + 1e-9)
    return (np.where(db > db.max() - 35)[0][-1] + 1) / 10
for i, arg in enumerate(sys.argv[2:], 1):
    src, _, at = arg.partition("@")
    out = P + "assets/music/" + f"{i}_" + os.path.splitext(os.path.basename(src))[0] + ".wav"
    end = float(at) if at else sound_end(src)
    fo = 1.0 if at else 0.6
    trim = f"atrim={max(0, end - dur):.3f}:{end:.3f},asetpts=PTS-STARTPTS" if end >= dur else f"aloop=loop=-1:size=2e9,atrim=0:{dur:.3f}"
    fc = (f"[0:a]{trim},apad=whole_dur={dur:.3f},acompressor=threshold=-30dB:ratio=4:attack=50:release=500,loudnorm=I=-26:TP=-9:LRA=3,aresample=48000,atrim=0:{dur:.3f},volume=-12.5dB,"
          f"afade=t=in:d=1.2,afade=t=out:st={dur - fo:.3f}:d={fo}[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[out]", "-ac", "2", "-c:a", "pcm_s16le", out], check=True)
    print("bed", out)
