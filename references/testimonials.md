# Testimonial supercuts

Sentences from several clients cut together so they seem to tell one story. Up to 90 seconds, vertical, for paid ads. Run from the project folder.

## What makes a good ad

- One angle per ad (burned before, results, the process, for the undecided...). **Every sentence serves that angle.** Shorter is fine, filler is not.
- **Close every loop**: whoever states a problem also says, in the same ad, what changed.
- Every ad ends with a participant's call to action, as a complete thought. The viewer should understand to act now. The closer also appears earlier in that ad, and closes only one ad.
- **No sentence appears in two ads.** Only recommendation lines may repeat, as a closer.
- Many faces and a quick pace are liked. Longer and clear beats short without a message. Fewer ads is fine.
- Get the list of ads approved as text before building.

## Cut on real pauses

The strongest complaint so far: people cut mid-word and endings that just stop. Every piece starts and ends on a real pause in the audio and is a full sentence. There is air before the next person. The last line is a real ending, then about 1s hold and a fade. **Whisper cannot verify this**: it completes clipped words.

## Steps

1. Put sources in `src/<key>.mp4` (1080x1920, 30fps). Transcribe each to `tr/<key>.json` with `tools/tr.py`.
2. `python tools/capscan.py <key> [--top]` finds captions already burned in. Write `work/sources.json`: `{"<key>": {"box": [y0, y1], "top": false, "thr": 17}}`. `thr` = how many dB under speech count as quiet; lower it (11) for a noisy source. Burned captions are also the best check for doubtful words.
3. `work/fix_words.json`: `{"<key>": {"<word index>": "spelling"}}`, `{}` to start. Numbers as digits. `python tools/dump.py` prints every transcript with word indexes.
4. `work/ads.json`: `{"01": {"name": "...", "segs": [["<key>", first word, last word, {"a": speech start, "b": speech end}], ...]}}`.
   `cut.py` creates `work/src_<key>.wav` on its first run and pauses.py needs it, so run one ad with rough a/b first, then `python tools/pauses.py` and set every a/b on a real pause.
5. `python tools/trclip.py work/src_<key>.wav <start>:<end>` hears a piece alone.
6. `python tools/cut.py 01`, then `python tools/joincheck.py 01` (must print `problems: 0`), `python tools/trcheck.py 01` (text at every join).
7. `python tools/music.py 01 <track>`, `python tools/build.py 01`. Burned captions are hidden under one dark frosted band with our one-word captions on it. The zoom changes at every change of person.
8. `bash tools/review-all.sh` opens one page with a menu of all ads. Rooms use port 4800 + 10 x (NN-1), so stay under ad 25, and make sure those ports are free: the page expects exactly these.
9. Render only approved ads, then `verify.py`.
