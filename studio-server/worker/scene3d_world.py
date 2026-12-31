"""🚗✈️🚢🏙️ Cars, planes, ships and city streets for HehuLab Studio (Dec 29, Fik: "please do full 3D with cars, planes etc."). Every model is made by our own code: no brand, no real airline or ship line.
python scene3d_world.py x <pictures>   ·   SHOT = {"id": "cars", "place": city | highway, "cam": follow | side | drone, "light"}
                                          | {"id": "plane", "kind": airliner | fighter | drone, "act": fly | takeoff, "light"} | {"id": "ship", "kind": cargo | warship, "cam": side | bow | drone, "light"}
The tools (box, tube, ball, wheel …) and the drawing part come from scene3d_scene.py, so the way to the graphics card stands in one place."""
import bpy, bmesh, math, random, sys, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = {"id": "cars", "light": "morning", **json.loads(os.environ.get("SHOT") or "{}")}
SRC = open(os.path.join(HERE, "scene3d_scene.py"), encoding="utf-8").read(); G_ = {"__name__": "tools", "__file__": os.path.join(HERE, "scene3d_scene.py")}
exec(compile(SRC[:SRC.index("# ---------- pickup truck")], "scene3d_scene.py", "exec"), G_)
for k in ("S", "D", "R", "Vector", "Matrix", "noise", "mat", "ramp", "plain", "dusty", "coll", "add", "pyd", "box", "tube", "path", "ball", "torus", "wheel", "body", "CUR", "SPIN", "BLK", "RUB", "STEEL", "GUNM", "SKIN", "BOOT"): globals()[k] = G_[k]
W = coll("world"); S.collection.children.link(W); random.seed(11)
FPS = 24; N = int(sys.argv[2]) if len(sys.argv) > 2 else 192; T = N / FPS; LIGHT = SHOT["light"]; NIGHT = LIGHT == "night"
def here(c=None): CUR[0] = c or W
def paint(name, c, rough=.28, flake=0): return plain(name, c, rough, .0, Coat_Weight=1, Coat_Roughness=.04)
def glow(name, c, k): return plain(name, c, .4, 0, Emission_Color=(*c, 1), Emission_Strength=k)
GLASS = plain("window", (.006, .009, .012), .03, 0, Coat_Weight=1, Coat_Roughness=.02); CHROME = plain("chrome", (.62, .63, .65), .16, 1); ALLOY = plain("alloy", (.42, .43, .45), .3, 1); PLASTIC = plain("plastic", (.025, .025, .027), .55); RUBBER = plain("tyre", (.018, .018, .019), .85)
HEADL = glow("headlight", (1, .95, .84), 28 if NIGHT else 5); TAIL = glow("taillight", (.9, .012, .008), 3.2 if NIGHT else 1.6); AMBER = plain("amber", (.8, .22, .01), .25); PLATE = plain("plate", (.8, .8, .76), .5)
def inst(c, loc=(0, 0, 0), rz=0, s=1):
    o = D.objects.new("i", c if isinstance(c, bpy.types.Mesh) else None)
    if not isinstance(c, bpy.types.Mesh): o.instance_type = "COLLECTION"; o.instance_collection = c
    W.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rz); o.scale = (s,) * 3 if not isinstance(s, tuple) else s; return o
def key(o, p, f): o.keyframe_insert(p, frame=f)
def linear(o):
    a = getattr(o, "animation_data", None)
    for la in (a.action.layers if a and a.action else ()):
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
def mesh(v, f, m, name="m", mats=None, idx=None, smooth=False, sub=0, bevel=0):
    o = add(name, pyd(v, f), m, smooth=smooth, sub=sub, bevel=bevel)
    for x in mats or (): o.data.materials.append(x)
    if idx is not None: o.data.polygons.foreach_set("material_index", idx)
    return o
def loft(rings, m, closed=True, caps=True, sub=0, mats=None, pick=None, name="loft"):
    """rings of points → a smooth skin; pick(i, j) = which material the face between ring i and i+1 at point j has"""
    k = len(rings[0]); v = [p for r in rings for p in r]; f = []; idx = []
    for i in range(len(rings) - 1):
        for j in range(k if closed else k - 1): f.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)); idx.append(pick(i, j) if pick else 0)
    if caps: f += [tuple(range(k))[::-1], tuple((len(rings) - 1) * k + j for j in range(k))]; idx += [0, 0]
    o = mesh(v, f, m, name, mats, idx, True, sub); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
# ---------- cars: a side line, grown into a body
#   y, bottom, half width, belt (where the windows start), top, half width of the top
CARS = {
 "sedan": ([(2.32, .34, .60, .56, .60, .50), (2.26, .24, .80, .66, .72, .66), (2.0, .20, .88, .74, .80, .74), (1.35, .20, .91, .82, .90, .78), (.95, .20, .91, .87, .96, .78), (.30, .20, .91, .90, 1.36, .62), (-.02, .20, .91, .905, 1.44, .60), (-.10, .20, .91, .91, 1.45, .60), (-.75, .20, .91, .92, 1.445, .60), (-.83, .20, .91, .925, 1.44, .60), (-1.15, .20, .91, .94, 1.37, .60), (-1.72, .20, .90, .96, 1.05, .70), (-2.05, .22, .88, .96, 1.02, .72), (-2.26, .30, .80, .88, .95, .64), (-2.32, .40, .62, .70, .78, .54)], ({4, 5, 7, 9}, {4, 5}, {10}), 1.40, .335),
 "suv": ([(2.34, .42, .66, .70, .76, .56), (2.28, .32, .86, .86, .93, .72), (2.0, .28, .93, .95, 1.02, .80), (1.3, .28, .95, 1.02, 1.10, .82), (1.0, .28, .95, 1.05, 1.15, .82), (.42, .28, .95, 1.07, 1.66, .70), (.12, .28, .95, 1.08, 1.76, .68), (.02, .28, .95, 1.08, 1.77, .68), (-.72, .28, .95, 1.09, 1.785, .68), (-.82, .28, .95, 1.09, 1.785, .68), (-1.62, .28, .95, 1.10, 1.76, .68), (-1.76, .28, .95, 1.10, 1.74, .68), (-2.08, .30, .94, 1.10, 1.62, .70), (-2.30, .38, .88, 1.08, 1.15, .74), (-2.35, .48, .70, .90, .96, .6)], ({4, 5, 7, 9}, {4, 5}, {12}), 1.43, .385),
 "van": ([(2.42, .42, .66, .72, .80, .60), (2.36, .32, .84, .98, 1.08, .74), (2.15, .28, .90, 1.10, 1.24, .80), (1.95, .28, .91, 1.14, 1.42, .80), (1.45, .28, .91, 1.16, 1.92, .74), (1.20, .28, .91, 1.16, 2.02, .73), (.62, .28, .91, 1.16, 2.06, .73), (.52, .28, .91, 1.16, 2.06, .73), (-.70, .28, .91, 1.16, 2.06, .73), (-.80, .28, .91, 1.16, 2.06, .73), (-1.95, .28, .91, 1.16, 2.05, .73), (-2.10, .28, .91, 1.16, 2.03, .73), (-2.32, .30, .90, 1.16, 1.96, .72), (-2.42, .36, .86, 1.10, 1.50, .72), (-2.45, .46, .72, .9, 1.0, .6)], ({3, 4, 5, 7, 9}, {3, 4}, {12}), 1.52, .345)}
def car(name, kind, P, taxi=False):
    c = coll(name); ST, (SIDE, WIND, REAR), wy, rad = CARS[kind]; rings = []
    for y, zb, w, zs, zr, wr in ST:
        up = max(0, zr - zs); h = [(0, zb), (w * .72, zb), (w * .95, zb + .05), (w * 1.0, zb + (zs - zb) * .45), (w * 1.0, zs - .07), (w * .972, zs), (w * .972 + (wr - w * .972) * .10, zs + up * .06), (wr + (w * .972 - wr) * .12, zs + up * .86), (wr * .93, zs + up * .955), (wr * .55, zr), (0, zr + .012 * (up > .3))]
        rings.append([(x, y, z) for x, z in h] + [(-x, y, z) for x, z in h[-2:0:-1]])
    def pick(i, j):
        j_ = j if j < 10 else 19 - j
        if j_ == 6 and i in SIDE: return 1                    # side windows; the posts between them stay painted
        if j_ >= 8 and i in WIND | REAR: return 1
        return 2 if j_ <= 1 else 0
    o = loft(rings, P, mats=(GLASS, PLASTIC), pick=pick, sub=2, name="body")
    L = ST[0][0]; Wd = max(q[2] for q in ST); belt = ST[4][3]
    for y in (wy, -wy + (.05 if kind != "van" else .0)):
        k = tube((-3, y, rad + .0), (3, y, rad), rad + .065, BLK, n=48); k.hide_render = True; k.modifiers.clear(); b = o.modifiers.new("cut", "BOOLEAN"); b.operation = "DIFFERENCE"; b.object = k; b.solver = "EXACT"; tube((-Wd * .8, y, rad), (Wd * .8, y, rad), rad + .06, PLASTIC, n=40)
        for s in (-1, 1): rim((s * (Wd - .115), y, rad), rad, .215, s)
    nose = ST[1][0]; zl = ST[1][3]; back = ST[-2][0]; zt = ST[-3][3]
    for s in (-1, 1):
        x = s * ST[1][2] * .80; loft_lamp((x, nose - .07, zl - .035), (.17, .12, .062), HEADL, s, -R(28)); loft_lamp((x, nose - .085, zl - .035), (.205, .12, .085), GLASS, s, -R(28))
        x = s * ST[-2][2] * .84; ball((x, back + .06, zt - .10), (.155, .10, .085 if kind == "sedan" else .20), TAIL, (0, 0, s * R(24)))
        ball((s * (Wd + .10), (.86, .80, 1.62)[("sedan", "suv", "van").index(kind)], belt + .13), (.10, .055, .075), P); tube((s * (Wd - .05), (.86, .80, 1.62)[("sedan", "suv", "van").index(kind)], belt + .07), (s * (Wd + .06), (.86, .80, 1.62)[("sedan", "suv", "van").index(kind)], belt + .1), .018, PLASTIC)
        for y in ((.15, -.62) if kind != "van" else (1.0, -.1)): box(min(s * (Wd - .01), s * (Wd + .018)), max(s * (Wd - .01), s * (Wd + .018)), y - .09, y + .09, belt - .15, belt - .118, CHROME if kind == "suv" else P, .008)
        box(min(s * (Wd - .06), s * (Wd + .004)), max(s * (Wd - .06), s * (Wd + .004)), -wy + .5, wy - .5, ST[4][1] + .0, ST[4][1] + .09, PLASTIC, .02)
    zg = ST[1][1] + .10; box(-.44, .44, nose - .06, nose + .038, zg, zg + .15, PLASTIC, .03)
    for i in range(4): box(-.42, .42, nose + .02, nose + .046, zg + .02 + i * .034, zg + .031 + i * .034, CHROME if i == 3 else STEEL, .004)
    box(-.26, .26, ST[0][0] - .02, ST[0][0] + .016, zg + .19 if kind != "sedan" else zg + .165, zg + .27 if kind != "sedan" else zg + .235, PLATE, .006); box(-.26, .26, ST[-1][0] - .016, ST[-1][0] + .03, zt - .30, zt - .19, PLATE, .006)
    if taxi: box(-.26, .26, -.42, -.24, 1.44, 1.59, glow("taxi", (1, .74, .12), 3 if NIGHT else .6), .03)
    if kind == "van":
        for s in (-1, 1): tube((s * .62, 1.0, 2.10), (s * .62, -2.0, 2.09), .022, BLK)
        for y in (.8, .1, -.6, -1.3, -1.9): tube((-.62, y, 2.10), (.62, y, 2.10), .018, BLK)
        for i in range(7): b = random.uniform(.22, .38); box(-b + (i % 2 - .5) * .55, b + (i % 2 - .5) * .55, -1.9 + i * .38, -1.9 + i * .38 + .34, 2.12, 2.12 + random.uniform(.2, .42), random.choice(BAGS), .05)
    return c
