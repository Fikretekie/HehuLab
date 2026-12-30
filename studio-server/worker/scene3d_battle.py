"""🔥🌙💨🛩️🌉 Battle scenes and the bridge for HehuLab Studio (Dec 30, Fik: "night, gunfire, smoke and fire, drone, the bridge… build it now").
scene3d_scene.py runs this file inside itself when SHOT["id"] is battle or bridge, so the pickups, the land, the light and the way to the graphics card stay in one place.
SHOT = {"id": "battle", "act": fire | burn | strike | retreat, "cam": ground | drone, "force": wrap | army, "light": morning | noon | evening | night}
     | {"id": "bridge", "act": whole | falls | broken, "cam": ground | drone, "light"}
Our rule: no blood, no bodies, nobody is hit. Burning pickups and the one that the drone hits are empty."""
ACT = SHOT.get("act") or ("fire" if SHOT["id"] == "battle" else "whole"); AIR = SHOT.get("cam") == "drone"; BR = SHOT["id"] == "bridge"; YB = 62  # (the middle of the bridge)
HIT_T = 3.1 if ACT == "strike" else 2.5  # second of the explosion
RND = random.Random(12)


def channel(y):  # the dry river under the bridge
    u = max(0, 1 - max(0, abs(y - YB) - 20) / 24); return u * u * (3 - 2 * u)


def spin_free(c):  # a pickup that stands still: its wheels do not turn
    mine = set(c.objects); SPIN[:] = [q for q in SPIN if q[0] not in mine]


def wreck_of(name, seed, roof=True):
    c = truck(name, dusty("burnt" + name, (.028, .024, .022), dust=(.10, .055, .035), rough=.85, amount=.55, scale=7), seed, False, roof, crew=False); spin_free(c)
    dark = plain("soot" + name, (.012, .011, .010), .95)
    for o in c.objects:
        d = o.data
        if d and hasattr(d, "materials"):
            for i, m in enumerate(d.materials):
                if m in (LAMP, GLASSD, GLASS, ORANGE): d.materials[i] = dark
    return c


# ---------- where everything stands
STILL = []
def bat_layout():
    global WRECK, PARK, SPANS, FIRES
    FIRES = []
    if BR: return bridge()
    if ACT in ("burn", "retreat", "strike"): WRECK = [wreck_of("w1", 4), wreck_of("w2", 9, False)]
    def stand(c, off, y, turn, tilt=0):
        x = roadx(y) + off; o = link(c, (x, y, gz(x, y) + .02), (R(tilt), R(tilt * .7), R(turn)), 1); STILL.append(o); return o
    CUR[0] = W
    if ACT == "fire":
        for i, (c, off, y) in enumerate(((T1, .75, 8.6), (T4, -5.6, 13), (T2, 6.4, 14.5), (T5, -11.6, 20), (T3, 1.2, 23), (T1, 12.8, 22), (T4, -6.2, 31), (T2, 7.2, 32), (T5, -17.5, 30), (T1, 18.5, 34), (T4, .2, 40), (T2, -12.5, 43), (T5, 12, 46), (T1, -5, 54), (T4, 5.6, 57), (T2, -19, 58), (T1, 20, 60))): put(c, off, y, R(random.uniform(-5, 5)))
        for c, off, y in ((M1, -2.4, 11), (M3, 3.6, 12.6), (M1, -8.8, 17), (M3, 9.6, 19), (M1, -2.6, 28), (M3, 4.2, 29), (M1, 15.5, 29), (M3, -14.5, 36)): put(c, off, y)
    elif ACT == "retreat":
        for c, off, y in ((T2, .7, -8), (T4, 6.2, -2), (T1, -.8, 10), (T5, 7.4, 18), (T3, 1.0, 27), (T2, -7.6, 26), (T1, 8.2, 38), (T4, -1.2, 45), (T5, 2.6, 60), (T2, -8.4, 55), (T1, 0, 78), (T4, 9, 72)): put(c, off, y)
        for c, off, y in ((M1, 3.4, -16), (M3, -1.6, 0), (M1, 3.6, 8), (M3, 4.0, 34), (M1, -4.4, 40), (M3, 4.6, 52)): put(c, off, y)
        for c, off, y, a in ((WRECK[0], -10.5, 31, 35), (WRECK[1], 14.5, 52, 200)): FIRES.append((stand(c, off, y, a, 3), 1.0))
    elif ACT == "burn":
        for c, off, y, a, s in ((WRECK[0], -3.2, 13.5, 152, 1.15), (WRECK[1], 4.6, 21, 25, .9), (WRECK[0], -8.5, 33, 215, 1.2), (WRECK[1], 1.6, 43, 170, 1.0), (WRECK[0], 11.5, 53, 80, 1.3), (WRECK[1], -4, 70, 190, 1.2), (WRECK[0], 8, 88, 20, 1.4)): FIRES.append((stand(c, off, y, a, RND.uniform(-4, 4)), s))
    else:  # strike: empty pickups stand on the road, the drone hits one
        PARK = truck("park", dusty("tanp", (.36, .25, .14)), 6, True, True, crew=False); spin_free(PARK); CUR[0] = W; y = 60
        globals()["GOAL"] = (stand(PARK, .2, y, 172), stand(WRECK[0], .2, y, 188, 5)); stand(PARK, -.6, 83, 184); stand(PARK, 4.9, 98, 165)


