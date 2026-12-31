# 🚂🛖🚁🪖 Dec 31 (Fik: "every 3D drawing should be included now"): train, village, helicopter, tanks, soldiers and people who really walk.
# It runs INSIDE scene3d_world.py (exec), so it has all its tools. No brand, no real army, no country's mark; nobody shoots, nobody is hurt.
# SHOT = {"id": "train", "kind": passenger | freight, "cam": side | front | drone} · {"id": "village", "cam": drone | street} · {"id": "heli", "kind": transport | rescue, "cam": side | front | drone}
#      | {"id": "tank", "force": army, "cam": side | front | drone} · {"id": "march", "force": wrap | army, "cam": side | front | drone}, all with "light"
for k in ("CAMO", "SCARF", "HELM", "ARMY", "rifle", "dusty", "camo", "cut"): globals()[k] = G_[k]
FRAME_DO = []  # functions(t) called for every picture
def every(fn): FRAME_DO.append(fn)
def _step(scene, dep=None):
    for fn in FRAME_DO: fn((scene.frame_current + scene.frame_subframe) / FPS)
bpy.app.handlers.frame_change_pre.append(_step)

# ---------- the land: hills far away, a flat way in the middle, trees, bushes, dry grass
def country(way=9, hills=1.0, trees=520, grass=9000, y0=-160, y1=900, stops=None, keep=lambda x, y: False, wide=1, seed=8):
    """way = half width of the flat strip along y → h(x, y)"""
    def h(x, y):
        d = max(0, abs(x) - way); return min(1, d / 40) * 2.2 * noise.noise((x * .022, y * .022, 7)) + min(1, d / 14) * .25 * noise.noise((x * .17, y * .17, 2)) + min(1, max(0, d - 170) / 420) * 150 * hills * max(0, noise.noise((x * .0034, y * .0030, 9)) + .33)
    xs = [0]; st = .8
    while xs[-1] < 2200: xs.append(xs[-1] + st); st *= 1.055 if xs[-1] > 12 else 1
    xs = [-a for a in xs[:0:-1]] + xs; ys = [0]; st = 1.3
    while ys[-1] < y1 * 3: ys.append(ys[-1] + st); st *= 1.02 if ys[-1] > 60 else 1
    ys = [-q for q in ys[:0:-1] if q < -y0 * 6] + ys; nx = len(xs)
    gm = ground_mat("dry land", stops or [(.25, (.17, .105, .052)), (.45, (.26, .165, .082)), (.62, (.20, .155, .065)), (.8, (.105, .105, .036))], .035, 3.2, .95, .10)
    mesh([(x, y, h(x, y)) for y in ys for x in xs], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys) - 1) for i in range(nx - 1)], gm, "land", smooth=True); air(gm, 260, 3000, .82, (.60, .66, .72))
    rnd = random.Random(seed); TR = [ACACIA(i) for i in range(3)]; bush = [leaves("bush%d" % i, [(0, 0, .5, .8), (.6, .2, .4, .6)], 1500, (.09, .10, .035), (.21, .19, .08), .10, .3, .05) for i in range(2)]; tuft = []
    for q in range(3):
        c = coll("tuft%d" % q); v = []; f = []; r2 = random.Random(q)
        for _ in range(46):
            a, r = r2.random() * 6.28, r2.random() * .20; hh = r2.uniform(.18, .52); x, y = r * math.cos(a), r * math.sin(a); lx, ly = r2.gauss(0, .13), r2.gauss(0, .13); w_ = .008; k = len(v); v += [(x - w_, y, 0), (x + w_, y, 0), (x + lx, y + ly, hh)]; f.append((k, k + 1, k + 2))
        mesh(v, f, GRASS[q], "grass"); tuft.append(c)
    here()
    for i in range(trees):
        x, y = rnd.choice((-1, 1)) * (way + 5 + 330 * rnd.random() ** 1.7 * wide), rnd.uniform(y0, y1); b = rnd.random() < .5
        if keep(x, y): continue
        inst(rnd.choice(bush if b else TR), (x, y, h(x, y) - .1), rnd.random() * 6, rnd.uniform(.7, 1.5) if b else rnd.uniform(.8, 1.6))
    for i in range(grass):
        x, y = rnd.choice((-1, 1)) * (way * .72 + 75 * rnd.random() ** 1.9), rnd.uniform(max(y0, -40), min(y1, 210))
        if not keep(x, y): inst(rnd.choice(tuft), (x, y, h(x, y) - .02), rnd.random() * 6, rnd.uniform(.7, 1.6))
    return h
GRASS = [plain("grass%d" % i, q, .9) for i, q in enumerate([(.42, .32, .13), (.33, .27, .11), (.24, .24, .08)])]
def track(half, m, seed=4):
    """an earth road with a worn, uneven edge that sinks into the land"""
    v = []; f = []; ys = [-300 + i * .8 for i in range(1400)]
    for y in ys:
        for s_ in (-1, 1): e = half + .55 * noise.noise((y * .22, s_ * 5, seed)) + .22 * noise.noise((y * 1.3, s_ * 9, seed)); v += [(s_ * (e + .5), y, -.05), (s_ * e * .9, y, .014)]
    for i in range(len(ys) - 1): a, b = i * 4, i * 4 + 4; f += [(a, a + 1, b + 1, b), (a + 1, a + 3, b + 3, b + 1), (a + 3, a + 2, b + 2, b + 3)]
    return mesh(v, f, m, "track", smooth=True)
def sky_puffs(seed=5, n=16):
    rnd = random.Random(seed); clouds([(rnd.uniform(-5200, 5200), rnd.choice((-1, 1, 1)) * rnd.uniform(3200, 7500), rnd.uniform(700, 1700), rnd.uniform(380, 900)) for _ in range(n)], QUAD(soft_card("cloud", (.80, .82, .85), 2.2, 1.3, .06)))
def dust(spots, col=(.52, .39, .25), dens=.62, life=2.6, big=2.6, each=9, rise=1.0):
    """spots = functions(t) → (x, y, z) of what throws the dust; soft cards stay behind, grow and fade"""
    me = QUAD(soft_card("dust", col, dens, 1.5, .03)); rnd = random.Random(3)
    for fn in spots:
        for i in range(each):
            q = D.objects.new("dust", me); W.objects.link(q); q.visible_shadow = False; cr = q.constraints.new("COPY_ROTATION"); cr.target = CO_[0]; ph = i / each * life; sx, dx = rnd.uniform(.7, 1.3), rnd.uniform(-.7, .7); last = None
            for f in range(0, N + 2):
                a = (f / FPS + ph) % life; u = a / life; x, y, z = fn(f / FPS - a); s_ = (.25 + big * u ** .7) * sx * (1 - max(0, u - .75) * 4); new = last is not None and u < last; last = u
                q.location = (x + dx * u * 1.6, y, z + .25 + rise * u * sx); q.scale = (s_ * 1.3, s_, s_); q.keyframe_insert("location", frame=f); q.keyframe_insert("scale", frame=f)
            linear(q)