def loft_lamp(c, s, m, side, tilt): ball(c, s, m, (0, 0, side * tilt))
def rim(c, rad, w, s):
    """a tyre and a five-spoke wheel that really turns"""
    x, y, z = c; e = D.objects.new("spin", None); CUR[0].objects.link(e); e.location = c; old = set(CUR[0].objects)
    r = rad * .20; torus((0, 0, 0), rad - r, r, RUBBER, sy=(w / 2) / r); tube((-s * .02, 0, 0), (s * w * .28, 0, 0), rad * .64, PLASTIC, n=40); torus((s * w * .36, 0, 0), rad * .63, .018, ALLOY); tube((s * w * .1, 0, 0), (s * w * .43, 0, 0), rad * .13, ALLOY, n=20); tube((0, 0, 0), (s * w * .2, 0, 0), rad * .42, STEEL, n=30)
    for i in range(5):
        for da in (-.13, .13): a = i * 2 * math.pi / 5; tube((s * w * .40, rad * .10 * math.cos(a), rad * .10 * math.sin(a)), (s * w * .37, rad * .62 * math.cos(a + da), rad * .62 * math.sin(a + da)), rad * .055, ALLOY, n=8)
    for o in set(CUR[0].objects) - old: o.parent = e
    e.rotation_euler = (random.uniform(0, 6), 0, 0); SPIN.append((e, rad, e.rotation_euler[0]))
def lorry(name, P, box_c):
    """a truck with a closed box"""
    c = coll(name); box(-1.2, 1.2, 1.9, 3.9, .75, 2.95, P, .12, top=(.08, .34, .02)); box(-1.02, 1.02, 3.62, 3.93, 1.85, 2.72, GLASS, .05, top=(.05, .27, .0)); box(-1.23, 1.23, 3.75, 4.02, .45, 1.0, PLASTIC, .07); box(-.8, .8, 3.88, 3.96, 1.08, 1.62, PLASTIC, .03)
    for i in range(5): box(-.76, .76, 3.94, 3.975, 1.14 + i * .095, 1.17 + i * .095, CHROME, .006)
    for s in (-1, 1): ball((s * .95, 3.98, .82), (.17, .06, .1), HEADL); box(min(s * 1.195, s * 1.225), max(s * 1.195, s * 1.225), 2.35, 3.35, 1.75, 2.6, GLASS, .02, top=(0, .2, 0)); box(min(s * 1.3, s * 1.42), max(s * 1.3, s * 1.42), 3.55, 3.66, 1.9, 2.55, PLASTIC, .03); box(min(s * .9, s * 1.15), max(s * .9, s * 1.15), -4.48, -4.42, .95, 1.1, TAIL, .01)
    box(-.45, .45, -4.4, 3.6, .7, .95, BLK, .02); box(-1.27, 1.27, -4.45, 1.72, 1.12, 3.55, box_c, .035); 
    for i in range(13): 
        for s in (-1, 1): y = -4.3 + i * .48; box(min(s * 1.27, s * 1.285), max(s * 1.27, s * 1.285), y, y + .05, 1.2, 3.48, box_c, .005)
    for y in (2.95, -2.3, -3.4):
        for s in (-1, 1): rim((s * 1.02, y, .5), .5, .3, s)
        if y > 0: box(-1.21, 1.21, y - .72, y + .72, .95, 1.12, P, .05)
    return c
BAGS = [plain("bag%d" % i, q, .85) for i, q in enumerate([(.30, .10, .05), (.08, .16, .24), (.35, .27, .12), (.12, .2, .09), (.42, .38, .32)])]
# ---------- people of the street
def walker(name, shirt, trousers, skirt=False, wrap=False):
    c = coll(name); hair = plain("hair", (.012, .010, .009), .75); P = [((0, 0, .95), .135), ((0, 0, 1.2), .125), ((0, .01, 1.42), (.165, .10)), ((0, .02, 1.53), .055)]; E = [(0, 1), (1, 2), (2, 3)]
    for s, st in ((-1, 1), (1, -1)): b = len(P); P += [((s * .19, 0, 1.44), .062), ((s * .24, -st * .13, 1.17), .048), ((s * .23, -st * .07 + .07, .93), .038)]; E += [(2, b), (b, b + 1), (b + 1, b + 2)]
    body(P, E, shirt)
    if skirt:
        loft([[(r * math.cos(a) * 1.05, r * math.sin(a) * .85 + .02, z) for a in [i * math.pi / 8 for i in range(16)]] for z, r in ((1.12, .13), (.95, .185), (.6, .22), (.22, .27), (.16, .275))], trousers, sub=1)
    else:
        P = [((0, 0, .97), .14)]; E = []
        for s, st in ((-1, 1), (1, -1)): b = len(P); P += [((s * .085, 0, .88), .095), ((s * .10, st * .14, .50), .066), ((s * .10, st * .16 - .06, .10), .052)]; E += [(0, b), (b, b + 1), (b + 1, b + 2)]
        body(P, E, trousers)
    for s, st in ((-1, 1), (1, -1)): ball((s * .10, st * .2 - .0, .05), (.05, .125, .05), BOOT); ball((s * .23, -st * .07 + .085, .885), (.034, .04, .05), SKIN)
    ball((0, .035, 1.68), (.078, .094, .112), SKIN); ball((0, .012, 1.715), (.088, .098, .098), shirt if wrap else hair, (R(-12), 0, 0))
    if wrap: ball((0, -.02, 1.52), (.15, .12, .10), shirt)
    return c
# ---------- houses with real windows
def building(name, w, d, floors, wall, trim, seed, shop=True):
    """windows sit inside the wall, balconies, a roof edge, shops below"""
    c = coll(name); rnd = random.Random(seed); fh = 3.3; h0 = 4.2 if shop else 3.3; H = h0 + floors * fh; v = []; f = []; idx = []
    def quad(a, b, c_, d_, m): k = len(v); v.extend((a, b, c_, d_)); f.append((k, k + 1, k + 2, k + 3)); idx.append(m)
    style = rnd.choice(("wide", "tall", "band")); bal = rnd.random() < .6; LIT = []
    for side_, (L, off) in enumerate(((w, d / 2), (d, w / 2), (w, d / 2), (d, w / 2))):
        a = side_ * math.pi / 2; co, si = math.cos(a), math.sin(a)
        def P(x, out, z, co=co, si=si, off=off): y = -(off + out); return (x * co - y * si, x * si + y * co, z)
        n = max(2, round(L / 3.1)); cw = L / n; ww = cw * {"wide": .62, "tall": .40, "band": .84}[style]; wh = {"wide": 1.5, "tall": 2.05, "band": 1.55}[style]; z0 = {"wide": .95, "tall": .55, "band": .95}[style]
        for fl in range(-1, floors):
            zf = 0 if fl < 0 else h0 + fl * fh; top = h0 if fl < 0 else zf + fh; b0, wh_, ww_ = (z0, wh, ww) if fl >= 0 or not shop else (.35, 2.75, cw * .86)
            for i in range(n):
                x0, x1 = -L / 2 + i * cw, -L / 2 + (i + 1) * cw; xm = (x0 + x1) / 2; p, q = xm - ww_ / 2, xm + ww_ / 2; zb, zt = zf + b0, zf + b0 + wh_; r = -.22
                quad(P(x0, 0, zf), P(p, 0, zf), P(p, 0, top), P(x0, 0, top), 0); quad(P(q, 0, zf), P(x1, 0, zf), P(x1, 0, top), P(q, 0, top), 0); quad(P(p, 0, zf), P(q, 0, zf), P(q, 0, zb), P(p, 0, zb), 0); quad(P(p, 0, zt), P(q, 0, zt), P(q, 0, top), P(p, 0, top), 0)
                quad(P(p, 0, zb), P(q, 0, zb), P(q, r, zb), P(p, r, zb), 1); quad(P(p, r, zt), P(q, r, zt), P(q, 0, zt), P(p, 0, zt), 1); quad(P(p, 0, zb), P(p, r, zb), P(p, r, zt), P(p, 0, zt), 1); quad(P(q, r, zb), P(q, 0, zb), P(q, 0, zt), P(q, r, zt), 1)
                g = 3 if NIGHT and rnd.random() < (.8 if fl < 0 else .42) else 4 if rnd.random() < .35 else 2; quad(P(p, r, zb), P(q, r, zb), P(q, r, zt), P(p, r, zt), g)
                for k in ((.5,) if ww_ < 2 else (.33, .66)): x = p + (q - p) * k; quad(P(x - .035, r + .04, zb), P(x + .035, r + .04, zb), P(x + .035, r + .04, zt), P(x - .035, r + .04, zt), 1)
                if fl >= 0: quad(P(p - .1, .09, zb - .09), P(q + .1, .09, zb - .09), P(q + .1, .09, zb), P(p - .1, .09, zb), 1); quad(P(p - .1, .09, zb), P(q + .1, .09, zb), P(q + .1, 0, zb), P(p - .1, 0, zb), 1)
                if bal and fl >= 0 and side_ in (0, 2) and i % 2 == seed % 2:
                    for (o1, o2, z1, z2, m) in ((0, 1.1, zf - .08, zf + .08, 1),): quad(P(x0 + .2, o2, z1), P(x1 - .2, o2, z1), P(x1 - .2, o2, z2), P(x0 + .2, o2, z2), m); quad(P(x0 + .2, o1, z2), P(x0 + .2, o2, z2), P(x1 - .2, o2, z2), P(x1 - .2, o1, z2), m); quad(P(x0 + .2, o1, z1), P(x1 - .2, o1, z1), P(x1 - .2, o2, z1), P(x0 + .2, o2, z1), m)
                    for k in range(12): x = x0 + .22 + (cw - .44) * k / 11; quad(P(x - .015, 1.07, zf + .08), P(x + .015, 1.07, zf + .08), P(x + .015, 1.07, zf + 1.02), P(x - .015, 1.07, zf + 1.02), 5)
                    quad(P(x0 + .2, 1.05, zf + 1.0), P(x1 - .2, 1.05, zf + 1.0), P(x1 - .2, 1.1, zf + 1.06), P(x0 + .2, 1.1, zf + 1.06), 5)
        for z1, z2, o in ((H, H + .75, .12), (h0 - .28, h0 - .02, .14)): quad(P(-L / 2 - o, o, z1), P(L / 2 + o, o, z1), P(L / 2 + o, o, z2), P(-L / 2 - o, o, z2), 1); quad(P(-L / 2 - o, o, z2), P(L / 2 + o, o, z2), P(L / 2, 0, z2), P(-L / 2, 0, z2), 1); quad(P(-L / 2, 0, z1), P(L / 2, 0, z1), P(L / 2 + o, o, z1), P(-L / 2 - o, o, z1), 1)
    quad((-w / 2, -d / 2, H + .1), (w / 2, -d / 2, H + .1), (w / 2, d / 2, H + .1), (-w / 2, d / 2, H + .1), 6)
    o = mesh(v, f, wall, "house", (trim, GLASS, WARM, CURTAIN, STEEL, ROOF), idx)
    for i in range(rnd.randint(1, 3)): x, y = rnd.uniform(-w * .35, w * .35), rnd.uniform(-d * .3, d * .3); tube((x, y, H), (x, y, H + 1.9), .75, rnd.choice((BLK, STEEL, WHITEP)), n=28)
    if shop:
        for s in (-1, 1):
            m = rnd.choice(AWN); n = max(2, round(w / 5))
            for i in range(n):
                if rnd.random() < .75: x = -w / 2 + (i + .5) * w / n; q = w / n * .43; mesh([(x - q, s * d / 2, 3.35), (x + q, s * d / 2, 3.35), (x + q, s * (d / 2 + 1.5), 2.75), (x - q, s * (d / 2 + 1.5), 2.75), (x - q, s * (d / 2 + 1.5), 2.5), (x + q, s * (d / 2 + 1.5), 2.5)], [(0, 1, 2, 3), (3, 2, 5, 4)], m, "awning")
    return c, H