def bridge():
    global SPANS
    CONCB = dusty("bridge", (.40, .38, .345), dust=(.24, .17, .11), rough=.9, amount=.42, scale=2.2); ASPH = dusty("deck road", (.065, .062, .058), dust=(.30, .20, .12), rough=.95, amount=.62, scale=1.1)
    sp = coll("span"); L = 17.9
    box(-4.5, 4.5, -L / 2, L / 2, -.36, -.04, CONCB, .03); box(-3.5, 3.5, -L / 2, L / 2, -.05, 0, ASPH, .01)
    for x in (-3.3, -1.1, 1.1, 3.3): box(x - .24, x + .24, -L / 2 + .1, L / 2 - .1, -1.42, -.35, CONCB, .03); box(x - .38, x + .38, -L / 2 + .1, L / 2 - .1, -1.58, -1.38, CONCB, .03)
    for s in (-1, 1):
        box(min(s * 3.55, s * 4.5), max(s * 3.55, s * 4.5), -L / 2, L / 2, -.05, .22, CONCB, .03)
        for k in range(10): y = -L / 2 + .55 + k * (L - 1.1) / 9; box(s * 4.32 - .09, s * 4.32 + .09, y - .09, y + .09, .2, 1.18, CONCB, .015)
        for z in (.58, .86): tube((s * 4.32, -L / 2 + .1, z), (s * 4.32, L / 2 - .1, z), .04, STEEL, n=10)
        box(s * 4.32 - .13, s * 4.32 + .13, -L / 2, L / 2, 1.1, 1.24, CONCB, .02)
    br = coll("span broken")  # the same, with torn ends: iron bars and lumps of concrete
    for o in list(sp.objects): br.objects.link(o)
    CUR[0] = br; q = random.Random(3)
    for e in (-1, 1):
        for i in range(26):
            x = q.uniform(-4.3, 4.3); z = q.uniform(-1.3, -.05) if i % 2 else q.uniform(-.34, -.06); l_ = q.uniform(.4, 1.5); path([(x, e * (L / 2 - .1), z), (x + q.uniform(-.1, .1), e * (L / 2 + l_ * .5), z + q.uniform(-.1, .1)), (x + q.uniform(-.4, .4), e * (L / 2 + l_), z + q.uniform(-.7, .3))], .016, plain("bar", (.12, .06, .035), .7, .5))
        for i in range(14): ball((q.uniform(-4.2, 4.2), e * (L / 2 - q.uniform(-.15, .3)), q.uniform(-.4, -.05)), tuple(q.uniform(.15, .42) for _ in range(3)), CONCB, (q.random() * 3, q.random() * 3, 0), .5)
    def pier(name, top):
        c = coll(name)
        for x in (-2.7, 2.7): tube((x, 0, -14), (x, 0, top - .9 if top > -2 else top + q.uniform(-.8, .5)), .55, CONCB, n=30)
        if top > -2: box(-4.1, 4.1, -.75, .75, top - 1.0, top, CONCB, .06)
        else:
            for x in (-2.7, 2.7): [path([(x + .4 * math.cos(a), .4 * math.sin(a), top - .6), (x + .45 * math.cos(a), .45 * math.sin(a), top + .7), (x + q.uniform(-.2, 1.1) * math.cos(a), q.uniform(-.2, 1.1) * math.sin(a), top + q.uniform(1.1, 1.9))], .018, D.materials["bar"]) for a in [i * .78 for i in range(8)]]
        return c
    P1, P2 = pier("pier", -1.55), pier("pier broken", -4.3); ab = coll("bank wall"); box(-5.2, 5.2, -1.5, 1.2, -7, -1.5, CONCB, .08); box(-5.2, 5.2, .9, 1.5, -2, .0, CONCB, .05); CUR[0] = W; ZD = .12
    for k in range(5):
        y = YB - 36 + 18 * k; hurt = ACT != "whole" and k in (2, 3); SPANS_ = globals().setdefault("SPAN", {}); SPANS_[k] = link(sp, (0, y, ZD), (0, 0, 0), 1)
        if hurt: SPANS_[k, "b"] = link(br, (0, y, ZD), (0, 0, 0), 1)
    for k in range(4):
        y = YB - 27 + 18 * k; o = link(P1, (0, y, ZD), (0, 0, 0), 1)
        if k == 2 and ACT != "whole": globals()["PIER"] = (o, link(P2, (0, y, ZD), (0, 0, 0), 1))
    link(ab, (0, YB - 45.6, ZD), (0, 0, 0), 1); link(ab, (0, YB + 45.6, ZD), (0, 0, math.pi), 1)
    for s in (-1, 1): box(-4, 4, *sorted((YB + s * 45, YB + s * 62)), .03, .1, ASPH, .02)
    water = plain("water", (.030, .034, .022), .05, 0); pyd_ = pyd([(-90, YB - 30, 0), (90, YB - 30, 0), (90, YB + 30, 0), (-90, YB + 30, 0)], [(0, 1, 2, 3)]); o = add("water", pyd_, water); o.location.z = -7.35
    n_, l_ = water.node_tree.nodes, water.node_tree.links; no = n_.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.6; no.inputs["Detail"].default_value = 4; tc = n_.new("ShaderNodeTexCoord"); l_.new(tc.outputs["Object"], no.inputs[0]); bu = n_.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .08; l_.new(no.outputs[0], bu.inputs["Height"]); l_.new(bu.outputs[0], n_["Principled BSDF"].inputs["Normal"])


