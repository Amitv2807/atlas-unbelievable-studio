"""Extract the source frames each segment needs (30 fps JPEG) for the canvas renderer.
python3 -I tools/compilation/frames.py PROJECT_DIR   -> PROJECT_DIR/build/f/sNN[cK]/00001.jpg ..."""
import json, os, subprocess, sys
P = os.path.abspath(sys.argv[1]); E = json.load(open(f"{P}/project.json"))
d = json.load(open(f"{P}/build/timeline_full.json")); fps = d["fps"]
def ext(src, t0, n, out):
    if os.path.isdir(out) and len(os.listdir(out)) >= n: return
    os.makedirs(out, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t0), "-i", os.path.join(P, E["sources"][src]), "-vf", f"fps={fps}",
                    "-frames:v", str(n), "-q:v", "2", f"{out}/%05d.jpg"], check=True)
for i, s in enumerate(d["segs"]):
    n = round(s["dur"] * fps) + 2
    ext(s["src"], s["in"], n, f"{P}/build/f/s{i:02d}")
    for k, c in enumerate(s.get("cards", [])): ext(c["src"], c["in"], n, f"{P}/build/f/s{i:02d}c{k}")
print("frames ready for", len(d["segs"]), "segments")