ROOF = plain("roof", (.19, .175, .16), .95); WARM = glow("lit room", (1, .60, .24), 1.25); CURTAIN = plain("curtain", (.20, .19, .17), .5, 0, Coat_Weight=1, Coat_Roughness=.05); WHITEP = plain("white paint", (.72, .72, .70), .45)
AWN = [plain("awning%d" % i, q, .8) for i, q in enumerate([(.45, .05, .04), (.05, .22, .30), (.10, .28, .12), (.60, .42, .10), (.55, .55, .5)])]
def stucco(name, c):
    m, n, l, b = mat(name); tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .35; no.inputs["Detail"].default_value = 10; no.inputs["Roughness"].default_value = .7; l.new(tc.outputs["Object"], no.inputs[0]); r = ramp(n, [(.3, tuple(x * .72 for x in c)), (.6, c)]); l.new(no.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; return m
def ground_mat(name, stops, scale, fine=30, rough=.9, bump=.02, wet=0):
    m, n, l, b = mat(name); g = n.new("ShaderNodeNewGeometry"); a = n.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = scale; a.inputs["Detail"].default_value = 10; a.inputs["Roughness"].default_value = .62; f = n.new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value = fine; f.inputs["Detail"].default_value = 6
    for q in (a, f): l.new(g.outputs["Position"], q.inputs[0])
    r = ramp(n, stops); l.new(a.outputs[0], r.inputs[0]); k = ramp(n, [(.3, (.72, .72, .72)), (.7, (1.18, 1.18, 1.18))]); l.new(f.outputs[0], k.inputs[0]); x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; l.new(r.outputs[0], x.inputs[6]); l.new(k.outputs[0], x.inputs[7]); l.new(x.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if wet: q = n.new("ShaderNodeMapRange"); q.inputs[1].default_value = .42; q.inputs[2].default_value = .58; q.inputs[3].default_value = .22; q.inputs[4].default_value = rough; l.new(a.outputs[0], q.inputs[0]); l.new(q.outputs[0], b.inputs["Roughness"])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = bump; l.new(f.outputs[0], bu.inputs["Height"]); l.new(bu.outputs[0], b.inputs["Normal"]); return m
def slab(x0, x1, y0, y1, z, m): return mesh([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m, "slab")
def leaves(name, blobs, n, c1, c2, size=.16, trunk=2.4, r=.14):
    """a tree with real leaves"""
    c = coll(name); rnd = random.Random(name); v = []; f = []
    for _ in range(n):
        bx, by, bz, br = rnd.choice(blobs); u = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, .8))).normalized() * br * rnd.uniform(.55, 1.05); p = Vector((bx, by, bz)) + u; a = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); b = a.orthogonal().normalized(); a = a * size * rnd.uniform(.7, 1.3); b = b * size * .55; k = len(v); v += [p - a, p + b, p + a, p - b]; f.append((k, k + 1, k + 2, k + 3))
    m, nn, l, bs = mat(name); g = nn.new("ShaderNodeNewGeometry"); rr = ramp(nn, [(0, c1), (1, c2)]); l.new(g.outputs["Random Per Island"], rr.inputs[0]); l.new(rr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = .6; bs.inputs["Transmission Weight"].default_value = .0; mesh([tuple(q) for q in v], f, m, "leaves"); bark = plain("bark", (.11, .075, .05), .95); tube((0, 0, 0), (0, 0, trunk), r, bark, r2=r * .7)
    for bx, by, bz, br in blobs: tube((0, 0, trunk * .82), (bx * .8, by * .8, bz), r * .5, bark, r2=r * .18, n=10)
    return c
STREET_TREE = lambda i: leaves("tree%d" % i, [(0, 0, 4.4, 1.5), (.9, .3, 3.9, 1.1), (-.8, .5, 4.0, 1.15), (.1, -.9, 3.8, 1.1), (.2, .2, 5.3, 1.0)], 5200, (.035, .075, .018), (.12, .17, .04))
ACACIA = lambda i: leaves("acacia%d" % i, [(0, 0, 4.2, 1.3), (1.7, .4, 4.3, 1.2), (-1.6, .6, 4.1, 1.2), (.3, -1.7, 4.2, 1.2), (-.3, 1.7, 4.35, 1.1)], 4600, (.07, .095, .03), (.17, .19, .07), .13, 3.0, .17)

# ---------- the scenes
FLEET = []  # (object, function(t) → (x, y, z), (rx, ry, rz)); the wheels turn with SPEED
SPEED = 11.0
def flat(x, y): return 0.0
def drive(o, fn):
    for f in range(0, N + 2): o.location, o.rotation_euler = fn(f / FPS); key(o, "location", f); key(o, "rotation_euler", f)
    linear(o)
LAND = SHOT["id"] in ("train", "village", "heli", "tank", "march")
SKYSET = {"morning": (27, 118, 5.4, (1, .86, .70), .19), "noon": (58, 60, 5.8, (1, .96, .9), .15), "evening": (9, 76, 5.2, (1, .62, .36), .23), "night": (-6, 0, .10, (.55, .68, 1), .02)}
FOG = None  # (from, to, strength): far things fade into the air
def cars_colors(): return [paint("car%d" % i, q) for i, q in enumerate([(.62, .63, .64), (.018, .019, .022), (.30, .022, .018), (.025, .07, .22), (.20, .21, .225), (.72, .71, .68), (.05, .13, .10), (.36, .30, .20)])]
def cars_scene():
    global SPEED, CAMF
    city = SHOT.get("place") != "highway"; cam = SHOT.get("cam") if SHOT.get("cam") in ("side", "drone") else "follow"; C = cars_colors(); taxi = paint("taxi yellow", (.78, .43, .015))
    M = {"a": car("sedan a", "sedan", C[2]), "b": car("sedan b", "sedan", C[0]), "c": car("sedan c", "sedan", C[3]), "t": car("taxi", "sedan", taxi, True), "s": car("suv a", "suv", C[5]), "k": car("suv b", "suv", C[1]), "v": car("van a", "van", C[5]), "w": car("van b", "van", C[3]), "l": lorry("lorry", paint("cab", (.05, .16, .34)), WHITEP)}
    here(); lane = 3.3; asph = ground_mat("asphalt", [(.3, (.030, .030, .032)), (.7, (.062, .061, .060))], .22, 55, .82, .008, wet=1 if city else 0); line = plain("line", (.62, .61, .56), .7); yell = plain("yellow line", (.62, .36, .03), .7)
    SPEED = 9.5 if city else 21.0; RD = 2 * lane + .5; far = 420 if city else 900
    if city:
        slab(-RD, RD, -120, far, 0, asph); pave = ground_mat("pavement", [(.3, (.20, .185, .165)), (.7, (.33, .31, .28))], .5, 14, .9, .01); kerb = plain("kerb", (.42, .41, .39), .85); 
        for s in (-1, 1): slab(min(s * RD, s * (RD + 5.2)), max(s * RD, s * (RD + 5.2)), -120, far, .16, pave); box(min(s * (RD - .16), s * (RD + .1)), max(s * (RD - .16), s * (RD + .1)), -120, far, 0, .17, kerb, .02)
        dash(line, (-lane, lane), 3.0, 5.0, -60, 330); [slab(x - .07, x + .07, -120, far, .006, yell) for x in (-.16, .16)]
        for yz in (34.0, 142.0, 250.0): [slab(x, x + .5, yz, yz + 3.2, .007, line) for x in [-RD + .5 + i * 1.02 for i in range(13)]]
        walls = [stucco("wall%d" % i, q) for i, q in enumerate([(.56, .43, .27), (.62, .56, .46), (.45, .25, .16), (.40, .46, .47), (.60, .50, .36), (.50, .34, .24), (.66, .62, .55)])]; trims = [plain("trim%d" % i, q, .8) for i, q in enumerate([(.62, .60, .55), (.30, .26, .22), (.70, .66, .58)])]
        B = [building("house%d" % i, (17, 13, 22, 15, 19, 12, 16, 24)[i], (14, 13, 15, 14, 13, 13, 15, 16)[i], (3, 5, 4, 7, 2, 6, 9, 5)[i], walls[i % 7], trims[i % 3], i) for i in range(8)]; here(); rnd = random.Random(5)
        for s in (-1, 1):
            y, last = -70.0, -1
            while y < 360:
                k = rnd.choice([i for i in range(8) if i != last]); last = k; w, d = (17, 13, 22, 15, 19, 12, 16, 24)[k], (14, 13, 15, 14, 13, 13, 15, 16)[k]; gap = rnd.choice((.0, .0, .0, 3.5)); inst(B[k][0], (s * (RD + 5.2 + d / 2), y + w / 2, .16), math.pi / 2 if s < 0 else -math.pi / 2); y += w + gap
                if rnd.random() < .5: inst(B[(k + 3) % 8][0], (s * (RD + 5.2 + 34), y - 8, .1), 0 if rnd.random() < .5 else math.pi)
        TR = [STREET_TREE(i) for i in range(3)]; here()
        for s in (-1, 1):
            for y in range(-40, 330, 13): inst(TR[rnd.randrange(3)], (s * (RD + 1.0), y + rnd.uniform(-1, 1) + (5 if s > 0 else 0), .16), rnd.random() * 6, rnd.uniform(.82, 1.12))
        lp = coll("lamp"); tube((0, 0, 0), (0, 0, 7.4), .075, BLK, r2=.05); path([(0, 0, 7.3), (.5, 0, 7.9), (1.9, 0, 8.0)], .04, BLK); box(1.5, 2.3, -.13, .13, 7.92, 8.02, BLK, .03); slab(1.55, 2.25, -.1, .1, 7.91, glow("lamp light", (1, .76, .45), 60 if NIGHT else .4)); tube((0, 0, 0), (0, 0, .7), .13, BLK, r2=.09); here()
        for s in (-1, 1):
            for y in range(-34, 330, 26):
                inst(lp, (s * (RD + .45), y + (13 if s > 0 else 0), .16), 0 if s < 0 else math.pi)
                if NIGHT and y < 150: q = D.lights.new("l", "SPOT"); q.energy = 1500; q.color = (1, .72, .42); q.spot_size = R(125); q.spot_blend = .8; q.shadow_soft_size = .3; o = D.objects.new("l", q); W.objects.link(o); o.location = (s * (RD - 1.5), y + (13 if s > 0 else 0), 8.0)
        cl = [plain("cloth%d" % i, q, .9) for i, q in enumerate([(.62, .60, .55), (.05, .10, .26), (.42, .05, .05), (.65, .44, .10), (.06, .24, .20), (.035, .035, .04), (.36, .22, .34)])]
        PP = [walker("p%d" % i, *q) for i, q in enumerate([(cl[0], cl[5]), (cl[1], cl[5]), (cl[2], cl[1]), (cl[0], cl[0], True, True), (cl[3], cl[3], True, True), (cl[4], cl[4], True, True), (cl[6], cl[5]), (cl[5], cl[1])])]; here()
        for i in range(150):
            s = rnd.choice((-1, 1)); x = s * (RD + rnd.uniform(1.7, 4.7)); y0 = rnd.uniform(-30, 190); v = rnd.choice((-1, 1)) * rnd.uniform(1.0, 1.5); o = inst(rnd.choice(PP), (x, y0, .16), 0, rnd.uniform(.94, 1.05)); ph = rnd.random() * 6
            drive(o, lambda t, x=x, y0=y0, v=v, ph=ph: ((x + .03 * math.sin(t * 6 + ph), y0 + v * t, .16 + .022 * abs(math.sin(t * 6 + ph))), (0, 0, 0 if v > 0 else math.pi)))
        PLAN = [("a", lane * 1.5, 6, 0), ("t", lane * .5, 15, .3), ("s", lane * 1.5, 17.5, .2), ("v", lane * 1.5, 29, -.3), ("b", lane * .5, 31, .1), ("k", lane * 1.5, 41, .3), ("w", lane * .5, 46, 0), ("c", lane * 1.5, 57, 0), ("t", lane * .5, 60, 0), ("b", lane * .5, 76, 0), ("s", lane * 1.5, 72, 0), ("v", lane * .5, 92, 0), ("a", lane * 1.5, 88, 0), ("k", lane * .5, 108, 0), ("c", lane * 1.5, -14, .4)]
        BACK = [("t", -lane * .5, 30), ("v", -lane * 1.5, 42), ("b", -lane * .5, 52), ("k", -lane * 1.5, 63), ("a", -lane * .5, 74), ("s", -lane * 1.5, 86), ("w", -lane * .5, 99), ("c", -lane * .5, 118), ("t", -lane * 1.5, 112), ("b", -lane * 1.5, 137), ("s", -lane * .5, 146), ("v", -lane * .5, 170), ("a", -lane * 1.5, 164), ("k", -lane * .5, 12)]
    else:
        def hill(x, y):
            d = max(0, abs(x) - 13); return -.35 + (d ** 1.25) * .030 * (1 + .9 * noise.noise((x * .012, y * .009, 3))) + min(1, d / 30) * 3.4 * noise.noise((x * .03, y * .03, 7)) + min(1, d / 12) * .35 * noise.noise((x * .2, y * .2, 2)) + min(1, max(0, d - 130) / 260) * 130 * max(0, noise.noise((x * .0042, y * .0036, 9)) + .35)
        xs = [0]; st = 1.2
        while xs[-1] < 760: xs.append(xs[-1] + st); st *= 1.05 if xs[-1] > 14 else 1
        xs = [-a for a in xs[:0:-1]] + xs; ys = [-140]; 
        while ys[-1] < 1500: ys.append(ys[-1] + (1.6 if ys[-1] < 130 else 1.6 + (ys[-1] - 130) * .022))
        nx = len(xs); mesh([(x, y, hill(x, y)) for y in ys for x in xs], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys) - 1) for i in range(nx - 1)], ground_mat("dry land", [(.25, (.13, .085, .045)), (.45, (.21, .135, .068)), (.62, (.15, .13, .05)), (.8, (.075, .085, .028))], .035, 3.2, .95, .12), "land", smooth=True)
        slab(-RD - 1.6, RD + 1.6, -140, 1500, 0, asph); dash(line, (0,), 4.0, 8.0, -100, 700); [slab(x - .08, x + .08, -140, 1500, .008, line) for x in (-RD + .1, RD - .1)]; dash(line, (-lane, lane), 3.0, 9.0, -100, 700)
        for s in (-1, 1): box(min(s * (RD + 1.9), s * (RD + 1.96)), max(s * (RD + 1.9), s * (RD + 1.96)), -140, 900, .48, .78, STEEL, .02); [box(min(s * (RD + 1.96), s * (RD + 2.06)), max(s * (RD + 1.96), s * (RD + 2.06)), y, y + .12, -.3, .72, STEEL, .01) for y in range(-60, 260, 4)]
        TR = [ACACIA(i) for i in range(3)]; bush = [leaves("bush%d" % i, [(0, 0, .5, .8), (.6, .2, .4, .6)], 1500, (.09, .10, .035), (.21, .19, .08), .10, .3, .05) for i in range(2)]; here(); rnd = random.Random(8)
        for i in range(620):
            x, y = rnd.choice((-1, 1)) * (13 + 190 * rnd.random() ** 1.7), rnd.uniform(-60, 620); b = rnd.random() < .6; inst(rnd.choice(bush if b else TR), (x, y, hill(x, y) - .1), rnd.random() * 6, rnd.uniform(.7, 1.6) if b else rnd.uniform(.8, 1.5))
        PLAN = [("a", lane * 1.5, 6, 0), ("l", lane * 1.5, 30, -.4), ("s", lane * .5, 22, .3), ("v", lane * 1.5, 58, 0), ("t", lane * .5, 76, 0), ("l", lane * 1.5, 104, 0), ("k", lane * .5, 118, 0), ("b", lane * 1.5, 150, 0), ("c", lane * 1.5, -22, .5)]
        BACK = [("s", -lane * .5, 70), ("l", -lane * 1.5, 120), ("b", -lane * .5, 160), ("v", -lane * 1.5, 210), ("k", -lane * .5, 250), ("t", -lane * .5, 320), ("a", -lane * 1.5, 300), ("l", -lane * 1.5, 380)]
    def go(o, x0, y0, dirn, wob, ph): drive(o, lambda t: ((x0 + .10 * math.sin(t * .8 + ph), y0 + dirn * SPEED * t + wob * 1.5 * math.sin(t * .7 + ph), .012 * math.sin(t * 9 + ph) * .5), (R(.18) * math.sin(t * 8 + ph), R(.25) * math.sin(t * 5 + ph), (0 if dirn > 0 else math.pi) - R(.4) * math.cos(t * .8 + ph))))
    for i, (k, x, y, wob) in enumerate(PLAN): go(inst(M[k]), x, y, 1, wob, i * 1.7)
    for i, (k, x, y) in enumerate(BACK): go(inst(M[k]), x, y, -1, .2, i * 2.3)
    L = lambda t: Vector((lane * 1.5, 6 + SPEED * t, 0)); big = 1 if city else 1.25
    if cam == "follow": CAMF = lambda t: (L(t) + Vector((-3.7 + .6 * ease(t / T), -5.6 * big - 1.6 * ease(t / T), 1.25 + .9 * ease(t / T))), L(t) + Vector((-.7, 6.5, 1.05)), 28, 8, None)
    elif cam == "side": CAMF = lambda t: (L(t) + Vector((-4.6, 5.6 - 7.4 * ease(t / T), .80 + .3 * ease(t / T))), L(t) + Vector((.1, .25, .74)), 30, 5.6, None)
    else: CAMF = lambda t: (Vector((-19 + 15 * ease(t / T), 6 + SPEED * t * .75 - 30, 33 - 6 * ease(t / T))), Vector((1.0, 6 + SPEED * t * .85 + 21, 0)), 30, 0, None)
