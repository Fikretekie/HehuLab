"""🗺️ The 3D map of HehuLab Studio, professional look since Dec 29 (Fik: "I need the best pro level, don't start with the simple one"): countries in colors, lakes, rivers, name plates, houses, moving vehicles, a flying camera. First made Dec 28 ( Fik: "the Studio should design the map with the 3D"): real places on real mountains, the road grows, red arrows show the attacks.
python scene3d_map.py x <pictures>   ·   SHOT = {"id": "map", "lang": "ti", "places": [{"name", "lat", "lon", "role": road | attack | name}]}
Heights: Terrain Tiles on AWS (open data, "terrarium" pictures); no internet → almost flat land, never invented mountains. Borders: Natural Earth (world_map.py)."""
import bpy, math, random, sys, os, json, subprocess, tempfile, urllib.request
import numpy as np
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = json.loads(os.environ.get("SHOT") or "{}")
PL = SHOT["places"]; LANG = SHOT.get("lang") or "en"; FORCE = SHOT.get("force") if SHOT.get("force") in ("wrap", "army") else ""; WHO = str(SHOT.get("who") or "").strip()[:24] if FORCE else ""
bpy.ops.wm.read_factory_settings(use_empty=True)
CARS = []
if FORCE and any(p["role"] == "attack" for p in PL):  # 🛻 the same pickups and motorcycles as in the military column (its program up to the ground)
    src = open(os.path.join(HERE, "scene3d_scene.py"), encoding="utf-8").read(); G_ = {"__name__": "cars", "__file__": os.path.join(HERE, "scene3d_scene.py")}
    src = src[:src.index("# ---------- ground")]  # (sharp although they are small here: dust, scratches and folds follow the vehicle, not the map)
    for a, b in (('l.new(geo.outputs["Position"],sp.inputs[0])', 'l.new(tc.outputs["Object"],sp.inputs[0])'), ('"Distance"].default_value=.01;', '"Distance"].default_value=.00025;'), ('"Distance"].default_value=.035;', '"Distance"].default_value=.0007;'),
                 # clear paints: seen from a drone every truck, uniform and head cloth must stand out from the sand
                 ('amount=.5,scale=5):', 'amount=.24,scale=5):'), ('else (.5,.47,.41))', 'else (.66,.64,.58))'), ('else (.29,.22,.13))', 'else (.12,.13,.075))'), ('else (.36,.25,.14))', 'else (.40,.29,.15))'),
                 ('[(.40,.29,.18),(.30,.20,.115),(.46,.36,.24),(.19,.125,.075)]', '[(.33,.26,.16),(.19,.135,.075),(.43,.36,.24),(.085,.065,.04)]'), ('[(.36,.27,.18),(.25,.18,.11),(.42,.33,.22),(.16,.11,.07)]', '[(.25,.20,.12),(.15,.11,.06),(.36,.29,.18),(.07,.055,.035)]'),
                 ('[(.47,.36,.22),(.40,.28,.16),(.52,.44,.32),(.33,.25,.15)]', '[(.62,.54,.40),(.30,.20,.11),(.50,.37,.20),(.17,.18,.11)]')):
        if a not in src: raise RuntimeError("scene3d_scene.py changed: " + a)
        src = src.replace(a, b)
    exec(compile(src, "scene3d_scene.py", "exec"), G_); CARS = [G_[k] for k in ("T1", "M1", "T2", "M3", "T4", "T3")]
random.seed(4)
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
    """which country is where, row by row: 0 = none (dry land under the sea level, like the Danakil, must never become water)"""
    out = np.zeros((ny, nx), np.int16); la, lo = la0 + gy / K, lo0 + gx / K / kx
    for num, ge in enumerate(WD["geo"], 1):
        for po in ([ge["a"]] if ge["t"] == "P" else ge["a"]):
            rs = [np.array(ringof(q)) for q in po]; fill(out, rs, la, lo, num)
    return out
def fill(out, rs, la, lo, num):
            o = rs[0]
            if o[:, 0].max() < lo[0] or o[:, 0].min() > lo[-1] or o[:, 1].max() < la[0] or o[:, 1].min() > la[-1]: return
            for j in np.nonzero((la > o[:, 1].min()) & (la < o[:, 1].max()))[0]:
                xs = []
                for q in rs: a, b_ = q[:-1], q[1:]; k = (a[:, 1] > la[j]) != (b_[:, 1] > la[j]); xs += list(a[k, 0] + (la[j] - a[k, 1]) * (b_[k, 0] - a[k, 0]) / (b_[k, 1] - a[k, 1]))
                xs.sort()
                for x1, x2 in zip(xs[::2], xs[1::2]): out[j, (lo >= x1) & (lo <= x2)] = num
nx, ny = 860, 731; gx = np.linspace(-SX, SX, nx); gy = np.linspace(-SY, SY, ny); GX, GY = np.meshgrid(gx, gy)
try:
    M_ = heights()(la0 + GY / K, lo0 + GX / K / kx); REAL = True; print("HEIGHTS real", int(M_.min()), int(M_.max()), flush=True)
except Exception as e:
    M_ = np.zeros((ny, nx)); REAL = False; print("HEIGHTS none:", str(e)[:120], flush=True)
CID = dry_land(); LAND = CID > 0; M_ = np.where(LAND & (M_ <= 0), 1, M_) if REAL else M_; WET = bool((M_ < 0).any()) if REAL else not LAND.all()
DRY = M_[M_ > 0] if REAL and (M_ > 0).sum() > 99 else np.zeros(9)
low, high = np.percentile(DRY, 2), np.percentile(DRY, 99.5)
UP = min(1.7 / max(60, high - low), K / 111000 * 14) if REAL else 0  # metres → table (mountains a little taller than real, at most 14 times)
def big_(a, h, w):  # a small grid made big, smooth
    y, x = np.linspace(0, a.shape[0] - 1.001, h), np.linspace(0, a.shape[1] - 1.001, w); j, i = y.astype(int), x.astype(int); v, u = (y - j)[:, None], (x - i)[None]; v, u = v * v * (3 - 2 * v), u * u * (3 - 2 * u)
    return (a[j][:, i] * (1 - u) + a[j][:, i + 1] * u) * (1 - v) + (a[j + 1][:, i] * (1 - u) + a[j + 1][:, i + 1] * u) * v
def soft(a, r):  # blur, three times a box
    for ax in (0, 1):
        for _ in range(3): q = np.concatenate([np.repeat(np.take(a, [0], ax), r + 1, ax), a, np.repeat(np.take(a, [-1], ax), r, ax)], ax).cumsum(ax); n_ = a.shape[ax]; a = (np.take(q, range(2 * r + 1, 2 * r + 1 + n_), ax) - np.take(q, range(0, n_), ax)) / (2 * r + 1)
    return a
fine = np.array([[.02 * noise.noise((x * 1.1, y * 1.1, 1)) + .008 * noise.noise((x * 5, y * 5, 4)) for x in gx[::5]] for y in gy[::5]]); fine = big_(fine, ny, nx)
HG = (np.maximum(M_, -90) - low) * UP + fine * (1 if REAL else 1.6) + (0 if REAL else np.where(LAND, .09, -.09)); SEA = -low * UP + .004 if REAL else 0
def H(x, y):
    u = min(nx - 1.01, max(0, (x + SX) / (2 * SX) * (nx - 1))); v = min(ny - 1.01, max(0, (y + SY) / (2 * SY) * (ny - 1))); i, j = int(u), int(v); u, v = u - i, v - j
    return max(SEA if WET else -9, float((HG[j, i] * (1 - u) + HG[j, i + 1] * u) * (1 - v) + (HG[j + 1, i] * (1 - u) + HG[j + 1, i + 1] * u) * v))
# ---------- materials
def new(name): m = D.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
def mat(name, c, rough=.8):
    m, n, l, b = new(name); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; return m
