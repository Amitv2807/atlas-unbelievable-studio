"""Print a source transcript as timed sentences, mark laughter/applause gaps, to pick punchlines and b-roll.
python3 -I tools/compilation/moments.py PROJECT v2 [--from 200 --to 400] [--grep word]
Lines ending in a long gap ([LAUGH 6.7s]) are usually punchlines; the gap itself is good b-roll (reaction, no talking)."""
import sys, json, os
P, k = sys.argv[1], sys.argv[2]; a = sys.argv
E = json.load(open(f"{P}/project.json")); w = json.load(open(os.path.join(P, os.path.splitext(E["sources"][k])[0] + ".words.json")))
t0 = float(a[a.index("--from") + 1]) if "--from" in a else 0; t1 = float(a[a.index("--to") + 1]) if "--to" in a else 1e9
g = a[a.index("--grep") + 1].lower() if "--grep" in a else None
line, s0 = [], None
for i, (x, s, e) in enumerate(w):
    if s0 is None: s0 = s
    line.append(x); nxt = w[i + 1][1] if i + 1 < len(w) else e
    if x[-1:] in ".?!" or len(line) > 22 or nxt - e > 1.5:
        txt = " ".join(line); gap = nxt - e
        if t0 <= s0 <= t1 and (not g or g in txt.lower()):
            print(f"{s0:8.2f}-{e:8.2f} ({e - s0:4.1f}s) {txt}" + (f"   [LAUGH {gap:.1f}s]" if gap >= 2.5 else ""))
        line, s0 = [], None
