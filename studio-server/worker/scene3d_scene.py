"""🛠️ One 3D scene of the HehuLab library, made only by code: a column of pickups and motorcycles comes to a border gate (or only the gate and the road).
python scene3d_scene.py x <pictures>   ·   SHOT = {"id": convoy | border, "size": few | many | army | war (300 pickups + 500 two-man bikes, Dec 29), "flag": sd … | none, "light": morning | noon | evening, "force": wrap | army, "cam": gate | drone | side | gunner | shoulder | clouds}
cam = where the camera is (Dec 28, Fik: "bird eye view, close lens changes, like AiTelly"); gate = the first one, unchanged."""
import bpy, bmesh, math, random, sys, json, os, base64
SHOT = {"id": "convoy", "size": "army", "flag": "sd", "light": "morning", "force": "wrap", **json.loads(os.environ.get("SHOT") or "{}")}
BAT = SHOT["id"] in ("battle", "bridge"); NIGHT = SHOT["light"] == "night"  # 🔥🌙 Dec 30: scene3d_battle.py
CAM = SHOT.get("cam") or "gate"; CAM = "battle" if BAT else CAM if SHOT["id"] != "border" and CAM in ("drone", "side", "gunner", "shoulder", "clouds") else "gate"
SIZE = "none" if SHOT["id"] == "border" or BAT else SHOT["size"]; ARMY = SHOT["force"] == "army"; WAR = SIZE == "war"; BACKLAND = CAM in ("shoulder", "clouds", "battle"); AWAY = BAT and SHOT.get("act") == "retreat"; HERE_ = os.path.dirname(os.path.abspath(__file__))
from mathutils import Vector, Matrix, noise
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; D=bpy.data
R=math.radians
# ---------- materials
def mat(name): 
    m=D.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes.get("Principled BSDF")
def ramp(n,stops):
    r=n.new("ShaderNodeValToRGB"); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for q,(p,c) in zip(e,stops): q.position=p; q.color=(*c,1)
    return r
def plain(name,c,rough=.5,metal=0,**k):
    m,n,l,b=mat(name); b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    for a,v in k.items(): b.inputs[a.replace("_"," ")].default_value=v
    return m
def dusty(name,c,dust=(.42,.27,.16),rough=.35,metal=0,amount=.5,scale=5):
    """paint + dust that is thicker low down and on top faces + small scratches"""
    m,n,l,b=mat(name)
    tc=n.new("ShaderNodeTexCoord"); no=n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value=scale; no.inputs["Detail"].default_value=9; no.inputs["Roughness"].default_value=.68
    l.new(tc.outputs["Object"],no.inputs["Vector"])
    geo=n.new("ShaderNodeNewGeometry"); sp=n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Position"],sp.inputs[0])
    mr=n.new("ShaderNodeMapRange"); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=1.5; mr.inputs[3].default_value=.42; mr.inputs[4].default_value=-.12; l.new(sp.outputs[2],mr.inputs[0])
    ns=n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"],ns.inputs[0])
    up=n.new("ShaderNodeMath"); up.operation="MULTIPLY"; up.inputs[1].default_value=.16; up.use_clamp=True; l.new(ns.outputs[2],up.inputs[0])
    a=n.new("ShaderNodeMath"); a.operation="ADD"; l.new(no.outputs[0],a.inputs[0]); l.new(mr.outputs[0],a.inputs[1])
    a2=n.new("ShaderNodeMath"); a2.operation="ADD"; l.new(a.outputs[0],a2.inputs[0]); l.new(up.outputs[0],a2.inputs[1])
    r=ramp(n,[(.95-amount*.9,(0,0,0)),(1.12-amount*.75,(1,1,1))]); l.new(a2.outputs[0],r.inputs[0])
    mx=n.new("ShaderNodeMix"); mx.data_type="RGBA"; mx.inputs[6].default_value=(*c,1); mx.inputs[7].default_value=(*dust,1); l.new(r.outputs[0],mx.inputs[0]); l.new(mx.outputs[2],b.inputs["Base Color"])
    rr=n.new("ShaderNodeMapRange"); rr.inputs[3].default_value=rough; rr.inputs[4].default_value=.92; l.new(r.outputs[0],rr.inputs[0]); l.new(rr.outputs[0],b.inputs["Roughness"])
    b.inputs["Metallic"].default_value=metal
    bu=n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value=.12; bu.inputs["Distance"].default_value=.01; l.new(no.outputs[0],bu.inputs["Height"]); l.new(bu.outputs[0],b.inputs["Normal"])
    return m
def camo(name,cols):
    m,n,l,b=mat(name); tc=n.new("ShaderNodeTexCoord"); no=n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value=13; no.inputs["Detail"].default_value=2.5; no.inputs["Distortion"].default_value=.7
    l.new(tc.outputs["Object"],no.inputs["Vector"])
    r=ramp(n,[(0,cols[0]),(.44,cols[1]),(.52,cols[2]),(.6,cols[3])]); r.color_ramp.interpolation="CONSTANT"; l.new(no.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs["Base Color"])
    b.inputs["Roughness"].default_value=.95
    f=n.new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value=17; f.inputs["Detail"].default_value=5; l.new(tc.outputs["Object"],f.inputs["Vector"])
    bu=n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value=.75; bu.inputs["Distance"].default_value=.035; l.new(f.outputs[0],bu.inputs["Height"]); l.new(bu.outputs[0],b.inputs["Normal"])
    return m
TAN=dusty("tan",(.10,.125,.055) if ARMY else (.36,.25,.14)); WHITE=dusty("white",(.13,.14,.075) if ARMY else (.5,.47,.41)); GREENP=dusty("sand2",(.08,.10,.05) if ARMY else (.29,.22,.13))
BLK=dusty("black",(.018,.018,.018),rough=.45,amount=.42); RUB=dusty("rubber",(.018,.017,.016),rough=.85,amount=.62,scale=9)
STEEL=dusty("steel",(.16,.15,.14),rough=.38,metal=.85,amount=.3); GUNM=plain("gun",(.03,.031,.033),.34,.85)
GLASS=plain("glass",(.012,.016,.018),.06,0); GLASSD=dusty("glassd",(.012,.016,.018),rough=.07,amount=.34,scale=3)
LAMP=plain("lamp",(.85,.85,.8),.08,.3,Emission_Color=(1,.86,.6,1),Emission_Strength=42 if NIGHT else 5); ORANGE=plain("ind",(.8,.2,.02),.2)
WOOD=plain("wood",(.16,.075,.03),.6); SKIN=plain("skin",(.052,.025,.014),.5); BOOT=plain("boot",(.10,.065,.035),.9)
CAMO=[camo("camo1",[(.40,.29,.18),(.30,.20,.115),(.46,.36,.24),(.19,.125,.075)]),camo("camo2",[(.36,.27,.18),(.25,.18,.11),(.42,.33,.22),(.16,.11,.07)])]
if ARMY: CAMO=[camo("camo1",[(.13,.15,.075),(.075,.095,.045),(.20,.19,.10),(.045,.045,.03)]),camo("camo2",[(.115,.135,.07),(.065,.085,.04),(.18,.17,.09),(.04,.04,.028)])]
HELM=plain("helmet",(.075,.09,.045),.75)
SCARF=[camo("scarf%d"%i,[c,tuple(x*.93 for x in c),c,tuple(x*.88 for x in c)]) for i,c in enumerate([(.47,.36,.22),(.40,.28,.16),(.52,.44,.32),(.33,.25,.15)])]
REDM=dusty("redm",(.42,.035,.03),amount=.38)
# ---------- geometry helpers (all write to the current collection)
CUR=[None]
def coll(name): c=D.collections.new(name); CUR[0]=c; return c
def add(name,me,m,smooth=True,bevel=0,seg=3,sub=0):
    o=D.objects.new(name,me); CUR[0].objects.link(o); me.materials.append(m)
    if smooth: me.polygons.foreach_set("use_smooth",[True]*len(me.polygons))
    if bevel: b=o.modifiers.new("b","BEVEL"); b.width=bevel; b.segments=seg; b.limit_method="ANGLE"; b.angle_limit=R(32); b.harden_normals=True
    if sub: s=o.modifiers.new("s","SUBSURF"); s.levels=s.render_levels=sub
    return o
def pyd(v,f): me=D.meshes.new("m"); me.from_pydata(v,[],f); me.update(); return me
def box(x0,x1,y0,y1,z0,z1,m,bevel=.012,top=None,rot=None):
    """top=(dx,dyfront,dyback): the upper edge moved inwards"""
    t=top or (0,0,0)
    v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0+t[0],y0+t[2],z1),(x1-t[0],y0+t[2],z1),(x1-t[0],y1-t[1],z1),(x0+t[0],y1-t[1],z1)]
    o=add("box",pyd(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]),m,bevel=bevel); 
    if rot: o.matrix_world=rot
    return o
def tube(p,q,r,m,r2=None,n=20,caps=True):
    p,q=Vector(p),Vector(q); bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=caps,segments=n,radius1=r,radius2=r if r2 is None else r2,depth=(q-p).length)
    me=D.meshes.new("t"); bm.to_mesh(me); bm.free(); o=add("tube",me,m); 
    o.matrix_world=Matrix.Translation((p+q)/2)@(q-p).to_track_quat("Z","Y").to_matrix().to_4x4()
    e=o.modifiers.new("e","EDGE_SPLIT"); e.split_angle=R(40); return o