# ---------- people who really walk: 24 poses for one double step, one for every picture
def strider(name, look, phase, gun=False):
    """phase 0..1 of a double step; look = dict(kind: wrap | army | man | woman, m: clothes, n: trousers, s: scarf). The hips are over (0, 0)."""
    c = coll(name); a = 2 * math.pi * phase; sw = math.sin(a); K = look["kind"]; run = 1.0; skirt = K == "woman"
    bob = -.020 * math.cos(2 * (a + math.pi / 2)); hip = .925 + bob; lean = .05
    def leg(ph):  # → knee, ankle, pitch of the foot
        s_ = math.sin(ph); lift = max(0, math.cos(ph)) ** 1.5; fy = .34 * s_; fz = .085 + .13 * lift * (1 if s_ < .8 else .5) + (.05 if s_ < -.75 else 0); H = Vector((0, 0, hip - .03)); F = Vector((0, fy, fz)); d = F - H; L = min(d.length, .845); mid = (H + F) / 2; bend = math.sqrt(max(0, .425 ** 2 - (L / 2) ** 2)); nrm = Vector((0, -d.z, d.y)).normalized(); return mid + nrm * (bend + .015), F, R(-26) * max(0, -s_) + R(16) * max(0, s_) * lift
    arm = 1 if not gun else 0
    P = [((0, 0, hip), (.155, .115) if K != "woman" else (.17, .13)), ((0, lean * .5, hip + .22), (.145, .105)), ((0, lean, hip + .45), (.19, .118) if K != "woman" else (.158, .108)), ((0, lean + .02, hip + .60), .06)]; E = [(0, 1), (1, 2), (2, 3)]; hands = []
    for s_, ph in ((-1, a + math.pi), (1, a)):  # the arm goes against the leg of the same side
        q = math.sin(ph) * .8 * arm; b = len(P); sh = (s_ * .205, lean, hip + .50)
        if gun: el, ha = ((s_ * .27, .10, hip + .22), (-.06, .30, hip + .30)) if s_ < 0 else ((s_ * .27, -.02, hip + .20), (.13, .20, hip + .14))
        else: el = (s_ * .245, lean + .10 * q - .03, hip + .22); ha = (s_ * .235, lean + .30 * q + .06, hip + .015 + .06 * max(0, q))
        P += [(sh, .066), (el, .050), (ha, .036)]; E += [(2, b), (b, b + 1), (b + 1, b + 2)]; hands.append(ha)
    body(P, E, look["m"]); legs = []
    if skirt:
        sway = .055 * sw; loft([[(r * math.cos(q) * 1.0, r * math.sin(q) * (.85 + .28 * u) + sway * u * math.cos(q), z) for q in [i * math.pi / 10 for i in range(20)]] for z, r, u in ((hip + .16, .145, 0), (hip, .195, .2), (.62, .235, .5), (.30, .275, .8), (.13, .30, 1))], look["n"], sub=1)
    P = [((0, 0, hip), .13)]; E = []
    for s_, ph in ((-1, a), (1, a + math.pi)):
        kn, an, pt = leg(ph); b = len(P); P += [((s_ * .088, .01, hip - .06), .094), ((s_ * .095, kn.y, kn.z), .064), ((s_ * .10, an.y, an.z + .02), .050)]; E += [(0, b), (b, b + 1), (b + 1, b + 2)]; legs.append((s_, an, pt))
    if not skirt: body(P, E, look["n"])
    for s_, an, pt in legs: ball((s_ * .10, an.y + .055, an.z - .035), (.050, .125, .048), BOOT if K in ("wrap", "army") else SANDAL, (pt, 0, 0))
    for ha in hands: ball(ha, (.034, .042, .046), SKIN)
    hd = Vector((0, lean + .045, hip + .735)); ball(hd, (.080, .097, .115), SKIN); ball(hd + Vector((0, .092, -.012)), (.016, .022, .022), SKIN); sc = look.get("s") or HAIR
    if K == "army":
        ball(hd + Vector((0, -.012, .045)), (.122, .140, .098), HELM, (R(-6), 0, 0)); torus(tuple(hd + Vector((0, -.012, .028))), .125, .011, HELM).rotation_euler = (R(-6), R(90), 0)
    elif K == "wrap":
        ball(hd + Vector((0, -.020, .052)), (.100, .114, .082), sc, (R(-12), 0, 0), .10); ball(hd + Vector((0, .008, -.095)), (.095, .108, .055), sc, (R(8), 0, 0), .14); torus(tuple(hd + Vector((0, -.008, .062))), .094, .021, sc).rotation_euler = (R(4), R(98), 0); ball(hd + Vector((0, 0, -.165)), (.135, .135, .068), sc, (R(-10), 0, 0), .3)
    elif K == "woman":  # a long white cotton cloth over head and shoulders
        ball(hd + Vector((0, -.030, .018)), (.108, .108, .135), sc, (R(-10), 0, 0), .05); ball((0, lean - .03, hip + .50), (.235, .150, .19), sc, (R(6), 0, 0), .10); ball((0, lean - .07, hip + .30), (.19, .11, .24), sc, (R(8), 0, 0), .10)
    else:
        ball(hd + Vector((0, -.022, .030)), (.086, .094, .096), HAIR, (R(-10), 0, 0))
        if look.get("s"): ball((0, lean - .01, hip + .50), (.225, .140, .095), sc, (R(8), R(6), 0), .12)
    if K in ("wrap", "army"):
        for x in (-.105, 0, .105): box(x - .042, x + .042, lean + .115, lean + .165, hip + .27, hip + .41, BOOT, .012)
        for x in (-.1, .1): path([(x, lean + .13, hip + .42), (x * 1.1, lean + .08, hip + .575), (x, lean - .11, hip + .46)], .014, BOOT)
        box(-.15, .15, lean - .30, lean - .115, hip + .18, hip + .56, look["n"], .06); tube((-.16, lean - .21, hip + .60), (.16, lean - .21, hip + .60), .055, sc if K == "wrap" else HELM)
    if gun: rifle((.19, .06, hip + .10), (-.26, .44, hip + .47))
    return c
HAIR = plain("hair", (.012, .010, .009), .75); SANDAL = plain("sandal", (.07, .035, .015), .7)
def walkers(looks, gun=False, steps=24): return [[strider("s%d_%d" % (i, k), q, k / steps, gun) for k in range(steps)] for i, q in enumerate(looks)]
def stride(o, poses, ph, v, turn):
    """the pose follows the way that was walked, so no foot slides (a double step = 1.36 m)"""
    n_ = len(poses); every(lambda t: setattr(o, "instance_collection", poses[int((ph + int(t * FPS + .001) / FPS * v / 1.36) * n_) % n_]))
def cams(C, L, near=1.0):
    """C = {name: function(t)}; the usual ways to look at something that moves along y"""
    return C.get(SHOT.get("cam")) or next(iter(C.values()))

