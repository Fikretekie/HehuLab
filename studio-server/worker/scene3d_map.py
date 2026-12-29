"""🗺️ The 3D battle map of HehuLab Studio (Dec 28, Fik: "the Studio should design the map with the 3D"): real places on real mountains, the road grows, red arrows show the attacks.
python scene3d_map.py x <pictures>   ·   SHOT = {"id": "map", "lang": "ti", "places": [{"name", "lat", "lon", "role": road | attack | name}]}
Heights: Terrain Tiles on AWS (open data, "terrarium" pictures); no internet → almost flat land, never invented mountains. Borders: Natural Earth (world_map.py)."""
import bpy, math, random, sys, os, json, subprocess, tempfile, urllib.request
import numpy as np
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = json.loads(os.environ.get("SHOT") or "{}")
PL = SHOT["places"]; LANG = SHOT.get("lang") or "en"
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; D = bpy.data; R = math.radians
FPS = 24; N = int(sys.argv[2]) if len(sys.argv) > 2 else 192; F = N / 192  # (all times below are for 192 pictures)
# ---------- the place on earth → the table: 10 units = the widest side of the places
la0 = (max(p["lat"] for p in PL) + min(p["lat"] for p in PL)) / 2; lo0 = (max(p["lon"] for p in PL) + min(p["lon"] for p in PL)) / 2; kx = math.cos(R(la0))
span = max(.3, (max(p["lon"] for p in PL) - min(p["lon"] for p in PL)) * kx, (max(p["lat"] for p in PL) - min(p["lat"] for p in PL)) * 1.6); K = 10 / span
XY = lambda lat, lon: ((lon - lo0) * kx * K, (lat - la0) * K)
GEO = lambda x, y: (la0 + y / K, lo0 + x / K / kx)
SX, SY = 20, 17  # half of the table
def heights():
    """metres on a grid, from the open height pictures"""
    lat1, lon0 = GEO(-SX, SY); lat2, lon1 = GEO(SX, -SY); lat1, lat2 = min(84, lat1), max(-84, lat2)
    z = max(2, min(12, int(math.log2(360 * 9 / max(.01, lon1 - lon0)))))
    tx = lambda lo: (lo + 180) / 360 * 2 ** z
    ty = lambda la: (1 - math.asinh(math.tan(R(la))) / math.pi) / 2 * 2 ** z
    a, b, c, d = int(tx(lon0)), int(tx(lon1)), int(ty(lat1)), int(ty(lat2)); big = np.zeros(((d - c + 1) * 256, (b - a + 1) * 256), np.float32); tmp = tempfile.mkdtemp()
    if (b - a + 1) * (d - c + 1) > 140: raise RuntimeError("too many height pictures")
    for x in range(a, b + 1):
        for y in range(c, d + 1):
            f = f"{tmp}/{x}_{y}.png"
            for go in (1, 2, 3):
                try: open(f, "wb").write(urllib.request.urlopen(f"{os.environ.get('TILES', 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium')}/{z}/{x % 2 ** z}/{y}.png", timeout=15).read()); break
                except Exception:
                    if go == 3: raise
            im = D.images.load(f); im.colorspace_settings.name = "Non-Color"; q = np.empty(256 * 256 * 4, np.float32); im.pixels.foreach_get(q); q = np.round(q.reshape(256, 256, 4)[::-1] * 255)
            big[(y - c) * 256:(y - c + 1) * 256, (x - a) * 256:(x - a + 1) * 256] = q[..., 0] * 256 + q[..., 1] + q[..., 2] / 256 - 32768; D.images.remove(im)
    def at(lat, lon):
        u = np.clip((tx(lon) - a) * 256 - .5, 0, big.shape[1] - 1.01); v = np.clip((np.vectorize(ty)(np.clip(lat, -84, 84)) - c) * 256 - .5, 0, big.shape[0] - 1.01); i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
        return (big[j, i] * (1 - u) + big[j, i + 1] * u) * (1 - v) + (big[j + 1, i] * (1 - u) + big[j + 1, i + 1] * u) * v
    return at