def path(pts,r,m):
    c=D.curves.new("c","CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=4; s=c.splines.new("BEZIER"); s.bezier_points.add(len(pts)-1)
    for b,p in zip(s.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type="AUTO"
    o=D.objects.new("path",c); CUR[0].objects.link(o); c.materials.append(m); return o
def ball(c,s,m,rot=(0,0,0),bump=0):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=18,radius=1)
    if bump:
        for v in bm.verts: v.co*=1+bump*noise.noise(v.co*2.3+Vector(c)*9)
    me=D.meshes.new("s"); bm.to_mesh(me); bm.free(); o=add("ball",me,m); o.location=c; o.scale=s; o.rotation_euler=rot; return o
def torus(c,Rb,r,m,axis="X",sy=1,rot=None):
    v=[];f=[];N=56;M=14
    for i in range(N):
        a=2*math.pi*i/N
        for j in range(M):
            b=2*math.pi*j/M; k=Rb+r*math.cos(b); x=r*sy*math.copysign(abs(math.sin(b))**.75,math.sin(b)); v.append((x,k*math.cos(a),k*math.sin(a)))
            f.append((i*M+j,((i+1)%N)*M+j,((i+1)%N)*M+(j+1)%M,i*M+(j+1)%M))
    o=add("torus",pyd(v,f),m); o.location=c
    if rot: o.rotation_euler=rot
    return o
SPIN=[]
def wheel(c,rad,w,car=True,m=RUB):
    old=set(CUR[0].objects); wheel_parts(c,rad,w,car,m)
    e=D.objects.new("spin",None); CUR[0].objects.link(e); e.location=c; bpy.context.view_layer.update()
    for o in set(CUR[0].objects)-old-{e}: mw=o.matrix_basis.copy(); o.parent=e; o.matrix_parent_inverse=Matrix.Translation(c).inverted(); o.matrix_basis=mw
    e.rotation_euler=(random.uniform(0,6),0,0); SPIN.append((e,rad,e.rotation_euler[0]))
def wheel_parts(c,rad,w,car=True,m=RUB):
    x,y,z=c; r=w/2 if not car else rad*.24
    torus(c,rad-r,r,m,sy=(w/2)/r)
    N=34 if car else 44; v=[];f=[]
    for i in range(N):
        a=2*math.pi*i/N
        for s in (-1,1):
            aa=a+(math.pi/N if s>0 else 0); base=len(v)
            for dx in ((.01,w*.47) if car else (.004,w*.4)):
                for da in (-.055 if car else -.04,.055 if car else .04):
                    for rr in (rad-.02,rad+(.014 if car else .012)): v.append((x+s*dx,y+(rr-(dx*.12 if car else dx*.4))*math.cos(aa+da),z+(rr-(dx*.12 if car else dx*.4))*math.sin(aa+da)))
            b=base; f+=[(b+1,b+3,b+7,b+5),(b,b+1,b+5,b+4),(b+2,b+6,b+7,b+3),(b,b+2,b+3,b+1),(b+4,b+5,b+7,b+6)]
    add("tread",pyd(v,f),m,smooth=False)
    if car:
        for s in (-1,1):
            tube((x+s*w*.1,y,z),(x+s*w*.33,y,z),rad*.62,STEEL,n=40); torus((x+s*w*.34,y,z),rad*.6,.014,STEEL); tube((x+s*w*.3,y,z),(x+s*w*.46,y,z),rad*.2,STEEL,r2=rad*.15,n=24)
            for i in range(6): a=i*math.pi/3; tube((x+s*w*.33,y+rad*.3*math.cos(a),z+rad*.3*math.sin(a)),(x+s*w*.38,y+rad*.3*math.cos(a),z+rad*.3*math.sin(a)),.014,GUNM,n=8)
            for i in range(8): a=(i+.5)*math.pi/4; tube((x+s*w*.325,y+rad*.46*math.cos(a),z+rad*.46*math.sin(a)),(x+s*w*.338,y+rad*.46*math.cos(a),z+rad*.46*math.sin(a)),.03,BLK,n=14)
    else:
        torus(c,rad-w*.75,.012,STEEL,sy=1.6); tube((x-.06,y,z),(x+.06,y,z),.045,STEEL)
        for i in range(28):
            a=2*math.pi*i/28; s=1 if i%2 else -1; tube((x+s*.045,y+.04*math.cos(a+.5*s),z+.04*math.sin(a+.5*s)),(x,y+(rad-w*.8)*math.cos(a),z+(rad-w*.8)*math.sin(a)),.0022,STEEL,n=5)
def cut(o,c,r,w=3):
    k=tube((c[0]-w,c[1],c[2]),(c[0]+w,c[1],c[2]),r,BLK,n=48); k.hide_render=True; k.hide_viewport=True; k.modifiers.clear()
    b=o.modifiers.new("cut","BOOLEAN"); b.operation="DIFFERENCE"; b.object=k; b.solver="EXACT"
    o.modifiers.move(len(o.modifiers)-1,0)
def body(pts,edges,m):
    """clothes and limbs: joints with a thickness, grown into one smooth body"""
    me=D.meshes.new("b"); me.from_pydata([p[0] for p in pts],edges,[]); o=D.objects.new("body",me); CUR[0].objects.link(o); 
    sk=o.modifiers.new("k","SKIN"); sk.use_smooth_shade=True; sk.branch_smoothing=.6
    for i,p in enumerate(pts): r=p[1]; me.skin_vertices[0].data[i].radius=r if isinstance(r,tuple) else (r,r)
    me.skin_vertices[0].data[0].use_root=True
    s=o.modifiers.new("s","SUBSURF"); s.levels=s.render_levels=2; me.materials.append(m); return o
def person(o,pose,i=0,yaw=0):
    """o = hips; pose = dict of joints relative to the hips (front = +y)"""
    M=Matrix.Translation(o)@Matrix.Rotation(yaw,4,"Z"); w=lambda p:tuple(M@Vector(p)); q=pose; c=CAMO[i%2]; sc=SCARF[i%4]
    ch=q.get("chest",(0,.05,.42)); nk=(ch[0],ch[1]+.03,ch[2]+.17); hd=(ch[0],ch[1]+.07,ch[2]+.34)
    P=[((0,0,0),(.17,.13)),(((ch[0])*.5,ch[1]*.4,ch[2]*.5),(.155,.115)),(ch,(.19,.125)),(nk,(.075,.075))]; E=[(0,1),(1,2),(2,3)]
    for s,k in ((-1,"L"),(1,"R")):
        b=len(P); el,ha=q["el"+k],q["ha"+k]; P+=[((ch[0]+s*.2,ch[1],ch[2]+.06),.078),(el,.058),(ha,.042)]; E+=[(2,b),(b,b+1),(b+1,b+2)]
        b=len(P); kn,fo=q["kn"+k],q["fo"+k]; P+=[((s*.1,.02,-.04),.105),(kn,.075),(fo,.062)]; E+=[(0,b),(b,b+1),(b+1,b+2)]
    body([(w(p),r) for p,r in P],E,c)
    for k in "LR":
        ball(w(q["ha"+k]),(.042,.05,.042),SKIN); f=Vector(q["fo"+k]); ball(w(f+Vector((0,.06,-.03))),(.052,.13,.055),BOOT,(0,0,yaw))
    # head and the long cotton cloth wound around it
    h=Vector(hd); ball(w(h),(.088,.103,.118),SKIN,(0,0,yaw))
    if ARMY:
        ball(w(h+Vector((0,-.012,.05))),(.128,.145,.1),HELM,(R(-6),0,yaw)); torus(w(h+Vector((0,-.012,.03))),.13,.012,HELM).rotation_euler=(R(-6),R(90),yaw)
        for sx in (-.075,.075): path([w(h+Vector((sx,.0,.02))),w(h+Vector((sx*.8,.05,-.07))),w(h+Vector((0,.075,-.105)))],.006,BOOT)
    else:
        ball(w(h+Vector((0,-.022,.082))),(.118,.128,.078),sc,(R(-12),0,yaw),.12)
        ball(w(h+Vector((0,.008,-.098))),(.1,.115,.058),sc,(R(8),0,yaw),.14)
        for j,(z,rr,t) in enumerate([(.048,.102,.021),(.085,.103,.028)]):
            t=torus(w(h+Vector((0,-.008,z))),rr,t,sc); t.rotation_euler=(R(random.uniform(-9,9)),R(90+random.choice((-1,1))*random.uniform(8,16)),yaw)
        ball(w(h+Vector((0,.0,-.175))),(.15,.15,.075),sc,(R(-10),R(random.uniform(-8,8)),yaw),.3)
        ball(w(h+Vector((.035,-.13,-.16))),(.07,.05,.16),sc,(R(14),0,yaw),.2)
    # chest rig
    for x in (-.11,0,.11): a=Vector(ch)+Vector((x,.125,-.1)); b=box(-.045,.045,-.028,.028,-.075,.075,BOOT,.012); b.matrix_world=M@Matrix.Translation(a)
    for x in (-.1,.1): path([w(Vector(ch)+Vector((x,.13,-.03))),w(Vector(ch)+Vector((x*1.1,.09,.15))),w(Vector(ch)+Vector((x,-.12,.05)))],.014,BOOT)
def rifle(a,b,k=1):
    a,b=Vector(a),Vector(b); d=(b-a).normalized(); L=.87; M=Matrix.Translation(a)@d.to_track_quat("Y","Z").to_matrix().to_4x4()
    for c in [(-.018,.018,.18,.46,-.03,.035,GUNM),(-.017,.017,-.02,.2,-.05,.02,WOOD),(-.02,.02,.46,.62,-.02,.025,WOOD),(-.012,.012,.31,.36,-.17,-.02,GUNM),(-.012,.012,.2,.24,-.12,-.02,WOOD)]:
        o=box(*c[:6],c[6],.006); o.matrix_world=M
    tube(M@Vector((0,.6,.008)),M@Vector((0,.88,.008)),.008,GUNM,n=8); tube(M@Vector((0,.82,.0)),M@Vector((0,.82,.045)),.005,GUNM,n=6)
STAND=dict(chest=(0,.06,.45),elL=(-.27,.22,.25),haL=(-.1,.46,.32),elR=(.27,.22,.25),haR=(.1,.46,.32),knL=(-.14,.06,-.42),foL=(-.17,-.02,-.84),knR=(.14,.1,-.42),foR=(.17,.04,-.84))
SIT=dict(chest=(0,.06,.42),elL=(-.28,.14,.18),haL=(-.1,.34,.17),elR=(.28,.14,.2),haR=(.08,.3,.3),knL=(-.15,.4,.06),foL=(-.15,.46,-.36),knR=(.15,.4,.06),foR=(.15,.46,-.36))
RIDE=dict(chest=(0,.17,.41),elL=(-.35,.3,.24),haL=(-.34,.58,.21),elR=(.35,.3,.24),haR=(.34,.58,.21),knL=(-.24,.36,-.06),foL=(-.19,.14,-.43),knR=(.24,.36,-.06),foR=(.19,.14,-.43))
BACK=dict(chest=(0,.03,.43),elL=(-.28,.12,.18),haL=(-.16,.32,.12),elR=(.29,.06,.24),haR=(.2,.22,.42),knL=(-.27,.3,-.06),foL=(-.24,.1,-.42),knR=(.27,.3,-.06),foR=(.24,.1,-.42))
# ---------- pickup truck with a mounted gun (front = +y)
def truck(name,P,seed,big=True,roof=True,crew=True):
    c=coll(name); random.seed(seed)
    box(-.5,.5,-2.45,2.2,.52,.7,BLK,.02)
    for y in (-1.55,1.55): tube((-.7,y,.42),(.7,y,.42),.06,BLK); ball((.12,y,.42),(.15,.14,.14),BLK)
    for x in (-.77,.77):
        for y in (-1.55,1.55): wheel((x,y,.42),.42,.27)
    # nose
    box(-.62,.62,.72,2.2,.72,1.2,P,.05,top=(.07,.05,0)); box(-.42,.42,.8,2.12,1.18,1.235,P,.03,top=(.08,.1,.02))
    for s in (-1,1):
        f=box(min(s*.56,s*.9),max(s*.56,s*.9),.74,2.3,.6,1.13,P,.055,top=(.03,.07,0)); cut(f,(s*.8,1.55,.42),.53)
        a=torus((s*.86,1.55,.42),.545,.03,BLK,sy=1.8)
        for v in a.data.vertices:
            if v.co.z<.12: v.co.z=.12
        tube((s*.71,2.27,.96),(s*.71,2.325,.96),.125,STEEL,n=36); ball((s*.71,2.315,.96),(.105,.035,.105),LAMP); torus((s*.71,2.325,.96),.112,.013,BLK,rot=(0,0,R(90)))
        box(min(s*.6,s*.82),max(s*.6,s*.82),2.28,2.32,.74,.8,ORANGE,.01)
        path([(s*.8,.86,1.24),(s*.98,.92,1.3),(s*1.02,.9,1.42)],.012,BLK); box(min(s*.95,s*1.11),max(s*.95,s*1.11),.87,.9,1.33,1.58,BLK,.02)
        box(min(s*.8,s*.93),max(s*.8,s*.93),-.4,.72,.5,.55,BLK,.015)
        g=box(-.17,.17,-.012,.012,-.2,.2,RUB,.004); g.location=(s*.77,-2.12,.42)
    box(-.56,.56,2.2,2.3,.8,1.1,BLK,.02)
    for i in range(5): box(-.53,.53,2.29,2.315,.83+i*.055,.85+i*.055,STEEL,.006)
    box(-.55,.55,2.28,2.325,1.09,1.13,P,.012)
    box(-.92,.92,2.36,2.5,.55,.74,STEEL,.03)
    for x in (-.42,.42): tube((x,2.46,.7),(x,2.5,1.22),.032,BLK)
    for z in (1.21,.98): tube((-.78 if z<1 else -.42,2.5,z),(.78 if z<1 else .42,2.5,z),.03,BLK)
    for s in (-1,1): path([(s*.78,2.5,.98),(s*.9,2.44,.86),(s*.88,2.42,.7)],.03,BLK)
    # cab
    for s in (-1,1):
        box(min(s*.6,s*.87),max(s*.6,s*.87),-.46,.76,.55,1.22,P,.035); box(min(s*.872,s*.88),max(s*.872,s*.88),-.36,.66,.62,1.17,P,.02); box(min(s*.88,s*.9),max(s*.88,s*.9),-.28,-.14,1.08,1.11,BLK,.006)
    box(-.8,.8,-.46,.74,.6,1.2,P,.03); 
    if roof:
        box(-.85,.85,-.44,.76,1.2,1.86,P,.06,top=(.1,.36,.05)); g=box(-.71,.71,-.36,.7,1.27,1.79,BLK,.01,top=(.07,.33,.0))
        # windows: flat panes just outside the shell
        def pane(v,m=GLASSD): o=add("pane",pyd(v,[(0,1,2,3)]),m); k=o.modifiers.new("t","SOLIDIFY"); k.thickness=.012; k.offset=0
        pane([(-.72,.745,1.25),(.72,.745,1.25),(.66,.44,1.8),(-.66,.44,1.8)])
        for s in (-1,1): pane([(s*.848,-.34,1.26),(s*.848,.62,1.26),(s*.765,.36,1.79),(s*.765,-.32,1.79)]); tube((s*.848,.36,1.24),(s*.768,.33,1.8),.014,BLK)
        for x in (-.3,.25): path([(x,.79,1.25),(x+.2,.71,1.4),(x+.33,.68,1.43)],.007,BLK)
        for x in (-.62,.62): tube((x,-.3,1.86),(x,-.3,1.97),.012,BLK); tube((x,.28,1.86),(x,.28,1.97),.012,BLK); tube((x,-.36,1.97),(x,.34,1.97),.015,BLK)
        for y in (-.36,-.1,.12,.34): tube((-.66,y,1.97),(.66,y,1.97),.013,BLK)
        for k in range(3): ball((-.42+k*.4,random.uniform(-.05,.12),2.03),(random.uniform(.17,.22),.14,.075),random.choice(SCARF+CAMO),(0,0,random.uniform(-.5,.5)),.35)
        for y in (-.1,.1): path([(-.66,y,1.98),(-.3,y+.02,2.12),(.3,y,2.12),(.66,y,1.98)],.008,WOOD)
    else:
        box(-.76,.76,.55,.76,1.18,1.3,BLK,.03); torus((-.36,.42,1.36),.17,.014,BLK,rot=(R(25),0,R(90)))
        for x in (-.36,.36): box(x-.24,x+.24,-.42,-.3,1.1,1.62,BOOT,.05)
        if crew: p=dict(SIT,haL=(-.12,.42,.36),haR=(.12,.42,.36),elL=(-.26,.2,.2),elR=(.26,.2,.2)); person((-.36,-.12,1.0),p,seed); person((.36,-.12,1.0),SIT,seed+1); rifle((.5,.2,1.05),(.52,.55,1.75))
        for x in (-.78,.78): tube((x,.72,1.2),(x,.5,1.55),.02,P)
    tube((.9,.8,1.1),(.86,.42,1.95),.03,BLK); ball((.86,.44,1.98),(.05,.07,.05),BLK); tube((-.8,.9,1.2),(-.85,.6,3.1),.005,BLK,n=6)
    # bed
    box(-.86,.86,-2.5,-.52,.74,.8,P,.015)
    for s in (-1,1):
        w=box(min(s*.83,s*.89),max(s*.83,s*.89),-2.5,-.52,.6,1.26,P,.018); cut(w,(s*.8,-1.55,.42),.53); a=torus((s*.88,-1.55,.42),.545,.03,BLK,sy=1.8)
        for v in a.data.vertices:
            if v.co.z<.12: v.co.z=.12
        tube((s*.86,-2.5,1.28),(s*.86,-.52,1.28),.028,P)
        for y in (-2.3,-1.9,-1.2,-.75): box(min(s*.885,s*.905),max(s*.885,s*.905),y-.02,y+.02,.86 if abs(y+1.55)>.6 else 1.0,1.24,P,.008)
    box(-.86,.86,-2.52,-2.46,.72,1.26,P,.018); box(-.86,.86,-.56,-.5,.72,1.28,P,.018)
    for x in (-.8,.8): tube((x,-.55,1.25),(x,-.55,1.8),.024,BLK)
    tube((-.8,-.55,1.8),(.8,-.55,1.8),.024,BLK)
    for s in (-1,1):
        for k in range(2): b=box(-.07,.07,-.17,.17,-.21,.21,dusty("can",(.10,.11,.05)),.035); b.location=(s*.98,-.75-k*.4,1.06); 
    # the gun on its post
    tube((0,-1.4,.8),(0,-1.4,2.2),.05,BLK); 
    for a in (0,1,2,3): x,y=.32*math.cos(a*math.pi/2+.78),.32*math.sin(a*math.pi/2+.78); tube((x,-1.4+y,.8),(0,-1.4,1.25),.024,BLK)
    M=Matrix.Translation((0,-1.4,2.26))@Matrix.Rotation(R(seed%3*9-9),4,"Z")@Matrix.Rotation(R(5),4,"X"); w=lambda *p:M@Vector(p)
    o=box(-.055,.055,-.35,.4,-.06,.08,GUNM,.015); o.matrix_world=M; o=box(-.06,.06,-.2,.1,-.12,-.05,GUNM,.012); o.matrix_world=M
    tube(w(0,.4,.02),w(0,1.45,.02),.02,GUNM); tube(w(0,.4,.02),w(0,.85,.02),.034,GUNM)
    for k in range(12): tube(w(0,.44+k*.034,.02),w(0,.452+k*.034,.02),.046,GUNM,n=16)
    tube(w(0,1.42,.02),w(0,1.56,.02),.038,GUNM,r2=.03); tube(w(0,1.36,.03),w(0,1.36,.1),.006,GUNM); tube(w(0,.4,-.05),w(0,.95,-.03),.012,GUNM)
    o=box(-.24,-.07,-.12,.14,-.18,.04,dusty("ammo",(.10,.11,.05)),.012); o.matrix_world=M
    for s in (-1,1): tube(w(s*.07,-.3,0),w(s*.11,-.52,0),.014,GUNM); tube(w(s*.11,-.52,-.07),w(s*.11,-.52,.08),.018,BLK)
    if big:
        for s in (-1,1): o=box(min(s*.09,s*.5),max(s*.09,s*.5),.2,.212,-.34,.34,P,.004); o.matrix_world=M
    if not crew: return c
    g=dict(STAND,haL=(-.11,.36,.35),haR=(.11,.36,.35),elL=(-.28,.16,.2),elR=(.28,.16,.2)); person((0,-2.02,1.86),g,seed+2)
    person((-.62,-1.0,1.2),SIT,seed+3,R(80)); person((.62,-.95,1.2),SIT,seed,R(-75)); person((.62,-1.75,1.2),SIT,seed+1,R(-95)); person((-.62,-1.8,1.2),SIT,seed+2,R(95))
    for k,(sx,y) in enumerate(((-1,-1.4),(1,-1.35),(-1,-2.2),(1,-2.15))): person((sx*.64,y,1.24),SIT,seed+k,R(sx*-86+random.uniform(-12,12))); rifle((sx*.5,y-.05,1.25),(sx*.6,y+.1,2.12))
    rifle((-.45,-1.0,1.2),(-.52,-.85,2.1)); rifle((.42,-1.0,1.2),(.6,-.8,2.1)); rifle((.45,-1.7,1.2),(.7,-1.75,2.0))
    return c
def moto(name,P,seed,two):
    c=coll(name); random.seed(seed)
    wheel((0,.68,.33),.33,.09,False); wheel((0,-.66,.33),.33,.11,False)
    for s in (-1,1):
        tube((s*.085,.68,.33),(s*.085,.42,.95),.022,STEEL); tube((s*.09,-.66,.33),(s*.09,-.05,.38),.02,BLK); tube((s*.12,-.6,.36),(s*.13,-.42,.72),.024,STEEL)
        for k in range(9): torus((s*.125,-.585+k*.018,.4+k*.036),.034,.005,BLK).rotation_euler=(R(20),R(90),0)
        path([(s*.02,.4,1.0),(s*.16,.4,1.08),(s*.36,.31,1.06)],.013,STEEL); tube((s*.27,.335,1.07),(s*.4,.3,1.055),.02,BLK); path([(s*.28,.36,1.07),(s*.34,.42,1.06),(s*.4,.38,1.05)],.006,STEEL)
        path([(s*.2,.38,1.08),(s*.25,.36,1.2),(s*.3,.35,1.27)],.005,BLK); ball((s*.31,.34,1.29),(.055,.012,.035),BLK); ball((s*.2,.5,.93),(.03,.035,.025),ORANGE); tube((s*.1,-.02,.33),(s*.2,-.02,.33),.014,BLK)
    path([(0,.4,.92),(0,.1,.72),(0,-.35,.72),(0,-.62,.8)],.022,BLK); path([(0,.38,.86),(0,.3,.5),(0,.1,.3),(0,-.18,.36)],.022,BLK)
    ball((0,.17,.86),(.135,.25,.13),P,(R(6),0,0)); box(-.11,.11,-.66,-.02,.79,.87,BLK,.035); box(-.12,.12,-.18,.2,.33,.56,STEEL,.04)
    tube((0,.08,.52),(0,.18,.72),.085,STEEL)
    for k in range(6): tube((0,.09+k*.014,.54+k*.028),(0,.094+k*.014,.546+k*.028),.108,BLK,n=24)
    tube((-.15,-.02,.42),(.15,-.02,.42),.09,STEEL); path([(.08,.2,.62),(.13,.3,.42),(.14,.05,.3),(.14,-.2,.34)],.02,STEEL); tube((.15,-.2,.35),(.17,-.72,.48),.038,STEEL)
    tube((0,.47,.95),(0,.56,.95),.095,BLK,n=30); ball((0,.555,.95),(.085,.025,.085),LAMP); torus((0,.56,.95),.09,.009,STEEL,rot=(0,0,R(90)))
    for y,a0,a1 in ((.68,30,150),(-.66,20,140)):
        v=[];f=[]
        for i in range(15):
            a=R(a0+(a1-a0)*i/14)
            for x in (-.075,-.045,.045,.075): v.append((x,y+(.385+(.012 if abs(x)<.05 else 0))*math.cos(a),.33+(.385+(.012 if abs(x)<.05 else 0))*math.sin(a)))
        for i in range(14):
            for j in range(3): f.append((i*4+j,i*4+j+1,i*4+j+5,i*4+j+4))
        o=add("mud",pyd(v,f),P); k=o.modifiers.new("t","SOLIDIFY"); k.thickness=.008
    person((0,-.18,.94),RIDE,seed)
    if two: person((0,-.52,.97),BACK,seed+1); rifle((.16,-.36,1.1),(.42,-.1,1.95))
    else:
        rifle((.2,-.38,1.05),(-.2,-.3,1.85)); ball((0,-.62,.98),(.16,.15,.11),SCARF[1],(0,0,.3),.3)
    return c
AIM=dict(chest=(.02,.02,.47),elL=(.02,.3,.3),haL=(.24,.52,.47),elR=(.36,.04,.33),haR=(.2,.2,.44),knL=(-.27,.3,-.06),foL=(-.24,.1,-.42),knR=(.27,.3,-.06),foR=(.24,.1,-.42))
def quad(name,P,seed,aim=True):
    """a four-wheel bike: the first man drives, the second one shoots (Dec 29, Fik)"""
    c=coll(name); random.seed(seed)
    for x in (-.5,.5): wheel((x,.72,.32),.32,.24); wheel((x,-.66,.33),.33,.28)
    for y in (.72,-.66): tube((-.42,y,.33),(.42,y,.33),.035,STEEL)
    for s in (-1,1):
        tube((s*.16,.8,.42),(s*.4,.72,.36),.02,BLK); tube((s*.2,.62,.75),(s*.38,.7,.4),.026,ORANGE); tube((s*.2,-.5,.75),(s*.38,-.62,.42),.026,ORANGE)
        for y,z in ((.72,.74),(-.66,.77)): box(min(s*.3,s*.68),max(s*.3,s*.68),y-.4,y+.36,z-.05,z+.03,P,.03,top=(.03,.1,.1))
        box(min(s*.24,s*.52),max(s*.24,s*.52),-.3,.34,.3,.35,BLK,.015)
        ball((s*.2,1.04,.78),(.075,.03,.055),LAMP); path([(s*.02,.42,1.0),(s*.18,.4,1.08),(s*.38,.3,1.07)],.014,STEEL); tube((s*.29,.33,1.08),(s*.42,.28,1.06),.021,BLK)
    box(-.22,.22,-.75,.85,.36,.62,BLK,.04); box(-.2,.2,.55,1.05,.6,.86,P,.06,top=(.04,.16,0)); ball((0,.2,.84),(.17,.3,.13),P); box(-.17,.17,-.78,.02,.78,.9,BLK,.04)
    tube((0,.55,.8),(0,.42,1.02),.025,STEEL); tube((-.3,1.12,.5),(.3,1.12,.5),.022,BLK); path([(-.3,1.12,.5),(-.26,1.14,.78),(.26,1.14,.78),(.3,1.12,.5)],.022,BLK)
    for y0,y1,z in ((.62,1.0,.92),(-1.05,-.62,.92)):
        for k in range(4): y=y0+(y1-y0)*k/3; tube((-.42,y,z),(.42,y,z),.012,BLK,n=8)
        for x in (-.42,.42): tube((x,y0,z),(x,y1,z),.014,BLK,n=8)
    ball((0,-.86,1.03),(.3,.17,.12),SCARF[seed%4],(0,0,.1),.3)
    person((0,-.12,.97),dict(RIDE,elL=(-.36,.2,.2),haL=(-.37,.43,.125),elR=(.36,.2,.2),haR=(.37,.43,.125)),seed)
    person((0,-.52,1.17 if aim else 1.02),AIM if aim else BACK,seed+1); rifle(*(((.13,-.42,1.61),(.72,.73,1.63)) if aim else ((.16,-.34,1.15),(.42,-.08,2.0))))
    return c
T4=truck("t4",dusty("tan2",(.09,.11,.055) if ARMY else (.30,.205,.11)),10); T5=truck("t5",dusty("sand3",(.12,.125,.065) if ARMY else (.40,.31,.20)),13,False); M3=moto("m3",dusty("blue",(.05,.07,.10),amount=.4),5,True); T1=truck("t1",TAN,3); T2=truck("t2",WHITE,5,False); T3=truck("t3",GREENP,7,True,False)
M1=moto("m1",REDM,1,True); M2=moto("m2",BLK,2,False)
if WAR: Q1=quad("m4q",dusty("qtan",(.36,.25,.13)),3); Q2=quad("m5q",dusty("qgreen",(.11,.13,.06)),6); Q3=quad("m6q",dusty("qblack",(.03,.03,.03)),9,False)
if NIGHT:  # 🌙 headlights: a real light in front, a soft beam in the dusty air, red lights behind
    BEAM,n,l,b=mat("beam"); n.remove(b); tc=n.new("ShaderNodeTexCoord"); sx=n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"],sx.inputs[0]); lw=n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value=.5; q=n.new("ShaderNodeMapRange"); q.inputs[1].default_value=.95; q.inputs[2].default_value=.25; q.interpolation_type="SMOOTHSTEP"; l.new(lw.outputs[1],q.inputs[0])
    f=n.new("ShaderNodeMath"); f.operation="POWER"; f.inputs[1].default_value=2.6; l.new(sx.outputs[2],f.inputs[0]); k=n.new("ShaderNodeMath"); k.operation="MULTIPLY"; l.new(f.outputs[0],k.inputs[0]); l.new(q.outputs[0],k.inputs[1]); a=n.new("ShaderNodeMath"); a.operation="MULTIPLY"; a.inputs[1].default_value=.075; l.new(k.outputs[0],a.inputs[0])
    e=n.new("ShaderNodeEmission"); e.inputs[0].default_value=(1,.86,.62,1); e.inputs[1].default_value=1; t=n.new("ShaderNodeBsdfTransparent"); mx=n.new("ShaderNodeMixShader"); l.new(a.outputs[0],mx.inputs[0]); l.new(t.outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n["Material Output"].inputs[0]); REDL=plain("tail light",(.5,.01,.005),.3,0,Emission_Color=(1,.02,.01,1),Emission_Strength=7)
    def lights(c,ys,x,z,power,back):
        CUR[0]=c; ld=D.lights.new("head","SPOT"); ld.energy=power; ld.spot_size=R(62); ld.spot_blend=.8; ld.color=(1,.85,.62); ld.shadow_soft_size=.12; o=D.objects.new("head",ld); c.objects.link(o); o.location=(0,ys+.12,z); o.rotation_euler=(R(86),0,0)
        for s in ((-1,1) if x else (0,)): b_=tube((s*x,ys+7.5,z-.55),(s*x,ys+.03,z),1.5,BEAM,r2=.09,n=28,caps=False); b_.visible_shadow=False; b_.visible_diffuse=False; b_.visible_glossy=False
        for s in ((-1,1) if x else (0,)): ball((s*x*1.12,back,z),(.06,.03,.09),REDL)
    for c_ in (T1,T2,T3,T4,T5): lights(c_,2.33,.71,.96,620,-2.54)
    for c_ in (M1,M2,M3): lights(c_,.58,0,.95,190,-1.0)
    if WAR:
        for c_ in (Q1,Q2,Q3): lights(c_,1.08,.2,.78,260,-1.08)
if BAT: exec(compile(open(os.path.join(HERE_,"scene3d_battle.py"),encoding="utf-8").read(),"scene3d_battle.py","exec"))
# ---------- ground
W=coll("world"); S.collection.children.link(W)
def roadx(y): return 0 if BAT and BR else 1.4*math.sin(y*.028)+.019*max(0,min(y,170)-9)**1.6
def gz(x,y):
    d=abs(x-roadx(y)); e=min(1,max(0,(d-3.2)/5)); z=e*(.22+.5*noise.noise((x*.07,y*.07,1))+.12*noise.noise((x*.35,y*.35,2)))
    for r in (-.78,.78): z-=.045*math.exp(-((x-roadx(y)-r*1.0)/.2)**2)
    z+=.03*noise.noise((x*.9,y*.9,4))+.016*noise.noise((x*3.1,y*3.1,4)); 
    if BAT and BR: z=z*(1-.7*channel(y))-7.2*channel(y)*(1+.22*noise.noise((x*.05,y*.09,3)))+.5*channel(y)*noise.noise((x*.22,y*.22,6))
    if y>150: z+=max(0,((y if CAM!="clouds" else 150+230*(1-math.exp(-(y-150)/330)))-150)/60)**1.4*(1.2+1.6*noise.noise((x*(.012 if CAM!="clouds" else .0035),y*(.008 if CAM!="clouds" else .0025),8)))
    return z
ys=([-11-3*1.12**i for i in range(48,0,-1)] if BACKLAND else [])+[-14+.11*i for i in range(640)]; y=ys[-1]; st=.11
while y<(4200 if CAM=="clouds" else 700): st*=1.035; y+=st; ys.append(y)
us=[]; u=0; st=.09
while u<(3000 if CAM=="clouds" else 420): us.append(u); st*=1.0 if u<7 else 1.045; u+=st
xs=[-a for a in us[:0:-1]]+us; nx=len(xs)
vv=[(x+roadx(y) if abs(x)<60 else x+roadx(y),y,0) for y in ys for x in xs]; vv=[(a,b,gz(a,b)) for a,b,_ in vv]
ff=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(len(ys)-1) for i in range(nx-1)]
m,n,l,b=mat("earth"); tc=n.new("ShaderNodeTexCoord")
n1=n.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value=.35; n1.inputs["Detail"].default_value=10; n1.inputs["Roughness"].default_value=.62
n2=n.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value=9; n2.inputs["Detail"].default_value=12; n2.inputs["Roughness"].default_value=.7
vo=n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value=16
for q in (n1,n2,vo): l.new(tc.outputs["Object"],q.inputs["Vector"])
r1=ramp(n,[(.3,(.20,.105,.05)),(.5,(.31,.175,.09)),(.72,(.42,.26,.14))]); l.new(n1.outputs[0],r1.inputs[0])
r2=ramp(n,[(.3,(.45,.45,.45)),(.62,(1.1,1.08,1.05))]); l.new(n2.outputs[0],r2.inputs[0])
mu=n.new("ShaderNodeMix"); mu.data_type="RGBA"; mu.blend_type="MULTIPLY"; mu.inputs[0].default_value=.85; l.new(r1.outputs[0],mu.inputs[6]); l.new(r2.outputs[0],mu.inputs[7]); l.new(mu.outputs[2],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=.95
b1=n.new("ShaderNodeBump"); b1.inputs["Strength"].default_value=.7; b1.inputs["Distance"].default_value=.05; l.new(n2.outputs[0],b1.inputs["Height"])
b2=n.new("ShaderNodeBump"); b2.inputs["Strength"].default_value=.35; b2.inputs["Distance"].default_value=.02; l.new(vo.outputs[0],b2.inputs["Height"]); l.new(b1.outputs[0],b2.inputs["Normal"]); l.new(b2.outputs[0],b.inputs["Normal"])
add("ground",pyd(vv,ff),m)
def link(me_or_coll,loc,rot,s):
    if isinstance(me_or_coll,bpy.types.Collection): o=D.objects.new("i",None); o.instance_type="COLLECTION"; o.instance_collection=me_or_coll
    else: o=D.objects.new("i",me_or_coll)
    W.objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=(s,s,s) if not isinstance(s,tuple) else s; return o
def leafmat(name,c1,c2):
    m,n,l,b=mat(name); oi=n.new("ShaderNodeObjectInfo"); r=ramp(n,[(0,c1),(1,c2)]); l.new(oi.outputs["Random"],r.inputs[0]); l.new(r.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=.8
    t=n.new("ShaderNodeBsdfTranslucent"); l.new(r.outputs[0],t.inputs[0]); mx=n.new("ShaderNodeMixShader"); mx.inputs[0].default_value=.35; l.new(b.outputs[0],mx.inputs[1]); l.new(t.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n.get("Material Output").inputs[0]); return m
GR=leafmat("grass",(.36,.25,.10),(.50,.38,.19)); LF=leafmat("leaf",(.085,.10,.03),(.16,.15,.05)); BARK=plain("bark",(.10,.065,.04),.95); THATCH=plain("thatch",(.25,.17,.09),1); MUDW=dusty("mudw",(.33,.2,.12),amount=.5)
def clump(nb,h):
    v=[];f=[]
    for _ in range(nb):
        a=random.uniform(0,6.28); d=random.random()**.7*.16; x,y=d*math.cos(a),d*math.sin(a); H=h*random.uniform(.5,1); lean=random.uniform(.1,.55)*H; w=random.uniform(.003,.007); px,py=-math.sin(a)*w,math.cos(a)*w; k=len(v)
        for t,ww in ((0,1),(.45,.9),(.8,.55),(1,.08)): q=lean*t*t; v+=[(x+q*math.cos(a)-px*ww,y+q*math.sin(a)-py*ww,H*t*(1-.12*t)),(x+q*math.cos(a)+px*ww,y+q*math.sin(a)+py*ww,H*t*(1-.12*t))]
        f+=[(k+i,k+i+1,k+i+3,k+i+2) for i in (0,2,4)]
    me=pyd(v,f); me.materials.append(GR); return me
CL=[clump(70,h) for h in (.3,.45,.6,.8)]
random.seed(11); cnt=0
while cnt<15000:
    y=-11+165*random.random()**1.6
    if CAM=="shoulder" and random.random()<.6: y=-11-70*random.random()**1.3
    if BAT and BR and random.random()<.5: y=15+100*random.random()
    x=roadx(y)+random.choice((-1,1))*(3.4+(12+(abs(y) if CAM=="shoulder" else y)*.75)*random.random()**1.25)
    if WAR and abs(x-roadx(y))<62 and random.random()<(.93 if y<45 else .75): cnt+=1; continue  # (the army drives here: little grass is left)
    if noise.noise((x*.12,y*.12,5))+random.uniform(-.3,.35)<-.02: continue
    link(random.choice(CL),(x,y,gz(x,y)-.02),(0,0,random.uniform(0,6.28)),random.uniform(.7,1.5)); cnt+=1
ROCK=plain("rock",(.24,.16,.10),.95)
for i in range(420):
    y=-11+90*random.random()**1.7; x=roadx(y)+random.choice((-1,1))*random.uniform(2.3,16); s=random.uniform(.02,.09)*(2 if random.random()<.08 else 1); o=ball((x,y,gz(x,y)),(s*1.3,s,s*.7),ROCK,(0,0,random.uniform(0,6)),.55)
def acacia(seed):
    c=coll("ac%d"%seed); random.seed(seed); H=random.uniform(3.6,4.8); P=[((0,0,-.2),.2),((.12,.05,1.1),.15),((.05,.15,2.0),.13)]; E=[(0,1),(1,2)]; tips=[]
    for i in range(6):
        a=i*1.05+random.uniform(-.3,.3); d=random.uniform(1.3,2.5); k=len(P); P+=[((d*.35*math.cos(a),d*.35*math.sin(a),H*.66),.07),((d*.75*math.cos(a),d*.75*math.sin(a),H*.88),.04),((d*1.15*math.cos(a),d*1.15*math.sin(a),H),.02)]; E+=[(2,k),(k,k+1),(k+1,k+2)]; tips+=[P[-1][0],P[-2][0]]
    o=body(P,E,BARK); o.modifiers[1].render_levels=1; v=[];f=[]
    for _ in range(170):
        t=random.choice(tips); a=random.uniform(0,6.28); d=random.random()**.5*1.25; cx,cy,cz=t[0]+d*math.cos(a),t[1]+d*math.sin(a),H+random.uniform(-.12,.28)-.05*(t[0]**2+t[1]**2)**.5
        for _ in range(90):
            p=Vector((cx+random.gauss(0,.2),cy+random.gauss(0,.2),cz+random.gauss(0,.075))); q=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,.6))).normalized()*.05; r=q.cross(Vector((random.random(),random.random(),1))).normalized()*.018; k=len(v); v+=[tuple(p-r),tuple(p+q),tuple(p+r),tuple(p-q)]; f.append((k,k+1,k+2,k+3))
    add("leaves",pyd(v,f),LF,smooth=False); return c
