import bpy,math,random,sys
from mathutils import Vector,Matrix
from math import pi,sin,cos
D=bpy.data
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.world=D.worlds.new('w');return s
def ntree(m):
    m.use_nodes=True;return m.node_tree
def world(c,k):
    w=bpy.context.scene.world;t=ntree(w);b=t.nodes.get('Background') or t.nodes.new('ShaderNodeBackground')
    o=t.nodes.get('World Output') or t.nodes.new('ShaderNodeOutputWorld');t.links.new(b.outputs[0],o.inputs[0]);b.inputs[0].default_value=(*c,1);b.inputs[1].default_value=k
class Mat:
    def __init__(s,name,color=(.8,.8,.8),metal=0,rough=.5,**k):
        s.m=D.materials.new(name);s.t=ntree(s.m);s.p=s.t.nodes['Principled BSDF'];s.set('Base Color',(*color,1));s.set('Metallic',metal);s.set('Roughness',rough)
        for a,b in k.items():s.set(a.replace('_',' '),b)
    def set(s,i,v):s.p.inputs[i].default_value=v
    def n(s,typ,**k):
        x=s.t.nodes.new('ShaderNode'+typ)
        for a,b in k.items():
            if a.startswith('i_'):
                q=a[2:];x.inputs[int(q) if q.isdigit() else q.replace('_',' ')].default_value=b
            else:setattr(x,a,b)
        return x
    def l(s,a,b):s.t.links.new(a,b)
    def to(s,o,i):s.l(o,s.p.inputs[i])
    def ramp(s,src,stops,interp='LINEAR'):
        r=s.n('ValToRGB');e=r.color_ramp;e.interpolation=interp
        while len(e.elements)<len(stops):e.elements.new(.5)
        for x,(p,c) in zip(e.elements,stops):x.position=p;x.color=(*c,1) if len(c)==3 else c
        s.l(src,r.inputs[0]);return r.outputs[0]
    def coord(s,scale=(1,1,1),kind='Object',rot=(0,0,0),loc=(0,0,0)):
        c=s.n('TexCoord');m=s.n('Mapping');m.inputs['Scale'].default_value=scale;m.inputs['Rotation'].default_value=rot;m.inputs['Location'].default_value=loc;s.l(c.outputs[kind],m.inputs[0]);return m.outputs[0]
    def noise(s,v,scale,detail=6,dist=0,rough=.55):
        x=s.n('TexNoise');x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;x.inputs['Distortion'].default_value=dist;x.inputs['Roughness'].default_value=rough;s.l(v,x.inputs['Vector']);return x.outputs[0]
    def bump(s,h,strength,dist=.001):
        b=s.n('Bump');b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=dist;s.l(h,b.inputs['Height']);s.to(b.outputs[0],'Normal');return b
def srgb(h):
    return tuple(((c/12.92) if c<=.04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2],16)/255 for i in(0,2,4)))
def brushed(name,color,rough=.24,axis='z',amt=.12):
    m=Mat(name,color,1,rough);sc={'z':(700,700,2.5),'x':(2.5,700,700),'y':(700,2.5,700)}[axis]
    f=m.noise(m.coord(sc),1,3);mr=m.n('MapRange');mr.inputs[3].default_value=rough-.035;mr.inputs[4].default_value=rough+.06;m.l(f,mr.inputs[0])
    sm=m.noise(m.coord((1,1,1)),2.2,5,.4);mm=m.n('Math',operation='MULTIPLY_ADD');mm.inputs[1].default_value=.09;m.l(sm,mm.inputs[0]);m.l(mr.outputs[0],mm.inputs[2]);m.to(mm.outputs[0],'Roughness')
    m.bump(f,amt,.0004);return m.m
