"""🗺️ Dec 31 (Fik: "Gallabat Sudan, Metema Ethiopia… very precise"): makes public/ad/world.json + worker/world_map.py + api/world.json.gz from Natural Earth 1:10m
(npm world-atlas, public domain). Land borders keep every point; coasts get fewer points. "x" = the borders that are disputed (drawn dashed): numbers of arcs.
python3 docs/tools/make_world.py <folder with countries-10m.json and countries-50m.json>"""
import gzip, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SRC = Path(sys.argv[1])
T, T5 = (json.load(open(SRC / f"countries-{k}.json")) for k in ("10m", "50m"))
OLD = json.loads(sys.modules.get("old_world") or Path(sys.argv[2]).read_text())  # the codes of the countries (the rough world.json)
CODE = {(g.get("id"), g["properties"]["name"]): w["i"] for g, w in zip(T5["objects"]["countries"]["geometries"], OLD["geo"])}
IDS = {k[0]: v for k, v in CODE.items() if k[0]}
MORE = {"Gibraltar": "GI", "Tuvalu": "TV", "U.S. Minor Outlying Is.": "UM", "Dhekelia": "GB", "Akrotiri": "GB", "USNB Guantanamo Bay": "CU", "Baikonur": "KZ", "Indian Ocean Ter.": "AU", "Cyprus U.N. Buffer Zone": "CY"}
(sx, sy), (ox, oy) = T["transform"]["scale"], T["transform"]["translate"]
ARCS = []
for a in T["arcs"]:
    x = y = 0; q = []
    for dx, dy in a: x += dx; y += dy; q.append((x, y))
    ARCS.append(q)
GEO = [{"i": IDS.get(g.get("id")) or MORE.get(g["properties"]["name"], ""), "n": g["properties"]["name"], "t": "P" if g["type"] == "Polygon" else "M", "a": g["arcs"]} for g in T["objects"]["countries"]["geometries"]]
used = {}
for k, g in enumerate(GEO):
    for po in ([g["a"]] if g["t"] == "P" else g["a"]):
        for r in po:
            for i in r: used.setdefault(i if i >= 0 else ~i, set()).add(k)
# Which borders are disputed: (one side, the other side, west, south, east, north). Only well-known ones; Fik checks this list.
DISPUTED = [("SD", "ET", 35.9, 13.02, 36.7, 14.3), ("SD", "SS", 27.6, 9.2, 29.2, 10.6), ("EG", "SD", 33.0, 21.5, 38, 23), ("SS", "KE", 33.5, 4, 36.5, 6), ("MA", "EH", -20, 20, -8, 28), ("DZ", "EH", -20, 20, -8, 28), ("MR", "EH", -20, 20, -4, 28),
            ("IN", "PK", 73, 32.2, 78.5, 37.5), ("IN", "CN", 73, 26, 98, 37.5), ("PK", "CN", 73, 32, 78.5, 37.5), ("IL", "SY", 35, 32, 36.5, 34), ("IL", "PS", 34, 31, 36, 33), ("JO", "PS", 35, 31, 36, 33), ("UA", "RU", 32, 44, 41, 50.5)]
AREAS = {"": 1}  # land that only some countries recognise (Somaliland, Kosovo, N. Cyprus, Siachen): its land borders
pt = lambda p: (p[0] * sx + ox, p[1] * sy + oy)
def bad(who, p):
    names = [GEO[k]["i"] for k in who]
    if len(who) < 2: return False
    if "" in names: return True
    lo, la = pt(p)
    return any({a, b} == set(names) and w <= lo <= e and s <= la <= n for a, b, w, s, e, n in DISPUTED)