def march_scene():
    """a column of soldiers on foot"""
    global CAMF
    CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here(); h = country(way=6.5, grass=12000, trees=420); v = 1.45; road = ground_mat("track", [(.3, (.27, .175, .092)), (.7, (.36, .24, .135))], .5, 9, .95, .05); here(); track(3.7, road); K = "army" if ARMY else "wrap"
    looks = [{"kind": K, "m": CAMO[i % 2], "n": CAMO[(i + 1) % 2], "s": SCARF[i % 4]} for i in range(4)]; POSES = walkers(looks, True); here(); rnd = random.Random(4); men = []
    for r in range(34):
        for c_ in range(2):
            x, y = (c_ * 2 - 1) * 1.35 + rnd.uniform(-.28, .28), 6 - r * 1.95 + rnd.uniform(-.35, .35); o = inst(POSES[0][0], (x, y, .015), 0, rnd.uniform(.95, 1.06)); ph = rnd.random(); stride(o, POSES[rnd.randrange(4)], ph, v, 0); men.append((x, y)); wob = rnd.uniform(-.05, .05)
            drive(o, lambda t, x=x, y=y, w_=wob: ((x + w_ * math.sin(t * .9 + y), y + v * t, .015), (0, 0, R(3) * math.sin(t * .8 + y))))
    dust([lambda t, x=x, y=y: (x, y + v * t - .25, 0) for x, y in men[::3]], dens=.95, life=2.2, big=.75, each=4, rise=.25); sky_puffs(); L = lambda t: Vector((0, 6 + v * t, 0))
    CAMF = cams({"side": lambda t: (L(t) + Vector((-6.4 + .5 * ease(t / T), 2.6 - 7.5 * ease(t / T), 1.30)), L(t) + Vector((0, -2.4 - 4.0 * ease(t / T), 1.16)), 35, 3.2, None), "front": lambda t: (L(t) + Vector((-1.7 + .9 * ease(t / T), 6.6 - 2.3 * ease(t / T), .75 + .75 * ease(t / T))), L(t) + Vector((.1, -2.0, 1.22)), 34, 4.0, 5.6), "drone": lambda t: (L(t) + Vector((-15 + 7 * ease(t / T), -46 + 27 * ease(t / T), 15 - 3.5 * ease(t / T))), L(t) + Vector((.6, -22 + 8 * ease(t / T), .5)), 33, 0, None)}, L)

# ---------- tanks
def tank(name, P, seed):
    """a heavy tank of our own design; the links of its tracks are placed for every picture (TRACKS)"""
    c = coll(name); rnd = random.Random(seed); DK = dusty("tank dark", (.05, .052, .045), amount=.5); hw = 1.75
    loft([[(-w_, y, z0), (w_, y, z0), (w_, y, z1), (-w_, y, z1)] for y, w_, z0, z1 in ((3.35, 1.12, .98, 1.05), (2.55, 1.15, .52, 1.50), (-2.9, 1.15, .50, 1.55), (-3.35, 1.12, .85, 1.50))], P, name="hull").data.polygons.foreach_set("use_smooth", [False] * 14)
    loft([[(-w_, y, z0), (w_, y, z0), (w_, y, z1), (-w_, y, z1)] for y, w_, z0, z1 in ((2.75, hw, 1.30, 1.36), (1.5, hw, 1.22, 1.62), (-3.1, hw, 1.22, 1.66), (-3.4, hw, 1.30, 1.60))], P, name="deck")
    for s in (-1, 1):
        for k in range(7): y = 2.55 - k * .84; box(min(s * 1.73, s * 1.80), max(s * 1.73, s * 1.80), y - .80, y - .02, .80 + (k % 2) * .02, 1.30, P, .02)  # skirts
        for k in range(6): road_wheel((s * 1.42, 1.95 - k * .80, .42), .355, .38, s, P)
        for y, z, r in ((2.80, .78, .30), (-2.92, .80, .33)): road_wheel((s * 1.42, y, z), r - .02, .30, s, P)
        box(min(s * .95, s * 1.15), max(s * .95, s * 1.15), 2.72, 2.83, 1.42, 1.56, LENS, .02); box(min(s * .8, s * 1.7), max(s * .8, s * 1.7), -3.55, -3.36, 1.05, 1.5, DK, .04); tube((s * 1.2, -3.35, 1.0), (s * 1.2, -3.62, .98), .10, DK)
    for k in range(6): box(-.95, .95, -2.9 + k * .26, -2.78 + k * .26, 1.66, 1.70, DK, .01)
    T_ = coll(name + " turret"); ring = [(-1.02, .95), (-1.42, .1), (-1.36, -1.35), (-.98, -2.05), (.98, -2.05), (1.36, -1.35), (1.42, .1), (1.02, .95), (.42, 1.38), (-.42, 1.38)]
    o = loft([[(x * a, y * a + b, z) for x, y in ring] for z, a, b in ((0, .93, 0), (.18, 1.0, 0), (.52, .95, -.05), (.72, .78, -.12))], P, name="turret"); e = o.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = R(32)
    box(-.36, .36, 1.05, 1.62, .16, .60, P, .06); tube((0, 1.5, .38), (0, 5.9, .47), .083, P, r2=.068, n=28); tube((0, 3.3, .417), (0, 4.0, .431), .125, P, n=28); tube((0, 5.75, .467), (0, 5.96, .471), .092, DK, n=28); tube((0, 5.95, .4711), (0, 5.97, .4712), .058, BLK, n=20)
    for x, y in ((-.55, -.35), (.55, -.45)): tube((x, y, .68), (x, y, .86), .34, P, n=30); tube((x, y, .86), (x, y, .90), .30, DK, n=30)
    for k in range(5): q = R(-60 + k * 30); box(-.05, .05, -.03, .03, 0, .12, GLASS, .01).location = (.55 + .33 * math.sin(q), -.45 + .33 * math.cos(q), .80)
    tube((-.55, -.02, .92), (-.55, -.02, 1.16), .03, GUNM); tube((-.55, -.35, 1.18), (-.55, 1.05, 1.22), .024, GUNM); box(-.62, -.48, -.55, .05, 1.10, 1.25, GUNM, .02)
    box(-1.15, 1.15, -2.62, -2.02, .16, .20, DK, .01); [tube((x, -2.62, .2), (x, -2.62, .56), .014, DK) for x in (-1.12, -.56, 0, .56, 1.12)]; [tube((-1.12, -2.62, z), (1.12, -2.62, z), .014, DK) for z in (.38, .56)]
    for k in range(5): ball((-.85 + k * .43, -2.32, .36), (.24, .24, .17), rnd.choice(BAGS), (0, 0, rnd.random()), .2)
    for s in (-1, 1):
        for k in range(4): tube((s * 1.22, .55 - k * .17, .44), (s * 1.42, .68 - k * .17, .58), .045, DK, n=14)
        tube((s * .9, -1.75, .7), (s * .95, -1.95, 2.9), .012, BLK)
    CUR[0] = c; q = D.objects.new("turret", None); q.instance_type = "COLLECTION"; q.instance_collection = T_; c.objects.link(q); q.location = (0, -.15, 1.62); q.rotation_euler = (0, 0, R(rnd.uniform(-5, 5)))
    link = coll("link " + name); box(-.27, .27, -.069, .069, -.040, .030, TRACKM, .010); box(-.26, .26, -.018, .018, .028, .068, TRACKM, .006); [box(x - .07, x + .07, -.050, .050, .025, .060, RUBBER, .012) for x in (-.15, .15)]
    way = [Vector((0, 2.80 + .34 * math.cos(q_), .78 + .34 * math.sin(q_))) for q_ in [R(100 - 13 * i) for i in range(12)]] + [Vector((0, 1.95, .04)), Vector((0, -2.05, .04))] + [Vector((0, -2.92 + .37 * math.cos(q_), .80 + .37 * math.sin(q_))) for q_ in [R(-60 - 13 * i) for i in range(17)]]
    far = [0]
    for a_, b_ in zip(way, way[1:] + way[:1]): far.append(far[-1] + (b_ - a_).length)
    n_ = int(far[-1] / .15); TRACKS.append((c, way, far, n_, link)); return c
