"""🏙️ Jan 1 (Fik sent a picture of a clean white city model: "add this kind of 3D model"): one square of a REAL town, from OpenStreetMap (ODbL: the film says
"© OpenStreetMap contributors"). The page draws its preview and the worker its 3D film from the SAME file, so nobody pays for a surprise.
Everything in tenths of a metre from the middle (x east, y north): {"half", "b": [[height, guessed 0|1, [outer ring, hole …]]], "g": [[kind, rings]] (park | wood | pitch),
"w": [rings] (water), "r": [[width, kind, line]] (road | path | rail), "t": [[x, y, height]], "n": {"b", "known"}}. Never invented: streets, houses and water are real;
a height nobody wrote down is a careful guess (small house = low), trees in a park are placed by us."""
import json
import math
import random
import time
import urllib.parse
import urllib.request

SIZES = {"s": 600, "m": 1100, "l": 1700}  # metres from side to side
FEW = 25  # fewer houses than this = OpenStreetMap does not know this place well enough
MOST = 7000
SERVERS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter")
AGENT = "HehuLabStudio/1.0 (https://hehulab.org; hehulabai@gmail.com)"
ROADS = {"motorway": 15, "trunk": 14, "primary": 12, "secondary": 10, "tertiary": 8, "residential": 6, "unclassified": 6, "living_street": 5, "service": 4, "road": 6, "motorway_link": 7, "trunk_link": 7, "primary_link": 7, "secondary_link": 6, "tertiary_link": 6}
PATHS = {"pedestrian": 4, "footway": 2, "path": 2, "cycleway": 2.5, "track": 3, "steps": 2}


class Thin(ValueError):
    """Not enough is known about this place."""


def ask(lat, lon, size, end):
    h = SIZES[size] / 2 * 1.06
    dy, dx = h / 111320, h / 111320 / max(.05, math.cos(math.radians(lat)))
    box = f"({lat - dy:.6f},{lon - dx:.6f},{lat + dy:.6f},{lon + dx:.6f})"
    q = f"[out:json][timeout:20][maxsize:67108864];(" + "".join(x + box + ";" for x in (
        'way["building"]', 'relation["building"]["type"="multipolygon"]', f'way["highway"~"^({"|".join([*ROADS, *PATHS])})$"]', 'way["railway"~"^(rail|narrow_gauge|light_rail|tram|disused|preserved)$"]',
        'way["natural"~"^(water|coastline|wood|scrub|grassland)$"]', 'relation["natural"~"^(water|wood)$"]', 'way["waterway"~"^(river|stream|canal|riverbank)$"]', 'way["leisure"~"^(park|garden|pitch|stadium)$"]',
        'relation["leisure"="park"]', 'way["landuse"~"^(grass|forest|meadow|recreation_ground|village_green|cemetery|basin|reservoir)$"]', 'node["natural"="tree"]')) + ");out geom;"
    last = None
    for u in SERVERS:
        left = end - time.time()
        if left < 3:
            break
        try:
            r = urllib.request.Request(u, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": AGENT})
            with urllib.request.urlopen(r, timeout=min(left, 14)) as f:
                got = json.load(f)
            if got.get("remark") and not got.get("elements"):
                raise RuntimeError(got["remark"][:200])
            return got.get("elements") or []
        except Exception as e:
            last = e
            print("city map", u.split("/")[2], str(e)[:160])
    raise RuntimeError(f"OpenStreetMap does not answer: {str(last)[:160]}")


def area(r):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])) / 2


def inside(x, y, r):
    c, j = False, r[-1]
    for i in r:
        if (i[1] > y) != (j[1] > y) and x < (j[0] - i[0]) * (y - i[1]) / (j[1] - i[1]) + i[0]:
            c = not c
        j = i
    return c


def cut(r, h):
    """A ring cut at the edge of the square."""
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
        out = []
        for a, b in zip(r, r[1:] + r[:1]):
            da, db = h - s * a[ax], h - s * b[ax]
            if da >= 0:
                out.append(a)
            if (da > 0 > db) or (da < 0 < db):
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        r = out
        if len(r) < 3:
            return []
    return r


def cut_line(l, h):
    out, run = [], []
    for a, b in zip(l, l[1:]):
        t0, t1, d = 0.0, 1.0, (b[0] - a[0], b[1] - a[1])
        for p, q in ((-d[0], a[0] + h), (d[0], h - a[0]), (-d[1], a[1] + h), (d[1], h - a[1])):
            if p == 0:
                if q < 0:
                    t0, t1 = 1, 0
            elif p < 0:
                t0 = max(t0, q / p)
            else:
                t1 = min(t1, q / p)
        if t0 >= t1:
            if len(run) > 1:
                out.append(run)
            run = []
            continue
        p, q = (a[0] + d[0] * t0, a[1] + d[1] * t0), (a[0] + d[0] * t1, a[1] + d[1] * t1)
        if not run or t0 > 0:
            if len(run) > 1:
                out.append(run)
            run = [p]
        run.append(q)
        if t1 < 1:
            out.append(run)
            run = []
    return out + ([run] if len(run) > 1 else [])