def math_(n, l, op, a, b=None, clamp=False):
    q = n.new("ShaderNodeMath"); q.operation = op; q.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): q.inputs[i].default_value = v
        else: l.new(v, q.inputs[i])
    return q.outputs[0]
def rng_(n, l, v, a, b, c=0, d=1, smooth=False):
    q = n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    for i, x in enumerate((a, b, c, d)): q.inputs[i + 1].default_value = x
    l.new(v, q.inputs[0]); return q.outputs[0]
def mixc(n, l, f, a, b, how="MIX"):
    q = n.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = how
    for i, v in ((0, f), (6, a), (7, b)):
        if isinstance(v, tuple): q.inputs[i].default_value = (*v, 1)
        elif isinstance(v, (int, float)): q.inputs[i].default_value = v
        else: l.new(v, q.inputs[i])
    return q.outputs[2]
def glow(name, c, power=1, alpha=None):
    """a flat graphic color, not touched by the sun; alpha = None | number | function(nodes, links) → socket"""
    m, n, l, b = new(name); n.remove(b); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = power; out = n["Material Output"].inputs[0]
    if alpha is None: l.new(e.outputs[0], out); return m
    t = n.new("ShaderNodeBsdfTransparent"); x = n.new("ShaderNodeMixShader"); a = alpha if isinstance(alpha, (int, float)) else alpha(n, l)
    if isinstance(a, (int, float)): x.inputs[0].default_value = a
    else: l.new(a, x.inputs[0])
    l.new(t.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], out); return m
def lit(name, c, light, alpha):
    """a painted way: the sun and the shadows of the vehicles are seen on it"""
    m = glow(name, c, light, alpha); n, l = m.node_tree.nodes, m.node_tree.links; e = next(q for q in n if q.type == "EMISSION"); x = next(q for q in n if q.type == "MIX_SHADER"); d = n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*c, 1); a = n.new("ShaderNodeAddShader")
    l.new(e.outputs[0], a.inputs[0]); l.new(d.outputs[0], a.inputs[1]); l.new(a.outputs[0], x.inputs[2]); return m
def quiet(o):  # a graphic throws no shadow and no light on the land
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; return o
def obj(name, me, m):
    o = D.objects.new(name, me); S.collection.objects.link(o)
    if m: me.materials.append(m)
    return o
def pyd(v, f): me = D.meshes.new("m"); me.from_pydata([tuple(q) for q in v], [], f); me.update(); return me
def ramp(n, stops):
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
    return r
import map_water
WATER = json.loads(map_water.WATER); WETS = np.zeros((ny, nx), np.int16)
for r in WATER["lakes"]: fill(WETS, [np.array(r)], la0 + gy / K, lo0 + gx / K / kx, 1)
LAKE = soft((WETS > 0).astype(np.float32), 1)
# ---------- what the camera must show
ROAD = [p for p in PL if p["role"] == "road"]; HIT = [p for p in PL if p["role"] == "attack"]; NAME = [p for p in PL if p["role"] == "name"]
P3 = lambda p: Vector((*XY(p["lat"], p["lon"]), H(*XY(p["lat"], p["lon"]))))
def drape(pts, step=.07):
    out = []
    for (a, b_), (c, d) in zip(pts, pts[1:]):
        k = max(1, int(math.hypot(c - a, d - b_) / step)); out += [(a + (c - a) * i / k, b_ + (d - b_) * i / k) for i in range(k)]
    return out + [pts[-1]]
def smooth(P, k=12):
    out = []
    for i in range(len(P) - 1):
        p = [P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]]
        for s in range(k): t = s / k; out.append(tuple(.5 * (2 * p[1][d] + (p[2][d] - p[0][d]) * t + (2 * p[0][d] - 5 * p[1][d] + 4 * p[2][d] - p[3][d]) * t * t + (3 * p[1][d] - p[0][d] - 3 * p[2][d] + p[3][d]) * t ** 3) for d in (0, 1)))
    return out + [P[-1]]
def fit(ps):
    xs = [P3(p).x for p in ps]; ys = [P3(p).y for p in ps]; w, h = max(xs) - min(xs), max(ys) - min(ys)
    return Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0)), max(2.4, w * 1.45, h * 2.0)
start = ROAD[-1] if ROAD else (NAME[0] if NAME else None)  # the arrows leave from the end of the road (or from the first named place)
END = HIT + ([start] + [p for p in NAME if p is not start] if start and HIT else []) or PL
ce, de = fit(END); ca_, da = fit(PL); ce.y += de * .07; ce.z = H(ce.x, ce.y); ca_.z = H(ca_.x, ca_.y)
W = de * .0024; CELL = 2 * SX / nx
def curve(i, p):
    """the way of attack arrow i on the map, or None"""
    a, b_ = P3(start).xy, P3(p).xy; d = b_ - a; L = d.length
    if L < .02: return None
    u = d / L; q = Vector((-u.y, u.x)); bend = L * .18 * (1 if i % 2 else -1) if len(HIT) > 1 else L * .13; a2, tip = a + u * min(L * .1, de * .02), b_ - u * min(L * .1, de * .012)
    return drape([tuple(a2 * (1 - t) ** 2 + ((a2 + tip) / 2 + q * bend) * 2 * t * (1 - t) + tip * t * t) for t in [k / 60 for k in range(61)]], max(.004, L / 90))
def bed(pts, half):
    """a real road is built into the land: an even way for the wheels, without holes and steps, and the ground beside it joins softly"""
    pts = drape(pts, CELL * .6); z = np.array([H(*q) for q in pts]); k = max(1, int(.55 / (CELL * .6)))
    z = (z + np.array([z[max(0, i - k):i + k + 1].min() for i in range(len(z))])) / 2  # more cut into the hill than built up over the valley
    for _ in range(3): c = np.concatenate([np.repeat(z[:1], k + 1), z, np.repeat(z[-1:], k)]).cumsum(); z = (c[2 * k + 1:] - c[:-2 * k - 1]) / (2 * k + 1)
    r1, r2 = half, half + W * 24; near_, tall_ = np.full(HG.shape, 9e9), np.zeros(HG.shape); m_ = int(r2 / CELL) + 2; m2 = int(r2 / (gy[1] - gy[0])) + 2
    for (x, y), h_ in zip(pts, z):
        i, j = int((x + SX) / CELL), int((y + SY) / (gy[1] - gy[0])); a = (slice(max(0, j - m2), j + m2), slice(max(0, i - m_), i + m_)); d_ = np.hypot(GX[a] - x, GY[a] - y); k_ = d_ < near_[a]; near_[a] = np.where(k_, d_, near_[a]); tall_[a] = np.where(k_, h_, tall_[a])
    u = np.clip((r2 - near_) / (r2 - r1), 0, 1); u = u * u * (3 - 2 * u); HG[:] = HG * (1 - u) + tall_ * u
if len(ROAD) > 1: bed(smooth([XY(p["lat"], p["lon"]) for p in ROAD]), max(W * 6, CELL * 2.5))
if CARS and start:
    for i, p in enumerate(HIT):
        q = curve(i, p)
        if q: bed(q, max(W * 6, CELL * 2.5))