def marble(name,base,vein,scale=1,rough=.12,tile=None,sharp=.03):
    m=Mat(name,base,0,rough,Coat_Weight=.25,Coat_Roughness=.03);v=m.coord((1,1,1))
    def veins(sc,w,dist):
        n=m.noise(v,sc,12,dist,.6);a=m.n('Math',operation='SUBTRACT');a.inputs[1].default_value=.5;m.l(n,a.inputs[0]);b=m.n('Math',operation='ABSOLUTE');m.l(a.outputs[0],b.inputs[0]);return m.ramp(b.outputs[0],[(0,(1,1,1)),(w*.35,(.45,.45,.45)),(w,(0,0,0))])
    A=veins(.7*scale,sharp,1.4);B=veins(1.9*scale,sharp*.6,2.2);cl=m.ramp(m.noise(v,.9*scale,8,.8),[(.35,tuple(x*.86 for x in base)),(.7,base)])
    def mix(fac,k,c1,c2):
        x=m.n('Mix',data_type='RGBA');mu=m.n('Math',operation='MULTIPLY');mu.inputs[1].default_value=k;m.l(fac,mu.inputs[0]);m.l(mu.outputs[0],x.inputs[0]);m.l(c1,x.inputs[6]);x.inputs[7].default_value=(*c2,1);return x.outputs[2]
    c=mix(B,.35,mix(A,.7,cl,vein),vein)
    if tile:
        br=m.n('TexBrick');br.offset=tile[2];br.inputs['Scale'].default_value=1;br.inputs['Mortar Size'].default_value=.0022;br.inputs['Mortar Smooth'].default_value=.0;br.inputs['Brick Width'].default_value=tile[0];br.inputs['Row Height'].default_value=tile[1]
        m.l(m.coord((1,1,1),rot=tile[3] if len(tile)>3 else (0,0,0)),br.inputs[0]);c=mix(br.outputs[1],.75,c,tuple(x*.25 for x in base));inv=m.n('Math',operation='SUBTRACT');inv.inputs[0].default_value=1;m.l(br.outputs[1],inv.inputs[1]);m.bump(inv.outputs[0],.5,.002)
    m.to(c,'Base Color');return m.m
def emit(name,c,k):
    m=Mat(name,(0,0,0));m.set('Emission Color',(*c,1));m.set('Emission Strength',k);return m.m
def add(o,mat=None,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if mat:o.data.materials.append(mat)
    if parent:o.parent=parent
    return o
def bevel(o,w,seg=3):
    b=o.modifiers.new('b','BEVEL');b.width=w;b.segments=seg;b.limit_method='ANGLE';b.harden_normals=True
    for p in o.data.polygons:p.use_smooth=True
    return o
def box(c,s,mat,bv=.002,rot=None,parent=None):
    x,y,z=(a/2 for a in s);v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    me=D.meshes.new('box');me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);o=add(D.objects.new('box',me),mat,parent);o.location=c
    if rot:o.rotation_euler=rot
    if bv:bevel(o,min(bv,min(s)*.45))
    return o
def lathe(prof,mat,axis='x',loc=(0,0,0),n=160,parent=None,bv=0,smooth=35):
    # prof: (yarıçap, eksen konumu)
    v=[];f=[];k=len(prof)
    for i in range(n):
        a=2*pi*i/n
        for r,h in prof:
            p=(h,r*cos(a),r*sin(a));v.append(p if axis=='x' else (p[1],p[2],p[0]) if axis=='z' else (p[1],p[0],p[2]))
    for i in range(n):
        for j in range(k-1):
            q=(i*k+j,i*k+j+1,((i+1)%n)*k+j+1,((i+1)%n)*k+j);f.append(q)
    me=D.meshes.new('l');me.from_pydata(v,[],f);me.validate();o=add(D.objects.new('l',me),mat,parent);o.location=loc
    import bmesh;b=bmesh.new();b.from_mesh(me);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
    for p in me.polygons:p.use_smooth=True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    if bv:bevel(o,bv,2)
    return o
