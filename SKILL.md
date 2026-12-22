---
name: hebrew-video-editor
description: "Edits Hebrew talking-head videos end to end in one consistent, tested style: vertical reels and paid ads, long YouTube / VSL / tutorial videos, and client testimonial supercuts. Cuts mistakes, retakes and silences, adds captions, zooms, graphics and music, opens a browser review room and renders only after approval. Use whenever the user gives raw video or asks to edit one ('תערוך', 'סרטון', 'רילס', 'מודעה', 'כתוביות', 'לחתוך שתיקות', 'VSL', 'הדרכה', 'המלצות'), or to change an edit made this way."
---

# Hebrew video editor

One method, three kinds of video. Read this file fully, then the reference for the job:

| Job | Read |
|---|---|
| Vertical reel / ad / a series of them, one speaker | [references/reels.md](references/reels.md) |
| Landscape long-form: tutorial, VSL, YouTube | [references/longform.md](references/longform.md) |
| Supercut of several client testimonials | [references/testimonials.md](references/testimonials.md) |
| Any music, any render check | [references/music-and-delivery.md](references/music-and-delivery.md) |
| Opening the review room, handling notes | [references/review-room.md](references/review-room.md) |

`SKILL` below = the folder this file is in. `python` may be `python3` on a Mac.

## Start

1. First time on a computer: `python SKILL/scripts/doctor.py`. Fix what it lists as MISSING (ask before installing). It needs a real computer with a disk and a browser: in a claude.ai chat without one, say so and stop.
2. Look at the raw files: `ffprobe` (size, fps, length) and one frame. Check for captions already burned in.
3. `python SKILL/scripts/new_project.py reels|longform|testimonials <folder>` creates the folders and copies the tools into `<folder>/tools`. Edit the copies there, never the skill. **Copy** raws into `RAW/` as `1.mp4`, `2.mp4`...; do not move or rename the person's originals.
4. HyperFrames (HTML to video) does the preview and the render. Its own skills (`hyperframes`, `hyperframes-core`, `hyperframes-animation`, `hyperframes-keyframes`) are the source for its rules. The tested version is 0.10.61: always call `npx --yes hyperframes@0.10.61 ...`, so results match between computers.

## Talking to the person

- Every line they see is in Hebrew, including one-line notes between tool calls. Paths and tool names stay as they are. Short and direct.
- Never use an em dash, anywhere. Plain hyphen only.
- Say what is running and roughly how long it takes; say when it is done.
- Separate what was verified (measured, frames looked at) from what was not. Nobody watched the video end to end unless they did.
- One round of questions at the start, only for what changes the edit: target length, other versions wanted (reels from a long video, faster speech), brand colours or a page to take them from, spelling of names. If the brief already answers it, start.
- Ask for all notes in one list. Each round costs a re-cut and a check.

## Rules for every video

**Content**
- Never change what the speaker said without asking. What sounds like a slip may be right ("השאלה הרביעית והאחרונה" was correct). Never drop content just to reach a length: content beats length.
- Caption edits typed by the reviewer are kept exactly, even when they differ from the audio or break a style rule. Mention the conflict in one line.

**Cutting**
- Zero dead air: the first frame starts on the first word, silences are removed, max gap about 0.15s (0.45s in calm guided passages).
- **Retakes. The question is: did the speaker stop?**
  - Stopped, then said the same sentence again (even with one or two words changed): cut the earlier attempt, keep the last complete one.
  - Kept talking and repeated or re-angled the idea: it is emphasis, keep it.
- Whisper hides mistakes. On a whole file it merges a restarted phrase into one, its word times drift up to 1s, it completes clipped words, and it invents words ("תודה", "אז", "יש") on silence. So:
  1. Transcribe the raw, cut, then **transcribe the cut audio again** and read all of it.
  2. Read the text around every cut. Look for a leftover word, a half word, a false start before a restart, a sentence said twice.
  3. Where there is a pause plus a short burst before a word, or two neighbouring phrases start alike, or a kept piece is shorter than about 1s: run `tools/trclip.py` on that stretch alone.
  4. When a lone word and the audio level disagree, trust the level.
- Check the first and the last word of the video separately. The opening word is the easiest to clip.
- A clean raw is possible. Do not invent cuts.

**A/V sync**
- Never concat clips that each hold video and audio: it drifts (1.8s in 17 minutes). Video-only segments with cumulative frame counts, exact WAV segments, joined separately, then muxed. The tools do this; keep it that way.

**Voice**: louder, clear, "cinematic": the filter chain in `cut.py` / `aroll.py`, two-pass loudnorm to -14 LUFS.

**Text on screen**
- No punctuation. Numbers as digits (שמונה שנים -> 8 שנים, שלוש מאות -> 300, את כל החמש -> את כל ה-5, חמישים אחוז -> 50%). Ordinals and idioms stay words (החמישי, אחד הדברים). A vague amount stays a word (מאות פגישות).
- Latin words get `dir="ltr"`. Fonts: Rubik, Frank Ruhl Libre for quotes and cards, always from local files.
- Graphics and captions never appear before the word is spoken.
- Graphics that look flat or childish are rejected: realistic and impressive, or none. Add graphics only when the kind of video calls for them or the person asked.

**Rights**: every video may become a paid ad on Meta, YouTube or TikTok. Use only music, sound and footage licensed for that. See the music reference.

**Review before render**: every edit goes through the review room. Render only after the person clicks "מאשר לרינדור". The exception is when they said to work without review.

**Files**
- Never delete or overwrite anything in `renders/`. Move an old version to `work/`, or write a new name.
- Keep raw, aroll and project until every version is delivered. Without them any change is a full rebuild. Before deleting: look, state size and what is lost, get a clear yes, and suggest saving the final file elsewhere first.
- Stop only servers you started. The review server finds a free port by itself.

## Flow

raw -> transcribe -> cut -> transcribe the cut and read it -> captions / graphics -> music -> review room -> notes -> approval -> render -> `verify.py` + look at the sheet -> give the full path, what was checked, what was not.

When the person corrects you or approves something new, save it to your memory if you have one, and offer to add it to this skill so other computers get it too.
