# Blenderの場面を組み立てる。MCPから exec(..., {'ROOT': ...}) で実行。ROOT/data を読み、ROOT/web/scene.glb を書き出す
import bpy,json,math,struct,array,os
from mathutils import Vector
import numpy as np
N=json.load(open(ROOT+'/data/network.json',encoding='utf8'));L=N['lines']
K=2.6;LON0,LAT0=139.79,36.66;KX=math.cos(math.radians(LAT0))*111.32/K;KY=110.97/K;xy=lambda a,b:((a-LON0)*KX,(b-LAT0)*KY)
FPS=30;SECONDS=96;FRAMES=FPS*SECONDS;T0=3600        # 4:00から24時間
NAME='栃木24時間'
if NAME in bpy.data.scenes:bpy.data.scenes.remove(bpy.data.scenes[NAME])
for c in [c for c in bpy.data.collections if c.name.startswith('TC24_')]:
    for o in list(c.objects):bpy.data.objects.remove(o)
    bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_recursive=True)
S=bpy.data.scenes.new(NAME);bpy.context.window.scene=S
def coll(n,parent=None):c=bpy.data.collections.new('TC24_'+n);(parent or S.collection).children.link(c);return c
def lin(h):return tuple((lambda v:v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in (1,3,5))
def lift(h):                                         # 濃い紺などは暗い地図で見えないので明るくする
    import colorsys
    r=[int(h[i:i+2],16)/255 for i in (1,3,5)];a,b,c=colorsys.rgb_to_hls(*r);r=colorsys.hls_to_rgb(a,max(b,.56),c);return '#'+''.join('%02x'%round(v*255) for v in r)
def mat(n,col,emit=0,rough=.5,metal=0,alpha=1):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Alpha'].default_value=alpha
    if emit:b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emit
    if alpha<1:m.surface_render_method='BLENDED'
    return m
def obj(n,v,f,c,m=None,smooth=False):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.validate();me.update();o=bpy.data.objects.new(n,me);c.objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.shade_smooth()
    return o
# ── 地面 ──
G=coll('地形');E=N['terrain'];nx,ny=E['nx'],E['ny'];H=np.array(E['h'],np.float32).reshape(ny,nx);IN=np.array(E['inn'],np.float32).reshape(ny,nx)
gx,gy=np.meshgrid(E['x']+np.arange(nx)*E['cell'],E['y']+np.arange(ny)*E['cell']);keep=IN>.02
def ground(x,y):
    u=(x-E['x'])/E['cell'];v=(y-E['y'])/E['cell'];i,j=int(u),int(v);f,g=u-i,v-j;return float((H[j,i]*(1-f)+H[j,i+1]*f)*(1-g)+(H[j+1,i]*(1-f)+H[j+1,i+1]*f)*g)
q=keep[:-1,:-1]&keep[1:,:-1]&keep[:-1,1:]&keep[1:,1:];J,I_=np.nonzero(q);a=J*nx+I_;F=np.c_[a,a+1,a+nx+1,a+nx];used=np.unique(F);rm=np.full(nx*ny,-1);rm[used]=np.arange(len(used))
V_=np.c_[gx.ravel(),gy.ravel(),H.ravel()][used];land=obj('陸地',V_.tolist(),rm[F].tolist(),G,smooth=True)
# 標高で色を変え、県外は暗くする
stops=[(0,'#5d7f63'),(.12,'#5f8a5c'),(.35,'#4d7a4e'),(.8,'#5a7350'),(1.2,'#8a7c66'),(1.6,'#c9c4bb'),(1.9,'#f2f4f6')];ez=[k for k,_ in stops];ec=np.array([lin(c) for _,c in stops]);hz=H.ravel()[used];C_=np.stack([np.interp(hz,ez,ec[:,k]) for k in range(3)],1)*(.10+.90*IN.ravel()[used])[:,None]
land.data.color_attributes.new('Col','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[C_,np.ones(len(C_))].astype(np.float32).ravel())
lm=mat('陸地',(1,1,1),rough=.95);t=lm.node_tree;vc=t.nodes.new('ShaderNodeVertexColor');vc.layer_name='Col';t.links.new(vc.outputs['Color'],next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED').inputs['Base Color']);land.data.materials.append(lm)
v=[];f=[]
for r in N['rivers']:
    P=[Vector(r['p'][i:i+3]) for i in range(0,len(r['p']),3)];b=len(v)
    for i,p in enumerate(P):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)];d.z=0;d=d.normalized()*r['w']/2;v+=[(p.x-d.y,p.y+d.x,p.z+.012),(p.x+d.y,p.y-d.x,p.z+.012)]
        if i:f.append((b+2*i-2,b+2*i-1,b+2*i+1,b+2*i))
wm=mat('川',lin('#3f8fc4'),rough=.25);obj('川',v,f,G,wm)
v=[];f=[]
for l in N['lakes']:
    P=[(l['p'][i],l['p'][i+1],l['z']) for i in range(0,len(l['p']),2)]
    if P[0]==P[-1]:P.pop()
    if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,P[1:]+P[:1]))<0:P.reverse()
    b=len(v);v+=P;f.append(tuple(range(b,len(v))))