def thin(q, tol):
    keep = {0, len(q) - 1}; todo = [(0, len(q) - 1)]
    if q[0] == q[-1] and len(q) > 4: m = max(range(len(q)), key=lambda i: math.dist(q[i], q[0])); keep.add(m); todo = [(0, m), (m, len(q) - 1)]
    while todo:
        a, b = todo.pop(); (x1, y1), (x2, y2) = q[a], q[b]; L = math.hypot(x2 - x1, y2 - y1); best, at = 0, None
        for i in range(a + 1, b):
            d = abs((x2 - x1) * (y1 - q[i][1]) - (x1 - q[i][0]) * (y2 - y1)) / L if L else math.dist(q[i], q[a])
            if d > best: best, at = d, i
        if at is not None and best > tol: keep.add(at); todo += [(a, at), (at, b)]
    return [q[i] for i in sorted(keep)]
out, X, new = [], [], {}
for i, q in enumerate(ARCS):
    who = used.get(i, set())
    if not who: new[i] = []; continue
    border = len(who) > 1
    parts = []  # (a border that is disputed only in one part is cut there)
    for p, r in zip(q, q[1:]):
        b = border and bad(who, ((p[0] + r[0]) / 2, (p[1] + r[1]) / 2))
        if parts and parts[-1][0] == b: parts[-1][1].append(r)
        else: parts.append((b, [p, r]))
    new[i] = []
    for b, l in parts:
        l = thin(l, .4 if border else 4.5)
        new[i].append(len(out)); X += [len(out)] if b else []
        out.append(l)
def ring(r):
    o = []
    for i in r: o += new[i] if i >= 0 else [~k for k in reversed(new[~i])]
    return o
def size(r):
    q = [p for i in r for p in (out[i] if i >= 0 else out[~i])]; return (max(p[0] for p in q) - min(p[0] for p in q)) * sx * (max(p[1] for p in q) - min(p[1] for p in q)) * sy
geo = []
for g in GEO:
    ps = [[ring(r) for r in po] for po in ([g["a"]] if g["t"] == "P" else g["a"])]
    ps = sorted(ps, key=lambda po: -size(po[0])); big = size(ps[0][0]); ps = [po for k, po in enumerate(ps) if k == 0 or size(po[0]) > min(.004, big * .02)]  # (tiny rocks in the sea are left out)
    geo.append({"i": g["i"], "t": "P", "a": ps[0]} if len(ps) == 1 else {"i": g["i"], "t": "M", "a": ps})
keep = sorted({i if i >= 0 else ~i for g in geo for po in ([g["a"]] if g["t"] == "P" else g["a"]) for r in po for i in r}); num = {k: n for n, k in enumerate(keep)}
fix = lambda i: num[i] if i >= 0 else ~num[~i]
for g in geo: g["a"] = [[fix(i) for i in r] for r in g["a"]] if g["t"] == "P" else [[[fix(i) for i in r] for r in po] for po in g["a"]]
delta = lambda q: [list(q[0])] + [[b[0] - a[0], b[1] - a[1]] for a, b in zip(q, q[1:])]
W = {"s": [sx, sy], "o": [ox, oy], "arcs": [delta(out[k]) for k in keep], "geo": geo, "x": sorted(num[i] for i in X if i in num)}
t = json.dumps(W, separators=(",", ":"))
(ROOT / "public/ad/world.json").write_text(t)
(ROOT / "studio-server/worker/world_map.py").write_text('"""🗺️ The borders of the world for every map (Natural Earth 1:10m, public domain; the same as public/ad/world.json; made by docs/tools/make_world.py)."""\nWORLD = \'\'\'' + t + "'''\n")
with open(ROOT / "studio-server/api/world.json.gz", "wb") as f: f.write(gzip.compress(t.encode(), 9, mtime=0))
sys.path.insert(0, str(ROOT / "studio-server/worker"))
import map_names  # the names for the map on the page
(ROOT / "public/ad/countries.json").write_text(json.dumps({"names": map_names.NAMES, "disputed": map_names.DISPUTED}, ensure_ascii=False, separators=(",", ":")))
print(len(t), "letters", len(keep), "arcs", len(W["x"]), "disputed", "scale", sx, sy)
