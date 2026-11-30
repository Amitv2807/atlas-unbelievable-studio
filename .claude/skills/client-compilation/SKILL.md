---
name: client-compilation
description: Make client videos in the "funny moments" compilation style (e.g. "Barack Obama Has ZERO Filter"): real footage cut into clips of 5 s or less, narrator lines between them, yellow phrase captions, tilted quote text, emoji pops, red circles + name labels, black-and-white freezes, cards on white, SFX and music, rendered 1440p/24 Mbps. Use when the owner says a client wants a video like a reference, sends a client script/VO, or asks for a sample/compilation of a person or event.
---

# Client compilations

Kit: `tools/compilation/` · worked example: `clients/obama-sample/` (30 s sample, rebuilt with one command).
Client work is not Atlas Unbelievable content: no channel branding, but keep the owner's quality bar (1440p, 24 Mbps, −14 LUFS, TP ≤ −1).
Don't upload or publish anything; deliver files (chat for short samples, Drive via `tools/drive_upload.sh` for long ones).

## 0. Footage rules (say this to the owner when it comes up)
- There is no "under 5 seconds = fair use" rule, and Content ID matches short clips. Keeping clips ≤ 5 s is the client's style rule; the
  builder enforces it (`max_clip` in project.json).
- Safe sources: **public-domain US-government video** (White House, NASA, military, Congress' own feeds), Wikimedia Commons PD/CC0/CC BY(-SA).
  Talk shows, news networks and C-SPAN are copyrighted: use them only if the client supplies them and takes responsibility.
- No AI-generated footage of real people and no cloned voices of real people. A placeholder narrator (Kokoro) is fine until the client's VO arrives.
- Log every source in `PROJECT/credits.md` (fetch_commons.py writes it) and give the credit line to the owner.

## 1. Study the reference video
- `.venv/bin/python -I tools/compilation/ref_frames.py URL clients/NAME/ref` → storyboard grids (one frame per ~10 s over the whole video).
  Read them and list: caption style, overlays, grades, layouts, pacing. That is how the effect vocabulary below was built.
- YouTube blocks video downloads and playback from cloud sessions ("Sign in to confirm you're not a bot"), even with
  yt-dlp + the bgutil PO-token plugin and in headless Chromium. Don't loop on it; storyboards and metadata still work.
  For motion detail ask the owner to upload the reference (Drive/chat), then pull frames with ffmpeg.
- NexLev's watch/frames tools need a paid plan; TubeAlfred may be out of credits.

## 2. Set up the project
`clients/NAME/project.json` (copy the sample): `sources`, `commons`, `music`, `fix`, `items`. Footage goes in `clients/NAME/src/` (gitignored).
- Find PD footage: `python3 -I tools/compilation/find_commons.py "obama correspondents dinner"` (title, length, licence).
- Download + transcribe: put `"commons": {"v1": "File:....webm"}` in project.json, then
  `.venv/bin/python -I tools/compilation/fetch_commons.py clients/NAME` (720p transcode first; Commons rate-limits originals with 429/Retry-After 600 on cloud IPs).
- Client-supplied files: copy to `src/`, then `ffmpeg -i src/v4.mp4 -ac 1 -ar 16000 /tmp/x.wav && .venv/bin/python -I tools/transcribe.py /tmp/x.wav src/v4.words.json`.

## 3. Narration
- Client VO (normal): `.venv/bin/python -I tools/compilation/vo.py split clients/NAME client_vo.mp3` → `vo/n01.wav …` + `vo/index.txt` (text of each piece).
- Sample without VO: write `vo/lines.json` `{"n1": ["am_michael", 1.08, "text"]}` → `vo.py tts clients/NAME`.

## 4. Pick the moments
`python3 -I tools/compilation/moments.py clients/NAME v2 [--from 200 --to 400] [--grep turkey]` prints timed sentences and `[LAUGH 6.7s]` gaps.
- A clip = setup + punchline, ≤ 5 s; start ~0.1 s before the first word, end in the laugh. Split long jokes into two clips.
- Laughter gaps = b-roll under narrator lines (reaction, no lip movement). Check frames for lower-third titles / end cards before using them.
- Keep it light: avoid partisan attack jokes unless the client's script asks for them.

## 5. Look (per item in project.json)
- Camera: `zoom [z0,z1]` slow push, `cx`/`cy` anchor (cy 0.1 keeps heads in frame on close zooms), punch-in at `hit_at` s (default 60% of a clip; `"hit": false` to disable).
- `"cards": [{"src","in","at"}×3]` on a narrator item: clips pop in as shadowed cards on white, then the camera pushes into the card whose src = the item's src (opening montage).
- `fx` list (times relative to the item):
  `bw` (`freeze: true` holds the frame) · `vignette` · `shake` · `flash` ·
  `circle {x,y,r}` red ring that follows the camera (x,y = fraction of source frame) ·
  `label {text,x,y,size,rot}` yellow name/callout · `quote {text,…}` big tilted yellow quote in “ ” for the key line (y ≈ 0.12 keeps it off heads) ·
  `emoji {e,x,y,size,rot}` (Noto Color Emoji).
- `sfx [{"f": "hit.wav", "at": 4.45, "db": -5}]` from `sfx/`; a soft whoosh is added on every cut automatically.
- Captions are automatic: yellow 1–5-word phrases from the transcript (`nocap: true` when a quote shows the same words). Fix mishearings in `fix`.
- Reference grammar (Blooper-Verse style): punchline → B&W freeze + 😂 + hit; key line → tilted quote; people → red circle + name label;
  narrator beats over reaction b-roll; cards on white for montages; end on the biggest moment.

## 6. Check and render
- Previews: `python3 -m http.server 8790 --bind 127.0.0.1 --directory . &` then
  `.venv/bin/python -I tools/compilation/timeline.py clients/NAME && python3 -I tools/compilation/frames.py clients/NAME &&
   node tools/compilation/stills.js clients/NAME /tmp/sheet.jpg 1,5,9,…` and look at the sheet (text on faces? circles on target?).
- Render: `bash tools/compilation/render.sh clients/NAME clients/NAME/out/NAME.mp4` (≈ 6 s of render per second of video on 4 cores;
  1440p frames take ~27 MB per video second while capturing; for videos over ~10 min render in parts or free disk first).
- It prints loudness (target −14 LUFS, TP ≤ −1.5) and frame checks. Look at a few frames of the final file before sending.

## 7. Deliver
Short samples: SendUserFile. Long videos: `tools/drive_upload.sh` (needs a fresh OAuth Playground token saved as a network secret for www.googleapis.com).
Send the credits table with it. Nothing gets uploaded to YouTube or social accounts without the owner's go-ahead.