ce.z = H(ce.x, ce.y); ca_.z = H(ca_.x, ca_.y)
# line width that looks the same at the end of the film, near or far
VIEW = {"north": 180, "east": 90, "west": -90}.get(SHOT.get("view"), 0)  # 🧭 Dec 30 (Fik: "the same map from several sides"): where the camera looks from; south = the usual one
def cam(c, d, el, az): az += VIEW; return (c.x + d * math.sin(R(az)) * math.cos(R(el)), c.y - d * math.cos(R(az)) * math.cos(R(el)), c.z + d * math.sin(R(el)), c.x, c.y, c.z)
KEY = [(1, *cam(ca_, da * 1.55, 60, -14), 38)]
if len(ROAD) > 1:
    e = P3(ROAD[-1])
    way = [P3(p) for p in ROAD]; far_ = [0]
    for a, c in zip(way, way[1:]): far_.append(far_[-1] + (c - a).length)
    def along(u): i = max(0, min(len(way) - 2, int(np.searchsorted(far_, u * far_[-1])) - 1)); q = way[i].lerp(way[i + 1], (u * far_[-1] - far_[i]) / max(1e-6, far_[i + 1] - far_[i])); return Vector((q.x, q.y, H(q.x, q.y)))
    def low_(c, d, el, az):  # close to the ground, but never behind a hill
        while el < 60:
            q = Vector(cam(c, d, el, az)[:3])
            if all(H(*q.lerp(c, k / 24).xy) < q.lerp(c, k / 24).z - .012 * d for k in range(23)): break
            el += 3
        return cam(c, d, el, az)
    near = max(.7, de * .185); back_ = W * 22 / max(.01, far_[-1]); on = lambda f: along(max(0, (f - 14) / 78 - back_)) + Vector((0, 0, W * 4)); KEY += [(34, *cam(along(.22), da * .66, 38, -10), 35), (56, *low_(on(56), near * 1.15, 20, 30), 34), (72, *low_(on(72), near, 17, 38), 34), (84, *low_(on(84), near * 1.2, 22, 26), 34), (102, *cam(e, max(2.2, min(da * .8, de * .8)), 34, 9), 32)]
KEY += [(142 if HIT else 170, *cam(ce, de * 1.08, 46, 5), 34), (192, *cam(ce, de * 1.16, 50, -3), 35)]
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
fr = lambda f: max(1, round(f * F))
# ---------- the land: colors like a satellite picture, every country in its own color, brighter along its border
here = []
for p in PL:
    x, y = XY(p["lat"], p["lon"]); q = CID[min(ny - 1, max(0, int((y + SY) / (2 * SY) * (ny - 1)))), min(nx - 1, max(0, int((x + SX) / (2 * SX) * (nx - 1))))]
    if q and q not in here: here.append(int(q))
TINTS = [(.95, .50, .10), (.05, .52, .40), (.16, .34, .90), (.62, .20, .72), (.85, .16, .18), (.75, .70, .12)]
size = np.bincount(CID.ravel(), minlength=len(WD["geo"]) + 1); order = here + [int(q) for q in np.argsort(-size) if q and size[q] > 500 and q not in here]
tint = np.zeros((ny, nx, 4), np.float32); cell = 2 * SX / nx; edge = max(3, int(de * .022 / cell))
for i, q in enumerate(order[:10]):
    me_ = CID == q; inner = np.clip((1 - soft(me_.astype(np.float32), edge)) * 2, 0, 1) * me_; tint[me_, :3] = TINTS[i % 6]; tint[..., 3] += (.30 if q in here else .10) * me_ + (.60 if q in here else .3) * inner ** 1.4
for k in range(3): tint[..., k] = soft(tint[..., k], 1)
tint[..., 3] = soft(tint[..., 3], 1) * (1 - LAKE)
me = D.meshes.new("land"); vs = np.stack([GX, GY, HG], -1).reshape(-1, 3).astype(np.float32); idx = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx)
qs = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); me.vertices.add(nx * ny); me.vertices.foreach_set("co", vs.ravel()); me.loops.add(qs.size); me.loops.foreach_set("vertex_index", qs.ravel())
me.polygons.add(len(qs)); me.polygons.foreach_set("loop_start", np.arange(0, qs.size, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(qs), bool)); me.update(calc_edges=True)
def attr(name, kind, a, how): q = me.attributes.new(name, kind, "POINT"); q.data.foreach_set(how, a.astype(np.float32).ravel())
attr("tall", "FLOAT", np.clip((M_ - low) / max(700, high - low), 0, 1) if REAL else np.full((ny, nx), .1), "value"); attr("lake", "FLOAT", LAKE, "value"); attr("tint", "FLOAT_COLOR", tint, "color")
hz = big_(soft(HG[::4, ::4], max(2, int(de * .03 / cell / 4))), ny, nx); attr("hollow", "FLOAT", np.clip((HG - hz) / max(.02, de * .012), -1, 1), "value")  # valleys darker, ridges lighter
m, n, l, b = new("land"); A = lambda name, out="Fac": (lambda q: (setattr(q, "attribute_name", name), q.outputs[out])[1])(n.new("ShaderNodeAttribute"))
g = n.new("ShaderNodeNewGeometry"); xyz = n.new("ShaderNodeSeparateXYZ"); l.new(g.outputs["Normal"], xyz.inputs[0])
def tex(scale, detail=10, rough=.65, dist=0): q = n.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = rough; q.inputs["Distortion"].default_value = dist; l.new(g.outputs["Position"], q.inputs["Vector"]); return q.outputs[0]
big, mid, tiny = tex(7 / de, 9, .62, .4), tex(42 / de, 10, .7), tex(260 / de, 8, .75)
hgt = math_(n, l, "ADD", A("tall"), math_(n, l, "MULTIPLY", math_(n, l, "SUBTRACT", mid, .5), .34))
r1 = ramp(n, [(0, (.42, .27, .125)), (.12, (.37, .245, .11)), (.28, (.235, .195, .085)), (.5, (.125, .145, .055)), (.72, (.16, .15, .07)), (.88, (.25, .20, .13)), (1, (.46, .42, .36))]); l.new(hgt, r1.inputs[0]); col = r1.outputs[0]
col = mixc(n, l, math_(n, l, "MULTIPLY", rng_(n, l, big, .46, .64, smooth=True), .55), col, (.115, .135, .045))                      # savanna, greener in patches
col = mixc(n, l, rng_(n, l, tiny, .52, .70, 0, .55, True), col, (.055, .07, .022))                                              # trees and bushes far away
vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 26 / de; vo.inputs["Randomness"].default_value = .8; vo.distance = "CHEBYCHEV"; l.new(g.outputs["Position"], vo.inputs["Vector"]); flat = math_(n, l, "MULTIPLY", rng_(n, l, xyz.outputs[2], .985, .999, smooth=True), rng_(n, l, A("tall"), .40, .18, smooth=True)); fld = ramp(n, [(0, (.62, .60, .42)), (.35, (1.02, .98, .86)), (.65, (1.22, 1.08, .82)), (1, (.78, .92, .55))]); sc_ = n.new("ShaderNodeSeparateColor"); l.new(vo.outputs["Color"], sc_.inputs[0]); l.new(sc_.outputs[0], fld.inputs[0])
col = mixc(n, l, math_(n, l, "MULTIPLY", flat, .75), col, fld.outputs[0], "MULTIPLY")  # fields on the flat land
rock = math_(n, l, "MULTIPLY", rng_(n, l, xyz.outputs[2], .86, .62, smooth=True), .8); col = mixc(n, l, rock, col, (.25, .165, .10))  # steep = bare rock
hol = n.new("ShaderNodeMapRange"); l.new(A("hollow"), hol.inputs[0]); hol.inputs[1].default_value = -1; hol.inputs[2].default_value = 1; hol.inputs[3].default_value = .52; hol.inputs[4].default_value = 1.3
gr = n.new("ShaderNodeCombineColor"); [l.new(hol.outputs[0], gr.inputs[k]) for k in range(3)]; col = mixc(n, l, 1.0, col, gr.outputs[0], "MULTIPLY")
tn = n.new("ShaderNodeAttribute"); tn.attribute_name = "tint"; dark = mixc(n, l, 1.0, tn.outputs["Color"], (.55, .55, .55), "MULTIPLY"); col = mixc(n, l, tn.outputs["Alpha"], col, dark)
lk = A("lake"); col = mixc(n, l, lk, col, (.018, .11, .19)); l.new(col, b.inputs["Base Color"]); l.new(rng_(n, l, lk, 0, 1, .93, .16), b.inputs["Roughness"])
bu = n.new("ShaderNodeBump"); l.new(math_(n, l, "MULTIPLY", math_(n, l, "SUBTRACT", 1.0, lk), .55), bu.inputs["Strength"]); bu.inputs["Distance"].default_value = de * .004; l.new(math_(n, l, "ADD", mid, math_(n, l, "MULTIPLY", tiny, .7)), bu.inputs["Height"]); l.new(bu.outputs[0], b.inputs["Normal"])
HAZE = (.60, .66, .74); cd_ = n.new("ShaderNodeCameraData"); hz_ = rng_(n, l, cd_.outputs["View Distance"], da * 1.7, da * 1.7 + de * 5, 0, .6, True); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*HAZE, 1); e.inputs[1].default_value = .8
mx = n.new("ShaderNodeMixShader"); l.new(hz_, mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs[0]); obj("land", me, m)
if WET:
    sm, n, l, b = new("sea"); b.inputs["Base Color"].default_value = (.012, .085, .15, 1); b.inputs["Roughness"].default_value = .2; no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 160 / de; no.inputs["Detail"].default_value = 6; q = n.new("ShaderNodeTexCoord"); l.new(q.outputs["Object"], no.inputs[0])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .15; bu.inputs["Distance"].default_value = de * .002; l.new(no.outputs[0], bu.inputs["Height"]); l.new(bu.outputs[0], b.inputs["Normal"]); obj("sea", pyd([(-SX, -SY, SEA), (SX, -SY, SEA), (SX, SY, SEA), (-SX, SY, SEA)], [(0, 1, 2, 3)]), sm)