def dash(m, xs, on, off, y0, y1):
    v = []; f = []
    for x in xs:
        y = y0
        while y < y1: k = len(v); v += [(x - .07, y, .006), (x + .07, y, .006), (x + .07, y + on, .006), (x - .07, y + on, .006)]; f.append((k, k + 1, k + 2, k + 3)); y += on + off
    mesh(v, f, m, "dashes")

# ---------- planes
def wing(root, tip, y0, y1, c0, c1, t0, t1, m, dz=0, x0=0, side=1, up=False, thick=.12):
    """a real wing profile between two places; up = a fin"""
    prof = [(1, 0), (.92, .012), (.75, .035), (.5, .056), (.3, .062), (.15, .054), (.05, .034), (0, 0), (.05, -.022), (.15, -.032), (.3, -.036), (.5, -.030), (.75, -.016), (.92, -.004)]; rings = []
    for k in range(9):
        u = k / 8; c = c0 + (c1 - c0) * u; y = y0 + (y1 - y0) * u; th = t0 + (t1 - t0) * u; s_ = root + (tip - root) * u; z = dz * u
        rings.append([((x0 + q * c * th * 8) if up else side * s_, y - p * c, (s_ if up else x0 + z + q * c * th * 8)) for p, q in prof])
    return loft(rings, m, name="wing")
def tube_body(st, m, k=36, mats=None, pick=None, sub=0, caps=True):
    """st = (y, half width, half height, middle height)"""
    return loft([[(w_ * math.cos(a), y, z + h_ * math.sin(a)) for a in [2 * math.pi * j / k + math.pi / 2 for j in range(k)]] for y, w_, h_, z in st], m, mats=mats, pick=pick, sub=sub, caps=caps, name="tube")
def airliner():
    """a twin-jet passenger plane, 38 m, no airline"""
    c = coll("airliner"); P = paint("plane white", (.80, .81, .82), .22); B = paint("plane blue", (.02, .09, .30), .25); G = paint("plane grey", (.46, .48, .50), .32); R0 = 1.98
    st = [(18.9, .05, .05, -.55), (18.75, .42, .40, -.52), (18.3, .82, .82, -.42), (17.5, 1.25, 1.28, -.25), (16.4, 1.62, 1.66, -.10), (15.0, 1.86, 1.90, -.02), (13.4, R0, R0, 0)] + [(13.4 - i * 1.0, R0, R0, 0) for i in range(1, 22)] + [(-9.4, 1.93, 1.92, .06), (-11.5, 1.72, 1.70, .27), (-13.6, 1.40, 1.36, .58), (-15.6, 1.02, .98, .92), (-17.4, .62, .60, 1.22), (-18.6, .30, .32, 1.42), (-19.0, .08, .10, 1.48)]
    tube_body(st, P, 44)
    def skin(y, z, s, up=.012): y0 = max(min(y, 18.8), -18.9); i = max(k for k in range(len(st) - 1) if st[k][0] >= y0); a, b = st[i], st[i + 1]; u = (a[0] - y0) / max(1e-6, a[0] - b[0]); w_, h_, zc = (a[q] + (b[q] - a[q]) * u for q in (1, 2, 3)); q = max(-1, min(1, (z - zc) / h_)); return (s * (w_ * math.sqrt(1 - q * q) + up), y, z)
    v = []; f = []; idx = []
    for s in (-1, 1):
        for i in range(46):
            y = 12.6 - i * .53
            if i in (12, 13): continue
            k = len(v); pts = [(y + .12 * math.cos(a), .52 + .17 * math.sin(a)) for a in [j * math.pi / 5 for j in range(10)]]; v += [skin(p, z, s) for p, z in pts]; f.append(tuple(range(k, k + 10))); idx.append(0)
        for y0, y1, z0, z1 in ((14.75, 14.0, -.55, 1.25), (-10.4, -9.75, -.45, 1.25), (6.4, 5.95, .05, .95), (5.7, 5.25, .05, .95)):  # doors
            for a, b_, c_, d_ in ((y0, y1, z1, z1 + .03), (y0, y1, z0 - .03, z0), (y0, y0 - .03, z0, z1), (y1, y1 + .03, z0, z1)): k = len(v); v += [skin(a, c_, s), skin(b_, c_, s), skin(b_, d_, s), skin(a, d_, s)]; f.append((k, k + 1, k + 2, k + 3)); idx.append(1)
        n_ = 60  # the stripe
        for i in range(n_): y0, y1 = 17.2 - i * .55, 17.2 - (i + 1) * .55; k = len(v); z = lambda y: -.18 + max(0, (-6 - y)) ** 1.5 * .055; v += [skin(y0, z(y0) - .16, s, .006), skin(y1, z(y1) - .16, s, .006), skin(y1, z(y1) + .04, s, .006), skin(y0, z(y0) + .04, s, .006)]; f.append((k, k + 1, k + 2, k + 3)); idx.append(2)
        for (a, b_, z0, z1, z2, z3) in ((17.95, 17.35, .24, .30, .70, .92), (17.30, 16.75, .32, .40, .90, .98)): k = len(v); v += [skin(a, z0, s), skin(b_, z1, s), skin(b_, z3, s), skin(a, z2, s)]; f.append((k, k + 1, k + 2, k + 3)); idx.append(0)
    k = len(v); v += [skin(18.02, .20, -1), skin(18.02, .20, 1), skin(17.70, .80, 1), skin(17.70, .80, -1)]; f.append((k, k + 1, k + 2, k + 3)); idx.append(0)
    mesh(v, f, GLASS, "details", (G, B), idx)
    for s in (-1, 1):
        wing(1.2, 6.2, 5.0, 1.55, 7.6, 4.1, .135, .115, G, .45, -1.15, s); wing(6.2, 17.2, 1.55, -5.4, 4.1, 1.45, .115, .10, G, 1.15, -.70, s)
        loft([[(s * (17.2 + .9 * u ** 1.4), -5.4 - .55 * u - p * (1.45 - .85 * u), .45 + 2.3 * u + q * .5) for p, q in ((1, 0), (.6, .05), (.2, .06), (0, 0), (.2, -.05), (.6, -.04))] for u in [k / 6 for k in range(7)]], B, name="winglet")
        for a, b_ in ((2.4, 5.9), (6.6, 12.2)): pass
        for x, y, z in ((4.0, -2.9, -1.02), (8.2, -3.1, -.62), (11.6, -4.1, -.28)): ball((s * x, y, z), (.15, 1.35, .19), G)
        wing(.6, 6.1, -14.0, -17.3, 3.9, 1.5, .10, .09, G, .62, .95, s)
        x = s * 5.55; e = [(6.0, .92, .92, -1.98), (5.92, 1.02, 1.02, -1.98), (5.5, 1.12, 1.12, -1.98), (4.6, 1.17, 1.17, -1.98), (3.4, 1.08, 1.08, -1.96), (2.5, .88, .88, -1.93), (2.2, .80, .80, -1.92)]; o = tube_body(e, P, 40, caps=False); o.location.x = x; k_ = o.modifiers.new("t", "SOLIDIFY"); k_.thickness = .05; q_ = tube_body([(6.0, .90, .90, -1.98), (5.6, .93, .93, -1.98), (5.2, .93, .93, -1.98)], G, 40, caps=False); q_.location.x = x
        for y, r_, m_ in ((5.36, .94, BLK), (2.35, .74, BLK)): tube((x, y - .02, -1.98), (x, y, -1.98), r_, m_, n=40)
        torus((x, 5.93, -1.98), .97, .065, CHROME, rot=(0, 0, R(90))); tube((x, 2.9, -1.93), (x, 1.2, -1.90), .52, STEEL, r2=.30, n=30); tube((x, 1.3, -1.90), (x, .55, -1.88), .30, GUNM, r2=.03, n=24)
        fan = D.objects.new("fan", None); CUR[0].objects.link(fan); fan.location = (x, 5.62, -1.98); old = set(CUR[0].objects)
        for i in range(22): a = i * 2 * math.pi / 22; ca_, sa_ = math.cos(a), math.sin(a); mesh([(.22 * ca_ - .05 * sa_, .10, .22 * sa_ + .05 * ca_), (.22 * ca_ + .05 * sa_, -.06, .22 * sa_ - .05 * ca_), (.90 * ca_ + .12 * sa_, -.10, .90 * sa_ - .12 * ca_), (.90 * ca_ - .10 * sa_, .10, .90 * sa_ + .10 * ca_)], [(0, 1, 2, 3)], STEEL, "blade")
        ball((0, .16, 0), (.24, .34, .24), BLK)
        for q in set(CUR[0].objects) - old: q.parent = fan
        FANS.append((fan, 1, 9)); loft([[(x + s * w_, y, z) for w_, z in ((-.09, z0), (.09, z0), (.09, z1), (-.09, z1))] for y, z0, z1 in ((5.0, -.98, -.80), (3.4, -1.0, -.45), (1.4, -1.5, -.62), (.6, -1.3, -.72))], G, name="pylon")
        ball((s * 17.3, -5.1, .50), (.06, .14, .05), glow("nav%d" % s, ((.02, .9, .1) if s > 0 else (1, .02, .01)), 12)); ball((s * 2.2, 4.75, -1.0), (.10, .10, .10), glow("landing", (1, .95, .85), 60 if SHOT.get("act") == "takeoff" else 8))
    wing(1.6, 8.2, -11.4, -17.0, 6.2, 2.3, .10, .095, B, up=True)
    return c