import world_map
WD = json.loads(world_map.WORLD); (sx, sy), (ox, oy) = WD["s"], WD["o"]; ARCS = []
for a in WD["arcs"]:
    x = y = 0; q = []
    for dx, dy in a: x += dx; y += dy; q.append((x * sx + ox, y * sy + oy))
    ARCS.append(q)
def ringof(r):
    o = []
    for i in r: a = ARCS[~i][::-1] if i < 0 else ARCS[i]; o += a[1:] if o else a
    return o
def dry_land():
    """True where a country is, row by row (dry land under the sea level, like the Danakil, must never become water)"""
    out = np.zeros((ny, nx), bool); la, lo = la0 + gy / K, lo0 + gx / K / kx
    for ge in WD["geo"]:
        for po in ([ge["a"]] if ge["t"] == "P" else ge["a"]):
            rs = [np.array(ringof(q)) for q in po]; o = rs[0]
            if o[:, 0].max() < lo[0] or o[:, 0].min() > lo[-1] or o[:, 1].max() < la[0] or o[:, 1].min() > la[-1]: continue
            for j in np.nonzero((la > o[:, 1].min()) & (la < o[:, 1].max()))[0]:
                xs = []
                for q in rs: a, b_ = q[:-1], q[1:]; k = (a[:, 1] > la[j]) != (b_[:, 1] > la[j]); xs += list(a[k, 0] + (la[j] - a[k, 1]) * (b_[k, 0] - a[k, 0]) / (b_[k, 1] - a[k, 1]))
                xs.sort()
                for x1, x2 in zip(xs[::2], xs[1::2]): out[j, (lo >= x1) & (lo <= x2)] = True
    return out
nx, ny = 760, 640; gx = np.linspace(-SX, SX, nx); gy = np.linspace(-SY, SY, ny); GX, GY = np.meshgrid(gx, gy)
try:
    M_ = heights()(la0 + GY / K, lo0 + GX / K / kx); REAL = True; print("HEIGHTS real", int(M_.min()), int(M_.max()), flush=True)
except Exception as e:
    M_ = np.zeros((ny, nx)); REAL = False; print("HEIGHTS none:", str(e)[:120], flush=True)
LAND = dry_land(); M_ = np.where(LAND & (M_ <= 0), 1, M_) if REAL else M_; WET = bool((M_ < 0).any()) if REAL else not LAND.all()
DRY = M_[M_ > 0] if REAL and (M_ > 0).sum() > 99 else np.zeros(9)
low, high = np.percentile(DRY, 2), np.percentile(DRY, 99.5)
UP = min(1.5 / max(60, high - low), K / 111000 * 16) if REAL else 0  # metres → table (mountains a little taller than real, at most 16 times)
fine = np.array([[.02 * noise.noise((x * 1.1, y * 1.1, 1)) + .008 * noise.noise((x * 5, y * 5, 4)) for x in gx[::4]] for y in gy[::4]]).repeat(4, 0).repeat(4, 1)[:ny, :nx]
HG = (np.maximum(M_, -90) - low) * UP + fine * (1 if REAL else 1.6) + (0 if REAL else np.where(LAND, .09, -.09)); SEA = -low * UP + .004 if REAL else 0
def H(x, y):
    u = min(nx - 1.01, max(0, (x + SX) / (2 * SX) * (nx - 1))); v = min(ny - 1.01, max(0, (y + SY) / (2 * SY) * (ny - 1))); i, j = int(u), int(v); u, v = u - i, v - j
    return max(SEA if WET else -9, float((HG[j, i] * (1 - u) + HG[j, i + 1] * u) * (1 - v) + (HG[j + 1, i] * (1 - u) + HG[j + 1, i + 1] * u) * v))
# ---------- materials
def mat(name, c, rough=.8, em=0):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    if em: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = em
    return m
def obj(name, me, m): o = D.objects.new(name, me); S.collection.objects.link(o); me.materials.append(m); return o
def ramp(n, stops):
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
    return r