# ---------- ribbons that lie on the land
def normals(pts):
    o = []
    for i in range(len(pts)):
        a, c = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; d = math.hypot(c[0] - a[0], c[1] - a[1]) or 1; o.append((-(c[1] - a[1]) / d, (c[0] - a[0]) / d))
    return o
def lift(pts, wd, reach=1):
    q = normals(pts); z = [max(H(x + k * u * w_, y + k * v * w_) for k in (-1, -.5, 0, .5, 1)) for (x, y), (u, v), w_ in zip(pts, q, wd)]; z = [max(z[max(0, i - reach):i + reach + 1]) for i in range(len(z))]
    return [sum(z[max(0, i - 2):i + 3]) / len(z[max(0, i - 2):i + 3]) if reach > 1 else z[i] for i in range(len(z))]
def ribbon(pts, wd, m, up, zs=None, name="ribbon"):
    wd = wd if isinstance(wd, list) else [wd] * len(pts); q = normals(pts); zs = zs or lift(pts, wd); v = []; f = []; T = []; X = []; tot = [0]
    for a, c in zip(pts, pts[1:]): tot.append(tot[-1] + math.dist(a, c))
    for i, ((x, y), (u, w_), r, z) in enumerate(zip(pts, q, wd, zs)):
        for k in (-1, 0, 1): v.append((x + u * r * k, y + w_ * r * k, z + up)); T.append(tot[i] / (tot[-1] or 1)); X.append(k)
        if i: f += [(3 * i - 3, 3 * i, 3 * i + 1, 3 * i - 2), (3 * i - 2, 3 * i + 1, 3 * i + 2, 3 * i - 1)]
    me = pyd(v, f); me.attributes.new("t", "FLOAT", "POINT").data.foreach_set("value", T); me.attributes.new("s", "FLOAT", "POINT").data.foreach_set("value", X); return quiet(obj(name, me, m))
def reveal(n, l, f0, f1, soft_=.0):
    """alpha: the part of the ribbon that is already there"""
    q = n.new("ShaderNodeAttribute"); q.attribute_name = "t"; v = n.new("ShaderNodeValue"); o = v.outputs[0]
    for f, x in ((f0, -.02), (f1, 1.02)): o.default_value = x; o.keyframe_insert("default_value", frame=fr(f))
    return math_(n, l, "LESS_THAN", q.outputs["Fac"], o), q.outputs["Fac"]
def side(n, l): q = n.new("ShaderNodeAttribute"); q.attribute_name = "s"; return math_(n, l, "ABSOLUTE", q.outputs["Fac"])
def show(o, f0):
    for f, h in ((0, True), (fr(f0), False)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
def onmap(line):  # the pieces of a line [lon, lat] that are on the table
    run = []
    for lo, la in list(line) + [(999, 89)]:
        x, y = XY(la, lo)
        if abs(x) < SX - .3 and abs(y) < SY - .3: run.append((x, y)); continue
        if len(run) > 1: yield drape(run, .05)
        run = []
halo = lambda p, k: lambda n, l: math_(n, l, "MULTIPLY", math_(n, l, "POWER", math_(n, l, "SUBTRACT", 1.0, side(n, l)), p), k)
RIVER = glow("river", (.05, .24, .42), .75, .85); LINE = glow("border", (1, .97, .88), 1.7); LINEG = glow("border light", (1, .93, .75), 1.1, halo(2, .42))
for r in WATER["rivers"]:
    for q in onmap(r): ribbon(q, W * .75, RIVER, W * .5)
used = {}; DIS = set(WD.get("x") or []); DASHED = []
for ge in WD["geo"]:
    for po in ([ge["a"]] if ge["t"] == "P" else ge["a"]):
        for ring in po:
            for i in ring: used.setdefault(i if i >= 0 else ~i, set()).add(ge["i"])
for i, who in used.items():
    if len(who) > 1:  # (a coast is no border)
        for q in onmap(ARCS[i]):
            if i in DIS:  # 🗺️ Dec 31: a border that two countries argue about is dashed
                q = [Vector(p_) for p_ in q]; DASHED += [Vector((*p_[:2], H(*p_[:2]))) for p_ in q]; run, far_ = [q[0]], 0
                fine_ = [a.lerp(b_, t / n_) for a, b_ in zip(q, q[1:]) for n_ in [max(1, math.ceil((b_ - a).length / (W * 1.5)))] for t in range(n_)] + [q[-1]]
                for a, b_ in zip(fine_, fine_[1:]):
                    on = far_ % (W * 15) < W * 9; far_ += (b_ - a).length
                    if on: run.append(b_)
                    if (not on or b_ is fine_[-1]) and len(run) > 1: z = lift(run, [W * 1.2] * len(run)); ribbon(run, W * .8, LINE, W * 1.6, z)
                    if not on: run = [b_]
                continue
            z = lift(q, [W * 1.2] * len(q)); ribbon(q, W * 7, LINEG, W * 1.1, z); ribbon(q, W * .62, LINE, W * 1.6, z)
# ---------- towns: small houses with roofs
def house(wall, roof):
    m1, m2 = mat("wall", wall, .85), mat("roof", roof, .6); a, c, h, r = .5, .8, .62, .42; me = pyd([(-a, -c, -1), (a, -c, -1), (a, c, -1), (-a, c, -1), (-a, -c, h), (a, -c, h), (a, c, h), (-a, c, h), (-a * 1.15, -c * 1.1, h * .94), (a * 1.15, -c * 1.1, h * .94), (a * 1.15, c * 1.1, h * .94), (-a * 1.15, c * 1.1, h * .94), (0, -c * 1.1, h + r), (0, c * 1.1, h + r), (0, -c, h + r * .93), (0, c, h + r * .93)],
        [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 14), (6, 7, 15), (8, 12, 13, 11), (12, 9, 10, 13)]); me.materials.append(m1); me.materials.append(m2)
    for k in (6, 7): me.polygons[k].material_index = 1
    return me