FANS = []
def gear(c):
    """the wheels of the airliner, in their own collection so that they can go up"""
    g = coll("gear")
    for x, y in ((0, 13.2),): tube((x, y, -1.5), (x, y, -3.25), .11, STEEL); [rim((x + s * .24, y, -3.35), .40, .24, s) for s in (-1, 1)]
    for s in (-1, 1): tube((s * 2.9, -.6, -1.0), (s * 2.9, -.6, -3.05), .17, STEEL); tube((s * 2.9, -.6, -2.2), (s * 1.6, -.6, -1.4), .08, STEEL); [rim((s * 2.9 + q * .46, -.6, -3.13), .62, .42, q) for q in (-1, 1)]; box(s * 3.12 - .02, s * 3.12 + .02, -1.4, .2, -2.3, -1.2, paint("door", (.46, .48, .50)), .01)
    return g
def fighter():
    """a twin-tail jet of our own design, grey, no country"""
    c = coll("fighter"); P = plain("jet grey", (.235, .255, .275), .42); Q = plain("jet dark", (.13, .145, .16), .5); can = plain("canopy", (.035, .030, .012), .03, .2, Coat_Weight=1)
    tube_body([(9.4, .02, .02, -.05), (9.2, .07, .07, -.05), (8.0, .32, .30, -.02), (6.6, .55, .50, .04), (5.0, .74, .66, .10), (3.2, .86, .78, .12), (1.0, .98, .78, .08), (-2.0, 1.05, .74, .04), (-5.0, 1.0, .62, .02), (-7.2, .80, .42, .02), (-8.3, .35, .16, .03)], P, 32, sub=1)
    tube_body([(5.7, .05, .05, .62), (5.2, .30, .30, .66), (4.3, .44, .52, .72), (3.2, .47, .60, .78), (2.0, .42, .52, .78), (.6, .30, .36, .72), (-1.2, .14, .14, .68)], can, 28, sub=1); path([(-.44, 3.6, .86), (-.30, 3.6, 1.26), (0, 3.6, 1.37), (.30, 3.6, 1.26), (.44, 3.6, .86)], .03, Q); ball((0, 3.9, .98), (.15, .17, .18), WHITEP); box(-.2, .2, 3.05, 3.2, .5, 1.12, BLK, .05)
    for s in (-1, 1):
        loft([[(s * (.62 + a * w_), y, z0 + b * h_) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for y, w_, z0, h_ in ((4.1, .62, -.72, .82), (2.0, .82, -.78, .92), (-2, .95, -.70, .95), (-6.0, .92, -.56, .98))], P, name="intake", sub=1); box(min(s * .70, s * 1.18), max(s * .70, s * 1.18), 4.02, 4.11, -.62, .02, BLK, .02)
        wing(.7, 1.6, 6.0, 2.6, 6.6, 6.2, .035, .05, P, 0, .12, s); wing(1.5, 5.6, 1.9, -3.2, 6.0, 1.7, .055, .045, P, -.12, .05, s); wing(1.2, 3.9, -5.2, -7.9, 3.0, 1.3, .045, .04, P, -.05, -.02, s)
        o = wing(.4, 3.6, -3.4, -6.4, 3.4, 1.4, .05, .04, P, up=True); o.location.x = s * 1.25; o.rotation_euler = (0, s * R(14), 0)
        tube_body([(-6.0, .52, .52, 0), (-7.6, .52, .52, 0), (-8.5, .43, .43, 0), (-8.9, .39, .39, 0)], Q, 26).location.x = s * .72; tube((s * .72, -8.55, 0), (s * .72, -8.6, 0), .37, glow("engine", (1, .42, .12), 14), n=26); tube((s * 5.62, -1.8, -.06), (s * 5.62, -5.0, -.06), .075, WHITEP); tube((s * 3.6, 1.2, -.42), (s * 3.6, -2.4, -.42), .10, WHITEP)
        cone = tube((s * .72, -8.8, 0), (s * .72, -12.6, 0), .33, FLAME, r2=.03, n=24); cone.visible_shadow = False
    return c
def uav():
    """a long-wing drone of our own design"""
    c = coll("uav"); P = plain("uav grey", (.42, .44, .46), .42); tube_body([(4.1, .03, .04, .12), (3.9, .20, .22, .13), (3.3, .36, .44, .16), (2.5, .42, .52, .16), (1.4, .38, .42, .06), (-.5, .33, .34, 0), (-2.4, .30, .30, 0), (-3.4, .24, .24, .02), (-3.8, .10, .10, .03)], P, 28, sub=1)
    for s in (-1, 1):
        wing(.2, 8.4, .75, .10, 1.25, .55, .13, .11, P, .30, .12, s); o = wing(.15, 1.75, -2.5, -2.95, .95, .55, .10, .09, P, up=True); o.rotation_euler = (0, s * R(52), 0); o.location.z = .05
        for x in (2.0, 3.1): box(s * x - .04, s * x + .04, -.5, .35, -.14, .12, P, .02); tube((s * x, .75, -.20), (s * x, -.75, -.20), .075, WHITEP); tube((s * x, .75, -.20), (s * x, .92, -.20), .075, BLK, r2=.01)
    ball((0, 2.75, -.42), (.24, .24, .24), BLK); ball((0, 2.93, -.45), (.12, .10, .12), GLASS); pr = D.objects.new("prop", None); CUR[0].objects.link(pr); pr.location = (0, -3.88, .03); old = set(CUR[0].objects)
    for i in range(3): a = i * 2 * math.pi / 3; mesh([(-.05 * math.sin(a), 0, .05 * math.cos(a)), (.05 * math.sin(a), .03, -.05 * math.cos(a)), (.95 * math.cos(a) + .06 * math.sin(a), .03, .95 * math.sin(a) - .06 * math.cos(a)), (.95 * math.cos(a) - .06 * math.sin(a), -.02, .95 * math.sin(a) + .06 * math.cos(a))], [(0, 1, 2, 3)], BLK, "blade")
    for q in set(CUR[0].objects) - old: q.parent = pr
    FANS.append((pr, 1, 11)); return c
def soft_card(name, col, dens, scale=1.4, lit=.0):
    m, n, l, b = mat(name); n.remove(b); tc = n.new("ShaderNodeTexCoord"); oi = n.new("ShaderNodeObjectInfo"); mu = n.new("ShaderNodeVectorMath"); ad = n.new("ShaderNodeMath"); ad.operation = "MULTIPLY"; ad.inputs[1].default_value = 60; l.new(oi.outputs["Random"], ad.inputs[0]); l.new(tc.outputs["Object"], mu.inputs[0]); l.new(ad.outputs[0], mu.inputs[1])
    no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .58; no.inputs["Distortion"].default_value = .3; l.new(mu.outputs[0], no.inputs[0]); g = n.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; l.new(tc.outputs["Object"], g.inputs[0])
    a = n.new("ShaderNodeMapRange"); a.inputs[1].default_value = .30; a.inputs[2].default_value = .72; a.interpolation_type = "SMOOTHSTEP"; l.new(no.outputs[0], a.inputs[0]); x = n.new("ShaderNodeMath"); x.operation = "MULTIPLY"; l.new(a.outputs[0], x.inputs[0]); l.new(g.outputs[1], x.inputs[1]); y = n.new("ShaderNodeMath"); y.operation = "MULTIPLY"; y.use_clamp = True; l.new(x.outputs[0], y.inputs[0]); y.inputs[1].default_value = dens
    d = n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*col, 1); t = n.new("ShaderNodeBsdfTranslucent"); t.inputs[0].default_value = (*col, 1); s_ = n.new("ShaderNodeMixShader"); l.new(d.outputs[0], s_.inputs[1]); l.new(t.outputs[0], s_.inputs[2]); out = s_.outputs[0]
    if lit: em = n.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = lit; ads = n.new("ShaderNodeAddShader"); l.new(out, ads.inputs[0]); l.new(em.outputs[0], ads.inputs[1]); out = ads.outputs[0]
    tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); l.new(y.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(out, mx.inputs[2]); l.new(mx.outputs[0], n.get("Material Output").inputs[0]); return m
def flame():
    m, n, l, b = mat("flame"); n.remove(b); g = n.new("ShaderNodeNewGeometry"); lw = n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .35; e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, .40, .16, 1); e.inputs[1].default_value = 3.0; t = n.new("ShaderNodeBsdfTransparent"); x = n.new("ShaderNodeMixShader"); q = n.new("ShaderNodeMapRange"); q.inputs[1].default_value = 0; q.inputs[2].default_value = .9; q.inputs[3].default_value = .45; q.inputs[4].default_value = 0; l.new(lw.outputs[1], q.inputs[0]); l.new(q.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], n["Material Output"].inputs[0]); return m
FLAME = flame(); QUAD = lambda m: (lambda me: (me.materials.append(m), me)[1])(pyd([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]))
def clouds(places, me, seed=3):
    """white heaps: many soft cards that look at the camera"""
    rnd = random.Random(seed)
    for x, y, z, r in places:
        for i in range(26):
            u, w_ = rnd.gauss(0, .5), rnd.gauss(0, .42); h = abs(rnd.gauss(0, .30)) * max(.2, 1 - abs(u) * .7); o = D.objects.new("cloud", me); W.objects.link(o); o.location = (x + u * r, y + w_ * r, z + h * r); s_ = r * rnd.uniform(.26, .50); o.scale = (s_ * 1.25, s_, s_); q = o.constraints.new("COPY_ROTATION"); q.target = CO_[0]; o.visible_shadow = i % 4 == 0
