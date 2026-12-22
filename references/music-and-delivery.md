# Music and delivery

## Rights
Everything may run as a paid ad.
- **Allowed**: tracks the user downloaded from Pixabay (keep the link per track; YouTube may still raise a claim), and paid sources whose licence names digital ads (Epidemic Sound Pro, ElevenLabs Music on a paid plan).
- **Not allowed**: the HeyGen / HyperFrames music catalogue on a free plan, CapCut music (TikTok only), Meta Sound Collection outside Facebook and Instagram, any unclear source.
- No automated mass download from Pixabay. No tracks on this computer: ask the user for their music folder, or deliver without music and say so.
- API keys live in environment variables, never in files or chat.

## Choosing
Read the cut transcript, decide the mood, say it in one line:

| The message | Mood |
|---|---|
| personal, vulnerable | emotional, piano, heartfelt |
| "give it your all", call to action | motivational, epic, driving |
| provocative, challenges a belief | tense, bold, dramatic |
| teaching | calm, minimal |
| results, wins | upbeat, triumphant |

For the ad series the user prefers **epic**. Offer 3 tracks in the review room, best first; if told to choose alone, pick one.

## Level and timing
- Instrumental, truly in the background, **even level, no ducking**. `music.py` makes a bed at about -38 LUFS under a -14 voice; default volume **-2 dB** (`musicVolume` 0.794). The user moves it in the review room.
- The song ends with the video: music.py takes the **last** seconds of the track. `track.mp3@95` takes the part that ends at second 95, for reusing a track.
- Only the track or the volume changed after a render: `python tools/remix.py project/01 old.mp4 new.mp4`, seconds instead of a new render. Any change in the picture needs a render.

## Verify
`python tools/verify.py render.mp4 aroll.mp4 sheet.jpg`: lengths, loudness (about -14 LUFS, equal to the aroll), music level (about -40), sync at 5 points, contact sheet. Open the sheet and look: captions in place, right to left, nothing cut off. For any PROBLEMS line, fix and check again before delivering.

## Deliver
Full path, length, what was checked, what was not. If intermediates are large, list sizes and recommend keeping them until all versions are done.
