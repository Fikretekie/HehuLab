"""🏙️ Jan 1 (Fik sent a picture: "add this kind of 3D model"): a square of a REAL town as a clean white architect's model on a base, turned by the camera.
python scene3d_city.py x <pictures>   ·   SHOT = {"id": "model", "name", "cc", "lang", "lat", "lon", "size", "cam": turn | down | top, "light", "file": the town's data (api/city_data.py)}
Our own design. The houses grow out of the ground in the first 2 seconds. Colors and light are worked out by numbers (white roofs = 0.88 of full white), with the plain "Standard" view."""
import bpy, math, random, sys, os, json, subprocess
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from map_names import NAMES
SHOT = json.loads(os.environ.get("SHOT") or "{}"); CITY = json.load(open(SHOT["file"])); LANG = SHOT.get("lang") or "en"
bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(4)
S = bpy.context.scene; D = bpy.data; R = math.radians; FPS = 24; N = int(sys.argv[2]) if len(sys.argv) > 2 else 192; F = N / 192
K = 10 / CITY["half"]; TALL = 1.5  # the square is 20 wide; houses a little taller than real (the page says so)
# ---------- materials
def mat(name, c, rough=.75, spec=.25, spots=0):
    m = D.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec
    if spots:  # soft lighter and darker places, as in grass
        t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 1.6; t.inputs["Detail"].default_value = 6; g = n.new("ShaderNodeNewGeometry"); l.new(g.outputs["Position"], t.inputs["Vector"]); r = n.new("ShaderNodeValToRGB"); l.new(t.outputs["Fac"], r.inputs[0])
        r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = (*[q * (1 - spots) for q in c], 1); r.color_ramp.elements[1].color = (*[min(1, q * (1 + spots)) for q in c], 1); l.new(r.outputs[0], b.inputs["Base Color"])
    return m
HOUSE = mat("house", (.85, .84, .81), .7); ROOF = mat("roof", (.87, .86, .84), .8); GROUND = mat("ground", (.66, .59, .49), .9); BASE = mat("base", (.80, .76, .70), .55)
PARK = mat("park", (.20, .30, .085), .95, .1, .22); WOOD = mat("wood", (.13, .21, .06), .95, .1, .25); PITCH = mat("pitch", (.36, .44, .20), .9, .1, .08); WATER = mat("water", (.24, .52, .63), .16, .5); ROAD = mat("road", (.27, .265, .26), .85); PATH = mat("path", (.78, .68, .46), .9); RAIL = mat("rail", (.13, .125, .12), .6)
LEAF = [mat("leaf%d" % i, c, .9, .1) for i, c in enumerate(((.10, .17, .04), (.13, .20, .05), (.085, .14, .035)))]; BARK = mat("bark", (.16, .10, .06), .9); INK = mat("letters", (.016, .026, .052), .5)
def obj(name, me, parent=None):
    o = D.objects.new(name, me); S.collection.objects.link(o); o.parent = parent; return o
def mesh(name, v, f, mats, mi=None):
    me = D.meshes.new(name); me.from_pydata(v, [], f); [me.materials.append(m) for m in mats]
    if mi: me.polygons.foreach_set("material_index", mi)
    me.update(); return obj(name, me)
def turn(r, left=True):  # a ring that goes to the left (its walls then look outside)
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1])); return r if (a > 0) == left else r[::-1]
def top(rings, z):
    """rings (the first one outside, the others holes) → points, triangles that look up"""
    v = [(x * K, y * K, z) for r in rings for x, y in r]; out = []
    for t in tessellate_polygon([[Vector((x * K, y * K, 0)) for x, y in r] for r in rings]):
        (x1, y1, _), (x2, y2, _), (x3, y3, _) = (v[i] for i in t); a = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
        if abs(a) > 1e-12: out.append(tuple(t) if a > 0 else tuple(t)[::-1])
    return v, out
def sheet(name, shapes, z, m):
    v, f = [], []
    for rings in shapes: a, b = top(rings, z); f += [tuple(i + len(v) for i in t) for t in b]; v += a
    if f: mesh(name, v, f, [m])