me = D.meshes.new("land"); vs = np.stack([GX, GY, HG], -1).reshape(-1, 3); idx = np.arange(nx * ny).reshape(ny, nx)
me.from_pydata(vs.tolist(), [], np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
m = D.materials.new("land"); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = .95
g = n.new("ShaderNodeNewGeometry"); sp = n.new("ShaderNodeAttribute"); sp.attribute_name = "tall"; no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3; no.inputs["Detail"].default_value = 10; l.new(g.outputs["Position"], no.inputs["Vector"])
ma = n.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = .35; l.new(no.outputs[0], ma.inputs[0]); l.new(sp.outputs["Fac"], ma.inputs[2])
r1 = ramp(n, [(.14, (.36, .22, .11)), (.3, (.27, .19, .085)), (.52, (.115, .125, .045)), (.85, (.10, .09, .045)), (1, (.22, .17, .11))]); l.new(ma.outputs[0], r1.inputs[0])
n2 = n.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.1; n2.inputs["Detail"].default_value = 12; n2.inputs["Roughness"].default_value = .72; n2.inputs["Distortion"].default_value = .6; l.new(g.outputs["Position"], n2.inputs["Vector"])
r2 = ramp(n, [(.4, (.45, .54, .33)), (.6, (1.12, 1.04, .95))]); l.new(n2.outputs[0], r2.inputs[0]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = .85
l.new(r1.outputs[0], mx.inputs[6]); l.new(r2.outputs[0], mx.inputs[7]); l.new(mx.outputs[2], b.inputs["Base Color"]); bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = .04; l.new(no.outputs[0], bu.inputs["Height"]); l.new(bu.outputs[0], b.inputs["Normal"])
at_ = me.attributes.new("tall", "FLOAT", "POINT"); at_.data.foreach_set("value", (np.clip((M_ - low) / max(250, high - low), 0, 1) if REAL else np.full((ny, nx), .06)).astype(np.float32).ravel())
obj("land", me, m)
if WET:  # the sea
    q = D.meshes.new("sea"); q.from_pydata([(-SX, -SY, SEA), (SX, -SY, SEA), (SX, SY, SEA), (-SX, SY, SEA)], [], [(0, 1, 2, 3)]); obj("sea", q, mat("sea", (.012, .07, .12), .22))
# ---------- what the camera must show
ROAD = [p for p in PL if p["role"] == "road"]; HIT = [p for p in PL if p["role"] == "attack"]; NAME = [p for p in PL if p["role"] == "name"]
P3 = lambda p: Vector((*XY(p["lat"], p["lon"]), H(*XY(p["lat"], p["lon"]))))
def fit(ps):
    xs = [P3(p).x for p in ps]; ys = [P3(p).y for p in ps]; w, h = max(xs) - min(xs), max(ys) - min(ys)
    return Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0)), max(2.4, w * 1.45, h * 2.0)
