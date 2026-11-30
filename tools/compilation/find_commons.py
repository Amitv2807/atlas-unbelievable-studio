"""Search Wikimedia Commons for videos (title, length, licence).
python3 -I tools/compilation/find_commons.py "obama correspondents dinner" [--n 30]
Public-domain US-government footage (White House, NASA, military) is the safest source for people/events compilations."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from wm import api
q = sys.argv[1]; n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 30
d = api({"action": "query", "generator": "search", "gsrsearch": f"{q} filetype:video", "gsrnamespace": 6, "gsrlimit": n,
         "prop": "imageinfo", "iiprop": "extmetadata|size|mediatype"})
rows = []
for pg in d.get("query", {}).get("pages", {}).values():
    ii = pg["imageinfo"][0]; md = ii.get("extmetadata", {})
    rows.append((pg.get("index", 0), pg["title"], ii.get("duration", 0), md.get("LicenseShortName", {}).get("value", "?")))
for _, t, dur, lic in sorted(rows):
    print(f"{dur:7.0f}s  {lic:22.22s}  {t}")
