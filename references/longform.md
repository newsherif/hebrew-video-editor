# Long-form talking head: tutorials, VSLs, YouTube (1920x1080, 25fps)

Built from two approved films (17 and 28.5 minutes). Project in `<name>/`, heavy work files in the sibling `<name>-work/`.

## Steps

```bash
# per source n: RAW/n.mp4
ffmpeg -v error -y -i RAW/1.mp4 -ac 1 -ar 16000 ../<name>-work/s1.wav
python tools/tr.py ../<name>-work/s1.wav ../<name>-work/t1.json > ../<name>-work/t1.txt     # background
python tools/vad.py
# read the transcript, write <name>-work/drops.json {"1": [[from,to],...]} and, for guided imagery, calm.json
python tools/edl.py
python tools/aroll.py assets/aroll.mp4 60        # 60s test first, then without the number
python tools/mapw.py > ../<name>-work/out_lines.txt
```

`tools/wr.py t1.json 340:370` prints words with exact times for choosing a drop. After the full aroll, transcribe it again and read around every splice.

1. **Storyboard and a 90 second opening sample** for style approval, then the whole film.
2. While reading the transcript, mark strong 30-90s moments for reels. Build them right after the long film, while everything exists: raw or 1080p aroll, never cropped from the finished landscape film.
3. Graphics: `tools/build.py` is the generator and `tools/scenes.py` the scene list (demo text: replace all of it). Helpers: `scene`, `kw` (keyword card), `bh` (text behind the speaker), `window` (speaker in a frame), `full`, `card`, `chap`, `rows`, `punch`, `push`, `E` (element timed to its word). Colours are at the top of build.py and in the kit CSS. Vary scenes: diagrams, bars, counters, before/after, struck-out text.
4. Sound effects: copy from the `media-use` skill (`audio/assets/sfx/*.mp3`, Pixabay licence) to `assets/sfx/`.
5. Review room, one round of notes, approval, render, verify.

## Look ("cinematic v2")

- **Hook, first 20s**: starts on the first word; something changes every 2-3s in the first 15s; every number, result or promise appears big, in sync.
- **Pace**: a punch-in every 8-12s (1.0 <-> 1.08-1.18). Slow push or hard cut to close-up on punchlines. Nothing static for more than 5-7s.
- **Keywords, not full captions**: 2-4 words of kinetic type.
- **Explain visually**: diagrams, tables and before/after that build step by step with the speech. A tool or site that is mentioned gets a screen shot with a spotlight.
- **Chapter cards** 1-1.5s between topics.
- Alternate right side, left side and full-screen scenes. In full-screen scenes the speaker shrinks into a rounded window. When a graphic is on one side, the speaker moves to the other.
- After Effects feel: flip, rise, zoom, skew, drop, spin, wipe. A different entrance each scene.
- **Text behind the speaker**: `npx --yes hyperframes@0.10.61 remove-background seg.mp4 -o x.webm --quality best` (about 1.4 fps), huge text between the aroll and the cutout. Cut a little wider and use data-media-start. Recut the cutouts whenever the aroll changes. Long text: "|" breaks lines; scale so it never overflows.
- **Palette = the client's brand.** Ask for their page. One accent, one dark base, one light; a warm red or coral only for problems. Default: gold #FFC83D, red #FF4B3E, ink #0E1013.

## Graphics must not come before the speech

The main complaint on a first draft: graphics 1-2s early gave away the punch. `align(text, t)` finds the words in `words_out.json` and starts the element 0.12s before its word. Multi-line cards reveal line by line. Sounds move with their element. Text that paraphrases has no match and keeps its planned time: check those by hand.

## HyperFrames traps

- Scene ids must be unique: a duplicate silently overwrites another scene.
- Several Latin words inside RTL come out in reversed order: wrap them in `dir="ltr"`, then look at a frame.
- Class names on the root page leak into scenes: prefix them. One selector, one element.
- No CSS transform on an element GSAP moves. Do not tween letterSpacing. No round line caps on dashed paths. Intended overlap needs `data-layout-allow-overlap`.
- The riser sound is audible at 0.68-5.0s: use data-media-start 2.8.
- Words in rise animations sit in nowrap spans.

## Sound

Whoosh on cards in and out, pop on keywords, riser before a stat or chapter, bass hit on big moments, chime on wins, all at 0.25-0.6. Music in chapters, one mood each, 3s crossfades: `bgm.py` with `<name>-work/bgm/sections.json`. Put the bed in the composition as `<audio id="bgm">` so it is heard in the review.

## Render

HyperFrames extracts every frame of the source video, even for a short range: 28 minutes filled 17 GB. Check free space and render in chunks of about 5 minutes (about 25 min each):

```bash
bash tools/chunk.sh 0 290 ../<name>-work/p0.mp4        # one background loop for all chunks; cut on a scene boundary
python tools/finalize.py renders/film.mp4 assets/aroll.mp4 ../<name>-work/bgm/bed.wav ../<name>-work/p0.mp4 ../<name>-work/p1.mp4
python tools/build.py                                  # no CHUNK: points the project back at the full aroll
```

- If the bed is inside the composition, take it out before the chunks: finalize.py adds it once for the whole film. Set `MUSIC_DB` to -9 plus the reviewer's volume in dB.
- finalize.py replaces 0.2s of voice at each join (chunks leave clicks). Check **every** join, picture and sound, never a sample: the two that were skipped once were the ones that clicked.
- Compare loudness to the aroll before boosting. `VOICE_DB=2.8` only if the voice really came out 3 dB low.
- A killed render can leave node running: stop only the process you started.