start = ROAD[-1] if ROAD else (NAME[0] if NAME else None)  # the arrows leave from the end of the road (or from the first named place)
END = HIT + ([start] if start and HIT else []) or PL
ce, de = fit(END); ca_, da = fit(PL); ce.z = H(ce.x, ce.y); ca_.z = H(ca_.x, ca_.y)
W = de * .0024  # line width that looks the same at the end of the film, near or far
def cam(c, d, el, az): return (c.x + d * math.sin(R(az)) * math.cos(R(el)), c.y - d * math.cos(R(az)) * math.cos(R(el)), c.z + d * math.sin(R(el)), c.x, c.y, c.z)
KEY = [(1, *cam(ca_, da * 1.55, 60, -14), 38)]
if len(ROAD) > 1:
    mid = P3(ROAD[len(ROAD) // 2 - 1]) * .5 + P3(ROAD[len(ROAD) // 2]) * .5; e = P3(ROAD[-1])
    KEY += [(56, *cam(mid, da * .95, 42, -8), 35), (98, *cam(e, max(2.2, min(da * .8, de * .8)), 34, 9), 32)]
KEY += [(142 if HIT else 170, *cam(ce, de * .97, 50, 3), 34), (192, *cam(ce, de * 1.06, 55, -4), 35)]
def at(f):
    f = f / F; P = KEY
    for i in range(len(P) - 1):
        if f <= P[i + 1][0] or i == len(P) - 2:
            p = [P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]]; h = p[2][0] - p[1][0]; t = min(1, max(0, (f - p[1][0]) / h)); o = []
            for d in range(1, 8):
                m1 = 0 if i == 0 else (p[2][d] - p[0][d]) / (p[2][0] - p[0][0]) * h; m2 = 0 if i == len(P) - 2 else (p[3][d] - p[1][d]) / (p[3][0] - p[1][0]) * h
                o.append((2 * t ** 3 - 3 * t * t + 1) * p[1][d] + (t ** 3 - 2 * t * t + t) * m1 + (-2 * t ** 3 + 3 * t * t) * p[2][d] + (t ** 3 - t * t) * m2)
            return o
cd = D.cameras.new("c"); co = D.objects.new("c", cd); S.collection.objects.link(co); S.camera = co; cd.clip_end = 300; cd.clip_start = .02
for f in range(0, N + 2):
    q = at(f); c, t = Vector(q[:3]), Vector(q[3:6]); c.z = max(c.z, H(c.x, c.y) + .35); co.location = c; co.rotation_euler = (t - c).to_track_quat("-Z", "Y").to_euler(); cd.lens = q[6]
    co.keyframe_insert("location", frame=f); co.keyframe_insert("rotation_euler", frame=f); cd.keyframe_insert("lens", frame=f)
CAMS = [Vector(at(f)[:3]) for f in range(0, N + 2)]
# ---------- lines on the land
def drape(pts, step=.07):
    out = []
    for (a, b_), (c, d) in zip(pts, pts[1:]):
        k = max(1, int(math.hypot(c - a, d - b_) / step)); out += [(a + (c - a) * i / k, b_ + (d - b_) * i / k) for i in range(k)]
    return out + [pts[-1]]
def curve(pts, rad, m, up):
    c = D.curves.new("c", "CURVE"); c.dimensions = "3D"; c.bevel_depth = rad; c.bevel_resolution = 3; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    zs = [H(x, y) for x, y in pts]; zs = [max(zs[max(0, i - 1):i + 2]) for i in range(len(zs))]
    for q, (x, y), z in zip(s.points, pts, zs): q.co = (x, y, z + up, 1)
    c.materials.append(m); o = D.objects.new("c", c); S.collection.objects.link(o); o.visible_shadow = False; return o
def smooth(P, k=12):
    out = []
    for i in range(len(P) - 1):
        p = [P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]]
        for s in range(k): t = s / k; out.append(tuple(.5 * (2 * p[1][d] + (p[2][d] - p[0][d]) * t + (2 * p[0][d] - 5 * p[1][d] + 4 * p[2][d] - p[3][d]) * t * t + (3 * p[1][d] - p[0][d] - 3 * p[2][d] + p[3][d]) * t ** 3) for d in (0, 1)))
    return out + [P[-1]]