CO_ = [None]
def far_land(green=.5):
    """the land from high above: fields, hills, a river"""
    def hz(x, y): return 420 * max(0, noise.noise((x * .00016, y * .00016, 3)) + .12) + 60 * noise.noise((x * .0011, y * .0011, 5))
    n_ = 260; X = 150000; pts = [math.copysign(abs(q) ** 2.1, q) * X for q in [(-1 + 2 * i / n_) for i in range(n_ + 1)]]; mesh([(x, y, hz(x, y) - 2900) for y in pts for x in pts], [(j * (n_ + 1) + i, j * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i) for j in range(n_) for i in range(n_)], (m_ := ground_mat("far land", [(.28, (.15, .115, .062)), (.44, (.24, .18, .095)), (.56, (.10, .12, .045)), (.75, (.055, .085, .030))], .0011, .02, .95, 6)), "land", smooth=True)
    n, l = m_.node_tree.nodes, m_.node_tree.links; b = n["Principled BSDF"]; col = b.inputs["Base Color"].links[0].from_socket; g = n.new("ShaderNodeNewGeometry"); vo = n.new("ShaderNodeTexVoronoi"); vo.distance = "CHEBYCHEV"; vo.inputs["Scale"].default_value = .0042; l.new(g.outputs["Position"], vo.inputs[0]); r_ = ramp(n, [(0, (.7, .7, .55)), (.5, (1.1, 1.05, .9)), (1, (.85, 1.05, .6))]); sc = n.new("ShaderNodeSeparateColor"); l.new(vo.outputs["Color"], sc.inputs[0]); l.new(sc.outputs[0], r_.inputs[0]); x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = .7; l.new(col, x.inputs[6]); l.new(r_.outputs[0], x.inputs[7]); l.new(x.outputs[2], b.inputs["Base Color"]); air(m_, 3500, 42000, 1.0, (.66, .76, .88))
def air(m, a, b_, most, col):
    """far things fade into the air"""
    n, l = m.node_tree.nodes, m.node_tree.links; out = n["Material Output"].inputs[0]; src = out.links[0].from_socket; cd = n.new("ShaderNodeCameraData"); q = n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"
    for i, v in enumerate((a, b_, 0, most)): q.inputs[i + 1].default_value = v
    col = tuple(c * k for c, k in zip(col, {"evening": (1.15, .78, .60), "night": (.05, .06, .10)}.get(LIGHT, (1, 1, 1)))); l.new(cd.outputs["View Distance"], q.inputs[0]); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); x = n.new("ShaderNodeMixShader"); l.new(q.outputs[0], x.inputs[0]); l.new(src, x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], out)
def plane_scene():
    global CAMF, SPEED
    kind = SHOT.get("kind") if SHOT.get("kind") in ("fighter", "drone") else "airliner"; up = SHOT.get("act") == "takeoff" and kind != "drone"; C = {"airliner": airliner, "fighter": fighter, "drone": uav}[kind](); size = {"airliner": 1, "fighter": .5, "drone": .42}[kind]; CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here()
    puff = QUAD(soft_card("cloud", (.80, .82, .85), 2.6, 1.3, .06)); rnd = random.Random(4)
    if not up:
        far_land(); o = inst(C); more = [(inst(C), (-17, -22, -3)), (inst(C), (18, -25, 2.5))] if kind == "fighter" else []
        roll = lambda t: R(-7 + 13 * ease(t / T)) * (1 if kind != "drone" else .7)
        drive(o, lambda t: ((0, 0, .5 * math.sin(t * .7)), (R(1.5 + .5 * math.sin(t)), roll(t), 0)))
        for q, (x, y, z) in more: drive(q, lambda t, x=x, y=y, z=z: ((x + .5 * math.sin(t * .8 + x), y, z + .5 * math.sin(t * .9 + y)), (R(1.5), roll(t - .35), 0)))
        V_ = 190 if kind != "drone" else 60; hold = D.objects.new("sky moves", None); W.objects.link(hold); old = set(W.objects)
        clouds([(rnd.choice((-1, 1)) * rnd.uniform(190, 2600), rnd.uniform(-900, 6500), rnd.uniform(-900, -330), rnd.uniform(170, 520)) for _ in range(58)] + [(rnd.uniform(-9000, 9000), rnd.uniform(6500, 16000), rnd.uniform(-900, -100), rnd.uniform(900, 2100)) for _ in range(26)] + [(rnd.choice((-1, 1)) * rnd.uniform(75, 120), rnd.uniform(300, 1500), rnd.uniform(-60, -28), rnd.uniform(28, 46)) for _ in range(5)], puff)
        for q in list(set(W.objects) - old) + [x for x in W.objects if x.name.startswith("land")]: q.parent = hold
        for f in (0, N + 1): hold.location = (0, -V_ * f / FPS, 0); key(hold, "location", f)
        linear(hold); k = {"airliner": 1, "fighter": .62, "drone": .33}[kind]
        CAMF = lambda t: (Vector((-41 + 13 * ease(t / T), 42 - 50 * ease(t / T), 6 + 8 * ease(t / T))) * k * 1.12, Vector((1, 2.0 - 3.0 * ease(t / T), -.6)) * k, 32 + 4 * ease(t / T), 0, None)
        return
    gz_ = lambda x, y: -.04 + min(1, max(0, abs(x) - 60) / 200) * 2 * noise.noise((x * .01, y * .01, 2)) + max(0, (math.hypot(x, y - 900) - 1900) / 1000) ** 1.3 * 160 * max(0, noise.noise((x * .0009, y * .0009, 6)) + .35)
    a = [0]; st = 9
    while a[-1] < 9000: a.append(a[-1] + st); st *= 1.055
    a = [-q for q in a[:0:-1]] + a; nx = len(a); gm = ground_mat("airfield", [(.3, (.20, .15, .075)), (.5, (.17, .15, .06)), (.7, (.085, .11, .035))], .03, 2.0, .95, .08); mesh([(x, y + 900, gz_(x, y + 900)) for y in a for x in a], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nx - 1) for i in range(nx - 1)], gm, "land", smooth=True); air(gm, 900, 9000, .85, (.52, .62, .74))
    asph = ground_mat("runway", [(.3, (.040, .040, .042)), (.7, (.085, .083, .080))], .12, 24, .85, .008); wh = plain("runway white", (.70, .70, .67), .6); slab(-30, 30, -400, 2600, 0, asph); [slab(x, x + .9, -400, 2600, .012, wh) for x in (-24, 23.1)]
    for y in range(-380, 2500, 60): slab(-.45, .45, y, y + 30, .012, wh)
    for y0 in (40, 640, 1240): [slab(s * (6 + i * 2.6) - .9, s * (6 + i * 2.6) + .9, y0, y0 + 22, .012, wh) for s in (-1, 1) for i in range(3)]
    tyre = plain("tyre marks", (.022, .022, .023), .8); [slab(x, x + .5, rnd.uniform(-200, 500), rnd.uniform(700, 1500), .009, tyre) for x in (-4.6, -3.9, -3.1, 2.7, 3.4, 4.3)]
    lamp = coll("rlamp"); tube((0, 0, 0), (0, 0, .35), .07, BLK); ball((0, 0, .42), (.13, .13, .11), glow("rl", (1, .86, .58), 40 if LIGHT in ("night", "evening") else 7)); here(); [inst(lamp, (s * 31.5, y, 0)) for s in (-1, 1) for y in range(-400, 2600, 50)]
    tw = coll("tower"); tube((0, 0, 0), (0, 0, 34), 3.4, WHITEP, r2=2.7, n=32); tube((0, 0, 34), (0, 0, 36), 3.6, WHITEP, r2=6.2, n=32); tube((0, 0, 36), (0, 0, 40), 5.7, GLASS, r2=6.6, n=16); tube((0, 0, 40), (0, 0, 41), 6.9, WHITEP, n=32); tube((0, 0, 41), (0, 0, 48), .12, STEEL); here(); inst(tw, (150, 620, 0))
    hall = coll("hall"); box(-26, 26, -110, 110, 0, 13, WHITEP, .2); [box(-26.3, -26.0, -108 + i * 9, -108 + i * 9 + 8.2, 1, 11.2, GLASS, .05) for i in range(24)]; box(-34, 28, -114, 114, 13, 14.2, STEEL, .3); here(); inst(hall, (205, 380, 0)); hang = coll("hangar"); loft([[(x, y, z) for x, z in [(-32, 0)] + [(-32 * math.cos(q), 6 + 17 * math.sin(q)) for q in [i * math.pi / 12 for i in range(13)]] + [(32, 0)]] for y in (-28, 28)], STEEL, closed=False, caps=True); here(); [inst(hang, (195, 820 + i * 85, 0), math.pi / 2) for i in range(3)]
    if kind == "airliner":
        for i in range(4): inst(C, (140, 300 + i * 52, 3.75), -math.pi / 2)
    TR = [ACACIA(i) for i in range(2)]; here(); [inst(rnd.choice(TR), (x, y, gz_(x, y)), rnd.random() * 6, rnd.uniform(1, 1.8)) for x, y in [(rnd.choice((-1, 1)) * rnd.uniform(110, 900), rnd.uniform(-100, 2600)) for _ in range(420)] if not (90 < x < 250 and 200 < y < 1100)]
    high = {"airliner": 3.75, "fighter": 1.75}[kind]; o = inst(C); g = gear(C) if kind == "airliner" else None; here(); og = inst(g) if g else None; v0 = 62.0; lift_ = .40 * T; SPEED = v0
    if kind == "fighter":
        fg = coll("fgear"); [tube((x, y, -.4), (x, y, -1.4), .06, STEEL) for x, y in ((0, 5.6), (-1.35, -1.6), (1.35, -1.6))]; [rim((x, y, -1.4), .35, .2, 1) for x, y in ((0, 5.6), (-1.35, -1.6), (1.35, -1.6))]; here(); og = inst(fg)
    def fly(t):
        q = max(0, t - lift_); nose = 11 * ease((t - lift_ + 1.3) / 2.4); y = v0 * t + 2.2 * t * t; z = high + 1.35 * q ** 2.0 * (1 if q < 3 else 1) ; return (0, y, z + .012 * math.sin(t * 21) * (q == 0)), (R(nose), R(1.2 * math.sin(max(0, q) * .9)), 0)
    drive(o, fly); drive(og, fly)
    y1 = fly(lift_ + .5)[0][1]
    clouds([(rnd.uniform(-5200, 5200), rnd.uniform(4800, 9500), rnd.uniform(900, 1900), rnd.uniform(500, 1100)) for _ in range(20)], puff)
    CAMF = lambda t: (Vector((-46 if kind == "airliner" else -21, y1 - 25 + 7 * t, 2.1)), Vector(fly(t)[0]) + Vector((0, 4, -.5 + 1.2 * ease(t / T))), max(27 if kind == "airliner" else 30, min(150, math.hypot(fly(t)[0][1] - (y1 - 25 + 7 * t), 46 if kind == "airliner" else 21) * (.52 if kind == "airliner" else 1.2))), 0, None)