def thin(l, tol):
    """Fewer points on a line (Douglas-Peucker)."""
    if len(l) < 3:
        return l
    keep, todo = {0, len(l) - 1}, [(0, len(l) - 1)]
    while todo:
        a, b = todo.pop()
        (x1, y1), (x2, y2) = l[a], l[b]
        n, best, at = math.hypot(x2 - x1, y2 - y1), 0, None
        for i in range(a + 1, b):
            d = abs((x2 - x1) * (y1 - l[i][1]) - (x1 - l[i][0]) * (y2 - y1)) / n if n else math.dist(l[i], l[a])
            if d > best:
                best, at = d, i
        if best > tol:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [l[i] for i in sorted(keep)]


def rings_of(e, xy):
    """→ [outer rings], [holes] of a way or a relation (its pieces are joined at their ends)."""
    if e["type"] == "way":
        r = [xy(p) for p in e.get("geometry") or [] if p]
        return ([r[:-1]] if len(r) > 3 and r[0] == r[-1] else []), []
    got = {"outer": [], "inner": []}
    for role in got:
        parts = [[xy(p) for p in m.get("geometry") or [] if p] for m in e.get("members") or [] if m.get("type") == "way" and (m.get("role") or "outer") == role]
        parts = [p for p in parts if len(p) > 1]
        while parts:
            r = parts.pop()
            while r[0] != r[-1]:
                k = next((k for k, p in enumerate(parts) if r[-1] in (p[0], p[-1])), None)
                if k is None:
                    break
                p = parts.pop(k)
                r += p[1:] if p[0] == r[-1] else p[::-1][1:]
            if r[0] == r[-1] and len(r) > 3:
                got[role].append(r[:-1])
    return got["outer"], got["inner"]


def sea(lines, h):
    """The sea beside a coastline (OpenStreetMap: the water lies on the right side of the line) → rings."""
    seg = [(a, b) for l in lines for a, b in zip(l, l[1:]) if a != b]
    if not seg:
        return []
    n = 60
    st = 2 * h / n

    def d(x, y):  # > 0 = water
        best = None
        for a, b in seg:
            ux, uy = b[0] - a[0], b[1] - a[1]
            t = max(0, min(1, ((x - a[0]) * ux + (y - a[1]) * uy) / (ux * ux + uy * uy)))
            px, py = x - a[0] - ux * t, y - a[1] - uy * t
            m, s = math.hypot(px, py), (uy * px - ux * py) / math.hypot(ux, uy)
            if best is None or m < best[0] - .01 or (m < best[0] + .01 and abs(s) > abs(best[1])):
                best = (m, s)
        return math.copysign(best[0], best[1])
    F = [[d(-h + i * st, -h + j * st) for i in range(n + 1)] for j in range(n + 1)]
    out = []
    for j in range(n):
        run = None
        for i in range(n + 1):
            full = i < n and min(F[j][i], F[j][i + 1], F[j + 1][i], F[j + 1][i + 1]) >= 0
            if full and run is None:
                run = i
            if not full and run is not None:
                x0, x1, y0, y1 = -h + run * st, -h + i * st, -h + j * st, -h + (j + 1) * st
                out.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
                run = None
            if i < n and not full:
                c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                r = []
                for (a, b), (e, f) in zip(c, c[1:] + c[:1]):
                    u, v = F[b][a], F[f][e]
                    if u >= 0:
                        r.append((-h + a * st, -h + b * st))
                    if (u >= 0) != (v >= 0):
                        t = u / (u - v)
                        r.append((-h + (a + (e - a) * t) * st, -h + (b + (f - b) * t) * st))
                if len(r) > 2:
                    out.append(r)
    return out


def number(v):
    try:
        return float(str(v).replace("m", "").replace(",", ".").split(";")[0].strip())
    except ValueError:
        return None