HOMES = [house((.62, .53, .42), (.40, .155, .085)), house((.70, .64, .54), (.42, .40, .37)), house((.50, .38, .27), (.30, .19, .10)), house((.66, .57, .45), (.34, .24, .16))]
def inst(me, x, y, s, rz=0, sz=None, dz=0): o = D.objects.new("i", me); S.collection.objects.link(o); o.location = (x, y, H(x, y) + dz); o.scale = (s, s, sz or s); o.rotation_euler[2] = rz; return o
TOWN = []
def town(p, k):
    c = P3(p); random.seed(int(p["lat"] * 1000)); u = de * .0050; turn = random.random() * 3; R_ = de * .030 * k; TOWN.append((c.x, c.y, R_ * 1.7))
    for i in range(-10, 11):
        for j in range(-10, 11):  # streets
            x, y = i * u * 2.05 + (i // 3) * u * .9 + random.gauss(0, u * .18), j * u * 1.75 + (j // 2) * u * .8 + random.gauss(0, u * .18); d = math.hypot(x, y) / R_
            if d > 1.25 or random.random() < max(.06, d * d * .7): continue
            X, Y = c.x + x * math.cos(turn) - y * math.sin(turn), c.y + x * math.sin(turn) + y * math.cos(turn); s = u * random.uniform(.78, 1.2); inst(random.choice(HOMES), X, Y, s, turn + random.choice((0, math.pi / 2)) + random.gauss(0, .06), s * random.uniform(.8, 1.5))
first = {id(ROAD[0]), id(ROAD[-1])} if ROAD else set()
for p in PL: town(p, 1.35 if id(p) in first else 1.0)
# ---------- the road and the attacks, with the vehicles
def keep_linear(o):
    a = getattr(o, "animation_data", None)
    for la in (a.action.layers if a and a.action else ()):
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
LEAD = {}; PUFF = []
def drive(pts, zs, up, when, gap, count, f1, scale, wide, name=""):
    """vehicles along a line; when(f) = how far the front one is (0..1)"""
    tot = [0]
    for a, c in zip(pts, pts[1:]): tot.append(tot[-1] + math.dist(a, c))
    L = tot[-1]; tot = np.array(tot); PX, PY, PZ = [np.array(q) for q in (*zip(*pts), zs)]
    def spot(d): return [float(np.interp(d, tot, q)) for q in (PX, PY, PZ)]
    for i in range(count):
        c = CARS[i % len(CARS)]; o = D.objects.new("car", None); o.instance_type = "COLLECTION"; o.instance_collection = c; S.collection.objects.link(o); o.rotation_mode = "XYZ"; o.scale = (scale,) * 3; off = (wide if i % 2 else -wide) if wide and count > 3 else 0
        for f in range(0, N + 2, 2):
            d = when(f / F) * L - (i // 2 if wide and count > 3 else i) * gap - (gap * .45 if i % 2 and wide and count > 3 else 0); o.hide_render = d <= 0; o.keyframe_insert("hide_render", frame=f); d = max(1e-3, min(L * .999, d)); e = scale * 1.6
            x0, y0, z0 = spot(max(0, d - e)); x1, y1, z1 = spot(min(L, d + e)); h = math.atan2(y1 - y0, x1 - x0); s = math.hypot(x1 - x0, y1 - y0) or 1; x, y, z = spot(d)
            o.location = (x - math.sin(h) * off, y + math.cos(h) * off, z + up + W * .03); o.rotation_euler = (math.atan2(z1 - z0, s), 0, h - math.pi / 2); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
            if i == 0 and name: LEAD.setdefault(name, {})[f] = (o.location.copy(), not o.hide_render)
            if f % max(2, 2 * round(3 * F)) == (2 * i) % max(2, 2 * round(3 * F)) and not o.hide_render and d < L * .985: PUFF.append((o.location - Vector((math.cos(h), math.sin(h), 0)) * scale * 2.6, f, scale))
        keep_linear(o)
CAR = W * 3.4; WHEN = {}
if ROAD:
    WHEN[id(ROAD[0])] = 6
    if len(ROAD) > 1:
        pts = [XY(p["lat"], p["lon"]) for p in ROAD]; road = drape(smooth(pts), .045); zs = lift(road, [W * 4.6] * len(road), 4); lens = [math.dist(a, b_) for a, b_ in zip(pts, pts[1:])]
        ribbon(road, W * 9, glow("road light", (1, .45, .03), 1.1, lambda n, l: math_(n, l, "MULTIPLY", reveal(n, l, 14, 92)[0], halo(2.2, .30)(n, l))), W * .25, zs); ribbon(road, W * 3.5, lit("road edge", (.055, .04, .03), .05, lambda n, l: reveal(n, l, 14, 92)[0]), W * .34, zs); ribbon(road, W * 3.0, lit("road", (.86, .27, .012), .30, lambda n, l: reveal(n, l, 14, 92)[0]), W * .43, zs)
        for i, p in enumerate(ROAD[1:]): WHEN[id(p)] = 14 + 78 * sum(lens[:i + 1]) / max(.001, sum(lens)) - 6
        if CARS: drive(road, zs, W * .43, lambda f: max(0, min(1, (f - 14) / 78 * 1.02)) * .985, CAR * 5.6, 5, 92, CAR * .92, 0, "road")
for i, p in enumerate(NAME): WHEN[id(p)] = 8 + 6 * i
t0 = 100 if len(ROAD) > 1 else 40; each = min(20, 62 / max(1, len(HIT))); ease = lambda u: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, u)))
SOFT = lambda k: lambda n, l: (lambda oi: math_(n, l, "MULTIPLY", math_(n, l, "MULTIPLY", n.new("ShaderNodeObjectInfo").outputs["Alpha"], 1.0), k))(None)
RING = glow("ring", (1, .02, .008), 1.25, SOFT(1.0)); DISC = glow("disc", (.9, .01, .005), .8, lambda n, l: math_(n, l, "MULTIPLY", math_(n, l, "POWER", (lambda g, t: (setattr(g, "gradient_type", "SPHERICAL"), l.new(t.outputs["Object"], g.inputs[0]), g.outputs[1])[2])(n.new("ShaderNodeTexGradient"), n.new("ShaderNodeTexCoord")), 1.6), n.new("ShaderNodeObjectInfo").outputs["Alpha"]))
def smoke():
    m, n, l, b = new("smoke"); n.remove(b); tc = n.new("ShaderNodeTexCoord"); oi = n.new("ShaderNodeObjectInfo"); mv = n.new("ShaderNodeVectorMath"); l.new(tc.outputs["Object"], mv.inputs[0]); l.new(math_(n, l, "MULTIPLY", oi.outputs["Random"], 50.0), mv.inputs[1]); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.6; no.inputs["Detail"].default_value = 7; no.inputs["Distortion"].default_value = .5; l.new(mv.outputs[0], no.inputs[0])
    g = n.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; l.new(tc.outputs["Object"], g.inputs[0]); a = math_(n, l, "MULTIPLY", math_(n, l, "MULTIPLY", rng_(n, l, no.outputs[0], .3, .62, smooth=True), g.outputs[1]), math_(n, l, "MULTIPLY", oi.outputs["Alpha"], 2.2), True); d = n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.10, .088, .08, 1); t = n.new("ShaderNodeBsdfTransparent"); x = n.new("ShaderNodeMixShader"); l.new(a, x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(d.outputs[0], x.inputs[2]); l.new(x.outputs[0], n["Material Output"].inputs[0]); return m
SMOKE = smoke(); CARD = pyd([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]); CARD.materials.append(SMOKE)
def look(o): q = o.constraints.new("COPY_ROTATION"); q.target = co
def alpha(o, f, v): o.color = (1, 1, 1, v); o.keyframe_insert("color", frame=max(0, fr(f)))
def ring(c, r0, f0):
    k = 72; v = []; f = []
    for i in range(k): a = 2 * math.pi * i / k; v += [(math.cos(a) * q, math.sin(a) * q, 0) for q in (.90, 1)]; f.append((2 * i, 2 * i + 1, (2 * i + 3) % (2 * k), (2 * i + 2) % (2 * k)))
    me = pyd(v, f); me.materials.append(RING)
    for j in range(3):  # three waves, again and again
        o = quiet(obj("ring", me, None)); o.location = (c.x, c.y, max(H(c.x + r0 * .7 * a, c.y + r0 * .7 * e) for a in (-1, 0, 1) for e in (-1, 0, 1)) + W * 4); show(o, f0); t = f0 + j * 9
        while t < 200:
            for a, q, z in ((t, .15, 0), (t + 3, .35, 1), (t + 26, 1, 0)): o.scale = (r0 * q,) * 3; o.keyframe_insert("scale", frame=fr(a)); alpha(o, a, z)
            t += 27
    q = pyd([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]); o = quiet(obj("disc", q, DISC)); o.location = (c.x, c.y, max(H(c.x + r0 * .7 * a, c.y + r0 * .7 * e) for a in (-1, 0, 1) for e in (-1, 0, 1)) + W * 3); o.scale = (r0 * 1.15,) * 3; show(o, f0); alpha(o, f0, 0); alpha(o, f0 + 6, .8); alpha(o, 192, .55)
    random.seed(int(c.x * 999))
    for j in range(9):  # smoke that rises and drifts
        o = obj("smoke", CARD, None); look(o); o.visible_shadow = False; x, y = c.x + random.gauss(0, r0 * .16), c.y + random.gauss(0, r0 * .16); a = f0 + 3 + j * 4; show(o, a); z = H(x, y); g_ = r0 * random.uniform(.8, 1.1)
        for u, s, al in ((0, .10, 0), (.15, .22, .7), (.6, .5, .5), (1, .85, .16)): o.location = (x + g_ * u * .7, y + g_ * u * .25, z + g_ * (.1 + 1.25 * u)); o.scale = (r0 * s,) * 3; o.keyframe_insert("location", frame=fr(a + 60 * u)); o.keyframe_insert("scale", frame=fr(a + 60 * u)); alpha(o, a + 60 * u, al)
        o.rotation_mode = "XYZ"
for i, p in enumerate(HIT):
    f0 = t0 + i * each; WHEN[id(p)] = f0 + 12 if start else f0; far_ = de * .05; ring(P3(p), far_, f0 + 17 if start else f0 + 2)
    if not start: continue
    a, b_ = P3(start).xy, P3(p).xy; L = (b_ - a).length; full = curve(i, p)
    if not full: continue
    head = min(L * .42, de * .052); wid = min(W * 5.2, L * .09)
    wd = [wid * (.38 + .62 * (k / (len(full) - 1)) ** .8) for k in range(len(full))]; zs = lift(full, [wid * 2.1] * len(full), 5); tot = [0]
    for m_, k in zip(full, full[1:]): tot.append(tot[-1] + math.dist(m_, k))
    LL = tot[-1]; stop = max(.3, 1 - head * .8 / LL); go = lambda f, f0=f0, stop=stop: ease((f - f0) / 20) * stop
    def arrow(name, c, pw, grow_, up, k0, edge_=False):
        def al(n, l):
            v = n.new("ShaderNodeValue"); o = v.outputs[0]
            for f in range(max(0, int(f0) - 1), int(f0) + 23): o.default_value = go(f) if go(f) > 0 else -.02; o.keyframe_insert("default_value", frame=fr(f))
            q = n.new("ShaderNodeAttribute"); q.attribute_name = "t"; return math_(n, l, "MULTIPLY", math_(n, l, "LESS_THAN", q.outputs["Fac"], o), rng_(n, l, q.outputs["Fac"], 0, .22, .25, k0))
        ribbon(full, [w_ + grow_ for w_ in wd], lit(name, c, pw * .45, al), up, zs); me = pyd([(head + grow_ * 1.9, 0, 0), (-grow_, wid * 2.05 + grow_ * 1.7, 0), (head * .16 - grow_, 0, 0), (-grow_, -wid * 2.05 - grow_ * 1.7, 0)], [(0, 1, 2), (0, 2, 3)]); o = quiet(obj("head", me, glow(name + " head", c, pw, k0))); show(o, f0 + 1)
        for f in range(max(0, int(f0) - 1), int(f0) + 23):
            s = go(f) * LL; k = min(len(full) - 2, max(0, int(np.searchsorted(tot, s)) - 1)); t = (s - tot[k]) / max(1e-6, tot[k + 1] - tot[k]); x, y = [full[k][c_] + (full[k + 1][c_] - full[k][c_]) * t for c_ in (0, 1)]; k2 = min(len(full) - 1, k + 6); h = math.atan2(full[k2][1] - y, full[k2][0] - x) if k2 > k else 0
            z = max(H(x + math.cos(h) * head * a_ - math.sin(h) * wid * 2 * c_, y + math.sin(h) * head * a_ + math.cos(h) * wid * 2 * c_) for a_ in (0, .33, .66, 1) for c_ in (-1, -.5, 0, .5, 1) if abs(c_) <= 1 - a_ + .01)
            o.location = (x, y, max(z, zs[k]) + up); o.rotation_euler = (0, 0, h); o.keyframe_insert("location", frame=fr(f)); o.keyframe_insert("rotation_euler", frame=fr(f))
    arrow("arrow edge", (1, .80, .72), .95, W * .8, W * .7, .95); arrow("arrow", (.80, .004, .004), .82, 0, W * 1.0, .96)
    if CARS and L > de * .12: drive(full, zs, W * .75, lambda f, f0=f0, stop=stop: max(0, min(1, (f - f0 - 6) / max(30, 196 - f0 - 6))) * stop * .60, CAR * 7.2, max(2, min(6, int(L * .55 / (CAR * 3.6)))), f0, CAR * .95, CAR * 1.4, "attack" if i == max(range(len(HIT)), key=lambda k: (P3(HIT[k]).xy - a).length) else "")
# dust behind the wheels
if PUFF:
    m, n, l, b = new("dust"); n.remove(b); tc = n.new("ShaderNodeTexCoord"); oi = n.new("ShaderNodeObjectInfo"); mv = n.new("ShaderNodeVectorMath"); l.new(tc.outputs["Object"], mv.inputs[0]); l.new(math_(n, l, "MULTIPLY", oi.outputs["Random"], 50.0), mv.inputs[1]); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.5; no.inputs["Detail"].default_value = 6; l.new(mv.outputs[0], no.inputs[0])
    g = n.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; l.new(tc.outputs["Object"], g.inputs[0]); a = math_(n, l, "MULTIPLY", math_(n, l, "MULTIPLY", rng_(n, l, no.outputs[0], .32, .68, smooth=True), g.outputs[1]), oi.outputs["Alpha"], True); d = n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.72, .52, .34, 1); t = n.new("ShaderNodeBsdfTransparent"); x = n.new("ShaderNodeMixShader"); l.new(a, x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(d.outputs[0], x.inputs[2]); l.new(x.outputs[0], n["Material Output"].inputs[0])
    CARD2 = pyd([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]); CARD2.materials.append(m); random.seed(6)
    for q, f, k in PUFF[:260]:
        o = obj("puff", CARD2, None); look(o); o.visible_shadow = False; w_ = random.uniform(.8, 1.2); life = 26 * F
        for u, z, al in ((0, 1.0, 0), (.12, 1.5, .8), (.5, 2.6, .5), (1, 3.8, 0)): o.location = q + Vector((k * u * 1.2, k * u * .6, k * (.5 + 1.6 * u))); o.scale = (k * z * w_,) * 3; o.color = (1, 1, 1, al); fz = round(f + life * u); o.keyframe_insert("location", frame=fz); o.keyframe_insert("scale", frame=fz); o.keyframe_insert("color", frame=fz)
        for fz, hid in ((0, True), (f, False), (round(f + life), True)): o.hide_render = hid; o.keyframe_insert("hide_render", frame=fz)
# ---------- name plates: always the same size on the screen, never on top of each other at the end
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
def plate(w, h, r, k=8):
    v = [(cx + r * math.cos(a), cy + r * math.sin(a), 0) for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)) for a in [R(a0 + 90 * i / k) for i in range(k + 1)]]
    return pyd(v, [tuple(range(len(v)))])
