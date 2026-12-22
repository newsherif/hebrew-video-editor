# Vertical reels and ads (1080x1920, 30fps)

Approved on 25+ delivered videos. `NN` = video number (`01`), variants `01a`, `01b`, speed versions `s12`. Run from the project folder.

## Steps

```bash
mkdir -p work/01
ffmpeg -v error -y -i RAW/1.mp4 -ac 1 -ar 16000 work/01/a.wav
python tools/tr.py work/01/a.wav work/01/words.json > work/01/tr.txt       # background; about 3-4x the clip length on CPU
python tools/cut.py 01                                                    # -> project/01/assets/aroll.mp4, work/01/edl.txt
ffmpeg -v error -y -i project/01/assets/aroll.mp4 -ac 1 -ar 16000 work/01/out.wav
python tools/tr.py work/01/out.wav work/01/words_aroll.json > work/01/tr_out.txt
# write work/01/sents.txt (+ fix.json, zoom.json)
python tools/music.py 01 <track> [<track> ...]
python tools/build.py 01 && python tools/check_captions.py 01              # must say 0 mismatches
# review room -> approval
npx --yes hyperframes@0.10.61 render project/01 --output renders/<name>.mp4 --crf 18      # 3-6 min
python tools/verify.py renders/<name>.mp4 project/01/assets/aroll.mp4 work/01/sheet.jpg
```

1. **Alternative hooks.** A raw may open with 2+ openings doing the same job, often ending in the same sentence. They are not retakes: each becomes its own video with the shared body. Ask which sentences form each hook before building. Per variant copy `a.wav` and `words.json` to `work/01a/` and put the other hook in its `drops.json`.
2. **Retakes** go in `work/01/drops.json`: `[[from, to], ...]` in raw seconds. Start a drop about 0.12s before the unwanted sound (cuts are padded 0.08 / 0.12). When adding a drop keep the earlier ones. Whisper smears word starts by about 0.3s: check the level before cutting between two close words.
3. `edl.txt` is a map, not proof: the first word of a segment is often missing there while present in the audio. The second transcript is the proof, and caption times come from it.
4. **`sents.txt`**: the cut transcript, one short sentence per line, split **by meaning** (2-11 words), final spelling, no punctuation, numbers as digits. The word count must equal the transcript's; build.py stops if not.
   - Same number of words, different spelling: just write it right in sents.txt.
   - One Whisper word that is really several, or an extra word: `work/01/fix.json`, e.g. `{"ללאוף": "לה לעוף", "מאות": ""}`. It applies to every occurrence in the video.
   - An error that keeps coming back: add it to `tools/fix.json`.
   - "all in" is written as two words and stays one unit.
5. `work/01/style.json` or `tools/style.json`: `{"title": "...", "zoom": "rhythmic"}`.

## Captions (the user's choice)

White Rubik 800, 118px, thin black outline 7px, **one word at a time**, centred on the chest under the face (y 1190), no background, tiny 0.94 -> 1 scale-in. A word under 0.1s rides with the next. All in build.py already.
An earlier approved look, only if asked for: several words on screen, white with dark outline, the spoken word turns yellow (#FFC23D).

## Camera

- `"rhythmic"` (default, the ad series): a small zoom change at every sentence, 1.0-1.12, 0.3s, plus a slow push. "Rhythmic but not much".
- `"calm"`: when they ask for few or subtle moves. Changes only at the sentences in `zoom.json`, about every 8-10s, up to 1.10. Choose them by meaning: in on punchlines, warnings and conclusions, back out when a new topic starts. Example: `{"2": 1.06, "6": 1.0, "10": 1.09}`. Numbers are sents.txt lines.
- No other animation unless asked.

## Faster speech

`python tools/speed.py 01 1.2` makes `s12` (pitch kept, captions and zoom follow). Then `music.py s12 ...`, `build.py s12`, `check_captions.py s12`. If the person is unsure, build 1.2 and 1.3 and open both rooms. 1.2 was the one approved; at 1.3 movements start to look hurried.

## Split screen (when asked for an animation on top)

`work/01/split.json`: `{"end": 8.8, "src": "assets/x.mp4", "videoTop": -110, "capY": 1060}`. Animation in the top half, speaker in the bottom half, captions **above** his head, then it opens to full screen. Realistic 3D was approved; a flat SVG drawing was called childish.

Full-screen interludes that explain what is said (dark warm background, amber #FFC23D dots and lines) were also approved, and it is fine for the face to disappear for moments. Dots over the face were rejected as boring.

## Several videos

- "By the same instructions" / "no review" = work alone to the end: cut, captions, music chosen by you, verify, deliver.
- Never the same track in two consecutive videos. Log what was used in `music_usage.json`.
- Two renders may run in parallel, not more.