LANES=(-24,-18,-12.6,-7.6,7.6,12.6,18,24); GAPS=(-21,-15.3,-10.1,10.1,15.3,21)
def free(x,y):
    o=x-roadx(y)
    if WAR and abs(o)<92: return roadx(y)+math.copysign(92+abs(o)*1.4,o)
    if BAT and BR and abs(y-YB)<70: return -x if x<0 and x>-62 else x+(10 if x>0 else 0)  # (nothing stands between the camera and the bridge)
    return x if abs(o)>27.5 or y>175 else roadx(y)+min(GAPS,key=lambda g:abs(g-o))
AC=[acacia(i) for i in (1,2,3)]; CUR[0]=W; random.seed(21)
for x,y,s in [(-11.5,17,1.25),(17.5,27,1.35),(-20,36,1.3),(10.5,45,1.1),(24,40,1.4)]+[(roadx(y)+random.choice((-1,1))*random.uniform(9,20+y*.62),y,random.uniform(.8,1.5)) for y in [random.uniform(48,230) for _ in range(85)]+([random.uniform(-190,-18) for _ in range(45)] if BACKLAND else [])]: x=free(x,y); link(random.choice(AC),(x,y,gz(x,y)),(0,0,random.uniform(0,6)),s)
def hut(x,y,s):
    z=gz(x,y); tube((x,y,z-.3),(x,y,z+1.7*s),1.7*s,MUDW,n=30); o=tube((x,y,z+1.5*s),(x,y,z+3.6*s),2.35*s,THATCH,r2=.05,n=40)
