"""Study a reference video's editing (local session: downloads it with yt-dlp; also accepts a local file).
python -I tools/compilation/ref_study.py URL_OR_FILE OUT_DIR [--every 4] [--dense 61.5-64.5]

  OUT_DIR/reference.mp4              the reference (720p is enough to read the style)
  OUT_DIR/reference.words.json       its transcript (cut rhythm vs. narration)
  OUT_DIR/overview_NN.jpg            4x4 contact sheets, one frame every --every seconds (timestamps burnt in)
  OUT_DIR/dense_A-B.jpg              every 0.1 s across a range: how one effect animates (pop speed, shake, flash, B&W)
  OUT_DIR/cuts.txt                   detected cuts and the shot lengths (pacing)
Look at the sheets and write down: caption font/colour/position, overlays, grades, transitions, clip lengths, SFX moments.
"""
import shutil, sys, os, json, subprocess, glob
src, out = sys.argv[1], os.path.abspath(sys.argv[2]); a = sys.argv[3:]; os.makedirs(out, exist_ok=True)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PY = sys.executable; YT = shutil.which("yt-dlp", path=os.path.dirname(PY)) or shutil.which("yt-dlp") or "yt-dlp"
every = float(a[a.index("--every") + 1]) if "--every" in a else 4.0
ref = f"{out}/reference.mp4"
if os.path.exists(src): ref = os.path.abspath(src)
elif not os.path.exists(ref):
    subprocess.run([YT, "--no-warnings", "--no-playlist", "-f", "bv*[height<=720]+ba/b[height<=720]", "--merge-output-format", "mp4", "-o", ref, src], check=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ref], capture_output=True, text=True).stdout)
os.chdir(ROOT)  # bundled font path below is relative to the repo root
txt = "drawtext=fontfile=tools/compilation/fx/anton.ttf:text='%{pts\\:hms}':x=8:y=h-th-8:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vf", f"fps=1/{every},scale=480:-1,{txt},tile=4x4", f"{out}/overview_%02d.jpg"], check=True)
if "--dense" in a:
    r = a[a.index("--dense") + 1]; t0, t1 = map(float, r.split("-"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t0), "-t", str(t1 - t0), "-i", ref, "-vf",
                    f"fps=10,scale=480:-1,{txt.replace('pts', 'pts')},tile=6x{int((t1 - t0) * 10 / 6) + 1}", "-frames:v", "1", f"{out}/dense_{r}.jpg"], check=True)
sc = subprocess.run(["ffmpeg", "-i", ref, "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
cuts = [float(l.split("pts_time:")[1].split()[0]) for l in sc.splitlines() if "pts_time:" in l]
shots = [b - a_ for a_, b in zip([0] + cuts, cuts + [dur])]
with open(f"{out}/cuts.txt", "w") as f:
    f.write(f"{len(cuts)} cuts in {dur:.0f} s; median shot {sorted(shots)[len(shots) // 2]:.2f} s\n" + "\n".join(f"{c:8.2f}" for c in cuts))
print(open(f"{out}/cuts.txt").read().splitlines()[0])
wj = f"{out}/reference.words.json"
if not os.path.exists(wj) and "--no-transcript" not in a:
    wav = f"{out}/ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-ac", "1", "-ar", "16000", wav], check=True)
    subprocess.run([PY, "-I", f"{ROOT}/tools/transcribe.py", wav, wj], check=True); os.remove(wav)
print("sheets:", len(glob.glob(f"{out}/overview_*.jpg")), "in", out)