DARK = glow("plate", (.008, .014, .028), .7, .88); WHITE = glow("letters", (1, 1, 1), 2.6); SOFTW = glow("country", (1, .98, .92), 1.7, .72)
ROLE = {"road": glow("mark road", (1, .33, .005), 1.05), "attack": glow("mark attack", (.9, .005, .005), 1.0), "name": glow("mark name", (.75, .80, .86), 1.1)}
def words(t, m, space=1):
    c = D.curves.new("t", "FONT"); c.body = t; c.size = 1; c.align_x = "CENTER"; c.space_character = space; c.materials.append(m)
    if font(t): c.font = font(t)
    o = quiet(D.objects.new("t", c)); S.collection.objects.link(o); bpy.context.view_layer.update(); xs = [q[0] for q in o.bound_box]; ys = [q[1] for q in o.bound_box]; return o, (min(xs), max(xs), min(ys), max(ys))
def stand(e, pos, size, f0, dz, pole=None, half=.8):
    for f in range(max(0, fr(f0) - 1), N + 2, 2):
        far = (CAMS[f] - pos).length * size; u = min(1, max(0, (f / F - f0) / 9)); pop = 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2; up = dz * far; e.location = pos + Vector((0, 0, up)); e.scale = (max(1e-4, far * pop),) * 3; e.keyframe_insert("location", frame=f); e.keyframe_insert("scale", frame=f)
        if pole: pole.scale = (far, far, max(1e-4, (up - half * far) * min(1, u * 1.4))); pole.location = pos; pole.keyframe_insert("scale", frame=f)