# ---------- the base, the ground, green, water, ways
e = 10.35; deep = 1.05; bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -deep / 2 - .004)); box = bpy.context.object; box.scale = (2 * e, 2 * e, deep); bpy.ops.object.transform_apply(location=False, scale=True); box.data.materials.append(BASE)
q = box.modifiers.new("b", "BEVEL"); q.width = .11; q.segments = 5; q = box.modifiers.new("w", "WEIGHTED_NORMAL")
H_ = CITY["half"]; sheet("ground", [[[[-H_, -H_], [H_, -H_], [H_, H_], [-H_, H_]]]], .002, GROUND)
for k, m, z in (("park", PARK, .006), ("wood", WOOD, .008), ("pitch", PITCH, .010)): sheet(k, [r for a, r in CITY["g"] if a == k], z, m)
sheet("water", CITY["w"], .013, WATER)
def ribbons(kind, z, m):
    v, f = [], []
    for w, a, line in CITY["r"]:
        if a != kind: continue
        p = [(x * K, y * K) for x, y in line]; p = [q for i, q in enumerate(p) if not i or math.dist(q, p[i - 1]) > 1e-6]; w = max(w * 10 * K / 2, .012)
        if len(p) < 2: continue
        d = [((b[0] - a_[0]) / math.dist(a_, b), (b[1] - a_[1]) / math.dist(a_, b)) for a_, b in zip(p, p[1:])]; k = len(v)
        for i, (x, y) in enumerate(p):
            a_, b = d[max(0, i - 1)], d[min(i, len(d) - 1)]; nx, ny = -(a_[1] + b[1]), a_[0] + b[0]; l_ = math.hypot(nx, ny)
            if l_ < .2: nx, ny, l_ = -b[1], b[0], 1
            s = w * min(1.6, 2 / l_); x1, y1 = nx / l_ * s, ny / l_ * s; v += [(x + x1, y + y1, z), (x - x1, y - y1, z)]
            if i: j = k + 2 * i; f.append((j - 2, j - 1, j + 1, j))
    if f: mesh(kind, v, f, [m])
ribbons("water", .013, WATER); ribbons("path", .017, PATH); ribbons("road", .021, ROAD); ribbons("rail", .025, RAIL)
# ---------- the houses: 28 groups that grow one after the other, from the middle to the edge
GROUPS = [([], [], []) for _ in range(28)]
for high, _, rings in CITY["b"]:
    rings = [turn(r, i == 0) for i, r in enumerate(rings)]; x = sum(p[0] for p in rings[0]) / len(rings[0]); y = sum(p[1] for p in rings[0]) / len(rings[0]); g = min(27, int(math.hypot(x, y) / H_ / 1.42 * 22 + random.random() * 6)); v, f, mi = GROUPS[g]
    z = high * 10 * K * TALL; a, t = top(rings, z); k = len(v); v += a; f += [tuple(i + k for i in q) for q in t]; mi += [1] * len(t); k = len(v)
    for r in rings:  # (a hole goes to the right, so its walls look into the courtyard)
        n_ = len(r); k = len(v); v += [(px * K, py * K, 0) for px, py in r] + [(px * K, py * K, z) for px, py in r]; f += [(k + i, k + (i + 1) % n_, k + n_ + (i + 1) % n_, k + n_ + i) for i in range(n_)]; mi += [0] * n_
for g, (v, f, mi) in enumerate(GROUPS):
    if not f: continue
    o = mesh("houses", v, f, [HOUSE, ROOF], mi); a = (8 + g * 1.9) * F
    for i in range(13): u = i / 12; o.scale.z = max(.001, 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2); o.keyframe_insert("scale", index=2, frame=a + u * 20 * F)
# ---------- trees
def tree(i, lobes):
    import bmesh
    bm = bmesh.new()
    for x, y, z, r in lobes: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=__import__("mathutils").Matrix.Translation((x, y, z)))
    for p in bm.verts: p.co += p.normal * random.uniform(-.035, .045)
    k = len(bm.faces); bmesh.ops.create_cone(bm, segments=6, radius1=.05, radius2=.035, depth=.5, matrix=__import__("mathutils").Matrix.Translation((0, 0, .25))); bm.faces.ensure_lookup_table(); bark = [f.index for f in bm.faces][k:]
    me = D.meshes.new("tree"); bm.to_mesh(me); me.materials.append(LEAF[i]); me.materials.append(BARK)
    for j in bark: me.polygons[j].material_index = 1
    return me
TREES = [tree(0, ((0, 0, .66, .34),)), tree(1, ((-.08, 0, .62, .29), (.14, .08, .70, .24))), tree(2, ((0, .05, .60, .30), (.05, -.14, .74, .22), (-.15, 0, .74, .2)))]; GREEN = D.objects.new("green", None); S.collection.objects.link(GREEN)
for x, y, z in CITY["t"]: o = obj("tree", random.choice(TREES), GREEN); o.location = (x * K, y * K, 0); k = z * 10 * K * TALL; o.scale = (k, k, k); o.rotation_euler[2] = random.random() * 6
for u in range(9): GREEN.scale.z = max(.001, 1 - (1 - u / 8) ** 3); GREEN.keyframe_insert("scale", index=2, frame=(6 + u * 4) * F)
# ---------- the name on all four sides of the base
def font(t):
    eth = any("\u1200" <= c <= "\u139f" for c in t)
    if os.environ.get("FONT_ETH") and eth: return D.fonts.load(os.environ["FONT_ETH"])
    try: f = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans Ethiopic:bold" if eth else "Noto Sans:bold"], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: f = ""
    return D.fonts.load(f) if f.lower().endswith((".ttf", ".otf")) and (not eth or "thiopic" in f or "byssinica" in f) else None