TRACKM = plain("track steel", (.060, .052, .044), .55, .55); TRACKS = []; LENS = plain("head lens", (.6, .6, .55), .1, .2)
def road_wheel(c, rad, w, s, P):
    """a steel wheel with a rubber edge, for tanks"""
    x, y, z = c; e = D.objects.new("spin", None); CUR[0].objects.link(e); e.location = c; old = set(CUR[0].objects)
    for q in (-1, 1): tube((q * w * .12, 0, 0), (q * w * .5, 0, 0), rad, RUBBER, n=44); tube((q * w * .5, 0, 0), (q * w * .515, 0, 0), rad * .80, P, n=44); tube((q * w * .5, 0, 0), (q * w * .56, 0, 0), rad * .30, P, r2=rad * .24, n=30)
    for i in range(8): a = i * math.pi / 4; tube((s * w * .51, rad * .54 * math.cos(a), rad * .54 * math.sin(a)), (s * w * .522, rad * .54 * math.cos(a), rad * .54 * math.sin(a)), rad * .11, BLK, n=16)
    for i in range(10): a = i * math.pi / 5; tube((s * w * .55, rad * .20 * math.cos(a), rad * .20 * math.sin(a)), (s * w * .575, rad * .20 * math.cos(a), rad * .20 * math.sin(a)), rad * .035, STEEL, n=8)
    for o in set(CUR[0].objects) - old: o.parent = e
    e.rotation_euler = (random.uniform(0, 6), 0, 0); SPIN.append((e, rad, e.rotation_euler[0]))
def run_tracks(speed):
    for c, way, far, n_, link in TRACKS:
        ob = []
        for s in (-1, 1):
            for i in range(n_): o = D.objects.new("link", None); o.instance_type = "COLLECTION"; o.instance_collection = link; c.objects.link(o); ob.append((o, s, i))
        def put(t, ob=ob, way=way, far=far, n_=n_):
            L = far[-1]; k = 0
            for o, s, i in ob:
                d = (i / n_ * L - speed * t) % L if False else (i / n_ * L + speed * t) % L
                j = next(q for q in range(len(way)) if far[q + 1] >= d); a_, b_ = way[j], way[(j + 1) % len(way)]; u = (d - far[j]) / max(1e-6, far[j + 1] - far[j]); p = a_.lerp(b_, u); e = b_ - a_
                o.location = (s * 1.42, p.y, p.z); o.rotation_euler = (math.atan2(e.z, e.y) + math.pi, 0, 0)
        put(0); every(put)
def tank_scene():
    global CAMF, SPEED
    CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here(); SPEED = 7.5; h = country(way=9, grass=9000); here(); track(5.2, ground_mat("track", [(.3, (.25, .16, .085)), (.7, (.35, .235, .13))], .4, 7, .95, .06))
    TK = [tank("tank%d" % i, dusty("tank%d" % i, q, dust=(.40, .27, .155), rough=.55, amount=.46, scale=2.2), i + 2) for i, q in enumerate([(.20, .165, .095), (.13, .14, .075)])]; run_tracks(SPEED); here(); spots = []
    for i in range(9):
        x, y = (-.5 + .9 * (i % 2)), 8 - i * 17.5; o = inst(TK[i % 2], (x, y, 0)); drive(o, lambda t, x=x, y=y, i=i: ((x + .12 * math.sin(t * .6 + i), y + SPEED * t, .012 * math.sin(t * 8 + i)), (R(.55) * math.sin(t * 5 + i * 2), R(.35) * math.sin(t * 4 + i), R(.5) * math.sin(t * .6 + i))))
        spots += [lambda t, x=x + s * 1.4, y=y: (x, y - 3.4 + SPEED * t, 0) for s in (-1, 1)]
    dust(spots, dens=1.9, life=2.8, big=3.0, each=9, rise=1.5); sky_puffs(); L = lambda t: Vector((-.5, 8 + SPEED * t, 0))
    CAMF = cams({"side": lambda t: (L(t) + Vector((-9.5 + .8 * ease(t / T), 6.5 - 8.5 * ease(t / T), 1.35 + .5 * ease(t / T))), L(t) + Vector((.2, .6, 1.25)), 32, 5.6, None), "front": lambda t: (L(t) + Vector((-4.6 + 1.2 * ease(t / T), 15.5 - 4.5 * ease(t / T), 1.0 + .9 * ease(t / T))), L(t) + Vector((.3, -1.5, 1.45)), 31, 5.6, None), "drone": lambda t: (L(t) + Vector((-24 + 9 * ease(t / T), 26 - 10 * ease(t / T), 22 - 4 * ease(t / T))), L(t) + Vector((0, -16, 0)), 31, 0, None)}, L)

