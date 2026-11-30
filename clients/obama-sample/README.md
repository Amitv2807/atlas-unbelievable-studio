# Obama compilation sample (client pitch, Nov 2026)

30-second sample in the style of "Barack Obama Has ZERO Filter and It's HILARIOUS" (Blooper Verse), made before the client's script/VO arrived.
Every clip ≤ 5 s, public-domain White House footage, placeholder Kokoro narration (`vo/lines.json`).

Rebuild from a fresh session (after `bash setup/setup.sh`):

    .venv/bin/python -I tools/compilation/fetch_commons.py clients/obama-sample   # downloads src/v1-v3 (transcripts are committed)
    bash tools/compilation/render.sh clients/obama-sample clients/obama-sample/out/sample.mp4

Credit line: Footage: The Obama White House (public domain), via Wikimedia Commons. Music: YouTube Audio Library. Emoji: Noto Color Emoji (OFL).