S.frame_set(N); bpy.context.view_layer.update(); S.render.resolution_x = 1920; S.render.resolution_y = 1080
from bpy_extras.object_utils import world_to_camera_view as seen
from map_names import NAMES, DISPUTED  # 🌍 every country, in the map's language
NM = NAMES.get(LANG) or NAMES["en"]; GOLDW = glow("country of a town", (1, .80, .42), 1.9)
SZ = .038; asp = 16 / 9; unit = SZ * cd.lens / 36; put = [(q.x, q.y, .05, .075) for q in (seen(S, co, P3(p)) for p in PL)]
def clash(x, y, w, h): return any(abs(x - a) < (w + c) / 2 and abs(y - b_) < (h + d) / 2 for a, b_, c, d in put)
for p in sorted(PL, key=lambda p: (p["role"] == "name", -P3(p).y)):
    pos = P3(p); v = seen(S, co, pos); t, (x0, x1, y0, y1) = words(p["name"], WHITE); land_ = NM.get(p.get("cc") or "", ""); w = x1 - x0 + 1.25; h = 1.55; half = .8; e = D.objects.new("e", None); S.collection.objects.link(e); look(e); best_ = (2.3, 0)
    if land_: t2, (a0, a1, *_r) = words(land_, GOLDW); w = max(w, (a1 - a0) * .62 + 1.25); h = 2.25; half = 1.15  # 🗺️ Dec 31 (Fik: "Gallabat Sudan, Metema Ethiopia"): its country, small under the name
    tilt = max(.25, abs(math.cos(co.rotation_euler.x - math.pi / 2)) if False else math.sin(co.rotation_euler.x))
    for _, z, k in sorted((z + (.5 if k else 0), z, k) for z in (2.3, 3, 3.8, 4.6, 5.4, 6.4, 7.4) for k in (0, 1, -1)):
        x_, y_ = v.x + k * (w / 2 - .5) * unit, v.y + z * tilt * unit * asp
        if not clash(x_, y_, w * unit + .008, h * unit * asp + .012) and .015 < x_ - w * unit / 2 and x_ + w * unit / 2 < .985 and y_ < .95: best_ = (z, k); put.append((x_, y_, w * unit, h * unit * asp)); break
    z, k = best_; sx_ = k * (w / 2 - .5); pl_ = quiet(obj("plate", plate(w, h, .22), DARK)); mk = quiet(obj("mark", plate(.16, h - .5, .07), ROLE[p["role"]])); t.location = (sx_ + .14 - (x0 + x1) / 2, -.03 if land_ else -.36, .03)
    if land_: t2.scale = (.62,) * 3; t2.location = (sx_ + .14 - (a0 + a1) / 2 * .62, -.80, .03); t2.parent = e; show(t2, WHEN[id(p)])
    for o, q in ((pl_, (sx_, 0, 0)), (mk, (sx_ - w / 2 + .33, 0, .02))): o.location = q
    for o in (pl_, mk, t): o.parent = e; show(o, WHEN[id(p)])
    r = .045; pole = quiet(obj("pole", pyd([(r * math.cos(a), r * math.sin(a), q) for q in (0, 1) for a in [i * math.pi / 3 for i in range(6)]], [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]), WHITE)); show(pole, WHEN[id(p)]); dot = D.meshes.new("dot"); import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.17); bm.to_mesh(dot); dq = quiet(obj("dot", dot, ROLE[p["role"]])); show(dq, WHEN[id(p)]); stand(dq, pos, SZ, WHEN[id(p)], .05); stand(e, pos, SZ, WHEN[id(p)], z + half - .8, pole, half)
# who drives: a plate that goes with the first vehicle
SAND = glow("mark who", (.95, .72, .30), 1.2)
for key, track in LEAD.items():
    if not WHO: break
    t, (x0, x1, y0, y1) = words(WHO, WHITE); w = x1 - x0 + 1.25; h = 1.55; e = D.objects.new("e", None); S.collection.objects.link(e); look(e); pl_ = quiet(obj("plate", plate(w, h, .22), DARK)); mk = quiet(obj("mark", plate(.16, h - .5, .07), SAND)); mk.location = (-w / 2 + .33, 0, .02); t.location = (.14 - (x0 + x1) / 2, -.36, .03); r = .045
    pole = quiet(obj("pole", pyd([(r * math.cos(a), r * math.sin(a), q) for q in (0, 1) for a in [i * math.pi / 3 for i in range(6)]], [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]), WHITE))
    for o in (pl_, mk, t): o.parent = e
    first_ = [f for f, (_, on) in sorted(track.items()) if on and f / F > (26 if key == "road" else 0)]; last_ = 97 if key == "road" else 999; far_side = -1 if key == "attack" else 0
    for f, (q, on) in sorted(track.items()):
        far = (CAMS[f] - q).length * SZ * .92; up = (3.4 if key == "road" else 2.5) * far; u = min(1, max(0, (f - first_[0]) / F / 9)) if first_ else 0; see = bool(first_) and f >= first_[0] and f / F < last_; e.location = q + Vector((0, 0, up)); e.scale = (max(1e-4, far * (1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2)),) * 3; pole.location = q; pole.scale = (far, far, max(1e-4, up - .8 * far)); e.keyframe_insert("location", frame=f); e.keyframe_insert("scale", frame=f); pole.keyframe_insert("location", frame=f); pole.keyframe_insert("scale", frame=f)
        for o in (pl_, mk, t, pole): o.hide_render = not see; o.keyframe_insert("hide_render", frame=f)
    for o in (e, pole): keep_linear(o)
    if key == "attack" and track: q = seen(S, co, track[max(track)][0]); put.append((q.x, q.y + 2.5 * tilt * unit * asp, w * unit, h * unit * asp))
BOX = {}
def inside(lo, la, r):
    b = BOX.get(id(r)) or BOX.setdefault(id(r), (min(q[0] for q in r), min(q[1] for q in r), max(q[0] for q in r), max(q[1] for q in r)))
    if not (b[0] <= lo <= b[2] and b[1] <= la <= b[3]): return False
    c = False; j = r[-1]
    for i in r:
        if (i[1] > la) != (j[1] > la) and lo < (j[0] - i[0]) * (la - i[1]) / (j[1] - i[1]) + i[0]: c = not c
        j = i
    return c