# ---------- helicopter
def helicopter(rescue=False):
    """a medium helicopter of our own design; the rotor turns (every)"""
    c = coll("heli"); P = plain("heli paint", (.72, .72, .70), .32, 0, Coat_Weight=.6) if rescue else dusty("heli paint", (.135, .145, .085), dust=(.24, .18, .11), rough=.5, amount=.22, scale=1.2); Q = plain("heli stripe", (.52, .035, .025), .35) if rescue else P; DK = plain("heli dark", (.035, .037, .036), .6)
    st = [(5.55, .10, .10, -.38), (5.30, .48, .42, -.32), (4.75, .82, .72, -.18), (4.0, 1.02, .98, .02), (3.0, 1.10, 1.14, .14), (1.5, 1.12, 1.18, .16), (-1.2, 1.12, 1.18, .16), (-2.4, 1.02, 1.05, .26), (-3.3, .72, .72, .52), (-4.3, .44, .46, .72), (-7.2, .27, .30, .92), (-8.6, .20, .22, 1.02)]
    def pick(i, j): j_ = j if j < 18 else 36 - j; return 1 if i in (2, 3) and 4 <= j_ <= 9 else 0
    tube_body(st, P, 36, mats=(GLASS,), pick=pick, sub=2)
    for s in (-1, 1): path([(s * .06, 4.95, .44), (s * .07, 4.1, .95)], .035, P); path([(s * .80, 4.62, .16), (s * .93, 3.95, .55)], .03, P)
    for s in (-1, 1):
        box(min(s * 1.09, s * 1.145), max(s * 1.09, s * 1.145), .15, 1.75, -.72, .86, P, .06); box(min(s * 1.13, s * 1.155), max(s * 1.13, s * 1.155), .42, 1.48, .08, .66, GLASS, .05)
        for y in (-.85, 2.55): box(min(s * 1.10, s * 1.142), max(s * 1.10, s * 1.142), y - .30, y + .30, .12, .62, GLASS, .05)
        tube_body([(2.2, .16, .16, 1.42), (1.7, .33, .31, 1.42), (-.9, .36, .34, 1.42), (-1.8, .27, .27, 1.42)], P, 24, sub=1).location.x = s * .52; tube((s * .52, 2.16, 1.42), (s * .52, 2.24, 1.42), .15, DK, n=24); tube((s * .60, -1.75, 1.42), (s * .86, -2.15, 1.48), .19, DK, n=24)
        path([(s * .95, .9, -.85), (s * 1.62, .7, -1.42)], .07, P); rim((s * 1.62, .7, -1.50), .33, .22, s)
        box(min(s * .2, s * 1.55), max(s * .2, s * 1.55), -8.1, -7.5, .98, 1.03, P, .02); ball((s * 1.14, 3.4, -.55), (.05, .07, .05), AMBER)
    if rescue: loft([[(w_ * 1.012 * math.cos(q), y, z + h_ * 1.012 * math.sin(q)) for q in [R(-34 + 4 * i + (0 if side_ > 0 else 180)) for i in range(7)]] for side_ in (1,) for y, w_, h_, z in st[3:9]], Q, closed=False, caps=False)
    path([(0, 4.1, -.92), (0, 4.2, -1.42)], .06, P); rim((-.11, 4.2, -1.50), .24, .15, -1); rim((.11, 4.2, -1.50), .24, .15, 1); ball((0, 5.0, -.86), (.17, .17, .15), DK)
    tube_body([(1.9, .30, .20, 1.80), (.6, .42, .30, 1.84), (-1.4, .30, .20, 1.78)], P, 24, sub=1); tube((0, .35, 1.7), (0, .35, 2.62), .11, STEEL); tube((0, .35, 2.50), (0, .35, 2.72), .30, DK, n=28); [tube((.2 * math.cos(q), .35 + .2 * math.sin(q), 2.05), (.27 * math.cos(q), .35 + .27 * math.sin(q), 2.55), .025, STEEL) for q in (.4, 2.5, 4.6)]
    loft([[(x, y + a, z) for x, y in ((.055, .15), (0, .52), (-.055, .15), (-.05, -.42), (0, -.55), (.05, -.42))] for z, a in ((1.0, -8.0), (1.8, -8.45), (2.75, -8.95), (2.85, -9.0))], P, name="fin", sub=1)
    rot = D.objects.new("rotor", None); c.objects.link(rot); rot.location = (0, .35, 2.62); old = set(c.objects)
    for i in range(5):
        q = 2 * math.pi * i / 5; pts = []
        for r, z, w_ in ((.32, 0, .13), (1.1, .03, .24), (4.5, .16, .24), (7.7, .42, .23), (7.95, .45, .12)): pts.append([(r * math.cos(q) - a * w_ * math.sin(q), r * math.sin(q) + a * w_ * math.cos(q), z + b) for a, b in ((-1, -.012), (.3, .02), (1, .008), (.3, -.018))])
        loft(pts, DK, name="blade")
    for o in set(c.objects) - old: o.parent = rot
    tail = D.objects.new("tail rotor", None); c.objects.link(tail); tail.location = (.34, -8.85, 2.45); old = set(c.objects); tube((-.2, 0, 0), (.08, 0, 0), .09, DK)
    for i in range(4): q = math.pi / 2 * i; loft([[(b, r * math.cos(q) - a * .10 * math.sin(q), r * math.sin(q) + a * .10 * math.cos(q)) for a, b in ((-1, 0), (0, .02), (1, 0), (0, -.02))] for r in (.12, 1.35)], DK, name="blade")
    for o in set(c.objects) - old: o.parent = tail
    for ob, ax_, hz in ((rot, 2, 3.55), (tail, 0, 9.3)):
        for f in (0, N + 1): e = [0, 0, 0]; e[ax_] = 2 * math.pi * hz * f / FPS; ob.rotation_euler = e; key(ob, "rotation_euler", f)
        linear(ob)
    return c
def heli_scene():
    global CAMF
    CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here(); v = 34.0; h = country(way=5, grass=0, trees=1500, y0=-250, y1=1500, hills=1.25, wide=1.5); H_ = helicopter(SHOT.get("kind") == "rescue"); here(); o = inst(H_); high = 30
    fly = lambda t: ((1.2 * math.sin(t * .5), v * t, high + .7 * math.sin(t * .8)), (R(-6.5 + .8 * math.sin(t * .9)), R(2.2 * math.sin(t * .6)), R(1.5 * math.sin(t * .5)))); drive(o, fly); q2 = inst(H_) if SHOT.get("kind") != "rescue" else None
    if q2: drive(q2, lambda t: ((21 + 1.0 * math.sin(t * .6 + 2), v * t - 33, high + 5 + .8 * math.sin(t * .7 + 1)), (R(-6.5 + .7 * math.sin(t + 1)), R(2.0 * math.sin(t * .6 + 1)), 0)))
    sky_puffs(9, 22); L = lambda t: Vector((0, v * t, high))
    CAMF = cams({"side": lambda t: (L(t) + Vector((-19 + 2.5 * ease(t / T), 11 - 15 * ease(t / T), 1.6 + 1.6 * ease(t / T))), L(t) + Vector((0, -1.6, .4)), 33, 0, None), "front": lambda t: (Vector((-13, v * T * .66, 17.5)), L(t) + Vector((0, 0, .5)), 30 + 34 * max(0, 1 - t / (T * .60)) ** 1.2, 0, None), "drone": lambda t: (L(t) + Vector((-15 + 6 * ease(t / T), -24 + 7 * ease(t / T), 13 + 3 * ease(t / T))), L(t) + Vector((2, 11, -3)), 30, 0, None)}, L)

# ---------- train
def bogie(y, s_=1.0):
    for dy in (-1.05, 1.05):
        for s in (-1, 1): rim((s * .72, y + dy, .46), .46, .16, s)
    for s in (-1, 1): box(min(s * .86, s * .98), max(s * .86, s * .98), y - 1.5, y + 1.5, .42, .70, BLK, .05); [tube((s * .92, y + q, .46), (s * 1.0, y + q, .46), .15, STEEL, n=18) for q in (-1.05, 1.05)]; [tube((s * .92, y + q, .66), (s * .92, y + q, .95), .075, STEEL) for q in (-.2, .2)]