obj('湖',v,f,G,wm)
# ── 目印（見えるように、実際よりずっと大きくしている） ──
M=coll('ランドマーク');HS=1/1000
glass=mat('建物',lin('#8fa9c4'),emit=.12,rough=.25,metal=.3);white=mat('白い鉄骨',lin('#dfeaf5'),emit=.35,rough=.4);red=mat('赤い鉄骨',lin('#ff5a2a'),emit=.5,rough=.4);brick=mat('赤れんが',lin('#b5523b'),emit=.2);slate=mat('屋根',lin('#7f93ab'),emit=.18,rough=.6);lamp=mat('明かり',lin('#ffd98a'),emit=3)
class B:                                             # 部品を1つのメッシュに集める
    def __init__(s,name,at):s.v=[];s.f=[];s.m=[];s.mats=[];s.name=name;s.at=at
    def mi(s,m):
        if m not in s.mats:s.mats.append(m)
        return s.mats.index(m)
    def lathe(s,prof,m,n=16,c=(0,0),rot=0):
        b=len(s.v)
        for r,z in prof:s.v+=[(c[0]+r*math.cos(rot+k*math.tau/n),c[1]+r*math.sin(rot+k*math.tau/n),z) for k in range(n)]
        for i in range(len(prof)-1):
            for k in range(n):s.f.append((b+i*n+k,b+i*n+(k+1)%n,b+i*n+n+(k+1)%n,b+i*n+n+k));s.m.append(s.mi(m))
        s.f.append(tuple(b+(len(prof)-1)*n+k for k in range(n)));s.m.append(s.mi(m))
    def box(s,c,d,m,top=1):
        x,y,z=c;a,b,h=d[0]/2,d[1]/2,d[2];i=len(s.v)
        s.v+=[(x+sx*a*k,y+sy*b*k,z+zz) for zz,k in((0,1),(h,top)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
        for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):s.f.append(tuple(i+j for j in q));s.m.append(s.mi(m))
    def beam(s,a,b,w,m):
        a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.cross(Vector((0,0,1)) if abs(d.z)<.95 else Vector((1,0,0))).normalized()*w/2;t=d.cross(u.normalized())*w/2;i=len(s.v)
        s.v+=[tuple(p+q) for p in(a,b) for q in(u+t,t-u,-u-t,u-t)]
        for q in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)):s.f.append(tuple(i+j for j in q));s.m.append(s.mi(m))
    def done(s):
        o=obj(s.name,s.v,s.f,M);[o.data.materials.append(m) for m in s.mats];o.data.polygons.foreach_set('material_index',s.m);x,y=xy(*s.at);o.location=(x,y,ground(x,y));o.data.update();return o
def lattice(b,prof,m,w,n=4,rot=math.pi/4):
    R=[[(r*math.cos(rot+k*math.tau/n),r*math.sin(rot+k*math.tau/n),z) for k in range(n)] for r,z in prof]
    for i in range(len(R)-1):
        for k in range(n):
            q=(k+1)%n;b.beam(R[i][k],R[i+1][k],w,m);b.beam(R[i+1][k],R[i+1][q],w*.7,m);b.beam(R[i][k],R[i+1][q],w*.6,m);b.beam(R[i][q],R[i+1][k],w*.6,m)