# ---------- the camera
def bat_cam(t):
    u = t / T; e = ease(u); shake = 0
    if ACT in ("strike", "falls") and t > HIT_T: shake = .10 * math.exp(-(t - HIT_T) * 2.4)
    j = Vector((math.sin(t * 61), math.sin(t * 47 + 1), math.sin(t * 53 + 2))) * shake
    if BR:
        if AIR: a = R(-128 + 26 * u); r = 78 - 12 * e; return Vector((r * math.cos(a) * .92, YB + r * math.sin(a), 40 - 6 * e)) + j * 2, Vector((0, YB + 3, -3)), 34, 16
        return Vector((-43 + 5 * e, YB - 17 + 9 * u, -1.2 + 2.2 * e)) + j * 1.5, Vector((0, YB + 7, -1.9)), 25, 11
    if ACT == "fire":
        L = lead(t)
        if AIR: return L + Vector((-21 + 5 * u, -17 + 3 * u, 21 - 4 * e)), L + Vector((1.5, 15, 0)), 27, 16
        return L + Vector((-3.9 + 1.0 * u, -8.8 + 2.4 * e, 1.55 + .35 * u)), L + Vector((.9, 9, 2.1)), 23, 5.6
    if ACT == "retreat":
        L = Vector(at(.7, -8, t, 0, 0, False)[0])
        if AIR: return L + Vector((-7 + 3 * u, -24 + 4 * u, 17 + 5 * e)), L + Vector((3, 26, 0)), 28, 16
        y = -9 + 9 * e; return Vector((roadx(y) - 3.1, y, 2.1 + .7 * e)), Vector((roadx(y + 26) + 1.2, y + 26, 2.3)), 25, 7
    if ACT == "burn":
        y = -5 + 9 * e
        if AIR: return Vector((roadx(20) - 24 + 9 * u, -13 + 17 * u, 25 - 6 * e)), Vector((roadx(36) + 1, 37 + 6 * u, 3)), 26, 16
        return Vector((roadx(max(0, y)) + .9 - 1.2 * u, y, 1.65 + .25 * u)), Vector((roadx(30) + .2, 30, 4.4)), 23, 6
    X = roadx(60)
    if AIR:  # just behind the drone, looking down past its wing
        q = uav_at(t); return q + Vector((-5.6 + 1.4 * u, -12.5, 5.0 - .8 * e)) + j, Vector((X, 60, 0)).lerp(q + Vector((2, 12, -4)), .34 * (1 - e)), 30, 16
    return Vector((X - 7.5 + 1.0 * e, 39.5 - 2.5 * e, 1.7)) + j, Vector((X - .3, 60, 6.6 - 1.6 * e)), 22, 8


def uav_at(t): return Vector((roadx(60) - 15 + 1.0 * t, -26 + 6.5 * t, 47)) if AIR else Vector((roadx(60) - 52 + 15.5 * t, 150, 57))