def loco():
    c = coll("loco"); A_ = plain("loco red", (.46, .045, .030), .3, 0, Coat_Weight=.7); B_ = plain("loco cream", (.70, .60, .40), .35, 0, Coat_Weight=.5); DK = plain("loco dark", (.035, .036, .038), .5); w = 1.42
    def ring(y, k, top): return [(x * k, y, z) for x, z in ((-w, 1.05), (w, 1.05), (w, 1.75), (w, 2.45), (w * .985, 3.05), (w * .82, top - .12), (w * .4, top), (-w * .4, top), (-w * .82, top - .12), (-w * .985, 3.05), (-w, 2.45), (-w, 1.75))]
    for a, b in ((1, 1),): loft([ring(y, k, t_) for y, k, t_ in ((8.10, .74, 2.55), (7.95, .86, 2.72), (7.35, .97, 3.62), (7.0, 1.0, 3.78), (-7.0, 1.0, 3.78), (-7.35, .97, 3.62), (-7.95, .86, 2.72), (-8.10, .74, 2.55))], A_, mats=(B_, DK), pick=lambda i, j: 1 if j in (2, 10) else 2 if j == 0 else 0, name="loco")
    for e_ in (-1, 1):
        for s in (-1, 1): o = mesh([(s * .10, e_ * 7.93, 2.86), (s * 1.12, e_ * 7.86, 2.84), (s * 1.02, e_ * 7.47, 3.44), (s * .10, e_ * 7.52, 3.48)], [(0, 1, 2, 3)], GLASS, "pane"); k = o.modifiers.new("t", "SOLIDIFY"); k.thickness = .05; k.offset = 0
        for s in (-1, 1): ball((s * .72, e_ * 8.03, 1.72), (.15, .09, .15), HEADL if e_ > 0 else TAIL); torus((s * .72, e_ * 8.06, 1.72), .16, .02, STEEL, rot=(0, 0, R(90)))
        ball((0, e_ * 7.62, 3.66), (.16, .14, .13), HEADL if e_ > 0 else DK); box(-1.25, 1.25, min(e_ * 8.0, e_ * 8.35), max(e_ * 8.0, e_ * 8.35), .55, 1.05, DK, .06); [tube((s * .85, e_ * 8.3, .9), (s * .85, e_ * 8.62, .9), .10, STEEL) for s in (-1, 1)]; [tube((s * .85, e_ * 8.6, .9), (s * .85, e_ * 8.66, .9), .22, BLK, n=26) for s in (-1, 1)]
    for s in (-1, 1):
        for y in (6.2, -6.2): box(min(s * 1.405, s * 1.44), max(s * 1.405, s * 1.44), y - .38, y + .38, 2.5, 3.1, GLASS, .03); box(min(s * 1.41, s * 1.435), max(s * 1.41, s * 1.435), y - 1.25, y - .62, 1.2, 3.1, A_, .02)
        for k in range(9): box(min(s * 1.40, s * 1.445), max(s * 1.40, s * 1.445), -3.9 + k * .9, -3.2 + k * .9, 2.52, 3.02, DK, .02); [box(min(s * 1.44, s * 1.455), max(s * 1.44, s * 1.455), -3.88 + k * .9, -3.22 + k * .9, 2.56 + q * .09, 2.60 + q * .09, STEEL, .004) for q in range(5)]
        box(min(s * .8, s * 1.32), max(s * .8, s * 1.32), -1.9, 1.9, .42, 1.05, DK, .10)
    for y in (-2.6, 0, 2.6): tube((0, y, 3.76), (0, y, 3.90), .52, DK, n=30)
    bogie(4.7); bogie(-4.7); return c, 17.3
def coach(P, Q, name):
    c = coll(name); w = 1.42; DK = plain("coach dark", (.045, .047, .05), .6)
    loft([[(x, y, z) for x, z in ((-w, 1.0), (w, 1.0), (w * 1.0, 1.95), (w, 2.0), (w, 3.0), (w * .80, 3.52), (w * .38, 3.72), (-w * .38, 3.72), (-w * .80, 3.52), (-w, 3.0), (-w, 2.0), (-w * 1.0, 1.95))] for y in (8.6, -8.6)], P, mats=(Q, plain("coach roof", (.33, .34, .35), .6)), pick=lambda i, j: 1 if j in (3, 9) else 2 if 5 <= j <= 7 else 0, name="coach").modifiers.new("e", "EDGE_SPLIT").split_angle = R(40)
    for s in (-1, 1):
        for k in range(11): y = -6.4 + k * 1.28; box(min(s * 1.405, s * 1.428), max(s * 1.405, s * 1.428), y - .47, y + .47, 2.10, 2.86, STEEL, .03); box(min(s * 1.41, s * 1.436), max(s * 1.41, s * 1.436), y - .42, y + .42, 2.15, 2.81, WARM if NIGHT or (LIGHT == "evening" and k % 3) else GLASS, .02)
        for y in (7.75, -7.75): box(min(s * 1.40, s * 1.432), max(s * 1.40, s * 1.432), y - .42, y + .42, 1.08, 3.0, Q, .02); box(min(s * 1.425, s * 1.440), max(s * 1.425, s * 1.440), y - .27, y + .27, 2.1, 2.8, GLASS, .02)
        box(min(s * .6, s * 1.25), max(s * .6, s * 1.25), -2.6, 1.8, .55, 1.0, DK, .06)
    for y in (8.62, -8.62): box(-.62, .62, min(y, y * 1.035), max(y, y * 1.035), 1.0, 3.2, BLK, .05)
    for y in (-5, 0, 5): box(-.5, .5, y - .9, y + .9, 3.70, 3.84, DK, .05)
    bogie(6.2); bogie(-6.2); return c, 17.9
def freight(kind, P, name):
    c = coll(name); DK = plain("wagon dark", (.05, .048, .045), .7); box(-1.35, 1.35, -7.0, 7.0, .82, 1.08, DK, .03); bogie(4.9); bogie(-4.9)
    if kind == "box":
        box(-1.40, 1.40, -6.9, 6.9, 1.1, 3.55, P, .05); [box(min(s * 1.40, s * 1.45), max(s * 1.40, s * 1.45), y - .05, y + .05, 1.15, 3.5, P, .01) for s in (-1, 1) for y in [-6.6 + i * .94 for i in range(15)]]; [box(min(s * 1.44, s * 1.49), max(s * 1.44, s * 1.49), -1.2, 1.2, 1.2, 3.35, P, .02) for s in (-1, 1)]
    elif kind == "tank":
        o = tube_body([(6.6, .5, .5, 2.25), (6.4, .95, .95, 2.25), (6.0, 1.22, 1.22, 2.25), (-6.0, 1.22, 1.22, 2.25), (-6.4, .95, .95, 2.25), (-6.6, .5, .5, 2.25)], P, 40, sub=1); tube((0, 0, 3.4), (0, 0, 3.75), .42, DK, n=28); [tube((s * .4, -3, 3.45), (s * .4, 3, 3.45), .03, STEEL) for s in (-1, 1)]
    else:
        for y in (-3.45, 3.45): box(-1.22, 1.22, y - 3.02, y + 3.02, 1.12, 3.70, P if y < 0 else BOXC, .03); [box(min(s * 1.22, s * 1.25), max(s * 1.22, s * 1.25), y - 2.9 + k * .30, y - 2.77 + k * .30, 1.25, 3.58, P if y < 0 else BOXC, .004) for s in (-1, 1) for k in range(20)]
    return c, 14.9