# ---------- ships
def ocean_mat():
    m, n, l, b = mat("sea"); b.inputs["Base Color"].default_value = (.006, .032, .045, 1); b.inputs["Roughness"].default_value = .10; b.inputs["IOR"].default_value = 1.33; g = n.new("ShaderNodeNewGeometry"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.1; no.inputs["Detail"].default_value = 7; l.new(g.outputs["Position"], no.inputs[0]); bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .45; bu.inputs["Distance"].default_value = .16; l.new(no.outputs[0], bu.inputs["Height"]); l.new(bu.outputs[0], b.inputs["Normal"])
    fa = n.new("ShaderNodeAttribute"); fa.attribute_name = "foam"; q = n.new("ShaderNodeMapRange"); q.inputs[1].default_value = .05; q.inputs[2].default_value = .75; l.new(fa.outputs["Fac"], q.inputs[0]); f2 = n.new("ShaderNodeTexNoise"); f2.inputs["Scale"].default_value = .8; f2.inputs["Detail"].default_value = 10; f2.inputs["Roughness"].default_value = .72; l.new(g.outputs["Position"], f2.inputs[0]); q2 = n.new("ShaderNodeMapRange"); q2.inputs[1].default_value = .42; q2.inputs[2].default_value = .62; l.new(f2.outputs[0], q2.inputs[0]); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(q.outputs[0], mu.inputs[0]); l.new(q2.outputs[0], mu.inputs[1])
    wk = n.new("ShaderNodeAttribute"); wk.attribute_name = "wake"; w2 = n.new("ShaderNodeMath"); w2.operation = "MULTIPLY"; w2.use_clamp = True; q3 = n.new("ShaderNodeMapRange"); q3.inputs[1].default_value = .30; q3.inputs[2].default_value = .58; l.new(f2.outputs[0], q3.inputs[0]); l.new(wk.outputs["Fac"], w2.inputs[0]); l.new(q3.outputs[0], w2.inputs[1]); mm = n.new("ShaderNodeMath"); mm.operation = "MAXIMUM"; l.new(mu.outputs[0], mm.inputs[0]); l.new(w2.outputs[0], mm.inputs[1])
    x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (.006, .032, .045, 1); x.inputs[7].default_value = (.78, .84, .86, 1); l.new(mm.outputs[0], x.inputs[0]); l.new(x.outputs[2], b.inputs["Base Color"]); q4 = n.new("ShaderNodeMapRange"); q4.inputs[3].default_value = .10; q4.inputs[4].default_value = .75; l.new(mm.outputs[0], q4.inputs[0]); l.new(q4.outputs[0], b.inputs["Roughness"]); return m
WAVES = [(R(20 + 137.5 * i % 90 - 45), L_, a_) for i, (L_, a_) in enumerate(((96, .62), (61, .46), (43, .36), (29, .27), (19, .17), (13, .115), (8.5, .07), (5.9, .045)))]
def sea_scene(speed, hull):
    """waves that really roll (sum of long and short swells), drawn on a fine table that travels with the camera; the wake is white"""
    def axis(near, far, st, g):
        o = [0]
        while o[-1] < far: o.append(o[-1] + st); st *= g if o[-1] > near else 1
        return [-q for q in o[:0:-1]] + o
    import numpy as np
    ax, ay = np.array(axis(75, 6500, .85, 1.055)), np.array(axis(150, 7500, .95, 1.06)); X, Y = np.meshgrid(ax, ay); nx, ny = len(ax), len(ay); L_, B_ = hull
    def wave(t, x, y):
        z = np.zeros_like(x); dx = np.zeros_like(x); dy = np.zeros_like(x); far = np.clip(1 - np.hypot(x, y) / 5200, .0, 1)
        for i, (a, lam, amp) in enumerate(WAVES): k = 2 * math.pi / lam; w_ = math.sqrt(9.81 * k); ph = k * (math.cos(a) * x + math.sin(a) * (y + speed * t)) - w_ * t + i * 1.9; near = np.clip(1.6 - np.hypot(x, y) / (lam * 16), 0, 1); z += amp * near * np.cos(ph); dx -= .75 * amp * near * math.cos(a) * np.sin(ph); dy -= .75 * amp * near * math.sin(a) * np.sin(ph)
        return x + dx, y + dy, z
    f = np.stack([np.arange(nx * ny).reshape(ny, nx)[:-1, :-1], np.arange(nx * ny).reshape(ny, nx)[:-1, 1:], np.arange(nx * ny).reshape(ny, nx)[1:, 1:], np.arange(nx * ny).reshape(ny, nx)[1:, :-1]], -1).reshape(-1, 4)
    me = D.meshes.new("sea"); me.vertices.add(nx * ny); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); m = ocean_mat(); me.materials.append(m); air(m, 1500, 6000, .80, (.55, .64, .72)); o = D.objects.new("sea", me); W.objects.link(o)
    q = np.abs(X); back = -L_ / 2 - Y; half = B_ / 2
    side_ = np.exp(-((q - half - .6 - np.clip(L_ / 2 - Y, 0, 400) * .045) / (.8 + np.clip(L_ / 2 - Y, 0, 400) * .022)) ** 2) * (Y < L_ / 2 - 2) * np.exp(-np.clip(L_ / 2 - Y, 0, 900) / 170); trail = np.where(back > -4, np.exp(-(q / (half * .95 + np.clip(back, 0, 900) * .035)) ** 4) * np.exp(-np.clip(back, 0, 2000) / 260) * 1.1, 0); arm = np.exp(-((q - half * .3 - np.clip(L_ / 2 - Y, 0, 900) * .33) / (1.2 + np.clip(L_ / 2 - Y, 0, 900) * .035)) ** 2) * (Y < L_ / 2) * .55 * np.exp(-np.clip(L_ / 2 - Y, 0, 900) / 230); wk = np.clip(1.25 * side_ + trail + arm, 0, 1.4); at_ = me.attributes.new("wake", "FLOAT", "POINT"); at_.data.foreach_set("value", wk.astype(np.float32).ravel()); fo = me.attributes.new("foam", "FLOAT", "POINT")
    lump = arm * 1.3 + side_ * .8
    def step(scene, dep=None):
        t = (scene.frame_current + scene.frame_subframe) / FPS; x, y, z = wave(t, X, Y); z = z + lump * (.75 + .25 * np.sin(Y * .35 + t * 3)); me.vertices.foreach_set("co", np.stack([x, y, z - .2], -1).astype(np.float32).ravel()); fo.data.foreach_set("value", np.clip((z - 1.15) * 1.3, 0, 1).astype(np.float32).ravel()); me.update()
    me.update(calc_edges=True); bpy.app.handlers.frame_change_pre.append(step); step(S)
    return lambda t: tuple(float(q[0, 0]) for q in wave(t, np.array([[0.0]]), np.array([[0.0]])))
def hull_mesh(L, B, dk, dr, m, low, sheer=2.0, bow=.24, stern=.8, line=0.0):
    """the ship's body: sharp in front, wide at the back; red below the water line"""
    rings = []; K = 40
    for i in range(K + 1):
        u = i / K; y = L / 2 - u * L; w_ = B / 2 * (1 - max(0, 1 - u / bow) ** 2.1) if u < bow else B / 2 * (1 - (1 - stern) * max(0, (u - .86) / .14) ** 2); top = dk + sheer * max(0, 1 - u / .3) ** 2; fl = .30 + .70 * min(1, u / (bow * 1.5)); lean = max(0, 1 - u / .10) * L * .035
        half = [(w_, top), (w_ * (.93 * fl + .07 + .0), dk * .45), (w_ * fl * .97, line + .25), (w_ * fl * .955, line - .25), (w_ * fl * .80, dr * .6), (w_ * fl * .35, dr), (0, dr)]
        rings.append([(x + (.02 if x == 0 else 0), y + lean * (z / dk if z > 0 else -.15) * (1 if u < .1 else 0), z) for x, z in half] + [(-x - .02, y + lean * (z / dk if z > 0 else -.15) * (1 if u < .1 else 0), z) for x, z in half[::-1]])
    o = loft(rings, m, closed=True, caps=True, mats=(low, DECK), pick=lambda i, j: 2 if j == 13 else 1 if 3 <= j <= 9 else 0, name="hull"); e = o.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = R(38); return o
DECK = plain("deck", (.17, .065, .045), .8)
def rail(pts, h=1.1, m=None):
    m = m or WHITEP
    for a, b_ in zip(pts, pts[1:]):
        a, b_ = Vector(a), Vector(b_)
        for z in (.4, .75, h): tube(a + Vector((0, 0, z)), b_ + Vector((0, 0, z)), .028, m, n=6)
        k = max(1, int((b_ - a).length / 2.2)); [tube(a.lerp(b_, i / k), a.lerp(b_, i / k) + Vector((0, 0, h)), .032, m, n=6) for i in range(k + 1)]
def cargo():
    c = coll("cargo ship"); L, B = 178, 27; blue = dusty("hull", (.018, .050, .115), dust=(.12, .06, .03), rough=.4, amount=.16, scale=.35); red = dusty("bottom", (.26, .030, .022), dust=(.1, .05, .03), amount=.25, scale=.4); hull_mesh(L, B, 10.5, -6, blue, red, 3.2); rnd = random.Random(12)
    cols = [dusty("box%d" % i, q, dust=(.16, .08, .05), rough=.5, amount=.20, scale=.8) for i, q in enumerate([(.36, .05, .03), (.03, .12, .26), (.42, .20, .03), (.05, .19, .12), (.40, .40, .38), (.20, .21, .23), (.13, .05, .10), (.50, .30, .05)])]; bx = []
    for i, m in enumerate(cols):
        g = coll("container%d" % i); box(-1.22, 1.22, -6.05, 6.05, 0, 2.55, m, .03); [box(s * 1.22 - .03, s * 1.22 + .03, -5.8 + k * .30, -5.8 + k * .30 + .13, .14, 2.42, m, .004) for s in (-1, 1) for k in range(39)]; [box(-1.1 + k * .28, -1.1 + k * .28 + .12, y - .03, y + .03, .12, 2.42, m, .004) for y in (6.05, -6.05) for k in range(8)]; bx.append(g)
    CUR[0] = c
    def put(g, x, y, z): o = D.objects.new("i", None); o.instance_type = "COLLECTION"; o.instance_collection = g; c.objects.link(o); o.location = (x, y, z)
    for row in range(10):
        y = 66 - row * 12.7 - (0 if row < 8 else 21); wide = 5 if row == 0 else 7 if row == 1 else 10; hi = (3, 4, 5, 5, 6, 6, 6, 5, 5, 4)[row]; box(-B * .47 if row > 1 else -wide * 1.27, B * .47 if row > 1 else wide * 1.27, y - 6.1, y + 6.1, 10.4, 11.9, DECK, .05)
        for q in range(wide):
            for k in range(hi - (rnd.random() < .35)): put(rnd.choice(bx), (q - (wide - 1) / 2) * 2.56, y, 11.9 + k * 2.60)
        for s in (-1, 1): box(s * wide * 1.31 - .12, s * wide * 1.31 + .12, y - 6.5, y - 6.3, 10.5, 11.9 + min(hi, 4) * 2.6, STEEL, .02)
    y = -47.5; box(-B / 2 + 1.2, B / 2 - 1.2, y - 6.5, y + 6.5, 10.4, 31, WHITEP, .15); box(-B / 2 - .8, B / 2 + .8, y - 3, y + 5.6, 31, 34.6, WHITEP, .12); box(-B / 2 - .6, B / 2 + .6, y + 5.35, y + 5.75, 32.2, 34.0, GLASS, .04)
    for z in range(6):
        for k in range(9): box(-9.6 + k * 2.4 - .42, -9.6 + k * 2.4 + .42, y + 6.44, y + 6.56, 13.2 + z * 3.0, 14.4 + z * 3.0, WARM if NIGHT and rnd.random() < .6 else GLASS, .03)
        for s in (-1, 1): [box(min(s * (B / 2 - 1.25), s * (B / 2 - 1.13)), max(s * (B / 2 - 1.25), s * (B / 2 - 1.13)), y - 4.4 + k * 2.8, y - 3.5 + k * 2.8, 13.2 + z * 3, 14.4 + z * 3, GLASS, .02) for k in range(4)]
    box(-4, 4, y - 14, y - 7.5, 10.4, 33, plain("funnel", (.04, .12, .24), .5), .5); box(-4.05, 4.05, y - 14.05, y - 7.45, 27.5, 30, WHITEP, .5); [tube((x, y - 11, 33), (x, y - 11.4, 35.4), .45, BLK) for x in (-1.6, 0, 1.6)]; tube((0, y, 34.6), (0, y, 44), .26, WHITEP, r2=.12); box(-2.3, 2.3, y + .3, y + .7, 40, 40.35, WHITEP, .05); tube((0, 80, 13), (0, 80, 25), .30, WHITEP, r2=.16)
    for s in (-1, 1): ball((s * 11.2, y - 11, 17), (1.4, 3.8, 1.5), plain("lifeboat", (.72, .20, .03), .45)); rail([(s * 3.4, 84.5, 13.2), (s * 9.6, 74, 12.6), (s * 12.9, 60, 11.6)]); rail([(s * 13.2, 57, 10.8), (s * 13.2, -84, 10.6)]); torus((s * 8.4, 78.5, 8.6), .8, .22, BLK)
    return c, (L, B), 9.0