def build(els, lat, lon, size):
    """OpenStreetMap's answer → the model."""
    h, k = SIZES[size] / 2, 111320 * math.cos(math.radians(lat))
    xy = lambda p: (round((p["lon"] - lon) * k, 2), round((p["lat"] - lat) * 111320, 2))
    u = lambda r: [[round(x * 10), round(y * 10)] for x, y in r]
    rnd = random.Random(7)
    B, G, W, L, T, coast, known = [], [], [], [], [], [], 0

    def shapes(e):
        outer, holes = rings_of(e, xy)
        for o in outer:
            c = cut(thin(o + o[:1], .25)[:-1], h)
            if len(c) > 2 and abs(area(c)) > 4:
                yield o, c, [x for x in (cut(i, h) for i in holes if inside(*i[0], o)) if len(x) > 2]
    for e in els:
        t = e.get("tags") or {}
        if e["type"] == "node":
            x, y = xy(e)
            if max(abs(x), abs(y)) < h - 2:
                T.append([x, y, min(18, number(t.get("height")) or rnd.uniform(5, 9))])
        elif t.get("building") and t["building"] != "no":
            for o, c, holes in shapes(e):
                x, y = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
                if max(abs(x), abs(y)) > h:
                    continue
                a, lev, high = abs(area(o)), number(t.get("building:levels")), number(t.get("height"))
                sure = high or (lev * 3.2 + .6 if lev else None)
                known += bool(sure)
                guess = (3.2 if a < 60 else 4.2 if a < 160 else 6.4 if a < 500 else 8.5 if a < 1500 else 10) + rnd.uniform(-.4, .9)
                if t["building"] in ("hut", "shed", "garage", "roof", "kiosk"):
                    guess = 2.8
                if t["building"] in ("church", "cathedral", "mosque", "tower"):
                    guess = max(guess, 13)
                B.append([max(2.2, min(320, sure or guess)), 0 if sure else 1, [c, *holes], a])
        elif t.get("natural") == "coastline":
            coast.append([xy(p) for p in e.get("geometry") or [] if p])
        elif t.get("natural") == "water" or t.get("waterway") == "riverbank" or t.get("landuse") in ("basin", "reservoir"):
            W += [[c, *holes] for _, c, holes in shapes(e)]
        elif t.get("highway") or t.get("railway") or t.get("waterway"):
            if t.get("tunnel") in ("yes", "culvert", "building_passage"):
                continue
            way = t.get("highway")
            kind = "rail" if t.get("railway") and not way else "water" if t.get("waterway") else "road" if way in ROADS else "path"
            wide = number(t.get("width")) or {"rail": 2.4, "water": {"river": 22, "canal": 9}.get(t.get("waterway"), 3)}.get(kind) or ROADS.get(way) or PATHS.get(way, 2)
            for l in cut_line([xy(p) for p in e.get("geometry") or [] if p], h):
                L.append([min(60, max(1.4, wide)), kind, thin(l, .4)])
        else:
            kind = "pitch" if t.get("leisure") in ("pitch", "stadium") else "wood" if t.get("natural") in ("wood", "scrub") or t.get("landuse") == "forest" else "park"
            G += [[kind, [c, *holes]] for _, c, holes in shapes(e)]
    W += [[c] for c in sea([thin(l, 2) for l in coast if len(l) > 1], h)]
    if len(B) < FEW:
        raise Thin(f"OpenStreetMap, the free map of the world, knows only {len(B)} house{'' if len(B) == 1 else 's'} here, so the model would look empty. Choose the bigger square, move it, or use the 3D map for this place.")
    B = sorted(B, key=lambda b: -b[3])[:MOST]
    # the trees of a park or a wood: placed by us, never in the water, on a way or in a house
    cell, full = 6.0, set()
    for b in B:
        r = b[2][0]
        for i in range(int(min(p[0] for p in r) // cell), int(max(p[0] for p in r) // cell) + 1):
            full |= {(i, j) for j in range(int(min(p[1] for p in r) // cell), int(max(p[1] for p in r) // cell) + 1)}
    for wide, kind, l in L:
        for a, b in zip(l, l[1:]):
            n = max(1, int(math.dist(a, b) / 3))
            full |= {(int((a[0] + (b[0] - a[0]) * i / n) // cell), int((a[1] + (b[1] - a[1]) * i / n) // cell)) for i in range(n + 1)}
    for kind, rings in G:
        if kind == "pitch":
            continue
        r = rings[0]
        x0, x1, y0, y1 = min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r)
        for _ in range(min(4000, int((x1 - x0) * (y1 - y0) / (70 if kind == "wood" else 330)))):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if len(T) > 3500 or (int(x // cell), int(y // cell)) in full or not inside(x, y, r) or any(inside(x, y, q) for q in rings[1:]) or any(inside(x, y, w[0]) for w in W):
                continue
            full.add((int(x // cell), int(y // cell)))
            T.append([x, y, rnd.uniform(5, 10)])
    n = lambda rings: [u(r) for r in rings]
    return {"half": round(h * 10), "b": [[round(b[0], 1), b[1], n(b[2])] for b in B], "g": [[a, n(r)] for a, r in G], "w": [n(r) for r in W],
            "r": [[w, a, u(l)] for w, a, l in L], "t": [[round(x * 10), round(y * 10), round(z, 1)] for x, y, z in T[:3500]], "n": {"b": len(B), "known": known}}


def fetch(lat, lon, size, seconds=24):
    return build(ask(lat, lon, size, time.time() + seconds), lat, lon, size)