BOXC = dusty("box second", (.42, .20, .03), dust=(.16, .08, .05), rough=.5, amount=.2, scale=.8)
def train_scene():
    global CAMF, SPEED
    CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here(); SPEED = 17.0; h = country(way=8, grass=8000, trees=700, y0=-260, y1=1200, hills=1.5); here()
    stone = ground_mat("ballast", [(.3, (.15, .135, .12)), (.7, (.29, .265, .235))], 6, 26, .95, .05); ys = [-420 + i * 20 for i in range(100)]; prof = [(-3.1, -.05), (-1.75, .36), (1.75, .36), (3.1, -.05)]; UP = .62
    mesh([(x, y, z) for y in ys for x, z in prof], [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(len(ys) - 1) for i in range(3)], stone, "bed"); pb = [D.meshes.new("p")]; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); bm.to_mesh(pb[0]); bm.free(); pb[0].materials.append(stone); rnd = random.Random(2)
    for i in range(5200): s = rnd.uniform(.022, .05); x = rnd.choice((-1, 1)) * rnd.uniform(.0, 2.9); inst(pb[0], (x, rnd.uniform(-30, 190), (.37 if abs(x) < 1.75 else .37 - (abs(x) - 1.75) * .30)), rnd.random() * 6, (s, s * 1.3, s * .8))
    sl = coll("sleeper"); box(-1.25, 1.25, -.12, .12, .33, .47, plain("sleeper", (.22, .20, .18), .9), .02); here(); [inst(sl, (0, y * .64, 0)) for y in range(-420, 1500)]
    rail_ = plain("rail", (.36, .33, .30), .25, .9); rust = plain("rail side", (.13, .06, .035), .8, .2)
    for s in (-1, 1): slab(s * .72 - .035, s * .72 + .035, -420, 1560, UP + .001, rail_); box(s * .72 - .034, s * .72 + .034, -420, 1560, .56, UP, rust, 0); box(s * .72 - .012, s * .72 + .012, -420, 1560, .49, .57, rust, 0); box(s * .72 - .07, s * .72 + .07, -420, 1560, .46, .49, rust, 0)
    LC, l0 = loco(); goods = SHOT.get("kind") == "freight"; cars_ = []
    if goods:
        kinds = [freight("cont", dusty("cont blue", (.03, .12, .26), dust=(.16, .08, .05), amount=.2, scale=.8), "wagon a"), freight("tank", dusty("tank grey", (.30, .31, .31), amount=.3, scale=1), "wagon b"), freight("box", dusty("box brown", (.23, .075, .035), amount=.3, scale=1), "wagon c"), freight("cont", dusty("cont green", (.05, .19, .12), dust=(.16, .08, .05), amount=.2, scale=.8), "wagon d")]; cars_ = [kinds[i % 4] for i in (0, 3, 1, 1, 2, 0, 2, 3, 1, 0, 2, 3)]
    else: cars_ = [coach(plain("coach red", (.46, .045, .030), .32, 0, Coat_Weight=.6), plain("coach cream", (.70, .60, .40), .35, 0, Coat_Weight=.5), "coach")] * 8
    here(); y = 14.0; units = [(LC, y)]; back = y - l0 / 2
    for c_, l_ in cars_: units.append((c_, back - l_ / 2)); back -= l_
    for i, (c_, y) in enumerate(units): o = inst(c_); drive(o, lambda t, y=y, i=i: ((.010 * math.sin(t * 5 + i), y + SPEED * t, UP + .008 * math.sin(t * 9 + i * 2)), (0, R(.18) * math.sin(t * 3.3 + i), 0)))
    dust([lambda t: (0, 21 + SPEED * t, 4.2)], (.10, .10, .105), 1.0, 2.2, 1.6, 12, 1.4); sky_puffs(); L = lambda t: Vector((0, 14 + SPEED * t, 0))
    CAMF = cams({"side": lambda t: (L(t) + Vector((-15.5 + 3 * ease(t / T), 17 - 17 * ease(t / T), 2.0 + 1.3 * ease(t / T))), L(t) + Vector((0, 1.5 - 9 * ease(t / T), 2.2)), 30, 0, None), "front": lambda t: (Vector((-5.6, 14 + SPEED * T * .72, 1.5)), Vector((-.2, min(14 + SPEED * t + 6, 14 + SPEED * T * .72 - 8), 2.3)), 26 + 30 * max(0, 1 - t / (T * .6)) ** 1.3, 0, None), "drone": lambda t: (L(t) + Vector((-46 + 17 * ease(t / T), 40 - 34 * ease(t / T), 27 - 5 * ease(t / T))), L(t) + Vector((0, -30 + 8 * ease(t / T), 0)), 31, 0, None)}, L)

# ---------- village
def thatch():
    m, n, l, b = mat("straw"); tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (34, 34, 1.6); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.6; no.inputs["Detail"].default_value = 8; l.new(tc.outputs["Object"], mp.inputs[0]); l.new(mp.outputs[0], no.inputs[0]); r = ramp(n, [(.3, (.13, .085, .035)), (.55, (.34, .235, .10)), (.75, (.47, .35, .17))]); l.new(no.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .95; bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .9; bu.inputs["Distance"].default_value = .05; l.new(no.outputs[0], bu.inputs["Height"]); l.new(bu.outputs[0], b.inputs["Normal"]); return m
def tukul(name, seed, STRAW, MUD, DOOR):
    c = coll(name); rnd = random.Random(seed); r, hh = rnd.uniform(1.9, 2.5), rnd.uniform(1.65, 1.95); k = 48; v, f = [], []
    loft([[((r + .05 * noise.noise((math.cos(q) * 2, math.sin(q) * 2, z + seed))) * math.cos(q), (r + .05 * noise.noise((math.cos(q) * 2, math.sin(q) * 2, z + seed))) * math.sin(q), z) for q in [2 * math.pi * i / k for i in range(k)]] for z in (-.3, .3, .9, 1.4, hh)], MUD, caps=False)
    box(-.42, .42, r - .16, r + .05, 0, 1.45, BLK, .03); box(-.36, .10, r + .04, r + .09, .02, 1.40, DOOR, .02); [box(x - .05, x + .05, r - .1, r + .09, 0, 1.52, DOOR, .02) for x in (-.46, .46)]; box(-.52, .52, r - .1, r + .09, 1.45, 1.55, DOOR, .02)
    R_, top = r + .62, hh + r * 1.02
    for q in range(5):  # layers of straw, each one with a torn edge
        u0, u1 = q / 5, min(1, (q + 1.35) / 5); a, b_ = R_ * (1 - u0 * .97), R_ * (1 - u1 * .97); z0, z1 = hh - .34 + (top - hh + .34) * u0, hh - .34 + (top - hh + .34) * u1; loft([[(x_ * math.cos(g), x_ * math.sin(g), z_ + (rnd.uniform(-.05, .03) if e == 0 else 0)) for g in [2 * math.pi * i / 72 for i in range(72)]] for e, (x_, z_) in enumerate(((a + .05, z0 - .03), (a * .72 + b_ * .28, z0 * .72 + z1 * .28 + .05), (b_, z1)))], STRAW, caps=False)
    for i in range(420):
        g = rnd.random() * 6.283; x_ = R_ + rnd.uniform(-.10, .05); z_ = hh - .30 + rnd.uniform(-.02, .06); ln = rnd.uniform(.12, .32); j = len(v); w_ = .012; v += [(x_ * math.cos(g) - w_ * math.sin(g), x_ * math.sin(g) + w_ * math.cos(g), z_), (x_ * math.cos(g) + w_ * math.sin(g), x_ * math.sin(g) - w_ * math.cos(g), z_), ((x_ + ln * .55) * math.cos(g + rnd.uniform(-.03, .03)), (x_ + ln * .55) * math.sin(g), z_ - ln * .75)]; f.append((j, j + 1, j + 2))
    mesh(v, f, STRAW, "ends"); tube((0, 0, top - .12), (0, 0, top + .35), .16, STRAW, r2=.05); return c
def goat(name, m, head_down):
    c = coll(name); body([((0, -.30, .52), .125), ((0, 0, .53), .135), ((0, .28, .55), .115), ((0, .42, .70 if not head_down else .50), .060), ((0, .52, .80 if not head_down else .26), .055), ((0, .63, .74 if not head_down else .13), .032)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)], m); HZ = .80 if not head_down else .26
    for s in (-1, 1):
        for y in (-.29, .27): tube((s * .075, y, .47), (s * .08, y + .02, .24), .032, m, r2=.022); tube((s * .08, y + .02, .24), (s * .08, y, .0), .021, m, r2=.017)
        path([(s * .025, .50, HZ + .04), (s * .045, .44, HZ + .15), (s * .06, .36, HZ + .19)], .011, BOOT); ball((s * .075, .49, HZ + .01), (.055, .018, .024), m, (0, 0, s * -.4))
    tube((0, -.41, .56), (0, -.47, .66), .018, m, r2=.006); return c
