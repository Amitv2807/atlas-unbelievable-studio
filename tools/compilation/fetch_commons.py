"""Download public-domain / free-licensed videos from Wikimedia Commons into PROJECT/src/, then transcribe them.
.venv/bin/python -I tools/compilation/fetch_commons.py PROJECT        reads PROJECT/project.json "commons": {"v1": "File:Name.webm", ...}

- Fetches the 720p transcoded copy first (Commons rate-limits originals hard on shared cloud IPs; transcodes usually pass),
  then 480p, then the original. Honours Retry-After on HTTP 429. User-Agent contact comes from ~/.atlas_contact.
- Logs licence + page URL for every file to PROJECT/credits.md (check the licence column before using a clip).
- Transcribes each file to src/<key>.words.json (faster-whisper small.en) unless it exists.
Find candidates with: tools/compilation/find_commons.py "search words"
"""
import sys, os, json, time, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from wm import api as wm_api, UA
P = os.path.abspath(sys.argv[1]); E = json.load(open(f"{P}/project.json")); os.makedirs(f"{P}/src", exist_ok=True)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def api(title):
    d = wm_api({"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata|size"})
    pg = next(iter(d["query"]["pages"].values())); return pg["imageinfo"][0]

def get(url, out):
    for _ in range(12):
        c = subprocess.run(["curl", "-s", "-L", "-A", UA, "-D", out + ".h", "-o", out, "-w", "%{http_code}", url], capture_output=True, text=True).stdout
        if c == "200": return True
        if c == "429":
            ra = 120
            for line in open(out + ".h"):
                if line.lower().startswith("retry-after:"): ra = int(line.split(":")[1].strip() or 120)
            print("  429, waiting", ra, "s"); time.sleep(ra + 5); continue
        print("  HTTP", c); return False
    return False

cred = []
for key, title in E.get("commons", {}).items():
    out = f"{P}/src/{key}.webm"; info = api(title); md = info.get("extmetadata", {})
    lic = md.get("LicenseShortName", {}).get("value", "?"); page = info["descriptionurl"]
    cred.append(f"| {key} | [{title}]({page}) | {lic} | {md.get('Artist', {}).get('value', '')[:80]} |")
    if not os.path.exists(out) or os.path.getsize(out) < 1e6:
        u = info["url"]; d, b = u.rsplit("/", 1); t = d.replace("/commons/", "/commons/transcoded/")
        for cand in [f"{t}/{b}/{b}.720p.vp9.webm", f"{t}/{b}/{b}.480p.vp9.webm", u]:
            print(key, "<-", cand.rsplit("/", 1)[-1])
            if get(cand, out) and os.path.getsize(out) > 1e6: break
        for f in [out + ".h"]:
            if os.path.exists(f): os.remove(f)
    wj = f"{P}/src/{key}.words.json"
    if not os.path.exists(wj):
        wav = f"{P}/src/{key}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-ac", "1", "-ar", "16000", wav], check=True)
        subprocess.run([f"{ROOT}/.venv/bin/python", "-I", f"{ROOT}/tools/transcribe.py", wav, wj], check=True); os.remove(wav)
open(f"{P}/credits.md", "w").write("| key | file | licence | author |\n|---|---|---|---|\n" + "\n".join(cred) + "\n")
print(open(f"{P}/credits.md").read())