def warship():
    c = coll("warship"); L, B = 128, 15.5; g = dusty("navy", (.215, .240, .262), dust=(.16, .14, .12), rough=.5, amount=.12, scale=.3); red = plain("red", (.16, .02, .018), .7); global DECK; DECK = plain("grey deck", (.105, .115, .125), .85); hull_mesh(L, B, 6.8, -4, g, red, 2.6, .34, .86)
    def block(x, y0, y1, z0, z1, a=.12, b_=.16, m=g): return box(-x, x, y0, y1, z0, z1, m, .12, top=((z1 - z0) * a, (z1 - z0) * b_, (z1 - z0) * b_ * .6))
    block(7.3, -14, 24, 6.7, 12.2); block(6.0, 6, 21.5, 12.2, 17.0, .14, .22); box(-5.3, 5.3, 19.3, 20.6, 14.6, 15.8, GLASS, .03, top=(.17, .24, 0)); [box(min(s * 5.45, s * 5.75), max(s * 5.45, s * 5.75), 9, 19, 14.6, 15.75, GLASS, .02) for s in (-1, 1)]; block(3.2, 8, 14, 17, 26, .13, .12); tube((0, 11, 26), (0, 11, 33), .35, g, r2=.12); [box(-3.2 + q, 3.2 - q, 10.8, 11.1, 27.5 + q * 2, 27.8 + q * 2, g, .03) for q in (0, 1.1)]; ball((0, 14.0, 19.2), (1.5, 1.5, 1.5), WHITEP)
    block(3.4, -11, -3, 12.2, 19.5, .10, .10); [tube((x, -7, 19.3), (x, -7.6, 20.8), .7, BLK) for x in (-1.2, 1.2)]; block(6.6, -39, -17, 6.7, 12.6, .08, .02); box(-5.2, 5.2, -39.3, -38.9, 7.2, 11.8, BLK, .04); slab(-6.7, 6.7, -63, -40, 6.86, DECK); torus((0, -51, 6.92), 4.6, .14, WHITEP, rot=(0, R(90), 0)); [slab(x, x + .4, -53.4, -48.6, 6.93, WHITEP) for x in (-1.7, 1.3)]; slab(-1.4, 1.4, -51.2, -50.8, 6.93, WHITEP)
    tube((0, 40, 7.6), (0, 40, 8.6), 2.4, g, n=36); box(-1.7, 1.7, 38, 42.6, 8.5, 11.1, g, .25, top=(.45, 1.2, .3)); tube((0, 42, 10.0), (0, 49.2, 11.0), .17, GUNM, r2=.12); box(-3.2, 3.2, 27.5, 34.5, 7.3, 8.6, g, .06); [box(-2.8 + i * .95, -2.8 + i * .95 + .75, 28 + j * 1.5, 29.2 + j * 1.5, 8.58, 8.68, STEEL, .03) for i in range(6) for j in range(4)]
    for s in (-1, 1): ball((s * 6.5, -2, 13.2), (.9, .9, 1.4), WHITEP); [tube((s * 1.4, -20 - i * 1.4, 13.2), (s * 5.6, -20 - i * 1.4, 14.7), .42, g) for i in range(4)]; box(s * 7.0 - 1, s * 7.0 + 1, -11, -3.6, 9.0, 10.4, plain("boat", (.07, .08, .09), .7), .4); rail([(s * 1.8, 61, 9.1), (s * 6.2, 44, 8.3), (s * 7.5, 25, 7.2)], 1.0, g); rail([(s * 6.6, -40, 6.8), (s * 6.6, -63, 6.8)], 1.0, g); [tube((s * 4.6, 16 - i * 7, 16.8), (s * 4.9, 16 - i * 7, 24), .035, BLK) for i in range(2)]
    ball((0, -30, 13.7), (1.3, 1.3, 1.3), WHITEP); tube((0, -62.5, 6.8), (0, -63.2, 11), .06, WHITEP)
    return c, (L, B), 13.0
def ship_scene():
    global CAMF
    war = SHOT.get("kind") == "warship"; cam = SHOT.get("cam") if SHOT.get("cam") in ("bow", "drone") else "side"; C, hull, v = warship() if war else cargo(); CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here(); up = sea_scene(v, hull); o = inst(C); L = hull[0]; k = L / 178 * (1.16 if war else 1)
    drive(o, lambda t: ((0, 0, .22 * math.sin(t * .62)), (R(.75 if war else .35) * math.sin(t * .62 + .8), R(1.5 if war else .6) * math.sin(t * .48), 0))); rnd = random.Random(6)
    spray = QUAD(soft_card("spray", (.92, .95, .97), 1.7, 1.8, .10))
    for i in range(64):
        s = rnd.choice((-1, 1)); y0 = L / 2 - rnd.uniform(0, 5); q = D.objects.new("spray", spray); W.objects.link(q); q.visible_shadow = False; ph = rnd.random() * 1.7; cr = q.constraints.new("COPY_ROTATION"); cr.target = CO_[0]; sx = rnd.uniform(.7, 1.3)
        for f in range(0, N + 2, 2): u = ((f / FPS + ph) % 1.7) / 1.7; q.location = (s * (1.2 + 6.5 * u * k + 1.0), y0 - v * 1.7 * u, .6 + (3.4 * u - 3.7 * u * u) * (1.5 if war else 1)); z = (1.0 + 2.6 * u) * sx * (.8 + .4 * k); q.scale = (z, z * .8, z); q.keyframe_insert("location", frame=f); q.keyframe_insert("scale", frame=f)
        linear(q)
    smoke = QUAD(soft_card("exhaust", (.16, .16, .17), .55, 1.3)); fy, fz = (-59, 35) if not war else (-7.5, 21)
    for i in range(26):
        q = D.objects.new("exhaust", smoke); W.objects.link(q); q.visible_shadow = False; cr = q.constraints.new("COPY_ROTATION"); cr.target = CO_[0]; ph = i / 26 * 5
        for f in range(0, N + 2, 3): u = ((f / FPS + ph) % 5) / 5; q.location = (3 * u, fy - v * 1.1 * 5 * u, fz + 7 * u ** .6); z = (1.2 + 9 * u) * (1 - .0 * u); q.scale = (z, z * .7, z); q.keyframe_insert("location", frame=f); q.keyframe_insert("scale", frame=f)
        linear(q)
    puff = QUAD(soft_card("cloud", (.80, .82, .85), 2.0, 1.3, .06)); clouds([(rnd.uniform(-6500, 6500), rnd.choice((-1, 1)) * rnd.uniform(3500, 6500), rnd.uniform(650, 1500), rnd.uniform(450, 1100)) for _ in range(20)] + [(-rnd.uniform(4000, 6500), rnd.uniform(-4500, 4500), rnd.uniform(600, 1400), rnd.uniform(500, 1000)) for _ in range(8)] + [(rnd.uniform(4000, 6500), rnd.uniform(-4500, 4500), rnd.uniform(600, 1400), rnd.uniform(500, 1000)) for _ in range(9)], puff)
    if cam == "side": CAMF = lambda t: (Vector((-(128 - 16 * ease(t / T)) * k, (92 - 58 * ease(t / T)) * k, (8.5 + 4 * ease(t / T)))), Vector((0, (22 - 26 * ease(t / T)) * k, 13 * k)), 30, 0, None)
    elif cam == "bow": CAMF = lambda t: (Vector((-(30 - 6 * ease(t / T)) * k, L / 2 + (52 - 30 * ease(t / T)) * k, 5.5 + 2.5 * ease(t / T))), Vector((0, L / 2 - 26 * k, 12 * k)), 27, 0, None)
    else: CAMF = lambda t: (Vector((-(95 - 40 * ease(t / T)) * k, -L / 2 - (70 - 55 * ease(t / T)) * k, (92 - 14 * ease(t / T)) * k)), Vector((4, (8 + 10 * ease(t / T)) * k, 4)), 31, 0, None)
CAMF = None
if SHOT["id"] in ("train", "village", "heli", "tank", "march"): exec(compile(open(os.path.join(HERE, "scene3d_land.py"), encoding="utf-8").read(), "scene3d_land.py", "exec"))  # 🚂🛖🚁 Dec 31
{"cars": cars_scene, "plane": plane_scene, "ship": ship_scene, **{k: globals().get(k + "_scene") for k in ("train", "village", "heli", "tank", "march")}}[SHOT["id"]]()
for o, ax_, hz in FANS:
    for f in (0, N + 1): o.rotation_euler = (0, 2 * math.pi * hz * f / FPS, 0); key(o, "rotation_euler", f)
    linear(o)
for e, rad, a0 in SPIN:
    for f in (0, N + 1): e.rotation_euler = (a0 - SPEED * f / FPS / rad, 0, 0); key(e, "rotation_euler", f)
    linear(e)
# ---------- light and camera
wd = D.worlds.new("w"); S.world = wd; wd.use_nodes = True; n = wd.node_tree.nodes; sk = n.new("ShaderNodeTexSky"); sk.sky_type = "MULTIPLE_SCATTERING"; EL, AZ, PW, CO, SKY = (16, 128, 6.4, (1, .64, .38), .30) if LAND and LIGHT == "evening" else SKYSET[LIGHT]; sk.sun_elevation = R(max(EL, -4)); sk.sun_rotation = R(90 - AZ); sk.sun_disc = False
for a, v in (("aerosol_density", 1.4), ("dust_density", 1.4), ("air_density", 1.0)):
    if hasattr(sk, a): setattr(sk, a, v)
bg = n.get("Background") or n.new("ShaderNodeBackground"); ou = n.get("World Output") or n.new("ShaderNodeOutputWorld"); wd.node_tree.links.new(sk.outputs[0], bg.inputs[0]); wd.node_tree.links.new(bg.outputs[0], ou.inputs[0]); bg.inputs[1].default_value = SKY
if NIGHT: bg.inputs[0].default_value = (.012, .020, .045, 1); wd.node_tree.links.remove(bg.inputs[0].links[0]); bg.inputs[1].default_value = 1.0
if SHOT["id"] == "plane" and not NIGHT:  # below the horizon: the same air as the far land, no dark line
    l_ = wd.node_tree.links; tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l_.new(tc.outputs["Generated"], sp.inputs[0]); mr = n.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs[1].default_value = -.012; mr.inputs[2].default_value = .035; l_.new(sp.outputs[2], mr.inputs[0]); hz = n.new("ShaderNodeBackground"); hz.inputs[0].default_value = (*(c * k for c, k in zip((.66, .76, .88), (1.15, .78, .60) if LIGHT == "evening" else (1, 1, 1))), 1); mx = n.new("ShaderNodeMixShader"); l_.new(mr.outputs[0], mx.inputs[0]); l_.new(hz.outputs[0], mx.inputs[1]); l_.new(bg.outputs[0], mx.inputs[2]); l_.new(mx.outputs[0], ou.inputs[0])
su = D.lights.new("sun", "SUN"); su.energy = PW; su.angle = R(.7); su.color = CO; so = D.objects.new("sun", su); W.objects.link(so); az, el = R(AZ), R(max(EL, 30 if NIGHT else 2) + 1); dirn = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); so.rotation_euler = dirn.to_track_quat("Z", "Y").to_euler()
ca = D.cameras.new("c"); co = D.objects.new("c", ca); W.objects.link(co); S.camera = co; ca.clip_end = 200000 if SHOT["id"] == "plane" else 12000; ca.clip_start = .1
for f in range(0, N + 2):
    t = f / FPS; c0, tg, ca.lens, fs, foc = CAMF(t); c0 = c0 + Vector((.008 * math.sin(t * 7.3), 0, .008 * math.sin(t * 9.7 + 1))); co.location = c0; co.rotation_euler = (tg - c0).to_track_quat("-Z", "Y").to_euler(); key(co, "location", f); key(co, "rotation_euler", f)
    if CO_[0]: CO_[0].rotation_euler = co.rotation_euler; key(CO_[0], "rotation_euler", f)
    ca.keyframe_insert("lens", frame=f)
    ca.dof.use_dof = bool(fs)
    if fs: ca.dof.aperture_fstop = fs; ca.dof.focus_distance = foc or (tg - c0).length; ca.dof.keyframe_insert("focus_distance", frame=f)
linear(co)
if SHOT["id"] == "cars": bg.inputs[1].default_value *= 1.25 if SHOT.get("place") != "highway" else .62
if SHOT["id"] == "plane": bg.inputs[1].default_value *= .62; su.energy *= .8
if SHOT["id"] == "ship": bg.inputs[1].default_value *= .7
if SHOT["id"] in ("train", "village", "heli", "tank", "march"): bg.inputs[1].default_value *= .62
BRIGHT = (.75 if LIGHT == "evening" else .15) if LAND else {"cars": {"morning": .55, "noon": -.35, "evening": 1.25, "night": .6} if SHOT.get("place") != "highway" else {"morning": .1, "noon": -.2, "evening": .7}}.get(SHOT["id"], {"evening": .25}).get(LIGHT, 0) + (.35 if SHOT.get("cam") == "side" and SHOT["id"] == "cars" else 0)
OBJ = len(D.objects); print("SCENE", SHOT["id"], "objects", OBJ, flush=True)
draw_ = SRC[SRC.index("# ---------- draw (scene3d_map.py"):].replace("motion_blur_shutter=.5", "motion_blur_shutter=.35")
S.view_settings.exposure = BRIGHT
exec(compile(draw_, "scene3d_scene.py", "exec"), globals())