def village_scene():
    global CAMF
    CO_[0] = D.objects.new("eye", None); W.objects.link(CO_[0]); here(); rnd = random.Random(12); spots = []
    for y in range(-6, 92, 1):
        for s in (-1, 1):
            if len([1 for q in spots if q[2] == s and abs(q[1] - y) < 7.6]) or rnd.random() < .35: continue
            for deep in (0, 1, 2):
                if deep == 0 or rnd.random() < .62: spots.append((s * (6.9 + deep * 8.4 + rnd.uniform(-.8, 1.4)), y + rnd.uniform(-1, 1) + deep * 2.4, s if deep == 0 else 0))
    near = lambda x, y, d=4.0: any((x - a) ** 2 + (y - b) ** 2 < d * d for a, b, _ in spots); h = country(way=30, grass=7000, trees=360, hills=1.7, keep=lambda x, y: near(x, y) or (abs(x) < 34 and -14 < y < 102 and (abs(x) < 4.2)), stops=[(.25, (.22, .135, .068)), (.45, (.33, .21, .11)), (.62, (.27, .185, .085)), (.8, (.15, .135, .05))]); here()
    STRAW = thatch(); MUDS = [stucco("mud%d" % i, q) for i, q in enumerate([(.33, .20, .115), (.42, .28, .17), (.27, .155, .09)])]; DOORS = [plain("door%d" % i, q, .7) for i, q in enumerate([(.05, .20, .30), (.16, .085, .04), (.06, .22, .12)])]; HT = [tukul("hut%d" % i, i, STRAW, MUDS[i % 3], DOORS[i % 3]) for i in range(5)]; here()
    for i, (x, y, s) in enumerate(spots): inst(HT[rnd.randrange(5)], (x, y, 0), (math.pi / 2 if x > 0 else -math.pi / 2) + rnd.uniform(-.4, .4), rnd.uniform(.88, 1.1))
    FT = [ACACIA(7), STREET_TREE(8)]; here(); [inst(rnd.choice(FT), (x, y, 0), rnd.random() * 6, rnd.uniform(1.0, 1.5)) for x, y in [(rnd.choice((-1, 1)) * rnd.uniform(4.6, 32), rnd.uniform(4, 96)) for _ in range(46)] if not near(x, y, 4.6)]
    [inst(rnd.choice(FT), (x, y, h(x, y) - .1), rnd.random() * 6, rnd.uniform(.9, 1.7)) for x, y in [(rnd.uniform(-46, 46), rnd.uniform(108, 420)) for _ in range(150)]]
    fence = coll("fence"); fr = random.Random(5); wood = plain("stick", (.17, .115, .07), .95); [tube((-1.5 + i * .16 + fr.uniform(-.03, .03), fr.uniform(-.05, .05), 0), (-1.5 + i * .16 + fr.uniform(-.08, .08), fr.uniform(-.1, .1), fr.uniform(.85, 1.25)), .022, wood, n=7) for i in range(20)]; [tube((-1.55, 0, z), (1.6, 0, z + .03), .018, wood, n=7) for z in (.35, .80)]; here()
    for s in (-1, 1):
        for y in range(0, 88, 3):
            if rnd.random() < .42 and not near(s * 4.3, y, 3.1): inst(fence, (s * 4.35, y, 0), math.pi / 2 + rnd.uniform(-.06, .06))
    WH = plain("white cotton", (.74, .72, .66), .92); CL = [plain("cl%d" % i, q, .9) for i, q in enumerate([(.10, .19, .33), (.40, .09, .06), (.55, .38, .12), (.12, .26, .18), (.20, .17, .15)])]
    looks = [{"kind": "woman", "m": WH, "n": WH, "s": WH}, {"kind": "man", "m": CL[0], "n": CL[4], "s": WH}, {"kind": "woman", "m": CL[2], "n": CL[1], "s": WH}, {"kind": "man", "m": WH, "n": CL[4]}, {"kind": "woman", "m": CL[3], "n": CL[3], "s": CL[2]}]; POSES = walkers(looks, False); here()
    for i in range(24):
        x, y0, d = rnd.uniform(-2.7, 2.7), rnd.uniform(3, 74), rnd.choice((-1, 1)); kid = rnd.random() < .28; sz = rnd.uniform(.62, .76) if kid else rnd.uniform(.94, 1.05); v = rnd.uniform(1.0, 1.35) * sz ** .5; o = inst(POSES[0][0], (x, y0, 0), 0, sz); stride(o, POSES[rnd.randrange(5)], rnd.random(), v / sz, d); drive(o, lambda t, x=x, y0=y0, d=d, v=v: ((x, y0 + d * v * t, .0), (0, 0, 0 if d > 0 else math.pi)))
    GM = [plain("goat%d" % i, q, .9) for i, q in enumerate([(.55, .48, .38), (.05, .04, .035), (.28, .15, .07)])]; GT = [goat("goat a", GM[0], True), goat("goat b", GM[1], False), goat("goat c", GM[2], True)]; here(); [inst(rnd.choice(GT), (x, y, 0), rnd.random() * 6, rnd.uniform(.85, 1.1)) for x, y in [(rnd.choice((-1, 1)) * rnd.uniform(2.2, 4.0), rnd.uniform(6, 60)) for _ in range(15)]]
    pot = coll("pot"); ball((0, 0, .24), (.21, .21, .24), plain("clay", (.24, .085, .04), .8)); tube((0, 0, .42), (0, 0, .54), .10, plain("clay2", (.24, .085, .04), .8), r2=.125); here(); [inst(pot, (x + (-1 if x > 0 else 1) * rnd.uniform(2.7, 3.1), y + rnd.uniform(.9, 1.6), 0), 0, rnd.uniform(.8, 1.3)) for x, y, s in spots if s and rnd.random() < .7 for _ in range(2)]
    dust([lambda t, x=x, y=y: (x * .97, y, 1.0) for x, y, s in spots if not s][:5], (.50, .50, .52), .8, 6.0, 1.7, 8, 7.0); sky_puffs(6, 18)
    CAMF = cams({"drone": lambda t: (Vector((-13 + 9 * ease(t / T), -30 + 27 * ease(t / T), 17 - 7.5 * ease(t / T))), Vector((.5, 24 + 14 * ease(t / T), 0)), 30, 0, None), "street": lambda t: (Vector((-1.0 + .5 * ease(t / T), -2.5 + 9 * ease(t / T), 1.62)), Vector((.5, 26 + 9 * ease(t / T), 1.35)), 28, 7, 15)}, None)
