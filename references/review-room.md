# Review room

The person watches the edit live in the browser, before any render: a storyboard card per sentence or scene, a note box on each, on-screen text they can edit, track picker, volume slider, "שלח הערות ל-Claude" and "מאשר לרינדור".

## Open
Run both in the background:
```bash
node SKILL/review/server.mjs <project-dir>          # prints REVIEW_READY http://localhost:<port>/ - give exactly that address
node SKILL/review/wait.mjs <project-dir>            # exits when they send notes or approve
```
- The first free port from 4800 is used. Several versions = one server and one wait each.
- `<project-dir>` holds `index.html`. `review/config.json`: `{"title", "words": "review/words.json", "music": [{"name", "src"}], "musicPick", "musicVolume"}`. The build scripts write it. Give every clip a readable Hebrew `data-label`.
- Typed notes are saved at once but reach you only when a button is clicked. If they say they wrote something, read `review/review.json`.
- Replaced a media file under the same name: they need Ctrl+Shift+R (Mac: Cmd+Shift+R).

## A round of notes
`review/review.json`: `status` editing / submitted / approved, `general`, `comments` per card, `textEdits`.
1. Do the general note and every comment with `state: "open"` in one pass. `[0:12.4]` at the start of a note is the exact moment meant.
2. **Before any rebuild, port `textEdits` with `ported: false`** into the source (reels: that line in `sents.txt`), then set `ported: true`. A rebuild erases what was not ported.
3. Per comment write `state: "done"` and a one-line Hebrew `reply`; general answer in `generalReply`. Not done: leave it open and say why. Never edit the person's text.
4. `status: "editing"`, `round` + 1, tell them it is ready at the same address, start wait.mjs again.

## Approved
Port remaining text edits, check that index.html has their track and volume, render, verify, stop the servers you started. A change after approval returns the status to editing: do not render then. To reopen a delivered video set status to editing and raise the round.
