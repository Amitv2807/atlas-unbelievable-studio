"""Vertical Shorts that wrap a finished landscape episode (no re-layout of the episode needed).
Each Short = big hook on top, the episode's own scenes live in the middle (iframe, 16:9, sharp at 1440p),
word-by-word captions below, blurred backdrop, end card. Audio is cut from the episode mix.

python make_shorts_wrap.py PLAN.json EP_URL_PATH WORDS.json MIX.wav OUT_DIR
  PLAN.json: [{"id": 1, "hook": ["LINE ONE", "LINE TWO"], "segs": [[from_s, to_s], ...]}, ...]
             a segment starts at the first word starting at/after from_s and ends 0.35 s after the last word ending before to_s.
  EP_URL_PATH: the episode page as served from the repo root, e.g. /engine/ep2/index.html
Serve the repo root on :8766, then render each Short with
  URL=http://127.0.0.1:8766/<OUT_DIR>/sNN/index.html SIZE=1080x1920 tools/render_upload.sh 0 DUR OUT_DIR/sNN/audio.wav OUT.mp4 60
"""
import json, os, re, sys, subprocess
plan_p, ep_url, words_p, mix, outd = sys.argv[1:6]
PLAN = json.load(open(plan_p)); WORDS = json.load(open(words_p))
FIX = {"AIData": "AidData", "straights.": "straits.", "response.": "Response."}

def snap(a, b):
    ws = [w for w in WORDS if w[1] >= a - 0.05 and w[2] <= b - 0.02]
    return round(ws[0][1] - 0.05, 2), round(ws[-1][2] + 0.35, 2), ws

def tokens(ws):
    """merge transcript artefacts: '-thirds', '%', ',000', '.S.' attach to the previous word"""
    out = []
    for w, s, e in ws:
        w = FIX.get(w, w)
        if out and (w.startswith("-") or w in ("%", "%.", "%,") or re.match(r"^[,.][0-9A-Z]", w)):
            out[-1] = [out[-1][0] + w.replace(" ", ""), out[-1][1], e]
        else:
            out.append([w, s, e])
    return out

TPL = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "short_wrap.html")).read()
for sh in PLAN:
    sid = f"s{sh['id']:02d}"; d = os.path.join(outd, sid); os.makedirs(d, exist_ok=True)
    segs, caps, t0 = [], [], 0.0
    for a, b in sh["segs"]:
        s, e, ws = snap(a, b)
        for w, ws_, we in tokens(ws):
            caps.append([w, round(t0 + ws_ - s, 3), round(t0 + we - s, 3)])
        segs.append([s, e, round(t0, 3)]); t0 += e - s
    dur = round(t0 + 1.8, 2)  # 1.8 s end-card tail after the last word
    # caption chunks: up to 3 words, break after punctuation
    chunks, cur = [], []
    for c in caps:
        cur.append(c)
        if len(cur) == 3 or re.search(r"[.,?!]$", c[0]):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    cfg = {"id": sid, "hook": sh["hook"], "segs": segs, "dur": dur, "chunks": chunks, "ep": ep_url}
    open(os.path.join(d, "index.html"), "w").write(TPL.replace("/*CFG*/null", json.dumps(cfg)))
    parts = []
    for k, (s, e, _) in enumerate(segs):
        p = os.path.join(d, f"part{k}.wav"); parts.append(p)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", mix, "-af",
                        "afade=t=in:d=0.06,afade=t=out:st=%f:d=0.12" % (e - s - 0.12), p], check=True)
    inp = sum([["-i", p] for p in parts], []); n = len(parts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", "".join(f"[{k}]" for k in range(n)) +
                    f"concat=n={n}:v=0:a=1,apad=pad_dur=1.8,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.8:level=false,afade=t=out:st={dur-0.6}:d=0.6",
                    "-ar", "48000", "-c:a", "pcm_s16le", os.path.join(d, "audio.wav")], check=True)
    for p in parts: os.remove(p)
    print(sid, f"{dur:.1f}s", " / ".join(sh["hook"]), "| segs", [(s, e) for s, e, _ in segs])