polys = [(ge["i"], ringof(po[0])) for ge in WD["geo"] if ge["i"] in NM for po in ([ge["a"]] if ge["t"] == "P" else ge["a"])]; best = {}; CS = 1.25; wide = {}
for ix in range(-10, 11):
    for iy in range(-7, 8):
        x, y = ce.x + ix / 10 * de * .5, ce.y + iy / 7 * de * .34; v = seen(S, co, Vector((x, y, H(x, y)))); la, lo = GEO(x, y)
        for who, r in polys:
            if .05 < v.x < .95 and .1 < v.y < .9 and inside(lo, la, r):
                if who not in wide: t, (x0, x1, *_r) = words(NM[who], SOFTW, 1.35); wide[who] = (x1 - x0) * CS * unit; D.objects.remove(t)
                w = wide[who]; h = CS * unit * asp
                if .02 + w / 2 < v.x < .98 - w / 2 and not clash(v.x, v.y + h * .4, w * 1.08, h * 1.7): best.setdefault(who, []).append((min(math.dist((v.x, v.y), (a, b_)) for a, b_, _, _ in put), x, y, v.x, v.y))
for who, spots in sorted(best.items(), key=lambda q: -max(q[1])[0])[:6]:  # (the six with the most room)
    w = wide[who]; h = CS * unit * asp; spots = [q for q in sorted(spots, reverse=True) if q[0] > .07 and not clash(q[3], q[4] + h * .4, w * 1.08, h * 1.7)]
    if spots:
        _, x, y, a, b_ = spots[0]; put.append((a, b_ + h * .4, w, h * 1.4)); t, _b = words(NM[who], SOFTW, 1.35); e = D.objects.new("e", None); S.collection.objects.link(e); look(e); t.parent = e; f0 = 84 if len(ROAD) > 1 else 20; show(t, f0); stand(e, Vector((x, y, H(x, y) + de * .02)), SZ * CS, f0, 0)
if DASHED:  # the small word beside the dashed border: where it is seen, far from the other words
    t, (x0, x1, *_r) = words(DISPUTED.get(LANG) or DISPUTED["en"], SOFTW); cs = .72; w = (x1 - x0) * cs * unit; h = cs * unit * asp; free = []
    for q in DASHED[::2]:
        v = seen(S, co, q)
        if .03 + w / 2 < v.x < .97 - w / 2 and .08 < v.y < .92 and not clash(v.x, v.y + h * .9, w * 1.05, h * 1.6): free.append((min(math.dist((v.x, v.y), (a, b_)) for a, b_, _, _ in put), tuple(q)))
    if free: q = Vector(max(free)[1]); e = D.objects.new("e", None); S.collection.objects.link(e); look(e); t.parent = e; t.location = (0, .45, 0); f0 = 84 if len(ROAD) > 1 else 20; show(t, f0); stand(e, q + Vector((0, 0, de * .01)), SZ * cs, f0, 0)
    else: D.objects.remove(t)
    print("DISPUTED", "word" if free else "no room for the word", flush=True)
# ---------- trees on the lower, flatter land
import bmesh
def tree(c, lobes):
    bm = bmesh.new()
    for x, y, z, r in lobes: bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation((x, y, z + .75)) @ Matrix.Diagonal((1, 1, .42, 1)))
    for v in bm.verts: v.co += v.normal * (.20 * noise.noise(v.co * 3.1) + .10 * noise.noise(v.co * 8.3))
    k = len(bm.faces); bmesh.ops.create_cone(bm, segments=7, radius1=.10, radius2=.06, depth=1.3, matrix=Matrix.Translation((0, 0, .5))); bm.faces.ensure_lookup_table(); bark = [q.index for q in bm.faces][k:]; me = D.meshes.new("tr"); bm.to_mesh(me); me.materials.append(mat("tree", c, .95)); me.materials.append(mat("bark", (.16, .10, .06), .95))
    for q in bark: me.polygons[q].material_index = 1
    return me
from mathutils import Matrix
WOOD = [tree((.085, .125, .03), ((0, 0, .5, 1), (.8, .3, .35, .65))), tree((.12, .14, .045), ((0, 0, .45, .9), (-.6, .5, .3, .6), (.3, -.7, .3, .55))), tree((.065, .105, .03), ((0, 0, .6, 1),))]; k = 0; random.seed(8)
clear = [(q, W * 9) for q in (road[::6] if len(ROAD) > 1 else [])]; cx_ = np.array([q[0] for q in clear]) if clear else np.zeros((0, 2))
for _ in range(60000):
    x, y = ce.x + random.gauss(0, de * .85), ce.y + random.gauss(0, de * .7)
    if k > 8000: break
    if abs(x) > SX or abs(y) > SY or noise.noise((x * 7 / de, y * 7 / de, 9)) + random.uniform(-.16, .16) < .13: continue
    j, i = int((y + SY) / (2 * SY) * (ny - 1)), int((x + SX) / (2 * SX) * (nx - 1)); e = de * .006
    if LAKE[j, i] > .05 or not LAND[j, i] or abs(H(x + e, y) - H(x - e, y)) + abs(H(x, y + e) - H(x, y - e)) > e * 1.6 or any(math.hypot(x - a, y - b_) < r for a, b_, r in TOWN) or (len(cx_) and np.min(np.hypot(cx_[:, 0] - x, cx_[:, 1] - y)) < W * 9): continue
    inst(random.choice(WOOD), x, y, random.uniform(.0011, .0024) * de, random.random() * 6); k += 1
# ---------- thin clouds: the camera falls through them at the start
m, n, l, b = new("cloud"); n.remove(b); tc = n.new("ShaderNodeTexCoord"); oi = n.new("ShaderNodeObjectInfo"); mv = n.new("ShaderNodeVectorMath"); l.new(tc.outputs["Object"], mv.inputs[0]); l.new(math_(n, l, "MULTIPLY", oi.outputs["Random"], 40.0), mv.inputs[1]); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.5; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .6; no.inputs["Distortion"].default_value = .3; l.new(mv.outputs[0], no.inputs[0])
g = n.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; l.new(tc.outputs["Object"], g.inputs[0]); a = math_(n, l, "MULTIPLY", math_(n, l, "MULTIPLY", rng_(n, l, no.outputs[0], .46, .72, smooth=True), rng_(n, l, g.outputs[1], 0, .5, smooth=True)), oi.outputs["Alpha"]); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (.95, .97, 1, 1); e.inputs[1].default_value = 1.0; t = n.new("ShaderNodeBsdfTransparent"); x = n.new("ShaderNodeMixShader"); l.new(a, x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], n["Material Output"].inputs[0])
CL = pyd([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]); CL.materials.append(m); random.seed(21); c0 = CAMS[0]
for i in range(16):
    u = random.uniform(.18, .62); p = c0.lerp(Vector((ca_.x, ca_.y, ca_.z)), u); s = da * random.uniform(.16, .34); o = quiet(obj("cloud", CL, None)); o.location = (p.x + random.gauss(0, da * .42), p.y + random.gauss(0, da * .3), p.z); o.scale = (s * 1.7, s, s); o.rotation_euler[2] = random.random() * 6; alpha(o, 0, .8); alpha(o, 18, .7); alpha(o, 50, 0); o.hide_render = False; o.keyframe_insert("hide_render", frame=0); o.hide_render = True; o.keyframe_insert("hide_render", frame=fr(52))
# ---------- light: a low sun from the upper left, as on good printed maps, and a blue sky
su = D.lights.new("s", "SUN"); su.energy = 5.6; su.angle = R(.8); su.color = (1, .87, .70); so = D.objects.new("s", su); S.collection.objects.link(so); so.rotation_euler = (R(56), 0, R(-128) + math.pi)
w = D.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.45, .58, .80, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .42
print("MAP", len(PL), "places · road", len(ROAD), "· attacks", len(HIT), "· countries", ",".join(best), "· trees", k, "· vehicles", len(CARS) and "yes", flush=True)
# ---------- draw: the same way as the other 3D scenes
src = open(os.path.join(HERE, "scene3d_scene.py"), encoding="utf-8").read(); S.view_settings.exposure = .85; src = src.replace("motion_blur_shutter=.5", "motion_blur_shutter=.16").replace("AgX - Medium High Contrast", "AgX - Punchy"); exec(compile(src[src.index("# ---------- draw"):], "scene3d_scene.py", "exec"))