b=B('宇都宮タワー',(139.8859,36.5704));lattice(b,[(.13*(1-z/.62)+.03,z) for z in(0,.13,.26,.38)],red,.014);b.lathe([(.07,.38),(.12,.41),(.12,.47),(.07,.5)],glass,16);b.lathe([(.121,.43),(.123,.44),(.121,.45)],lamp,16);b.lathe([(.022,.5),(.012,.78)],white,8);b.done()
verm=mat('朱塗り',lin('#d8432b'),emit=.3);roof=mat('かわら',lin('#3d5a55'),emit=.1);wood=mat('木',lin('#8a6a4a'),emit=.1);fuji=mat('藤',lin('#a678e0'),emit=.6)
b=B('日光東照宮',(139.5992,36.7565))
for k in range(5):
    w=.2-.018*k;z=.03+.105*k;b.box((0,0,z),(w*.62,w*.62,.07),verm);b.box((0,0,z+.065),(w*1.45,w*1.45,.045),roof,.45)
b.box((0,0,0),(.24,.24,.03),slate);b.lathe([(.009,.55),(.006,.72)],lamp,6);b.done()
b=B('あしかがフラワーパーク',(139.5183,36.3152));b.lathe([(.018,0),(.016,.16)],wood,8);b.lathe([(.27,.12),(.3,.16),(.24,.23),(.12,.27),(.02,.28)],fuji,20)
for k in range(8):a=k*math.tau/8;b.box((.2*math.cos(a),.2*math.sin(a),0),(.012,.012,.14),wood)
b.done()
# ── 電車（長さ方向 = +y） ──
V=coll('車両');b=B('電車',(LON0,LAT0));bodym=mat('車体',(1,1,1),emit=1.2,rough=.35);win=mat('車窓',lin('#fff3cf'),emit=2.5);dark=mat('床下',lin('#1d2733'))
for i in range(3):
    y=(i-1)*.142;b.box((0,y,.012),(.082,.134,.03),bodym);b.box((0,y,.042),(.0835,.128,.02),win);b.box((0,y,.062),(.08,.134,.018),bodym,.86);b.box((0,y,0),(.05,.11,.012),dark)
tr=b.done();tr.location=(0,0,0);M.objects.unlink(tr);V.objects.link(tr)
# ── three.js へ ──
bpy.ops.object.select_all(action='DESELECT')
for c in(G,M,V):
    for o in c.objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=ROOT+'/web/scene.glb',export_format='GLB',use_selection=True,use_active_scene=True,export_apply=True,export_yup=True,export_animations=False)
bpy.ops.object.select_all(action='DESELECT');tr.hide_render=True;tr.hide_set(True)
# ── 路線 ──
R=coll('路線');sub={}
OP={'JR-East':'JR東日本','Tobu':'東武鉄道'}
def path(l):a=np.array(l['path'],dtype=np.float32).reshape(-1,3)/1000;return a
def poly(cu,a):s=cu.splines.new('POLY');s.points.add(len(a)-1);s.points.foreach_set('co',np.c_[a,np.ones(len(a),np.float32)].ravel());return s
ref=bpy.data.curves.new('線路の芯線','CURVE');ref.dimensions='3D'
for l in L:
    k=OP.get(l['op'],'LRT・第三セクター');sub.setdefault(k,None) or sub.__setitem__(k,coll(k,R));a=path(l);poly(ref,a)
    c=bpy.data.curves.new(l['name'],'CURVE');c.dimensions='3D';c.bevel_depth=.03;c.bevel_resolution=1;poly(c,a[::3] if (len(a)-1)%3==0 else np.r_[a[::3],a[-1:]]);c.materials.append(mat('線 '+l['name'],lin(lift(l['color'])),emit=.35));sub[k].objects.link(bpy.data.objects.new(l['name'],c))