for x,y,s in [(-17,72,1),(-22,77,1.1),(-13,84,.9),(-29,86,1.1),(24,92,1),(31,97,1.1),(18,104,1),(-20,100,1)]: hut(roadx(y)+x*1.35+(17 if x>0 else -17)*(4.6 if WAR else 1),y+(62 if BAT and BR else 0),s)
# ---------- border gate (we stand on the Sudanese side)
BEFORE=set(W.objects)
RED=dusty("red",(.5,.02,.015),amount=.3); WHT=dusty("wht",(.62,.6,.55),amount=.3); GRN=plain("gr",(.0,.16,.05),.8); CONC=dusty("conc",(.36,.33,.29),rough=.9,amount=.45)
gy=4.6; gx=roadx(gy)-1.6
A=Vector((gx-3.3,gy,1.0)); B=Vector((gx-1.5,gy,5.2)); dd=(B-A)/12
for i in range(12): tube(A+dd*i,A+dd*(i+1),.05,RED if i%2 else WHT,n=24)
tube((gx-3.3,gy,-.1),(gx-3.3,gy,1.12),.1,CONC); q=box(-.28,.28,-.2,.2,-.18,.18,CONC,.03); q.location=(gx-3.75,gy,.9); tube(A-dd*1.2,A,.04,GUNM)
POLE=tube((gx+5.3,gy+.6,-.2),(gx+5.3,gy+.6,4.95),.035,STEEL)
# flag
fv=[];ff=[];nx2,ny2=320,180
for j in range(ny2+1):
    for i in range(nx2+1): u=i/nx2; w=j/ny2; fv.append((gx+5.33+u*1.75,gy+.6,3.78+w*1.05-.14*u*u+.03*math.sin(u*11)))