def cyl(r,h,mat,axis='x',loc=(0,0,0),n=64,bv=.001,parent=None):return lathe([(0,-h/2),(r-bv,-h/2),(r,-h/2+bv),(r,h/2-bv),(r-bv,h/2),(0,h/2)],mat,axis,loc,n,parent)
def curve(polys,mat,extrude=0,bev=0,seg=4,parent=None):
    # düzlemsel şekiller (delikler ayrı poligon)
    c=D.curves.new('c','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=extrude;c.bevel_depth=bev;c.bevel_resolution=seg;c.offset=-bev
    for pts in polys:
        s=c.splines.new('POLY');s.points.add(len(pts)-1)
        for p,q in zip(s.points,pts):p.co=(q[0],q[1],0,1)
        s.use_cyclic_u=True
    return add(D.objects.new('c',c),mat,parent)
def tube(pts,r,mat,res=3,parent=None,cyc=False):
    c=D.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=res;s=c.splines.new('POLY');s.points.add(len(pts)-1);s.use_cyclic_u=cyc;s.use_smooth=True
    for p,q in zip(s.points,pts):p.co=(*q,1)
    return add(D.objects.new('t',c),mat,parent)
def area(loc,target,size,power,color=(1,1,1),spread=180,vis=True):
    l=D.lights.new('a','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=power;l.color=color;l.spread=math.radians(spread);o=add(D.objects.new('a',l));o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=vis;return o
def camera(loc,target,lens=35,focus=None,f=2.8):
    c=D.cameras.new('c');c.lens=lens;o=add(D.objects.new('c',c));o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.clip_start=.01
    if focus:c.dof.use_dof=True;c.dof.focus_distance=(Vector(focus)-Vector(loc)).length;c.dof.aperture_fstop=f
    bpy.context.scene.camera=o;return o
def render(out,w=1920,h=1080,spp=128,exposure=0,look='AgX - Medium High Contrast',view='AgX'):
    s=bpy.context.scene;r=s.render;r.resolution_x,r.resolution_y=w,h;r.resolution_percentage=100;r.image_settings.file_format='PNG';r.filepath=out
    c=s.cycles;c.device='CPU';c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=10;c.glossy_bounces=6;c.diffuse_bounces=4;c.transmission_bounces=8;c.sample_clamp_indirect=6;c.caustics_reflective=False;c.caustics_refractive=False
    s.view_settings.view_transform=view
    if view=='AgX':s.view_settings.look=look
    s.view_settings.exposure=exposure;bpy.ops.render.render(write_still=True)
# --- Logo (özgün 400x111 px koordinatları)
def _bez(a,b,c,d,n=24):return [tuple((1-t)**3*a[i]+3*(1-t)**2*t*b[i]+3*(1-t)*t*t*c[i]+t**3*d[i] for i in(0,1)) for t in [(k+1)/n for k in range(n)]]
def _path(s,*q):
    P=[s]
    for x in q:P+=[x[0]] if len(x)==1 else _bez(P[-1],*x)
    return [(125+x/6,15+y/6) for x,y in P]
BLUE=[(11.2,0),(100.5,0),(79,22.4),(33.2,22.4),(33.2,88.5),(44,88.5),(22.3,110.5),(.5,88.5),(11.2,88.5)]
ROSE=[(107,0),(129,22.4),(118.4,22.4),(118.4,110.7),(28.5,110.7),(50.3,88.4),(96,88.4),(96,22.4),(85,22.4)]
LA=_path((45,433),[(245,92)],[(262,63),(280,50),(302,50)],[(325,50),(344,63),(360,92)],[(552,433)],[(470,433)],[(410,326)],[(228,326)],[(265,262)],[(366,262)],[(300,152)],[(132,433)])
def LS(d):
    f=lambda x,y:(x+d,y);return _path(f(990,53),[f(690,53)],[f(628,53),f(585,100),f(585,158)],[f(585,216),f(628,263),f(690,263)],[f(890,263)],[f(930,263),f(957,287),f(957,316)],[f(957,345),f(930,368),f(890,368)],[f(593,368)],[f(593,433)],[f(900,433)],[f(968,433),f(1013,380),f(1013,318)],[f(1013,250),f(955,197),f(880,197)],[f(700,197)],[f(674,197),f(658,180),f(658,158)],[f(658,136),f(674,119),f(700,119)],[f(990,119)])
LI=[_path((1086,a),[(1155,a)],[(1155,b)],[(1086,b)]) for a,b in((53,121),(149,433))]
def grad(name,stops,p0,p1,rough=.2,metal=.6):
    m=Mat(name,(1,1,1),metal,rough,Coat_Weight=.6,Coat_Roughness=.06);c=m.n('TexCoord');v=m.n('VectorMath',operation='DOT_PRODUCT');a=Vector((p0[0]-200,55.5-p0[1],0));b=Vector((p1[0]-200,55.5-p1[1],0));d=b-a;v.inputs[1].default_value=d/d.length_squared;m.l(c.outputs['Object'],v.inputs[0])
    s=m.n('Math',operation='SUBTRACT');s.inputs[1].default_value=a.dot(d)/d.length_squared;m.l(v.outputs['Value'],s.inputs[0]);m.to(m.ramp(s.outputs[0],[(k,srgb(h)) for k,h in stops]),'Base Color');return m.m
def logo(width,center,depth=6,parent=None):
    """Duvar düzleminde (xz) logo; -y yönüne bakar."""
    e=add(D.objects.new('logo',None));k=width/400;e.scale=(k,k,k);e.location=center;e.rotation_euler=(pi/2,0,0)
    mb=grad('lb',[(0,'4a76a4'),(.16,'5a7cab'),(.36,'b4c0dc'),(.5,'7b92bb'),(.66,'3f6ea3'),(.85,'35587f'),(1,'2b3e58')],(12,0),(44,111));mr=grad('lr',[(0,'a38a80'),(.22,'cbb5ac'),(.45,'f0e6e2'),(.68,'e6d8d2'),(.8,'c9b5ac'),(1,'f0e8e4')],(118,0),(80,111));mw=grad('lw',[(0,'3f70a3'),(.2,'4b7aab'),(.38,'a3b2d6'),(.6,'4a74a8'),(.612,'26384f'),(1,'3f74aa')],(0,24),(0,87))
    U=lambda P:[(x-200,55.5-y) for x,y in P];o=[]
    for P,m in((BLUE,mb),(ROSE,mr),(LA,mw),(LS(0),mw),(LI[0],mw),(LI[1],mw),(LS(635),mw)):
        q=curve([U(P)],m,depth/2-.7,.7,5,e);q.location=(0,0,depth/2+1.5);o.append(q)
    fr=brushed('lf',srgb('a88f84'),.25);dm=grad('ld',[(0,'a8958b'),(1,'f3ece8')],(0,34),(0,80),.24);at=lambda x0,x1,y0,y1,z,d,m,bv=.25:box(((x0+x1)/2-200,55.5-(y0+y1)/2,z),(x1-x0,y1-y0,d),m,bv,None,e)
    for a in((44,85.5,32.5,34.6),(44,85.5,81,83),(44,45.4,32.5,83),(84.1,85.5,32.5,83)):at(*a,2,4,fr)
    for a in((45.4,64.6),(64.9,84.1)):q=at(*a,34.6,81,1.2,1.6,None);q.data.materials.clear();q.data.materials.append(doorgrad())
    at(58.5,70.5,27.3,31.3,1.5,2.4,fr);at(59.3,69.7,28,30.6,2.8,.4,emit('le',(.12,.35,1),2),0)
    at(88,92.6,41.5,69.7,1.5,2.4,fr);bl=Mat('lbt',srgb('2f62a5'),.3,.3).m;at(89.4,91.2,44,48,2.8,.5,bl)
    for i in range(5):at(89.6,91,50+i*2.2,51.3+i*2.2,2.8,.5,bl)
    return e
def doorgrad():
    m=D.materials.get('dg')
    if m:return m
    m=Mat('dg',(1,1,1),.6,.25);c=m.n('TexCoord');s=m.n('SeparateXYZ');m.l(c.outputs['Generated'],s.inputs[0]);m.to(m.ramp(s.outputs[1],[(0,srgb('f3ece8')),(1,srgb('a8958b'))]),'Base Color');return m.m
