# Studio status (handoff for new chats) — updated 2 Dec 2026

Read this at the start of a new chat, then CLAUDE.md and the matching skill.

## Atlas Unbelievable channel
- **Episode 2 "Trapped by the Map"** (22:22): finished. Upload file (1080p, 9 Mbps) is in Google Drive:
  https://drive.google.com/file/d/1VXAWeb-i7FILrudHwtlW8UsvlEiNS8D2/view (private). Title/description/tags: `episodes/ep2-geography-trap/youtube-upload.md`.
  Thumbnails: owner uses their own "LOCKED IN" image; A/B pair `thumb/thumbnail-noway-chains.jpg` / `thumbnail-trapped-chains.jpg`.
- **Ep2 Shorts**: 8 Shorts rendered (1440×2560, 24 Mbps; files are gitignored, rebuild with the atlas-shorts skill), upload sheet
  `episodes/ep2-geography-trap/shorts/youtube-shorts.md`. Designed thumbnails for s06–s08; s01–s05 still use frame grabs
  (offered to redesign them: owner hasn't answered).
- **Episode 3**: not started. From Ep3 on: render 1440p, 24 Mbps (CLAUDE.md 6b).

## Client work
- **Obama compilation sample** (`clients/obama-sample/`): 30 s sample with reference-style effects, delivered 30 Nov.
  Waiting for the client's script + voiceover to make the full video. Reference: https://www.youtube.com/watch?v=SALUEuAVehE
- Client jobs run in **local** sessions (YouTube downloads are blocked in cloud sessions). The owner only sends links, scripts and
  voiceovers; Claude runs `bash setup/bootstrap.sh` the first time on a computer and does everything else (skill `client-compilation`).

## Open decisions / loose ends
- **CLAUDE.md rule 7** still says "Altered/synthetic content = Yes (AI voice)". On 29 Nov Claude advised "No" for AI narration of
  our own script, and asked the owner to confirm changing the rule. No confirmation yet: don't change the rule without it.
- **Cloud environment network** is set to *unrestricted* (changed 30 Nov for YouTube tests). Setup now also downloads the spaCy model
  from github.com releases; if switching back to limited, add the GitHub release hosts.
- Drive uploads need a fresh OAuth Playground token (scope drive.file) saved as a network secret for www.googleapis.com; tokens last ~1 h.
