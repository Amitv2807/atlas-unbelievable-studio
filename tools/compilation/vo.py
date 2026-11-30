"""Narration for a client compilation. Two modes, both write PROJECT/vo/<id>.wav + <id>.words.json:

  Client voiceover (normal case): split the client's VO file into one piece per sentence (or per paragraph marker)
    python -I tools/compilation/vo.py split PROJECT client_vo.mp3 [--gap 0.6]
    -> vo/n01.wav, vo/n02.wav ... and vo/index.txt listing each piece's text; use "vo": "n01" in project.json items.

  Placeholder AI voice (sample before the client's VO exists; Kokoro, local and free):
    python -I tools/compilation/vo.py tts PROJECT        reads PROJECT/vo/lines.json {"n1": ["am_michael", 1.08, "text"], ...}

  python -I tools/compilation/vo.py warm               download/cache Whisper + Kokoro models (setup does this)
"""
import sys, os, json, subprocess
import numpy as np, soundfile as sf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
mode = sys.argv[1]

def kokoro_pipeline():
    # espeak-ng (Kokoro's fallback phonemizer) silently exits when its data path is longer than ~160 characters,
    # which happens when the project sits in a deeply nested folder. Use a short copy of the data in that case.
    import espeakng_loader, shutil, tempfile
    d = espeakng_loader.get_data_path()
    if len(d) > 120:
        short = os.path.join(os.path.expanduser("~"), ".atlas-espeak-data")
        if len(short) > 120: short = os.path.join(tempfile.gettempdir(), "atlas-espeak-data")
        if not os.path.exists(os.path.join(short, "phontab")): shutil.copytree(d, short, dirs_exist_ok=True)
        espeakng_loader.get_data_path = lambda: short
    from kokoro import KPipeline
    return KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")

if mode == "warm":
    from faster_whisper import WhisperModel; WhisperModel("small.en", device="cpu", compute_type="int8")
    p = kokoro_pipeline(); n = sum(len(x[2]) for x in p("Ready.", voice="am_michael")); print("models ready", n > 0); sys.exit(0)
P = os.path.abspath(sys.argv[2]); V = f"{P}/vo"; os.makedirs(V, exist_ok=True)

def words(path):
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
    segs, _ = m.transcribe(path, word_timestamps=True, beam_size=1)
    return [[x.word.strip(), round(x.start, 2), round(x.end, 2)] for s in segs for x in s.words]

def trim(path):  # strip leading/trailing silence
    tmp = path + ".t.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse", tmp], check=True); os.replace(tmp, path)

if mode == "tts":
    lines = json.load(open(f"{V}/lines.json")); p = kokoro_pipeline()
    for k, (voice, speed, text) in lines.items():
        a = np.concatenate([np.asarray(x[2]) for x in p(text, voice=voice, speed=speed)])
        sf.write(f"{V}/{k}.wav", a, 24000); trim(f"{V}/{k}.wav")
        json.dump(words(f"{V}/{k}.wav"), open(f"{V}/{k}.words.json", "w")); print(k, round(sf.info(f"{V}/{k}.wav").duration, 2), "s")
elif mode == "split":
    src = sys.argv[3]; gap = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.6
    wav = f"{V}/_full.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "48000", wav], check=True)
    W = words(wav); json.dump(W, open(f"{V}/_full.words.json", "w"))
    pieces, cur = [], []
    for i, w in enumerate(W):  # cut after sentence ends followed by a pause
        cur.append(w); nxt = W[i + 1][1] if i + 1 < len(W) else 1e9
        if w[0][-1:] in ".?!" and nxt - w[2] >= gap * 0.5 or nxt - w[2] >= gap * 2: pieces.append(cur); cur = []
    if cur: pieces.append(cur)
    a, sr = sf.read(wav); idx = []
    for j, pc in enumerate(pieces, 1):
        t0 = max(0, pc[0][1] - 0.06); t1 = pc[-1][2] + 0.12; k = f"n{j:02d}"
        sf.write(f"{V}/{k}.wav", a[int(t0 * sr):int(t1 * sr)], sr)
        json.dump([[x, round(s - t0, 2), round(e - t0, 2)] for x, s, e in pc], open(f"{V}/{k}.words.json", "w"))
        idx.append(f"{k}\t{t1 - t0:5.2f}s\t" + " ".join(x[0] for x in pc))
    open(f"{V}/index.txt", "w").write("\n".join(idx) + "\n"); print("\n".join(idx))
