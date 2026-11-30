"""Client compilation: timeline + audio mix + caption phrases.
.venv/bin/python -I tools/compilation/timeline.py PROJECT_DIR

PROJECT_DIR/project.json (see clients/obama-sample/project.json):
  sources  {"v1": "src/v1.webm", ...}        footage files (relative to PROJECT_DIR); each needs src/<key>.words.json
  music    {"file": "music/X.mp3", "ss": 1.1, "db": -21, "duck_db": -10}   (path relative to repo root)
  fix      {"whisperword": "fixed"}          caption word fixes
  max_clip 5.0                               hard limit for real-footage clips (seconds)
  items    in order:
    {"kind":"clip","src":"v2","in":12.3,"out":16.8, ...look}      real footage with its own sound
    {"kind":"vo","src":"v1","in":30.0,"vo":"n1","pad":0.3, ...}   narrator line (vo/n1.wav + vo/n1.words.json) over muted b-roll
  look keys  zoom [z0,z1], cx, cy (0..1 anchor), hit false | hit_at s, nocap, cards [...], fx [...], sfx [{"f","at","db"}]
Writes PROJECT_DIR/build/timeline_full.json and build/mix.wav (-14 LUFS, TP <= -1.5).
"""
import sys, json, os, subprocess, math
import numpy as np, soundfile as sf

P = os.path.abspath(sys.argv[1]); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
E = json.load(open(f"{P}/project.json")); FPS = E.get("fps", 30); MAXC = E.get("max_clip", 5.0)
SRC = {k: os.path.join(P, v) for k, v in E["sources"].items()}
WORDS = {k: json.load(open(os.path.splitext(v)[0] + ".words.json")) for k, v in SRC.items()}
B = f"{P}/build"; os.makedirs(B, exist_ok=True)
FIX = E.get("fix", {})
def vo_len(n): return sf.info(f"{P}/vo/{n}.wav").duration
def vo_words(n): return json.load(open(f"{P}/vo/{n}.words.json"))

t = 0.0; segs = []
for it in E["items"]:
    if it["kind"] == "clip":
        d = it["out"] - it["in"]; assert d <= MAXC + 1e-6, f"clip longer than {MAXC} s: {it}"
    else:
        d = vo_len(it["vo"]) + it.get("pad", 0.25)
    d = round(d * FPS) / FPS
    segs.append(dict(it, start=t, dur=d)); t += d
TOTAL = t
print("total", round(TOTAL, 2), "s,", len(segs), "segments")

# ---- audio (48 kHz stereo)
SR = 48000; N = int(math.ceil(TOTAL * SR)) + SR
fxb = np.zeros((N, 2)); dial = np.zeros((N, 2))
def load(path, ss=None, dur=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(dur)] if dur else []) + ["-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
def add(buf, x, at, g=1.0):
    i = int(at * SR); x = x[: max(0, len(buf) - i)]; buf[i:i + len(x)] += x * g
def match(x, target):  # RMS level match for dialogue pieces
    r = np.sqrt(np.mean(x ** 2) + 1e-12); return 10 ** ((target - 20 * np.log10(r)) / 20)
for s in segs:
    if s["kind"] == "clip":
        x = load(SRC[s["src"]], s["in"], s["dur"]); f = int(0.03 * SR)
        x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]
        add(dial, x, s["start"], match(x, -20))
    else:
        x = load(f"{P}/vo/{s['vo']}.wav"); add(dial, x, s["start"] + 0.08, match(x, -19))
        b = load(SRC[s["src"]], s["in"], s["dur"]); add(dial, b, s["start"], match(b, -38))  # room tone under the VO
SFX = os.path.join(ROOT, E.get("sfx_dir", "sfx"))
ev = list(E.get("sfx", []))
for i, s in enumerate(segs):
    if i and E.get("cut_sfx", "whoosh_soft.wav"): ev.append({"f": E.get("cut_sfx", "whoosh_soft.wav"), "t": max(0, s["start"] - 0.18), "db": E.get("cut_db", -13)})
    for h in s.get("sfx", []): ev.append({"f": h["f"], "t": s["start"] + h["at"], "db": h.get("db", -8)})
for e in ev: add(fxb, load(f"{SFX}/{e['f']}"), e["t"], 10 ** (e.get("db", -8) / 20))
m = E["music"]; mu = load(os.path.join(ROOT, m["file"]), m.get("ss", 0), TOTAL + 1)[:N]
env = np.ones(N)
for s in segs:  # duck music under real footage
    if s["kind"] == "clip": env[int(s["start"] * SR):int((s["start"] + s["dur"]) * SR)] = 10 ** (m.get("duck_db", -10) / 20)
k = int(0.12 * SR); env = np.convolve(env, np.ones(k) / k, mode="same")
add(fxb, mu * env[:len(mu), None] * 10 ** (m.get("db", -21) / 20), 0)
end = int(TOTAL * SR); fo = int(1.2 * SR); fxb[end - fo:end] *= np.linspace(1, 0.15, fo)[:, None]
sf.write(f"{B}/mix_raw.wav", (fxb + dial)[:end].astype(np.float32), SR)
def meas(af):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{B}/mix_raw.wav", "-af", af + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    return json.loads(r[r.rindex("{"):r.rindex("}") + 1])
lim = "alimiter=limit=0.79:level=disabled:attack=2:release=60,"
g = -14 - float(meas("")["input_i"])
for _ in range(4):  # gain into a fixed limiter until integrated loudness is -14
    mm = meas(f"volume={g:.2f}dB," + lim); err = -14 - float(mm["input_i"]); g += err
    if abs(err) < 0.15: break
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{B}/mix_raw.wav", "-af", f"volume={g:.2f}dB," + lim + "aresample=48000", "-ar", "48000", f"{B}/mix.wav"], check=True)
print("audio:", mm["input_i"], "LUFS, true peak", mm["input_tp"])

# ---- caption phrases (balanced chunks of <= 5 words inside each sentence)
def phrases(ws, n=5):
    sents, cur = [], []
    for w in ws:
        cur.append(w)
        if w[0][-1:] in ".?!": sents.append(cur); cur = []
    if cur: sents.append(cur)
    out = []
    for c in sents:
        kk = math.ceil(len(c) / n); sz = math.ceil(len(c) / kk); out += [c[i:i + sz] for i in range(0, len(c), sz)]
    res = []
    for i, c in enumerate(out):
        a = c[0][1]; b = c[-1][2] + 0.25
        if i + 1 < len(out): b = min(b, out[i + 1][0][1])
        res.append({"text": " ".join(x[0] for x in c).replace("- ", "-").upper(), "a": round(a, 3), "b": round(b, 3)})
    return res
for s in segs:
    if s["kind"] == "clip":
        ws = [[FIX.get(w, w), a - s["in"], b - s["in"]] for w, a, b in WORDS[s["src"]] if a >= s["in"] - 0.05 and b <= s["out"] + 0.15]
    else:
        ws = [[FIX.get(w, w), a + 0.08, b + 0.08] for w, a, b in vo_words(s["vo"])]
    s["caps"] = [] if s.get("nocap") else phrases(ws)
json.dump({"total": TOTAL, "fps": FPS, "segs": segs}, open(f"{B}/timeline_full.json", "w"), indent=1)
print("wrote", f"{B}/timeline_full.json")
