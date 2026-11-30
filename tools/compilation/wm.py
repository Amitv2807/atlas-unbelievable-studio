"""Shared Wikimedia API helper: descriptive User-Agent (contact from ~/.atlas_contact) and patient retries on HTTP 429."""
import os, json, time, urllib.request, urllib.error, urllib.parse
_c = os.path.expanduser("~/.atlas_contact")
UA = f"AtlasMediaFetcher/1.0 (educational videos; {open(_c).read().strip() if os.path.exists(_c) else 'contact via repo owner'})"
def api(params, tries=8):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(params, format="json", maxlag=5))
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1: raise
            w = int(e.headers.get("Retry-After") or 60); print(f"  Wikimedia 429: waiting {w} s"); time.sleep(w + 3)