fr = lambda f: max(1, round(f * F))
def grow(o, f0, f1): c = o.data; c.bevel_factor_end = 0; c.keyframe_insert("bevel_factor_end", frame=fr(f0)); c.bevel_factor_end = 1; c.keyframe_insert("bevel_factor_end", frame=fr(f1))
def show(o, f0):
    for f, h in ((0, True), (fr(f0), False)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
LINE = mat("line", (.9, .88, .82), .6, .35); ROADM = mat("road", (1, .36, 0), .4, 1.15); RED = mat("red", (.85, .01, .008), .35, .9); WORD = mat("word", (1, 1, 1), .5, 1); HOUSE = mat("house", (.62, .55, .45)); TREE = mat("tree", (.045, .06, .018), .9)
used = {}
for ge in WD["geo"]:
    for po in ([ge["a"]] if ge["t"] == "P" else ge["a"]):
        for ring in po:
            for i in ring: used.setdefault(i if i >= 0 else ~i, set()).add(ge["i"])
for i, who in used.items():
    if len(who) < 2: continue  # (a coast is no border)
    run = []
    for lo, la in ARCS[i] + [(999, 999)]:
        x, y = XY(la, lo)
        if abs(x) < SX - .3 and abs(y) < SY - .3: run.append((x, y)); continue
        if len(run) > 1: curve(drape(run), W * .8, LINE, W)
        run = []
def town(p, k):
    c = P3(p); random.seed(int(p["lat"] * 1000)); s = de * .017 * k
    for _ in range(18):
        x, y = c.x + random.gauss(0, s), c.y + random.gauss(0, s); h, w = random.uniform(.3, .75) * s, random.uniform(.16, .3) * s
        q = D.meshes.new("h"); q.from_pydata([(a * w, b_ * w, z) for z in (-.3 * s, h) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); o = obj("h", q, HOUSE); o.location = (x, y, H(x, y)); o.rotation_euler[2] = random.random()
for p in PL: town(p, 1.25 if p["role"] == "road" else .8)
WHEN = {}
if ROAD:
    WHEN[id(ROAD[0])] = 6
    if len(ROAD) > 1:
        pts = [XY(p["lat"], p["lon"]) for p in ROAD]; o = curve(drape(smooth(pts)), W * 2.4, ROADM, W * 2.6); grow(o, 14, 90); lens = [math.dist(a, b_) for a, b_ in zip(pts, pts[1:])]
        for i, p in enumerate(ROAD[1:]): WHEN[id(p)] = 14 + 76 * sum(lens[:i + 1]) / max(.001, sum(lens)) - 5
for i, p in enumerate(NAME): WHEN[id(p)] = 8 + 6 * i
t0 = 100 if len(ROAD) > 1 else 40; each = min(18, 62 / max(1, len(HIT)))
for i, p in enumerate(HIT):
    f0 = t0 + i * each; WHEN[id(p)] = f0 + 8 if start else f0
    if not start: continue
    a, b_ = P3(start).xy, P3(p).xy; d = b_ - a; L = d.length
    if L < .02: continue
    u = d / L; q = Vector((-u.y, u.x)); head = min(L * .3, de * .035); bend = L * .16 * (1 if i % 2 else -1) if len(HIT) > 1 else L * .1; a2, tip = a + u * min(L * .12, de * .03), b_ - u * min(L * .1, de * .022)
    pts = [tuple(a2 * (1 - t) ** 2 + ((a2 + tip) / 2 + q * bend) * 2 * t * (1 - t) + tip * t * t) for t in [k / 24 * .97 for k in range(25)]]; last = Vector(pts[-1]); u = (tip - Vector(pts[-3])).normalized(); q = Vector((-u.y, u.x))
    body = pts[:-1] if head < L * .1 else pts[:max(3, int(25 - 25 * head / L))]; o = curve(drape(body), W * 2.3, RED, W * 3.4); grow(o, f0, f0 + 12); show(o, f0)
    e = Vector(body[-1]); z = max(H(*e), H(*tip)) + W * 3.4; ax = D.meshes.new("a"); wide = head * .62
    ax.from_pydata([(tip.x, tip.y, z), (*(e + q * wide), z), (*(e - q * wide), z), (*((e + tip) / 2), z + W * 3)], [], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)]); o = obj("a", ax, RED); o.visible_shadow = False; show(o, f0 + 11)
# ---------- names: always the same size on the screen, never on top of each other at the end
def fontfile(eth):
    if os.environ.get("FONT_ETH") and eth: return os.environ["FONT_ETH"]
    try: f = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans Ethiopic:bold" if eth else "Noto Sans:bold"], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: f = ""
    return f if f.lower().endswith((".ttf", ".otf")) and (not eth or "thiopic" in f or "byssinica" in f) else ""
FO = {}
def font(t):
    e = any("\u1200" <= c <= "\u139f" for c in t)
    if e not in FO: q = fontfile(e); FO[e] = D.fonts.load(q) if q else None; print("FONT", e, q or "Blender's own", flush=True)
    return FO[e]