land = (NAMES.get(LANG) or NAMES["en"]).get(SHOT.get("cc") or "", ""); body = str(SHOT.get("name") or "")[:30] + (" · " + land if land else ""); cu = D.curves.new("name", "FONT"); cu.body = body; cu.size = .8; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .012; cu.materials.append(INK); fo = font(body)
if fo: cu.font = fo
for i in range(4):
    a = i * math.pi / 2; o = obj("name", cu); o.rotation_euler = (math.pi / 2, 0, a); o.location = (math.sin(a) * (e + .012), -math.cos(a) * (e + .012), -deep / 2)
bpy.context.view_layer.update(); wide = o.dimensions.x
if wide > 17: cu.size *= 17 / wide
# ---------- a soft white studio
v = [(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)]; fl = mesh("floor", v, [(0, 1, 2, 3)], [mat("floor", {"evening": (.84, .77, .70)}.get(SHOT.get("light"), (.84, .835, .82)), .9, .05)]); fl.location.z = -deep - .006
long_, warm = {"noon": (.6, (1, .985, .96)), "evening": (1.6, (1, .86, .70))}.get(SHOT.get("light"), (1.3, (1, .94, .85))); up = math.atan(1 / long_)
su = D.lights.new("sun", "SUN"); su.energy = 1.84 / math.sin(up); su.angle = R(2.2); su.color = warm; so = obj("sun", su); so.rotation_euler = Vector((.35, .9, -math.tan(up) * .966)).to_track_quat("-Z", "Y").to_euler()
w = D.worlds.new("w"); S.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n["Background"]; bg.inputs[0].default_value = (.86, .93, 1, 1); bg.inputs[1].default_value = .45
b2 = n.new("ShaderNodeBackground"); b2.inputs[0].default_value = {"evening": (.90, .78, .68, 1)}.get(SHOT.get("light"), (.88, .875, .865, 1)); lp = n.new("ShaderNodeLightPath"); mx = n.new("ShaderNodeMixShader"); l.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); l.new(bg.outputs[0], mx.inputs[1]); l.new(b2.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["World Output"].inputs[0])
# ---------- the camera: (angle around, height angle, distance, what it looks at)
WAY = {"down": ((-74, 38, 47, (0, 0, -1.8)), (-32, 17, 9.5, (0, 0, 0))), "top": ((-90, 88.5, 48, (0, 0, 0)), (-48, 34, 46, (0, 0, -2)))}.get(SHOT.get("cam"), ((-76, 34, 47, (0, 0, -2)), (-20, 32, 44, (0, 0, -2.2))))
cd = D.cameras.new("c"); co = obj("c", cd); S.camera = co; cd.lens = 40; cd.clip_end = 1200; cd.clip_start = .05
for f in range(0, N + 2):
    u = min(1, max(0, f / N)); s = u if SHOT.get("cam") not in ("down", "top") else u * u * (3 - 2 * u); (a, h, d, t), (a2, h2, d2, t2) = WAY; a, h, d = R(a + (a2 - a) * s), R(h + (h2 - h) * s), math.exp(math.log(d) + (math.log(d2) - math.log(d)) * s); t = Vector(t).lerp(Vector(t2), s)
    p = t + Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h))) * d; co.location = p; co.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler(); co.keyframe_insert("location", frame=f); co.keyframe_insert("rotation_euler", frame=f)
print("MODEL", body, "· houses", len(CITY["b"]), "· trees", len(CITY["t"]), "· ways", len(CITY["r"]), flush=True)
# ---------- draw: the same way as the other 3D scenes
src = open(os.path.join(HERE, "scene3d_scene.py"), encoding="utf-8").read(); src = src[src.index("# ---------- draw"):]
for a, b in (("motion_blur_shutter=.5", "motion_blur_shutter=.25"), ('view_transform="AgX"', 'view_transform="Standard"'), ('S.view_settings.look="AgX - Medium High Contrast"', 'S.view_settings.look="None"')):
    if a not in src: raise RuntimeError("scene3d_scene.py changed: " + a)
    src = src.replace(a, b)
exec(compile(src, "scene3d_scene.py", "exec"))