# ---------- fire, smoke, sparks: soft round cards that look at the camera, lit like balls
def fxmat(name, smoke, glow_, grain=1.15, soft=.30):
    m, n, l, b = mat(name); n.remove(b); tc = n.new("ShaderNodeTexCoord"); oi = n.new("ShaderNodeObjectInfo"); sp = n.new("ShaderNodeSeparateColor"); l.new(oi.outputs["Color"], sp.inputs[0])
    def mt(op, a, b_=None, c_=None, clamp=False):
        x = n.new("ShaderNodeMath"); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, b_, c_)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: l.new(v, x.inputs[i])
        return x.outputs[0]
    age, heat, seed = sp.outputs[0], sp.outputs[1], sp.outputs[2]; cv = n.new("ShaderNodeCombineXYZ"); [l.new(mt("MULTIPLY", seed, k), cv.inputs[i]) for i, k in enumerate((37, 71, 13))]
    va = n.new("ShaderNodeVectorMath"); l.new(tc.outputs["Object"], va.inputs[0]); l.new(cv.outputs[0], va.inputs[1]); no = n.new("ShaderNodeTexNoise"); no.noise_dimensions = "4D"; no.inputs["Scale"].default_value = grain; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .62; no.inputs["Distortion"].default_value = .5; l.new(va.outputs[0], no.inputs["Vector"]); l.new(mt("MULTIPLY", age, 1.6), no.inputs["W"])
    ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; l.new(tc.outputs["Object"], ln.inputs[0]); r = ln.outputs["Value"]
    d = mt("SUBTRACT", mt("ADD", mt("MULTIPLY", mt("SUBTRACT", no.outputs[0], .5), 2.1), mt("SUBTRACT", .62, r)), mt("MULTIPLY", mt("POWER", age, 2.0), .28)); q = n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; q.inputs[1].default_value = 0; q.inputs[2].default_value = soft; l.new(d, q.inputs[0])
    edge = n.new("ShaderNodeMapRange"); edge.interpolation_type = "SMOOTHSTEP"; edge.inputs[1].default_value = 1; edge.inputs[2].default_value = .8; l.new(r, edge.inputs[0]); alpha = mt("MULTIPLY", mt("MULTIPLY", q.outputs[0], edge.outputs[0]), oi.outputs["Alpha"], clamp=True)
    h = mt("MULTIPLY", heat, mt("ADD", .55, mt("MULTIPLY", mt("SUBTRACT", no.outputs[0], .42), 2.6)), clamp=True); rp = ramp(n, [(0, (0, 0, 0)), (.18, (.10, .006, .0)), (.42, (.92, .10, .003)), (.70, (1, .29, .015)), (1, (1, .60, .14))]); l.new(h, rp.inputs[0]); e = n.new("ShaderNodeEmission"); l.new(rp.outputs[0], e.inputs[0]); l.new(mt("MULTIPLY", mt("POWER", h, 1.35), glow_), e.inputs[1])
    # the light on a ball, not on a flat card
    sx = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sx.inputs[0]); z = mt("SQRT", mt("MAXIMUM", .06, mt("SUBTRACT", 1, mt("MULTIPLY", r, r)))); cx = n.new("ShaderNodeCombineXYZ"); l.new(sx.outputs[0], cx.inputs[0]); l.new(sx.outputs[1], cx.inputs[1]); l.new(z, cx.inputs[2]); vt = n.new("ShaderNodeVectorTransform"); vt.vector_type = "NORMAL"; vt.convert_from = "OBJECT"; vt.convert_to = "WORLD"; l.new(cx.outputs[0], vt.inputs[0]); nz = n.new("ShaderNodeVectorMath"); nz.operation = "NORMALIZE"; l.new(vt.outputs[0], nz.inputs[0]); bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 1; bu.inputs["Distance"].default_value = .55; l.new(no.outputs[0], bu.inputs["Height"]); l.new(nz.outputs[0], bu.inputs["Normal"])
    df = n.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (*smoke, 1); l.new(bu.outputs[0], df.inputs["Normal"]); tl = n.new("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value = (*smoke, 1); s1 = n.new("ShaderNodeMixShader"); s1.inputs[0].default_value = .25; l.new(df.outputs[0], s1.inputs[1]); l.new(tl.outputs[0], s1.inputs[2]); ad = n.new("ShaderNodeAddShader"); l.new(s1.outputs[0], ad.inputs[0]); l.new(e.outputs[0], ad.inputs[1])
    tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); l.new(alpha, mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(ad.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs[0]); return m


def steady(o):  # values that jump, never slide
    a = getattr(o, "animation_data", None)
    for la in (a.action.layers if a and a.action else ()):
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def show_from(o, on, off=None):
    for h, f in ((True, -1), (False, max(0, on)), *(((True, off),) if off is not None else ())): o.hide_render = h; key(o, "hide_render", f)


def puff(me, t0, life, pos, size, heat=lambda a: 0, alpha=lambda a: 1, wide=1.0, every=3, shadow=False):
    f0, f1 = max(0, math.floor(t0 * FPS)), min(N + 1, math.ceil((t0 + life) * FPS))
    if f1 <= f0: return
    p = D.objects.new("puff", me); W.objects.link(p); p.visible_shadow = shadow; sd = RND.random(); k = p.constraints.new("COPY_ROTATION"); k.target = EYE; sg = RND.choice((-1, 1)); fs = list(range(f0, f1, every if f1 - f0 > 2 * every else 1)) + [f1]
    for f in fs:
        s = f / FPS - t0; a = min(1, max(0, s / life)); p.location = pos(max(0, s), a); q = size(a); p.scale = (sg * q * wide, q, 1); p.color = (a, heat(a), sd, max(0, alpha(a)))
        for w in ("location", "scale", "color"): key(p, w, f)
    linear(p); show_from(p, f0, f1 + 1); return p


def lamp(loc, col, r=.4):
    li = D.lights.new("fire light", "POINT"); li.color = col; li.shadow_soft_size = r; o = D.objects.new("fire light", li); W.objects.link(o); o.location = loc; return o, li


def burning(base, s, big=1.0, t_on=-20.0):
    """flames and a black column of smoke from base; it has burned since t_on"""
    b = Vector(base); wind = Vector((1.25, .35, 0)); t = max(t_on, -9.0)
    while t < T:
        o = Vector((RND.gauss(0, .55), RND.gauss(0, 1.0), 0)) * s; sw = RND.uniform(-.5, .5); v = RND.uniform(2.3, 3.0); g = RND.uniform(.85, 1.2)
        puff(SMOKE, t, 9.0, lambda x, a, o=o, sw=sw, v=v: b + o * (1 + 1.4 * a) + Vector((0, 0, 1.2 * s + v * x * big ** .4)) + wind * (.10 * x * x + .22 * x) + Vector((sw * math.sin(x * .9 + sw * 9), sw * x * .3, 0)), lambda a, g=g: s * g * big * (.75 + 4.6 * a ** .8), lambda a: max(0, .5 - a * 7), lambda a: min(1, a * 9) * (1 - a) ** .75 * .97, every=6); t += .17
    t = max(t_on, -1.0)
    while t < T:
        o = Vector((RND.gauss(0, .42), RND.gauss(0, 1.15), 0)) * s; v = RND.uniform(1.9, 3.7); g = RND.uniform(.5, 1.1); life = RND.uniform(.55, 1.05)
        puff(FLAME, t, life, lambda x, a, o=o, v=v: b + o * (1 - .45 * a) + Vector((.25 * x, 0, .75 * s + v * x * s)), lambda a, g=g: s * g * (.55 + .55 * math.sin(math.pi * min(1, a * .8 + .2))), lambda a: 1.0 - .62 * a, lambda a: min(1, a * 6) * (1 - a) ** .6, wide=.62, every=2); t += .042
    for i in range(int(26 * s)):  # sparks
        t = RND.uniform(max(t_on, 0), T); o = Vector((RND.gauss(0, .5), RND.gauss(0, 1), .9)) * s; v = Vector((RND.gauss(.7, .6), RND.gauss(0, .5), RND.uniform(3, 6.5))); streak(SPARK, t, RND.uniform(.7, 1.5), lambda x, o=o, v=v: b + o + v * x + Vector((.4 * math.sin(x * 7 + v.x * 5), 0, 0)), .03, .014)
    o, li = lamp(b + Vector((-.4, -1.6, 1.9)) * s, (1, .42, .12), .7)
    for f in range(0, N + 2): li.energy = (1500 if NIGHT else 700) * s * s * (1 + .28 * math.sin(f * 1.7) + .2 * math.sin(f * 2.9 + 1)) if f / FPS >= t_on else 0; li.keyframe_insert("energy", frame=f)


def streak(m, t0, life, pos, length, r, every=1):
    """a thin line of light that flies: tracers, sparks, hot pieces"""
    f0, f1 = max(0, round(t0 * FPS)), min(N + 1, round((t0 + life) * FPS))
    if f1 <= f0: return
    o = D.objects.new("streak", ROD); W.objects.link(o); o.visible_shadow = False; o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = m; o.scale = (r, r, length); o.rotation_mode = "QUATERNION"
    for f in range(f0, f1 + 1, every):
        s = max(0, f / FPS - t0); p = pos(s); d = pos(s + .02) - p; o.location = p; o.rotation_quaternion = d.to_track_quat("Z", "Y"); key(o, "location", f); key(o, "rotation_quaternion", f)
    linear(o); show_from(o, f0, f1 + 1)


def muzzle_flash(m, at_, d, f, k=1.0):
    o = D.objects.new("flash", STAR); W.objects.link(o); o.visible_shadow = False; o.location = at_ + d * .15; o.rotation_euler = (d.to_track_quat("Z", "Y") @ Matrix.Rotation(RND.random() * 6, 3, "Z").to_quaternion()).to_euler(); q = RND.uniform(.8, 1.25) * k; o.scale = (q, q, q * RND.uniform(.9, 1.4)); show_from(o, f, f + 1)


def boom(at_, t0, k=1.0, col=None):
    """an explosion on the ground: flash, ball of fire, dark smoke that climbs, dust that runs along the ground, stones"""
    b = Vector(at_)
    for i in range(int(54 * k ** .5)):
        a_, up = RND.uniform(0, 6.283), RND.random() ** .7; d = Vector((math.cos(a_) * (1 - up * .75), math.sin(a_) * (1 - up * .75), .25 + up * 1.15)); v = RND.uniform(4, 11) * k; life = RND.uniform(3.6, 7.5); g = RND.uniform(1.0, 2.0) * k; hot = RND.uniform(.75, 1.05)
        puff(SMOKE, t0 + RND.uniform(0, .07), life, lambda x, a, d=d, v=v: b + d * v * (1 - math.exp(-x * 2.6)) / 1.6 + Vector((.5 * x + .08 * x * x, .1 * x, .4 * k + 1.0 * x * d.z)), lambda a, g=g: g * (.5 + 2.6 * min(1, a * 5) ** .5 * .55 + 1.7 * a), lambda a, hot=hot, life=life: max(0, hot * (1 - a * life / 1.15)), lambda a: min(1, a * 60) * (1 - a) ** .8, every=2)
    for i in range(int(34 * k ** .5)):  # earth thrown up
        a_ = RND.uniform(0, 6.283); v = Vector((math.cos(a_) * RND.uniform(1, 5), math.sin(a_) * RND.uniform(1, 5), RND.uniform(8, 17))) * k ** .5; g = RND.uniform(.5, 1.2) * k
        puff(DUST, t0 + RND.uniform(0, .05), RND.uniform(2.2, 3.6), lambda x, a, v=v: b + Vector((v.x * x * .8, v.y * x * .8, max(.4, v.z * x - 4.9 * x * x if x < v.z / 9.8 else (v.z ** 2 / 19.6) * math.exp(-(x - v.z / 9.8) * .9)))), lambda a, g=g: g * (.6 + 2.4 * a ** .7), alpha=lambda a: min(1, a * 30) * (1 - a) ** 1.1 * .95, every=2)
    for i in range(30):  # the ring of dust on the ground
        a_ = i * 6.283 / 30 + RND.uniform(-.1, .1); g = RND.uniform(1.0, 1.7) * k; far = RND.uniform(9, 15) * k
        def low(x, a, a_=a_, far=far): r = far * (1 - math.exp(-x * 2.1)); q = b + Vector((r * math.cos(a_), r * math.sin(a_), 0)); q.z = max(b.z, gz(q.x, q.y) if not BR else gz(q.x, q.y)) + .7 + .5 * x; return q
        puff(DUST, t0 + .03, RND.uniform(2.6, 4.2), low, lambda a, g=g: g * (.7 + 2.0 * a ** .6), alpha=lambda a: min(1, a * 25) * (1 - a) ** 1.2 * .85, every=2)
    for i in range(70):
        a_ = RND.uniform(0, 6.283); v = Vector((math.cos(a_) * RND.uniform(3, 15), math.sin(a_) * RND.uniform(3, 15), RND.uniform(6, 20))) * k ** .4; streak(SPARK if i % 3 else HOT, t0, RND.uniform(.5, 1.6), lambda x, v=v: b + Vector((v.x * x, v.y * x, .5 + v.z * x - 4.9 * x * x)), RND.uniform(.10, .35), RND.uniform(.012, .035))
    for i in range(26):  # stones
        a_ = RND.uniform(0, 6.283); v = Vector((math.cos(a_) * RND.uniform(2, 9), math.sin(a_) * RND.uniform(2, 9), RND.uniform(6, 15))) * k ** .4; s = RND.uniform(.04, .13) * k; o = ball(tuple(b), (s * 1.3, s, s * .8), col or ROCK, (0, 0, 0), .5); f0 = round(t0 * FPS); end = 2 * v.z / 9.8
        for f in range(f0, N + 2, 2):
            x = f / FPS - t0; y = min(x, end); q = b + Vector((v.x * y, v.y * y, v.z * y - 4.9 * y * y)); q.z = max(q.z, gz(q.x, q.y) + s * .3); o.location = q; o.rotation_euler = (y * 7 + i, y * 5, i); key(o, "location", f); key(o, "rotation_euler", f)
        linear(o); show_from(o, f0)
    o, li = lamp(b + Vector((0, -1.5, 3.2 * k)), (1, .52, .2), 1.6)
    for f in range(0, N + 2): x = f / FPS - t0; li.energy = 0 if x < 0 else (16000 if NIGHT else 7000) * k * k * math.exp(-x * 3.4); li.keyframe_insert("energy", frame=f)


def far_smoke(spots):
    for x, y, s in spots:
        b = Vector((x, y, gz(x, y)))
        for i in range(34): a0 = i / 34; g = RND.uniform(.8, 1.2); w = RND.uniform(-.5, .5); puff(SMOKE, -30.0, 60.0, lambda q, a, a0=a0, w=w: b + Vector((s * (5.5 * (a0 + q * .0032) ** 1.7 + w * (.3 + a0)), 0, s * (9 * (a0 + q * .0032)))), lambda a, a0=a0, g=g: s * g * (.55 + 2.1 * a0), alpha=lambda a, a0=a0: .9 * (1 - a0) ** .8, every=24)


def bat_fx():
    """everything that burns, shoots or falls (needs the camera, so it runs after it)"""
    global EYE, SMOKE, FLAME, DUST, SPARK, HOT, ROD, STAR
    EYE = co; CUR[0] = W; card = lambda m: (lambda me: (me.materials.append(m), me)[1])(pyd([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]))
    SMOKE = card(fxmat("smoke", (.030, .028, .027), 8, 1.35)); FLAME = card(fxmat("flames", (.02, .01, .005), 13, 1.7, .42)); DUST = card(fxmat("earth dust", (.50, .345, .215), 0, 1.3, .55))
    light = lambda n, c, k: plain(n, (0, 0, 0), 1, 0, Emission_Color=(*c, 1), Emission_Strength=k); SPARK = light("spark", (1, .42, .10), 22); HOT = light("hot", (1, .72, .34), 40); TR = light("tracer", (1, .24, .03), 11 if NIGHT else 24); TG = light("tracer back", (.16, 1, .14), 7 if NIGHT else 16); FL = light("muzzle", (1, .40, .07), 9 if NIGHT else 20)
    r_ = [(math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)) for i in range(8)]; ROD = pyd([(x, y, z) for z in (-.5, .5) for x, y in r_], [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(7, -1, -1)), tuple(range(8, 16))]); ROD.materials.append(SPARK)
    v, f_ = [], []
    for i in range(6):  # a star of flame around the end of the gun
        a = i * math.pi / 3; l_ = .62 if i % 2 else .42; c_, s_ = math.cos(a), math.sin(a); k = len(v); v += [(-.05 * s_, .05 * c_, 0), (.05 * s_, -.05 * c_, 0), (l_ * c_, l_ * s_, .30), (.10 * c_, .10 * s_, .12)]; f_ += [(k, k + 3, k + 2), (k + 3, k + 1, k + 2)]
    for a in (0, math.pi / 2): c_, s_ = math.cos(a) * .12, math.sin(a) * .12; k = len(v); v += [(-c_, -s_, 0), (c_, s_, 0), (c_ * 1.2, s_ * 1.2, .5), (0, 0, 1.25), (-c_ * 1.2, -s_ * 1.2, .5)]; f_.append((k, k + 1, k + 2, k + 3, k + 4))
    STAR = pyd(v, f_); STAR.materials.append(FL)
    for o, s in FIRES: burning(o.location, s, 1.15)
    if ACT == "fire":
        seeds = {"t1": 3, "t2": 5, "t3": 7, "t4": 10, "t5": 13}; near = 0
        for o, off, y0, ex, ph, mo in FLEET:
            if mo: continue
            z = R(seeds[o.instance_collection.name] % 3 * 9 - 9); gun = Matrix.Translation((0, -1.4, 2.26)) @ Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(R(5), 4, "X"); f = RND.randint(0, 14); left = RND.randint(5, 9); on = {}; near += 1
            li = lamp((0, 0, 0), (1, .55, .2), .12) if near <= 9 else None
            while f < N + 1:
                p, r = at(off, y0, f / FPS, ex, ph, mo); from mathutils import Euler; M = Matrix.Translation(p) @ Euler(r).to_matrix().to_4x4() @ gun; tip = M @ Vector((0, 1.62, .02)); d = ((M @ Vector((0, 3, .02))) - tip).normalized(); d = (d + Vector((RND.gauss(0, .012), RND.gauss(0, .012), RND.gauss(-.01, .012)))).normalized(); muzzle_flash(FL, tip, d, f); on[f] = tip + d * .5
                if left % 2: streak(TR, f / FPS + .02, 1.3, lambda x, tip=tip, d=d: tip + d * (1.5 + 105 * x) + Vector((0, 0, -4.9 * x * x)), RND.uniform(1.6, 2.6), .022)
                if near <= 6: puff(DUST, f / FPS, .7, lambda x, a, tip=tip, d=d: tip + d * (.4 + 1.6 * x) + Vector((0, 0, .5 * x)), lambda a: .18 + .5 * a, alpha=lambda a: .22 * (1 - a), every=2)
                left -= 1; f += 3
                if left <= 0: left = RND.randint(4, 9); f += RND.randint(9, 26)
            if li:
                for f in range(0, N + 2):
                    li[1].energy = (420 if NIGHT else 260) if f in on else 0; li[1].keyframe_insert("energy", frame=f)
                    if f in on: li[0].location = on[f]; key(li[0], "location", f)
                steady(li[0]); steady(li[1])
        for i in range(74):  # shots that come from the other side, over the road, and the earth they throw up
            t = RND.uniform(-.3, T); L = lead(max(0, t)); s = L + Vector((RND.uniform(-34, 34), -95, RND.uniform(2, 5))); e = L + Vector((RND.uniform(-20, 22), RND.uniform(6, 60), RND.uniform(-.5, 6)))
            if abs(e.x - (L.x - 3.4)) < 1.3 and e.y < L.y + 12: continue
            d = (e - s).normalized(); streak(TG, t, 1.5, lambda x, s=s, d=d: s + d * 110 * x, RND.uniform(1.6, 2.8), .022)
        for i in range(17):
            t = RND.uniform(-.8, T - .4); L = lead(max(0, t)); x_ = RND.choice((-1, 1)) * RND.uniform(3.3, 15); y_ = L.y + RND.uniform(-4, 30)
            if x_ < 0 and y_ < L.y + 3: x_ -= 5
            b = Vector((roadx(y_) + x_, y_, 0)); b.z = gz(b.x, b.y)
            for q in range(9): v_ = Vector((RND.gauss(0, .55), RND.gauss(0, .5), RND.uniform(1.6, 5.2))); puff(DUST, t, RND.uniform(1.2, 2.0), lambda x, a, b=b, v_=v_: b + Vector((v_.x * x + .4 * x, v_.y * x, .1 + max(0, v_.z * x - 2.6 * x * x if x < v_.z / 5.2 else v_.z ** 2 / 10.4))), lambda a: .22 + 1.0 * a ** .7, alpha=lambda a: min(1, a * 20) * (1 - a) ** 1.2 * .9, every=2)
        far_smoke([(roadx(150) - 60, 260, 6.5), (roadx(150) + 85, 300, 8)])
    if ACT in ("burn", "retreat"): far_smoke([(roadx(150) - 95, 270, 7), (roadx(150) + 60, 330, 8.5)])
    if ACT == "strike":
        g, w_ = GOAL; f0 = round(HIT_T * FPS); p0 = Vector(g.location); show_from(g, 0, f0 + 1); r0 = Vector(w_.rotation_euler)
        for f in range(f0, N + 2):  # the empty pickup is thrown up a little and falls back
            x = f / FPS - HIT_T; z = max(0, 5.4 * x - 4.9 * x * x); k = min(1, x / 1.1); w_.location = p0 + Vector((.5 * k, 1.0 * k, z)); w_.rotation_euler = (r0.x + R(16) * math.sin(math.pi * k), r0.y + R(9) * math.sin(math.pi * k), r0.z + R(14) * k); key(w_, "location", f); key(w_, "rotation_euler", f)
        linear(w_); show_from(w_, f0 + 1); boom(p0 + Vector((-.6, -.8, .2)), HIT_T, 1.15); burning(p0 + Vector((.5, 1.0, 0)), 1.15, 1.2, HIT_T + .35)
        U = uav_model(); CUR[0] = W; o = link(U, (0, 0, 0), (0, 0, 0), 1); o.scale = (1.0,) * 3 if AIR else (1.35,) * 3
        for f in range(0, N + 2): t = f / FPS; o.location = uav_at(t); o.rotation_euler = (R(1.2), R(-3 + 5 * math.sin(t * .6)), 0 if AIR else R(-90)); key(o, "location", f); key(o, "rotation_euler", f)
        linear(o); t1 = HIT_T - 1.75; a, b = uav_at(t1) + Vector((.8 if AIR else 0, 0, -.6)), p0 + Vector((-.3, -.4, .9)); c1 = a.lerp(b, .35) + Vector((0, 0, 9)); fly = lambda x: (lambda u: a * (1 - u) ** 2 + c1 * 2 * u * (1 - u) + b * u * u)(min(1.05, max(0, x / 1.75)) ** 1.35)
        ms = coll("missile"); tube((0, 0, -.8), (0, 0, .8), .085, plain("missile body", (.30, .31, .30), .5), n=16); tube((0, 0, .8), (0, 0, 1.02), .085, BLK, r2=.02, n=16); [box(min(q * .08, q * .3), max(q * .08, q * .3), -.012, .012, -.75, -.45, BLK, .004) for q in (-1, 1)]; [box(-.012, .012, min(q * .08, q * .3), max(q * .08, q * .3), -.75, -.45, BLK, .004) for q in (-1, 1)]; tube((0, 0, -.82), (0, 0, -1.9), .10, HOT, r2=.01, n=12); CUR[0] = W; mo_ = link(ms, a, (0, 0, 0), 1.25 if AIR else 1.7); mo_.rotation_mode = "QUATERNION"
        for f in range(round(t1 * FPS), f0 + 2): x = f / FPS - t1; mo_.location = fly(x); mo_.rotation_quaternion = (fly(x + .02) - fly(x) if x < 1.7 else fly(1.7) - fly(1.68)).to_track_quat("Z", "Y"); key(mo_, "location", f); key(mo_, "rotation_quaternion", f)
        linear(mo_); show_from(mo_, round(t1 * FPS), f0 + 1)
        for i in range(170): x0 = 1.72 * i / 170; q0 = fly(x0); w0 = Vector((RND.gauss(0, .3), RND.gauss(0, .3), RND.uniform(-.1, .3))); puff(TRAIL(card), t1 + x0, 3.6, lambda x, a, q0=q0, w0=w0: q0 + w0 * x, lambda a: (.30 + 1.1 * a ** .7) * (.7 if AIR else 1.9), alpha=lambda a: min(1, a * 25) * (1 - a) ** 1.4 * .8, every=3)
    if BR and ACT != "whole":
        # the pier breaks, two spans fall: one end stays on its pier, the other lies in the river bed
        fall = {2: (YB, 1, .0), 3: (YB + 18, -1, .10)}; L = 17.9; hurt = ACT == "falls"; f0 = round(HIT_T * FPS)
        for k, (y, s, late) in fall.items():
            o, b = SPAN[k], SPAN[k, "b"]; deep = 5.35 if k == 2 else 5.6; A = math.asin(deep / L)
            def pose(u): a = A * u; return (0, y - s * (L / 2) * (1 - math.cos(a)), .12 - L / 2 * math.sin(a) - .25 * u), (-s * a, R(2.6 if k == 2 else -3.4) * u, R(1.2) * u)
            if hurt: show_from(o, 0, f0 + 1); show_from(b, f0 + 1)
            else: o.hide_render = True
            for f in (range(0, N + 2) if hurt else (0,)): x = f / FPS - HIT_T - late; u = 1 if not hurt else 0 if x < 0 else min(1, (x / 1.12) ** 2) if x < 1.12 else 1 - .035 * math.exp(-(x - 1.12) * 5) * abs(math.sin((x - 1.12) * 13)); b.location, b.rotation_euler = pose(u); key(b, "location", f); key(b, "rotation_euler", f)
            linear(b)
        p1, p2 = PIER; CB = D.materials["bridge"]
        if hurt: show_from(p1, 0, f0 + 1); show_from(p2, f0 + 1); boom((-1.0, YB + 9, -3.6), HIT_T, 1.5, CB); boom((1.2, YB + 9.5, -.2), HIT_T + .09, .9, CB)
        else: p1.hide_render = True
        rb = random.Random(8)
        for i in range(60):  # lumps of concrete in the river bed
            x, y, s = rb.gauss(0, 4.2), YB + 9 + rb.gauss(0, 4.0), rb.uniform(.18, .95) ** 1.3; o = ball((x, y, gz(x, y) + s * .3), (s * 1.3, s, s * .7), CB, (rb.random() * 3, rb.random() * 3, rb.random() * 3), .6)
            if hurt: show_from(o, f0 + round((.9 + rb.random() * .3) * FPS))
        t_ = HIT_T + 1.05 if hurt else -5.0  # dust where the spans hit the ground; long after it only a thin smoke
        if hurt:
            for i in range(70): a_ = RND.uniform(0, 6.283); r = RND.uniform(3, 13); g = RND.uniform(1.2, 2.6); up = RND.uniform(.5, 2.6); puff(DUST, t_ + RND.uniform(0, .25), RND.uniform(3.4, 5.5), lambda x, a, a_=a_, r=r, up=up: Vector((r * math.cos(a_) * (1 - math.exp(-x * 1.3)), YB + 9 + 1.3 * r * math.sin(a_) * (1 - math.exp(-x * 1.3)), -5.8 + up * x)), lambda a, g=g: g * (.7 + 2.0 * a ** .6), alpha=lambda a: min(1, a * 20) * (1 - a) ** 1.1 * .9, every=2)
        burning((-1.4, YB + 10.5, -6.6), 1.0, 1.1, HIT_T + 1.4 if hurt else -20)
    print("BATTLE", ACT, "air" if AIR else "ground", "objects", len(W.objects), flush=True)


_TR = []
def TRAIL(card):
    if not _TR: _TR.append(card(fxmat("trail", (.92, .91, .89), 0, 1.0, .8)))
    return _TR[0]


def uav_model():
    """the long-wing drone of our own design: its shape stands in scene3d_world.py"""
    src = open(os.path.join(HERE_, "scene3d_world.py"), encoding="utf-8").read(); G = dict(globals()); G.update(FANS=[], WHITEP=plain("uav white", (.55, .56, .57), .4), here=lambda c=None: None)
    for a, b in (("def mesh(", "\ndef "), ("def loft(", "\ndef "), ("def tube_body(", "\ndef "), ("def wing(", "\ndef "), ("def uav(", "\ndef soft_card")):
        i = src.index(a); exec(compile(src[i:src.index(b, i + 5)], "scene3d_world.py", "exec"), G)
    c = G["uav"](); [pr.rotation_euler.__setitem__(1, f * 1.9) or pr.keyframe_insert("rotation_euler", frame=f) for pr, _, _ in G["FANS"] for f in range(0, N + 2)]
    return c