def label(t, pos, size, f0, m=WORD, pin=True, dz=0, side="CENTER"):
    c = D.curves.new("t", "FONT"); c.body = t; c.size = 1; c.align_x = side; c.extrude = .03; c.materials.append(m)
    if font(t): c.font = font(t)
    o = D.objects.new("t", c); S.collection.objects.link(o); o.visible_shadow = False; k = o.constraints.new("COPY_ROTATION"); k.target = co
    poles = None
    if pin: q = D.meshes.new("p"); q.from_pydata([(-.02, 0, 0), (.02, 0, 0), (.02, 0, 1), (-.02, 0, 1)], [], [(0, 1, 2, 3)]); poles = obj("p", q, m); poles.visible_shadow = False
    for f in range(max(0, fr(f0) - 1), N + 2, 2):
        far = (CAMS[f] - pos).length * size; u = min(1, max(0, (f / F - f0) / 7)); pop = 1 - (1 - u) ** 3; far = far * max(.001, pop); up = dz * (CAMS[f] - pos).length * size
        o.location = pos + Vector((0, 0, up)); o.scale = (far, far, far); o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        if poles: poles.location = pos; poles.scale = (far * 1.4, 1, max(.001, up * .94)); poles.keyframe_insert("scale", frame=f)
    for q in (o, poles):
        if q: show(q, f0)
S.frame_set(N); bpy.context.view_layer.update(); S.render.resolution_x = 1920; S.render.resolution_y = 1080
from bpy_extras.object_utils import world_to_camera_view as seen
SZ = .043; put = [(q.x, q.y, .045, .06) for q in (seen(S, co, P3(p)) for p in PL)]
wide = lambda t, s: sum(.86 if "\u1200" <= c <= "\u139f" else .58 for c in t) * s * cd.lens / 36 * 1.02
def clash(x, y, w, h): return any(abs(x - a) < (w + c) / 2 and abs(y - b_) < (h + d) / 2 for a, b_, c, d in put)
high_ = SZ * cd.lens / 36 * 16 / 9 * 1.35
for p in sorted(PL, key=lambda p: (p["role"] == "name", -P3(p).y)):
    pos = P3(p); v = seen(S, co, pos); w = wide(p["name"], SZ); dz, side = 1.5, "CENTER"
    for _, z, k in sorted((z + (.4 if k else 0), z, k) for z in (1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5) for k in (0, 1, -1)):
        x_, y_ = v.x + k * w / 2, v.y + z * high_ * .8 + high_ / 2
        if not clash(x_, y_, w, high_) and .01 < x_ - w / 2 and x_ + w / 2 < .99 and y_ < .97: dz, side = z, ("CENTER", "LEFT", "RIGHT")[k]; put.append((x_, y_, w, high_)); break
    put.append((v.x, v.y, .03, .04))
    label(p["name"], pos, SZ, WHEN[id(p)], dz=dz, side=side)
# the countries: a quiet place inside each one, far from the towns
NAMES = {"ti": dict(ER="ኤርትራ", ET="ኢትዮጵያ", SD="ሱዳን", SS="ደቡብ ሱዳን", DJ="ጅቡቲ", SO="ሶማልያ", KE="ኬንያ", UG="ኡጋንዳ", EG="ግብጺ", LY="ሊብያ", TD="ቻድ", SA="ስዑዲ ዓረብ", YE="የመን", CF="ማእከላይ ኣፍሪቃ"),
         "am": dict(ER="ኤርትራ", ET="ኢትዮጵያ", SD="ሱዳን", SS="ደቡብ ሱዳን", DJ="ጂቡቲ", SO="ሶማሊያ", KE="ኬንያ", UG="ኡጋንዳ", EG="ግብፅ", LY="ሊቢያ", TD="ቻድ", SA="ሳዑዲ አረቢያ", YE="የመን", CF="ማዕከላዊ አፍሪካ"),
         "": dict(ER="Eritrea", ET="Ethiopia", SD="Sudan", SS="South Sudan", DJ="Djibouti", SO="Somalia", KE="Kenya", UG="Uganda", EG="Egypt", LY="Libya", TD="Chad", SA="Saudi Arabia", YE="Yemen", CF="Central African Rep.", TZ="Tanzania", CD="DR Congo", RW="Rwanda", BI="Burundi", FR="France", GB="United Kingdom", DE="Germany", IT="Italy", ES="Spain", US="United States", RU="Russia", UA="Ukraine", IL="Israel", PS="Palestine", JO="Jordan", SY="Syria", IQ="Iraq", IR="Iran", TR="Turkey", LB="Lebanon")}
