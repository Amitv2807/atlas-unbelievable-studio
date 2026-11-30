"""Download a client project's footage from YouTube (or any yt-dlp site) and transcribe it. Run on a LOCAL machine:
YouTube blocks video downloads from cloud sessions ("Sign in to confirm you're not a bot").

.venv/bin/python -I tools/compilation/fetch_yt.py PROJECT
  reads PROJECT/project.json "youtube": {"v1": "https://www.youtube.com/watch?v=...", "v2": "https://youtu.be/...?t=95", ...}
  -> PROJECT/src/v1.mp4 (best <= 1080p, H.264/AAC when available), src/v1.words.json (Whisper word timings),
     adds "sources" entries automatically and writes PROJECT/credits.md (title, channel, URL, upload date).

Options:  --max-height 1080   --section v2=120-480  (download only that part, seconds; times in project.json are then relative to it)
If yt-dlp says "Sign in to confirm you're not a bot" you are on a cloud IP: run this in a local session instead,
or add  --cookies-from-browser chrome  (your own browser, locally only).
"""
import sys, os, json, subprocess
P = os.path.abspath(sys.argv[1]); a = sys.argv[2:]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PY = os.path.join(ROOT, ".venv", "bin", "python") if os.name != "nt" else os.path.join(ROOT, ".venv", "Scripts", "python.exe")
YT = os.path.join(os.path.dirname(PY), "yt-dlp" if os.name != "nt" else "yt-dlp.exe")
mh = a[a.index("--max-height") + 1] if "--max-height" in a else "1080"
sections = dict(x.split("=", 1) for i, x in enumerate(a) if i and a[i - 1] == "--section")
extra = []
if "--cookies-from-browser" in a: extra = ["--cookies-from-browser", a[a.index("--cookies-from-browser") + 1]]
pj = f"{P}/project.json"; E = json.load(open(pj)); os.makedirs(f"{P}/src", exist_ok=True)
E.setdefault("sources", {}); cred = []
for key, url in E.get("youtube", {}).items():
    out = f"{P}/src/{key}.mp4"
    meta = json.loads(subprocess.run([YT, "--no-warnings", "-j", "--no-playlist"] + extra + [url], capture_output=True, text=True, check=True).stdout)
    cred.append(f"| {key} | [{meta.get('title')}]({meta.get('webpage_url', url)}) | {meta.get('channel')} | {meta.get('upload_date')} | {meta.get('duration')} s |")
    if not os.path.exists(out):
        cmd = [YT, "--no-warnings", "--no-playlist", "-f", f"bv*[height<={mh}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={mh}]+ba/b[height<={mh}]",
               "--merge-output-format", "mp4", "-o", out] + extra
        if key in sections: cmd += ["--download-sections", f"*{sections[key]}", "--force-keyframes-at-cuts"]
        print(key, "<-", meta.get("title")); subprocess.run(cmd + [url], check=True)
    E["sources"][key] = f"src/{key}.mp4"
    wj = f"{P}/src/{key}.words.json"
    if not os.path.exists(wj):
        wav = f"{P}/src/{key}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-ac", "1", "-ar", "16000", wav], check=True)
        subprocess.run([PY, "-I", f"{ROOT}/tools/transcribe.py", wav, wj], check=True); os.remove(wav)
json.dump(E, open(pj, "w"), indent=1, ensure_ascii=False)
hdr = "| key | video | channel | uploaded | length |\n|---|---|---|---|---|\n"
open(f"{P}/credits.md", "w").write(hdr + "\n".join(cred) + "\n"); print(open(f"{P}/credits.md").read())