for j in range(ny2):
    for i in range(nx2): k=j*(nx2+1)+i; ff.append((k,k+1,k+nx2+2,k+nx2+1))
me=pyd(fv,ff); F=add("flag",me,plain("fk",(.01,.01,.01),.8)); 
uv=me.uv_layers.new(name="u")
for lp in me.loops: k=lp.vertex_index; uv.data[lp.index].uv=((k%(nx2+1))/nx2,(k//(nx2+1))/ny2)
if SHOT["flag"]!="none":
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from scene3d_flags import FLAGS
    import tempfile; ff_=tempfile.mktemp(suffix=".png"); open(ff_,"wb").write(base64.b64decode(FLAGS[SHOT["flag"]]))
    m,n,l,bs=mat("flagpic"); t=n.new("ShaderNodeTexImage"); t.image=D.images.load(ff_); t.extension="EXTEND"; l.new(t.outputs[0],bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value=.85; me.materials[0]=m
else: F.hide_render=True; POLE.hide_render=True
F.shape_key_add(name="Basis"); FK=[F.shape_key_add(name="a"),F.shape_key_add(name="b")]
for q,fn in zip(FK,(math.sin,lambda a:-math.cos(a))):
    q.slider_min=-1
    for i,p in enumerate(q.data): u=(i%(nx2+1))/nx2; w=(i//(nx2+1))/ny2; p.co=(p.co[0],p.co[1]+.16*u**.6*fn(u*9+w*1.2),p.co[2])
for i in range(7):
    b=ball((gx-4.9+(i%4)*.52+(.26 if i>3 else 0),gy+.5,.14+(.24 if i>3 else 0)),(.3,.2,.14),SCARF[2],(0,0,random.uniform(-.1,.1)),.15)
if CAM in ("clouds","battle"):  # (the road inside the country: no gate, no flag)
    for o in set(W.objects)-BEFORE: o.hide_render=True
# ---------- the column (front turned to us)
FLEET=[]
def put(c,off,y,extra=0,lift=0):
    o=put_(c,off,y,extra,lift); FLEET.append((o,off,y,extra,random.uniform(0,9),c.name[0]=='m')); return o
def put_(c,off,y,extra=0,lift=0):
    x=roadx(y)+off; h=math.atan((roadx(y+1)-roadx(y-1))/2); return link(c,(x,y,gz(x,y)+.02+lift),(R(random.uniform(-1,1)),0,math.pi-h+extra),1)
if SIZE!='none' and not WAR:
    put(T1,.75,8.6,R(-10)); put(M1,-1.9,7.6,R(3)); put(M2,3.5,10.2,R(-14)); put(T2,-1.3,17.5,R(-4)); put(M2,-3.4,13.5,R(-3)); put(M1,2.9,18,R(-8)); put(T3,1.3,26.5,R(-6)); put(T1,-1.2,40,R(2)); put(M1,-3.5,34); put(M2,3.9,37); put(T2,1.0,52); put(T3,-1,66); put(T1,1,82); put(T2,0,100)
if SIZE in ('many','army'):
    random.seed(31); kinds=(T1,T4,T2,T3,T5)
    for li,ln in enumerate(LANES):
        if SIZE!='army' and abs(ln)>13: continue
        y=(13.5,17,12.5,15.5,14.5,12,18,14)[li]
        while y<(112 if SIZE=='army' else 62):
            put(kinds[(li*2+int(y))%5],ln+random.uniform(-.7,.7),y+random.uniform(-1.2,1.2)); y+=random.uniform(13.5,17)
    for li,g in enumerate(GAPS+(-3.6,3.8,-27,27)):
        if SIZE!='army' and abs(g)>11: continue
        y=(20,15,18,16,21,17,46,44,22,19)[li]
        while y<(100 if SIZE=='army' else 56):
            put((M1,M2,M3)[(li+int(y))%3],g+random.choice((-1.55,1.55))*(abs(g)>5),y); y+=random.uniform(17,24)
    if SIZE=='army':
      for y,o in ((114,1),(127,-1),(141,1),(155,0)): put(kinds[y%5],o,y)
if WAR:  # 300 pickups in ragged lanes, 500 two-man bikes between them; the first four-wheel bike drives in front of the camera
    random.seed(44); kinds=(T1,T4,T2,T3,T5); bikes=(Q1,M1,Q2,M3,Q3); put(Q1,-3.1,8.8,R(2)); LN=18; late=[abs(i-8.2)**1.7*1.1+random.uniform(0,17) for i in range(LN)]; busy=[(-3.1,8.8,2.6,5)]
    def clear(o,y,w,d): return not any(abs(o-a)<(w+e)/2 and abs(y-b)<(d+g)/2 for a,b,e,g in busy)
    li=k=0; ny=[14+q for q in late]
    while k<300:
        i=li%LN; li+=1; o=(i-8.5)*6.4+random.uniform(-.9,.9); y=ny[i]; ny[i]+=random.uniform(10.5,17)*(1.7 if random.random()<.12 else 1)
        if clear(o,y,2.9,7): put(kinds[(li*7+li//LN)%5],o,y); busy.append((o,y,2.9,7)); k+=1
    far=max(ny); k=1
    while k<500:
        y=11+(far-14)*random.random()**1.08; o=random.uniform(-60,60)
        if y>10+abs(o/6.4)**1.7*.9 and clear(o,y,1.9,4): put(bikes[k%5],o,y); busy.append((o,y,1.9,4)); k+=1
    print("WAR",sum(not q[5] for q in FLEET),"pickups",sum(q[5] for q in FLEET),"bikes",round(far),"m long",flush=True)
print("ARMY pickups",sum(not q[5] for q in FLEET),"motorcycles",sum(q[5] for q in FLEET),"fighters",sum((12 if q[0].instance_collection in (T3,) else 9) if not q[5] else (2 if q[0].instance_collection in (M1,M3) else 1) for q in FLEET),flush=True)
if BAT: bat_layout()
# ---------- dust (soft cards that face the camera)
def dustmat(i,dens):
    m,n,l,b=mat("dust%d"%i); n.remove(b); tc=n.new("ShaderNodeTexCoord"); mp=n.new("ShaderNodeMapping"); mp.inputs["Location"].default_value=(i*3.7,i*1.3,i); l.new(tc.outputs["Object"],mp.inputs[0])
    no=n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value=1.3; no.inputs["Detail"].default_value=8; no.inputs["Roughness"].default_value=.55; no.inputs["Distortion"].default_value=.35; l.new(mp.outputs[0],no.inputs[0])
    g=n.new("ShaderNodeTexGradient"); g.gradient_type="SPHERICAL"; l.new(tc.outputs["Object"],g.inputs[0])
    a=n.new("ShaderNodeMapRange"); a.inputs[1].default_value=.34; a.inputs[2].default_value=.72; l.new(no.outputs[0],a.inputs[0]); a.interpolation_type="SMOOTHSTEP"
    x=n.new("ShaderNodeMath"); x.operation="MULTIPLY"; l.new(a.outputs[0],x.inputs[0]); l.new(g.outputs[1],x.inputs[1]); y=n.new("ShaderNodeMath"); y.operation="MULTIPLY"; y.inputs[1].default_value=dens; y.use_clamp=True; l.new(x.outputs[0],y.inputs[0])
    d=n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value=(.66,.46,.30,1); t=n.new("ShaderNodeBsdfTranslucent"); t.inputs[0].default_value=(.80,.56,.36,1); s=n.new("ShaderNodeMixShader"); l.new(d.outputs[0],s.inputs[1]); l.new(t.outputs[0],s.inputs[2])
    tr=n.new("ShaderNodeBsdfTransparent"); mx=n.new("ShaderNodeMixShader"); l.new(y.outputs[0],mx.inputs[0]); l.new(tr.outputs[0],mx.inputs[1]); l.new(s.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n.get("Material Output").inputs[0]); return m
FPS=24; N=int(sys.argv[2]) if len(sys.argv)>2 else 192; T=N/FPS; V=6.2; VC=4.3   # metres a second: the column, the camera
def at(off,y0,t,extra,ph,moto):
    y=y0+V*(T-t) if not AWAY else y0+V*1.35*t; x=roadx(y)+off; h=math.atan((roadx(y+1)-roadx(y-1))/2); d=.9 if moto else 1.55
    z1,z2=gz(x,y-d),gz(x,y+d); bz=.012*math.sin(t*11+ph)+.01*math.sin(t*17.3+ph*2); pit=math.atan((z2-z1)/(2*d))+R(.45)*math.sin(t*7.1+ph)+R(.3)*math.sin(t*12.7+ph)
    rol=R(.6)*math.sin(t*5.3+ph) if not moto else R(1.6)*math.sin(t*2.6+ph)
    return (x,y,(z1+z2)/2+.02+bz),(-pit if not AWAY else pit,rol,(math.pi if not AWAY else 0)-h+extra*(1 if not moto else .8)+(R(2)*math.sin(t*2.6+ph+.6) if moto else 0))
def key(o,path,f): o.keyframe_insert(path,frame=f)
def linear(o):
    a=getattr(o,"animation_data",None)
    if not a or not a.action: return
    for la in a.action.layers:
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation="LINEAR"
for o,off,y0,ex,ph,mo in FLEET:
    for f in range(0,N+2): o.location,o.rotation_euler=at(off,y0,f/FPS,ex,ph,mo); key(o,"location",f); key(o,"rotation_euler",f)
    linear(o)
for e,rad,a0 in SPIN:
    for f in (0,N+1): e.rotation_euler=(a0-V*f/FPS/rad*1.0,0,0); key(e,"rotation_euler",f)
    linear(e)
for f in range(0,N+2):
    for q,fn in zip(FK,(math.cos,math.sin)): q.value=fn(6.5*f/FPS); q.keyframe_insert("value",frame=f)
# ---------- dust: puffs stay where the wheel threw them, grow, drift and fade
def dustmat(i):
    m,n,l,b=mat("dust%d"%i); n.remove(b); tc=n.new("ShaderNodeTexCoord"); oi=n.new("ShaderNodeObjectInfo"); mp=n.new("ShaderNodeVectorMath"); mu=n.new("ShaderNodeMath"); mu.operation="MULTIPLY"; mu.inputs[1].default_value=60; l.new(oi.outputs["Random"],mu.inputs[0]); l.new(tc.outputs["Object"],mp.inputs[0]); l.new(mu.outputs[0],mp.inputs[1])
    no=n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value=1.3; no.inputs["Detail"].default_value=8; no.inputs["Roughness"].default_value=.55; no.inputs["Distortion"].default_value=.35; l.new(mp.outputs[0],no.inputs[0])
    g=n.new("ShaderNodeTexGradient"); g.gradient_type="SPHERICAL"; l.new(tc.outputs["Object"],g.inputs[0])
    a=n.new("ShaderNodeMapRange"); a.inputs[1].default_value=.30; a.inputs[2].default_value=.74; a.interpolation_type="SMOOTHSTEP"; l.new(no.outputs[0],a.inputs[0])
    x=n.new("ShaderNodeMath"); x.operation="MULTIPLY"; l.new(a.outputs[0],x.inputs[0]); l.new(g.outputs[1],x.inputs[1]); y=n.new("ShaderNodeMath"); y.operation="MULTIPLY"; y.use_clamp=True; l.new(x.outputs[0],y.inputs[0]); l.new(oi.outputs["Alpha"],y.inputs[1])
    d=n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value=(.66,.46,.30,1); t=n.new("ShaderNodeBsdfTranslucent"); t.inputs[0].default_value=(.80,.56,.36,1); q=n.new("ShaderNodeMixShader"); l.new(d.outputs[0],q.inputs[1]); l.new(t.outputs[0],q.inputs[2])
    tr=n.new("ShaderNodeBsdfTransparent"); mx=n.new("ShaderNodeMixShader"); l.new(y.outputs[0],mx.inputs[0]); l.new(tr.outputs[0],mx.inputs[1]); l.new(q.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],n.get("Material Output").inputs[0]); return m
DM=dustmat(0); DME=pyd([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)]); DME.materials.append(DM); random.seed(5)
def lead(t): return Vector(at(.75,8.6,t,0,0,False)[0])  # the first pickup
def ease(u): u=max(0,min(1,u)); return u*u*(3-2*u)
def shotcam(t):
    """where the camera is, what it looks at, the lens, the f-stop"""
    if BAT: return bat_cam(t)
    L=lead(t); u=t/T
    if CAM=="drone": return Vector((roadx(L.y+6)-1.5+3*u,L.y-9+4*u,44-15*ease(u))),Vector((roadx(L.y+13),L.y+14,0)),32,16
    if CAM=="side": return L+Vector((-7.4+.9*u,3.2-7.5*ease(u),.75+.5*u)),L+Vector((-.5,-.2,1.2)),27,4
    if CAM=="gunner": return L+Vector((-5.2+1.4*u,-10.5+.8*u,2.15)),L+Vector((-.1,1.5,2.12)),78+16*ease(u),2.2
    if CAM=="clouds":  # from the clouds over the whole army, down to the first four-wheel bike: the driver and the shooter
        H=Vector(at(-3.1,8.8,t,0,0,True)[0]); k=ease(u/.82); q=k**.55; hi=Vector((roadx(60)-70,H.y-95,235)); lo=H+Vector((-4.3+.5*u,-3.1,1.75)); m=hi.lerp(lo,q); m.z=lo.z+(hi.z-lo.z)*(1-q)**1.55
        return m,Vector((roadx(H.y+95)+6,H.y+105,0)).lerp(H+Vector((.5,.5,1.2)),k**.8),24+9*k,16-10*k
    return L+Vector((1.15-.35*u,5.0,3.25+.25*u)),L+Vector((-.75,-12,1.2)),26,5.6
def campos(t):
    if CAM!="gate": return shotcam(t)[0]
    y=-4.6+VC*(T-t); s=max(0,min(1,(T-.6-t)/(T-.6))); s=s*s*(3-2*s); return Vector((roadx(y)-1.9,y,4.5+11.5*s))
for vi,(o,off,y0,ex,ph,mo) in enumerate(FLEET):
    off_=abs(off)>5; far=max(1,(y0-8)/22); step=(2.4 if WAR else 1)*(1.05 if mo else .62 if y0<60 else 1.0) if off_ else (.3 if mo else .17)*min(2.2,far**.6); life=(1.3 if mo else 3.2); s0=(.75 if mo else 1.6)*min(2.8,far**.6); t=-life
    while t<T:
        t0=t+random.uniform(0,.05); (x,y,z),_=at(off,y0,t0,ex,ph,mo); y+=(.75 if mo else 2.3)*(-1 if AWAY else 1); x+=random.uniform(-.75,.75)*(0.1 if mo else 1); sx,sy=random.uniform(.85,1.25),random.uniform(.8,1.2); dr=random.uniform(.25,.7); sg=random.choice((-1,1))
        p=D.objects.new("puff",DME); W.objects.link(p); p.visible_shadow=False; f0=max(0,int(t0*FPS)); f1=min(N+1,int((t0+life)*FPS)+1)
        for f in range(f0,f1+1,3 if f1-f0>6 else 1):
            tt=f/FPS; a=min(1,max(0,(tt-t0)/life)); gr=.35+1.15*a**.55; cam=campos(tt); q=Vector((x+dr*(tt-t0),y,0)); 
            p.location=(q.x,q.y,z+.18+s0*(.22+.75*a)); p.scale=(sg*1.9*s0*gr*sx,.95*s0*gr*sy,1); dv=cam-Vector(p.location); p.rotation_euler=(R(90),0,math.atan2(dv.y,dv.x)+R(90))
            if CAM=="drone" or (CAM=="clouds" and cam.z>30): p.location.z=z+.9+a; p.rotation_euler=(0,0,sg*(ph+t0))  # (from above the dust lies flat)
            al=(0 if a<=0 else (.30 if AWAY else 1)*(2.9 if not mo else 1.7)*(.62 if off_ else 1)*min(1,a*8)*(1-a)**.9); near=min(1,max(0,(dv.length-3)/5)); p.color=(1,1,1,al*near)
            for k in ("location","scale","rotation_euler","color"): key(p,k,f)
        linear(p); 
        for h,f in ((True,-1),(False,f0),(True,f1+1)): p.hide_render=h; key(p,"hide_render",f)
        t+=step
if CAM=="clouds":
    random.seed(77)
    for i in range(420):
        y=random.uniform(-160,900); o=random.choice((-1,1))*(95+520*random.random()**1.4); x=roadx(min(y,170))+o; link(random.choice(AC),(x,y,gz(x,y)),(0,0,random.uniform(0,6)),random.uniform(.8,1.9))
    CM=dustmat(9); CM.name="cloud"; CME=pyd([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)]); CME.materials.append(CM)
    for nd in CM.node_tree.nodes:
        if nd.type in ("BSDF_DIFFUSE","BSDF_TRANSLUCENT"): nd.inputs[0].default_value=(.95,.94,.93,1)
    c0,tg,_,_=shotcam(0)
    for i in range(16):
        d=random.uniform(55,120); v=(tg-c0).normalized(); sd=v.cross(Vector((0,0,1))).normalized(); up=sd.cross(v); a=random.uniform(0,6.28); q=c0+v*d+(sd*math.cos(a)*1.25+up*math.sin(a)*.72)*d*random.uniform(.5,.95)
        o=D.objects.new("cloud",CME); W.objects.link(o); o.visible_shadow=False; o.location=q; o.scale=(random.uniform(26,48),random.uniform(17,30),1); o.rotation_euler=(-v).to_track_quat("Z","Y").to_euler(); o.color=(1,1,1,random.uniform(1.2,2.4))
# ---------- light, camera
wd=D.worlds.new("w"); S.world=wd; wd.use_nodes=True; n=wd.node_tree.nodes; sk=n.new("ShaderNodeTexSky"); print("sky",[e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items])
sk.sky_type="MULTIPLE_SCATTERING"; EL,AZ,PW,CO,SKY={'morning':(17,-28,5.2,(1,.82,.6),.13),'noon':(58,-50,6.4,(1,.96,.9),.115),'evening':(7,-14,4.6,(1,.62,.34),.17),'night':(17,-62,.16,(.60,.74,1),.0)}[SHOT['light']]; sk.sun_elevation=R(EL); sk.sun_rotation=R(90-AZ); sk.sun_disc=False
for a,v in (("aerosol_density",2.2),("dust_density",2.2),("air_density",1.0)):
    if hasattr(sk,a): setattr(sk,a,v)
bg=n.get("Background") or n.new("ShaderNodeBackground"); ou=n.get("World Output") or n.new("ShaderNodeOutputWorld"); wd.node_tree.links.new(sk.outputs[0],bg.inputs[0]); wd.node_tree.links.new(bg.outputs[0],ou.inputs[0]); bg.inputs[1].default_value=SKY
if NIGHT:  # 🌙 a dark blue sky, a little lighter at the horizon, stars, a weak moon
    nl=wd.node_tree.links; tc=n.new("ShaderNodeTexCoord"); sp=n.new("ShaderNodeSeparateXYZ"); nl.new(tc.outputs["Generated"],sp.inputs[0]); r_=ramp(n,[(0,(.016,.021,.034)),(.12,(.0095,.0145,.028)),(.6,(.0026,.0045,.012))]); nl.new(sp.outputs[2],r_.inputs[0]); vo=n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value=130; nl.new(tc.outputs["Generated"],vo.inputs[0]); st_=n.new("ShaderNodeMapRange"); st_.inputs[1].default_value=.085; st_.inputs[2].default_value=.03; nl.new(vo.outputs["Distance"],st_.inputs[0]); wn=n.new("ShaderNodeSeparateColor"); nl.new(vo.outputs["Color"],wn.inputs[0]); pw=n.new("ShaderNodeMath"); pw.operation="POWER"; pw.inputs[1].default_value=5; nl.new(wn.outputs[0],pw.inputs[0]); m1=n.new("ShaderNodeMath"); m1.operation="MULTIPLY"; nl.new(st_.outputs[0],m1.inputs[0]); nl.new(pw.outputs[0],m1.inputs[1])
    ad=n.new("ShaderNodeMix"); ad.data_type="RGBA"; ad.blend_type="ADD"; ad.inputs[0].default_value=1; nl.new(r_.outputs[0],ad.inputs[6]); cb=n.new("ShaderNodeCombineColor"); [nl.new(m1.outputs[0],cb.inputs[i]) for i in range(3)]; nl.new(cb.outputs[0],ad.inputs[7]); nl.new(ad.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=1
su=D.lights.new("sun","SUN"); su.energy=PW; su.angle=R(.9); su.color=CO; so=D.objects.new("sun",su); W.objects.link(so)
az=R(AZ); el=R(EL+2); dirn=Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el))); so.rotation_euler=dirn.to_track_quat("Z","Y").to_euler()
ca=D.cameras.new("c"); co=D.objects.new("c",ca); W.objects.link(co); S.camera=co; ca.lens=31; ca.dof.use_dof=True; ca.dof.aperture_fstop=5.6
if CAM=="gate":
  for f in range(0,N+2):
      t=f/FPS; c0=campos(t); lead_=at(.75,8.6,t,0,0,False)[0]; s=max(0,min(1,(T-.6-t)/(T-.6))); s=s*s*(3-2*s); y=10+(V*.9)*(T-t)+26*s; tg=Vector((roadx(y)+.35,y,1.75)); co.location=c0; co.rotation_euler=(tg-c0).to_track_quat("-Z","Y").to_euler(); ca.dof.focus_distance=max(4,(Vector(lead_)-c0).length-1.8)
      key(co,"location",f); key(co,"rotation_euler",f); ca.dof.keyframe_insert("focus_distance",frame=f)
else:
  for f in range(0,N+2):
    t=f/FPS; c0,tg,ca.lens,ca.dof.aperture_fstop=shotcam(t); sh=0 if CAM in ("drone","clouds") or (BAT and AIR) else .012; c0=c0+Vector((sh*math.sin(t*9.1),0,sh*math.sin(t*13.7+1)))
    co.location=c0; co.rotation_euler=(tg-c0).to_track_quat("-Z","Y").to_euler(); ca.dof.focus_distance=(tg-c0).length
    key(co,"location",f); key(co,"rotation_euler",f); ca.keyframe_insert("lens",frame=f); ca.dof.keyframe_insert("focus_distance",frame=f)
linear(co)
ca.clip_end=2000
if BAT: bat_fx()
if NIGHT: S.view_settings.exposure=1.35
# ---------- draw (scene3d_map.py uses everything from here on, so the way to the graphics card stands in one place)
S.render.engine="CYCLES"; c=S.cycles; c.device="CPU"; c.use_denoising=True; c.transparent_max_bounces=40; c.max_bounces=6; c.diffuse_bounces=3; c.glossy_bounces=3; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
import os,time,json,glob
OUT=os.environ.get("OUT","frames"); os.makedirs(OUT,exist_ok=True); pct=int(os.environ.get("PCT","100")); c.samples=int(os.environ.get("SPP","96")); LIMIT=float(os.environ.get("LIMIT_MIN","45"))*60
c.transparent_max_bounces=140; S.render.use_persistent_data=True; S.render.use_motion_blur=os.environ.get("BLUR","1")=="1"; S.render.motion_blur_shutter=.5
used="CPU"
if os.environ.get("GPU"):
    pr=bpy.context.preferences.addons["cycles"].preferences
    for kind in os.environ.get("KINDS","OPTIX,CUDA").split(","):
        try:
            pr.compute_device_type=kind; pr.refresh_devices(); hit=[d for d in pr.devices if d.type==kind]
            if not hit: continue
            for d in pr.devices: d.use=d.type==kind
            c.device="GPU"; used=kind+" "+hit[0].name; break
        except Exception as e: print("no",kind,e,flush=True)
    if used=="CPU": raise SystemExit("NO_GPU: Blender does not see the graphics card")
S.render.resolution_x=1920; S.render.resolution_y=1080; S.render.resolution_percentage=pct; S.render.fps=FPS
S.view_settings.view_transform="AgX"
try: S.view_settings.look="AgX - Medium High Contrast"
except Exception as e: print(e)
S.render.image_settings.file_format="PNG"; S.render.image_settings.compression=15; S.render.image_settings.color_mode="RGB"
print("DEVICE",used,"SAMPLES",c.samples,flush=True)
# 🧹 the grain cleaner: Dec 28 (order 1228-181738-96db61) the card's own one (OptiX) could not start on our machine → Open Image Denoise first, on the card, then on the processor, then no cleaner but more samples
def cleaner(name):
    c.use_denoising=name!="none"; c.denoiser="OPTIX" if name=="optix" else "OPENIMAGEDENOISE"
    if hasattr(c,"denoising_use_gpu"): c.denoising_use_gpu=name=="oidn-gpu"
    if name=="none": c.samples=max(c.samples,192)
    print("CLEANER",name,flush=True)
CLEAN=os.environ.get("CLEANERS","oidn-gpu,oidn-cpu,none").split(","); cleaner(CLEAN[0])
def draw():
    while True:
        try: bpy.ops.render.render(write_still=True); return
        except RuntimeError as e:
            print("CLEANER_FAILED",CLEAN[0],str(e).strip().replace("\n"," ")[:200],flush=True)
            if len(CLEAN)<2 or "enois" not in str(e): raise
            CLEAN.pop(0); cleaner(CLEAN[0])
frames=[int(x) for x in os.environ["FRAMES"].split(",")] if os.environ.get("FRAMES") else range(1,N+1); start=time.time(); done=0
for i,f in enumerate(frames):
    p="%s/%04d.png"%(OUT,f)
    if os.path.exists(p): continue
    a=time.time(); S.frame_set(f); S.render.filepath=OUT+"/part.png"; draw(); os.replace(OUT+"/part.png",p); done+=1; dt=time.time()-a
    left=len(frames)-i-1; print("FRAME %d %.1f %d %d"%(f,dt,left,c.samples),flush=True)
    if done==3 and dt*left>LIMIT and c.samples>32: c.samples=max(32,int(c.samples*LIMIT/(dt*left))); print("FEWER_SAMPLES",c.samples,flush=True)
print("ALL_DONE %.0f"%(time.time()-start),flush=True)