NM = NAMES.get(LANG) or NAMES[""]
def inside(lo, la, r):
    c = False; j = r[-1]
    for i in r:
        if (i[1] > la) != (j[1] > la) and lo < (j[0] - i[0]) * (la - i[1]) / (j[1] - i[1]) + i[0]: c = not c
        j = i
    return c
polys = [(ge["i"], ringof(po[0])) for ge in WD["geo"] if ge["i"] in NM for po in ([ge["a"]] if ge["t"] == "P" else ge["a"])]
best = {}
for ix in range(-9, 10):
    for iy in range(-6, 7):
        x, y = ce.x + ix / 9 * de * .46, ce.y + iy / 6 * de * .3; v = seen(S, co, Vector((x, y, H(x, y)))); la, lo = GEO(x, y)
        for who, r in polys:
            w = wide(NM[who], SZ * .95)
            if .06 + w / 2 < v.x < .94 - w / 2 and .16 < v.y < .86 and not clash(v.x, v.y + high_ / 2, w * 1.15, high_ * 1.3) and inside(lo, la, r):
                far = min(math.dist((v.x, v.y), (a, b_)) for a, b_, _, _ in put); best.setdefault(who, []).append((far, x, y, v.x, v.y))
GREY = mat("land name", (.78, .74, .62), .6, .5)
for who, spots in sorted(best.items(), key=lambda q: -max(q[1])[0])[:6]:  # (the six with the most room)
    w = wide(NM[who], SZ * .95); spots = [q for q in sorted(spots, reverse=True) if q[0] > .1 and not clash(q[3], q[4] + high_ / 2, w * 1.15, high_ * 1.3)]
    if spots: far, x, y, a, b_ = spots[0]; put.append((a, b_ + high_ / 2, w, high_)); label(NM[who], Vector((x, y, H(x, y) + W)), SZ * .95, 84 if len(ROAD) > 1 else 20, GREY, pin=False, dz=.15)
# ---------- bushes on the lower land, light
import bmesh
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); tm = D.meshes.new("tr"); bm.to_mesh(tm); tm.materials.append(TREE); k = 0; random.seed(8)
for _ in range(16000):
    x, y = ce.x + random.gauss(0, de * .9), ce.y + random.gauss(0, de * .8)
    if k > 3600 or abs(x) > SX or abs(y) > SY or noise.noise((x * 5 / de, y * 5 / de, 9)) + random.uniform(-.25, .3) < .02 or WET and H(x, y) < SEA + .01: continue
    o = D.objects.new("i", tm); S.collection.objects.link(o); q = random.uniform(.0022, .0052) * de; o.location = (x, y, H(x, y) + q * .4); o.scale = (q, q, q * .6); k += 1
su = D.lights.new("s", "SUN"); su.energy = 4.6; su.angle = R(1.2); su.color = (1, .8, .56); so = D.objects.new("s", su); S.collection.objects.link(so); so.rotation_euler = (R(60), 0, R(-58))
w = D.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .36, .30, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
print("MAP", len(PL), "places · road", len(ROAD), "· attacks", len(HIT), "· countries", ",".join(best), flush=True)
# ---------- draw: the same way as the other 3D scenes
src = open(os.path.join(HERE, "scene3d_scene.py"), encoding="utf-8").read(); exec(compile(src[src.index("# ---------- draw"):], "scene3d_scene.py", "exec"))