refo=bpy.data.objects.new('線路の芯線',ref);V.objects.link(refo);refo.hide_render=True;refo.hide_set(True)
# ── 全列車：1区間=1点。時刻と位置を属性に持たせ、ジオメトリノードで動かす ──
raw=open(ROOT+'/data/trips.bin','rb').read();nt,np_=struct.unpack_from('<2I',raw);o=8;off=np.frombuffer(raw,'<u4',nt+1,o);o+=4*(nt+1);tt=np.frombuffer(raw,'<u2',np_,o).astype(np.float32)*2;o+=2*np_;ss=np.frombuffer(raw,'<u2',np_,o).astype(np.float32)/1000;o+=2*np_;ln=np.frombuffer(raw,'u1',nt,o)
last=np.zeros(np_,bool);last[off[1:]-1]=True;I=np.nonzero(~last)[0];own=np.repeat(ln,np.diff(off))[I]
keep=tt[I+1]>tt[I];I=I[keep];own=own[keep]
me=bpy.data.meshes.new('列車ダイヤ');me.vertices.add(len(I))
for n,a in(('t0',tt[I]),('t1',tt[I+1]),('s0',ss[I]),('s1',ss[I+1])):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a)
me.attributes.new('line','INT','POINT').data.foreach_set('value',own.astype(np.int32))
C=np.array([(*lin(lift(l['color'])),1) for l in L],np.float32);me.attributes.new('col','FLOAT_COLOR','POINT').data.foreach_set('color',C[own].ravel())
to=bpy.data.objects.new('列車ダイヤ',me);V.objects.link(to)
tm=bpy.data.materials.new('電車の色');tm.use_nodes=True;nt_=tm.node_tree;b=next(x for x in nt_.nodes if x.type=='BSDF_PRINCIPLED');at=nt_.nodes.new('ShaderNodeAttribute');at.attribute_type='INSTANCER';at.attribute_name='col';nt_.links.new(at.outputs['Color'],b.inputs['Base Color']);nt_.links.new(at.outputs['Color'],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=2.2
tr2=tr.copy();tr2.data=tr.data.copy();tr2.name='電車（色つき）';V.objects.link(tr2);tr2.data.materials[tr2.data.materials.find('車体')]=tm;tr2.hide_render=True;tr2.hide_set(True)
g=bpy.data.node_groups.new('時刻表どおりに走らせる','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');g.is_modifier=True
def nd(t,**k):
    n=g.nodes.new(t)
    for a,b in k.items():setattr(n,a,b)
    return n
lk=lambda a,b:g.links.new(a,b)
def mth(op,a,b=None,c=None):
    n=nd('ShaderNodeMath',operation=op)
    for i,x in enumerate((a,b,c)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:lk(x,n.inputs[i])
    return n.outputs[0]
def attr(n,t='FLOAT'):a=nd('GeometryNodeInputNamedAttribute',data_type=t);a.inputs['Name'].default_value=n;return next(s for s in a.outputs if s.enabled and s.name=='Attribute')
gi=nd('NodeGroupInput');go=nd('NodeGroupOutput');fr=nd('GeometryNodeInputSceneTime').outputs['Frame']
T=mth('MULTIPLY_ADD',mth('SUBTRACT',fr,1),86400/FRAMES,T0);t0,t1,s0,s1=map(attr,('t0','t1','s0','s1'))
sel=mth('MULTIPLY',mth('SUBTRACT',1,mth('GREATER_THAN',t0,T)),mth('GREATER_THAN',t1,T))
sp=nd('GeometryNodeSeparateGeometry',domain='POINT');lk(gi.outputs[0],sp.inputs[0]);lk(sel,sp.inputs['Selection'])
mr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');u=mth('DIVIDE',mth('SUBTRACT',T,t0),mth('SUBTRACT',t1,t0));lk(u,mr.inputs[0]);e=mth('ADD',mth('MULTIPLY',mr.outputs[0],.45),mth('MULTIPLY',u,.55));s=mth('MULTIPLY_ADD',mth('SUBTRACT',s1,s0),e,s0)
oi=nd('GeometryNodeObjectInfo',transform_space='ORIGINAL');oi.inputs['Object'].default_value=refo
sc=nd('GeometryNodeSampleCurve',mode='LENGTH',data_type='FLOAT_VECTOR');lk(oi.outputs['Geometry'],sc.inputs['Curves']);lk(s,sc.inputs['Length']);lk(attr('line','INT'),sc.inputs['Curve Index'])
setp=nd('GeometryNodeSetPosition');lk(sp.outputs[0],setp.inputs['Geometry']);cr=nd('ShaderNodeVectorMath',operation='CROSS_PRODUCT');lk(sc.outputs['Tangent'],cr.inputs[0]);cr.inputs[1].default_value=(0,0,1)
sg=mth('MULTIPLY',mth('SIGN',mth('SUBTRACT',s1,s0)),-.045);sl=nd('ShaderNodeVectorMath',operation='SCALE');lk(cr.outputs[0],sl.inputs[0]);lk(sg,sl.inputs['Scale']);ad=nd('ShaderNodeVectorMath',operation='ADD');lk(sl.outputs[0],ad.inputs[0]);lk(sc.outputs['Position'],ad.inputs[1]);a2=nd('ShaderNodeVectorMath',operation='ADD');lk(ad.outputs[0],a2.inputs[0]);a2.inputs[1].default_value=(0,0,.03);lk(a2.outputs[0],setp.inputs['Position'])
al=nd('FunctionNodeAlignRotationToVector',axis='Y');lk(sc.outputs['Tangent'],al.inputs['Vector'])
ti=nd('GeometryNodeObjectInfo',transform_space='ORIGINAL');ti.inputs['Object'].default_value=tr2;ti.inputs['As Instance'].default_value=True
io=nd('GeometryNodeInstanceOnPoints');lk(setp.outputs[0],io.inputs['Points']);lk(ti.outputs['Geometry'],io.inputs['Instance']);lk(al.outputs[0],io.inputs['Rotation']);io.inputs['Scale'].default_value=(1.5,1.2,1.5);lk(io.outputs[0],go.inputs[0])
to.modifiers.new('時刻表どおりに走らせる','NODES').node_group=g
# ── 時間・カメラ・光 ──
S.frame_start=1;S.frame_end=FRAMES;S.render.fps=FPS;S.render.resolution_x=1920;S.render.resolution_y=1080
for k in range(24):S.timeline_markers.new('%02d:00'%((4+k)%24),frame=1+round(k*FRAMES/24))
cam=bpy.data.objects.new('カメラ',bpy.data.cameras.new('カメラ'));S.collection.objects.link(cam);S.camera=cam;cam.data.lens=35;cam.data.clip_end=300;cam.data.clip_start=.05
tg=bpy.data.objects.new('カメラの注視点',None);S.collection.objects.link(tg);k=cam.constraints.new('TRACK_TO');k.target=tg;k.track_axis='TRACK_NEGATIVE_Z';k.up_axis='UP_Y'
for fr_,p,q in((1,(0,-36,32),(0,-1,0)),(720,(-2,-15,8),(1,-4,0)),(1440,(5,-3,6),(-6,5,.3)),(2160,(12,-20,14),(0,0,0)),(FRAMES,(0,-36,32),(0,-1,0))):
    cam.location=p;cam.keyframe_insert('location',frame=fr_);tg.location=q;tg.keyframe_insert('location',frame=fr_)
sun=bpy.data.objects.new('太陽',bpy.data.lights.new('太陽','SUN'));S.collection.objects.link(sun);sun.rotation_euler=(.7,.3,.5)
w=bpy.data.worlds.new('空');S.world=w;w.use_nodes=True;bg=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND')
night,day=(.004,.008,.022,1),(.05,.1,.17,1)
for hr,d in((4,0),(5,.15),(7,1),(16,1),(18.5,.15),(19.5,0),(28,0)):
    fr_=1+(hr-4)/24*FRAMES;sun.data.energy=.25+2.2*d;sun.data.keyframe_insert('energy',frame=fr_);bg.inputs[0].default_value=[a*(1-d)+b_*d for a,b_ in zip(night,day)];bg.inputs[0].keyframe_insert('default_value',frame=fr_)
S.render.engine='BLENDER_EEVEE';S.view_settings.view_transform='AgX';S.frame_set(720)
STATS=dict(segments=len(I),lines=len(L),glb=os.path.getsize(ROOT+'/web/scene.glb'),objects=len(S.objects))
