"""Study a reference YouTube video's editing style when it can't be downloaded (cloud IPs get YouTube's bot wall).
python -I tools/compilation/ref_frames.py VIDEO_URL OUT_DIR
Downloads YouTube's storyboard sheets (3x3 tiles of 320x180, about one frame every 10 s across the whole video) to
OUT_DIR/s_NN.jpg and builds 2x2 grids OUT_DIR/grid_NN.jpg to look at. Shows captions, overlays, grades and layouts,
but not motion. For motion, ask the owner to upload the reference file (Drive or chat) and pull frames with ffmpeg."""
import shutil, sys, os, json, subprocess, glob
url, out = sys.argv[1], os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
YT = shutil.which("yt-dlp", path=os.path.dirname(sys.executable)) or "yt-dlp"
r = subprocess.run([YT, "--no-warnings", "--ignore-no-formats-error", "--extractor-args", "youtube:player_client=mweb", "-j", url],
                   capture_output=True, text=True)
info = json.loads(r.stdout); print(info.get("title"), "|", info.get("channel"), "|", info.get("duration"), "s")
sb = [f for f in info["formats"] if f.get("format_id") == "sb0"][0]
for i, fr in enumerate(sb["fragments"], 1):
    subprocess.run(["curl", "-s", "-m", "60", "-o", f"{out}/s_{i:02d}.jpg", fr["url"]], check=True)
sheets = sorted(glob.glob(f"{out}/s_*.jpg")); print(len(sheets), "sheets, ~", round(sb["fragments"][0].get("duration", 0) / 9, 1), "s per tile")
for g, i in enumerate(range(0, len(sheets), 4), 1):
    grp = sheets[i:i + 4]
    while len(grp) < 4: grp.append(grp[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", x] for x in grp], []) +
                   ["-filter_complex", "[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack,scale=1600:-1", f"{out}/grid_{g:02d}.jpg"], check=True)
print("look at", f"{out}/grid_*.jpg")
