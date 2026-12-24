import sys,os,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import fizik as F,zaman as Z
from bpy_extras.object_utils import world_to_camera_view
s=reset();random.seed(4)
CH=(.86,.74,.64);STEEL=(.62,.63,.65);V3=Vector
E=lambda n,loc=(0,0,0),p=None:(lambda o:(setattr(o,'location',loc),o)[1])(add(D.objects.new(n,None),None,p))
# malzemeler
bp=Mat('boya',srgb('1c4f8e'),0,.42,Coat_Weight=.35,Coat_Roughness=.16);bp.bump(bp.noise(bp.coord(),420,2),.1,.0004);blue=bp.m
turned=Mat('torna',(.60,.61,.63),1,.2);turned.bump(turned.noise(turned.coord((900,1,1)),1,2),.1,.0003);turned=turned.m
cast=Mat('dokum',(.17,.18,.20),.85,.45);cast.bump(cast.noise(cast.coord(),160,6),.35,.001);cast=cast.m
bolt=Mat('civata',(.55,.55,.56),1,.24).m;chrome=Mat('krom',(.8,.8,.82),1,.1).m
rose=brushed('gul',(.80,.62,.52),.25,'x');panel=brushed('panel',(.74,.62,.52),.3,'z',.12);door=brushed('kapi',(.80,.69,.60),.27,'z',.16);frm=brushed('kasa',CH,.2);st=brushed('celik',STEEL,.22)
galv=Mat('galvaniz',(.46,.48,.50),.9,.38);galv.to(galv.ramp(galv.noise(galv.coord(),45,4),[(.35,(.34,.36,.38)),(.65,(.52,.54,.56))]),'Base Color');galv=galv.m
railm=brushed('ray',(.60,.61,.62),.16,'z',.12);dark=Mat('koyu',(.012,.013,.015),0,.35).m;rub=Mat('kaucuk',(.012,.012,.014),0,.5).m
beam=Mat('kiris',(.05,.055,.062),.2,.42);beam.bump(beam.noise(beam.coord(),300,3),.12,.0004);beam=beam.m
conc=Mat('beton',(.3,.3,.3),0,.75);conc.to(conc.ramp(conc.noise(conc.coord(),1.6,10,.4),[(.3,(.25,.25,.25)),(.7,(.36,.355,.345))]),'Base Color');conc.bump(conc.noise(conc.coord(),35,9),.3,.003);conc=conc.m
cut=Mat('kesit',(.05,.10,.17),0,.7).m;iron=Mat('pik',(.10,.11,.13),.6,.5);iron.bump(iron.noise(iron.coord(),120,6),.4,.0012);iron=iron.m
yel=Mat('sari',(.75,.42,.02),0,.4).m;stone=marble('kzemin',(.55,.50,.45),(.2,.15,.11),2.4,.12,None,.03)
wallm=marble('duvar',(.80,.77,.72),(.50,.41,.33),.9,.16,(1.6,.95,.5,(pi/2,0,0)),.02);flo=marble('zemin',(.018,.02,.024),(.30,.27,.23),.75,.06,(1.2,1.2,0),.009);ceil=Mat('tavan',(.75,.73,.70),0,.8).m
rm=Mat('halat',(.46,.45,.43),1,.33);rm.to(rm.ramp(rm.noise(rm.coord(),240,3),[(.3,(.22,.21,.2)),(.7,(.58,.57,.55))]),'Base Color');ropeM=rm.m
def hexb(p,r=.007,h=.008,parent=None,axis='x'):lathe([(0,-h/2),(r*.86,-h/2),(r,-h/2+.0012),(r,h/2),(0,h/2)],bolt,axis,p,6,None,0,10).parent=parent
def channel(c,L,axis,mat,parent,w=.10,d=.05,t=.008): # U profil
    x,y,z=c
    if axis=='z':box((x,y,z),(t,w,L),mat,.002,None,parent);[box((x,y+q*(w/2-t/2),z),(d,t,L),mat,.002,None,parent) for q in(-1,1)]
    else:box((x,y,z),(L,t,w),mat,.002,None,parent);[box((x,y,z+q*(w/2-t/2)),(L,d,t),mat,.002,None,parent) for q in(-1,1)]
SH={} # sahneye özel görünürlük
def only(o,*shots):SH.setdefault(o.name,set()).update(shots);return o
def grab(f,*shots):
    a=set(D.objects.keys());r=f()
    for n in set(D.objects.keys())-a:only(D.objects[n],*shots)
    return r
ALLT=['kesit','ustten','aski','fren','sonuc']
# --- Kuyu (kesit: sağ duvar açık)
XI,YF,YB,TOP=.95,-.92,1.25,19.9
box((-XI-.1,(YF+YB)/2,9.0),(.2,YB-YF+.4,21.79),conc,0);box((0,YB+.1,9.0),(2*XI,.2,21.79),conc,0);box((0,(YF+YB)/2,-1.7),(2*XI+.4,YB-YF+.4,.4),conc,0)
OW,OH=.47,2.13
for i in range(6):
    z=i*3.2;zt=TOP if i==5 else z+3.2
    for q in(-1,1):box((q*(XI+OW)/2,YF-.1,(z+zt)/2-(.0)),(XI-OW,.2,zt-z),conc,0)
    box((0,YF-.1,(z+OH+zt)/2),(2*OW,.2,zt-z-OH),conc,0)
    box((0,YF-1.3,z-.11),(2*XI+.4,2.2,.2),conc,0);box((0,YF-1.3,z-.006),(2*XI+.4,2.2,.012),flo,0)
    for q in(-1,1):box((q*(OW-.005),YF-.11,z+OH/2),(.03,.24,OH),frm,.002)
    box((0,YF-.11,z+OH-.015),(2*OW,.24,.03),frm,.002);box((0,-.865,z-.02),(1.7,.07,.035),st,.002);box((0,-.87,z+OH+.12),(1.75,.06,.2),galv,.003)
box((0,YF-.1,-.86),(2*XI,.2,1.7),conc,0)
grab(lambda:[box((XI+.1,YF-.1,9.0),(.2,.2,21.79),cut,0),box((XI+.1,YB+.1,9.0),(.2,.2,21.79),cut,0)],'kesit')
# raylar: T profil + konsollar
def rail(x,y,q,w=.089,h=.062,t=.016):
    box((x+q*(h/2),y,9.1),(h,t,21.1),railm,.001);box((x+q*(h+.006),y,9.1),(.012,w,21.1),railm,.001)
for q in(-1,1):
    rail(q*.655,0,q);rail(q*.515,1.0,q,.07,.05,.01)
    for k in range(9):
        z=-1+k*2.45;box((q*.84,0,z),(.2,.14,.012),galv,.002);box((q*.74,0,z),(.012,.16,.09),galv,.002);box((q*(XI-.006),0,z+.03),(.012,.2,.14),galv,.002)
        for e in(-.055,.055):hexb((q*.728,e,z),.008,.012)
        box((q*.575,1.1,z),(.09,.24,.012),galv,.002)
for k in range(7):box((-XI+.03,-.62,.6+k*3.2),(.05,.07,.6),emit('kl%d'%k,(.85,.92,1),14),.004)
# tamponlar (hidrolik)
def buffer(x,y,z1,mv=None):
    h=z1+1.5;box((x,y,-1.49),(.24,.24,.02),beam,.002);cyl(.065,h*.6,blue,'z',(x,y,-1.5+h*.3),48,.004);cyl(.036,h*.5,chrome,'z',(x,y,z1-h*.25-.03),48,.002,mv);return cyl(.06,.03,rub,'z',(x,y,z1-.015),48,.005,mv)
buffer(0,0,-.60);cwb=E('cwb');buffer(0,1.0,-.90,cwb)
# --- Kabin
car=E('car');W2=.57
box((0,0,-.07),(1.18,1.46,.12),beam,.004,None,car);box((0,0,-.005),(1.1,1.4,.01),stone,0,None,car)
for q in(-1,1):
    for i in range(3):box((q*W2,-.45+i*.46,1.12),(.03,.452,2.22),panel,.003,None,car)
    box((q*.505,-.70,1.12),(.13,.03,2.22),panel,.002,None,car);tube([(q*.50,-.5,.95),(q*.50,.62,.95)],.016,st,5,car)
for i in range(3):box(((i-1)*.37,.70,1.12),(.362,.03,2.22),panel if i!=1 else Mat('ayna',(.93,.94,.95),1,.015).m,.003,None,car)
box((0,0,2.27),(1.18,1.44,.06),galv,.002,None,car);box((0,0,2.235),(.75,.95,.012),emit('kled',(1,.88,.74),11),0,None,car)
box((0,-.70,2.19),(1.0,.03,.1),panel,.002,None,car);box((0,-.775,-.02),(1.3,.07,.035),st,.002,None,car);box((0,-.807,-.46),(.9,.004,.76),galv,.001,None,car) # eşik + etek sacı
for q in(-1,1):channel((q*.622,0,1.18),3.1,'z',blue,car,.16,.05)
for e in(-.07,.07):box((0,e,2.62),(1.29,.012,.16),blue,.003,None,car);box((0,e,-.24),(1.29,.012,.16),blue,.003,None,car)
for q in(-1,1):
    for z in(2.76,-.72): # kılavuz patenler
        box((q*.63,0,z),(.03,.15,.12),galv,.004,None,car)
        for e in(-1,1):box((q*.672,e*.0225,z),(.055,.028,.11),beam,.004,None,car);box((q*.68,e*.0105,z),(.045,.004,.12),yel,.0005,None,car)
        for e in(-.05,.05):hexb((q*.655,e,z+.035),.007,.01,car)
# kapı operatörü ve üst donanım
box((0,-.78,2.34),(1.3,.05,.2),galv,.003,None,car);cyl(.05,.09,dark,'y',(.38,-.70,2.37),40,.004,car);cyl(.03,.03,rub,'y',(.38,-.82,2.37),32,.002,car);cyl(.03,.03,rub,'y',(-.5,-.82,2.37),32,.002,car);[box((-.06,-.82,2.37+q*.03),(.88,.012,.004),rub,0,None,car) for q in(-1,1)]
box((-.3,.35,2.38),(.34,.24,.16),galv,.006,None,car);box((.3,.38,2.33),(.10,.10,.06),emit('acil',(1,.8,.5),1),.004,None,car)
def bal():
    for x,y in((-.55,.62),(.55,.62),(-.55,-.2),(.55,-.2)):box((x,y,2.72),(.03,.03,.84),yel,.003,None,car)
    for z in(2.75,3.13):box((0,.62,z),(1.13,.028,.028),yel,.003,None,car);[box((q*.55,.21,z),(.028,.85,.028),yel,.003,None,car) for q in(-1,1)]
bal()
# askı plakası, halat soketleri ve yaylar
box((0,0,2.71),(.2,.16,.02),beam,.003,None,car);SOCK=2.95
for i in range(5):
    x=(i-2)*.02;off=.028*(1 if i%2 else -1);z=2.72+(0 if i%2 else .0)
    cyl(.0045,.20,bolt,'z',(x,0,2.80),16,.0005,car);tube([(x+.0085*cos(k*.5),.0085*sin(k*.5),2.725+k*.0011) for k in range(90)],.0014,chrome,2,car)
    lathe([(0,2.86),(.0065,2.86),(.0088,2.90),(.0062,SOCK),(0,SOCK)],chrome,'z',(x,0,0),24,car)
# güvenlik tertibatı (kaymalı): gövde + iki kama
wed=[]
for q in(-1,1):
    for e in(-1,1):
        box((q*.68,e*.062,-.36),(.075,.03,.20),rose,.005,None,car);w=box((0,0,0),(.05,.030,.13),turned,.003,None,car);wed.append((w,q,e))
        for z in(-.30,-.42):hexb((q*.722,e*.062,z),.009,.012,car)
    box((q*.632,0,-.36),(.02,.155,.20),rose,.004,None,car)
for q in(-1,1):box((q*.622,0,-.52),(.012,.13,.5),galv,.002,None,car)
lever=E('lever',(.60,.10,-.30),car);box((.12,.075,0),(.26,.02,.022),yel,.003,None,lever);cyl(.018,.05,chrome,'y',(0,.075,0),32,.002,lever)
# test ağırlıkları 25x25 kg
for i in range(5):
    for k in range(5):
        o=box((-.3+i*.15,.38,.057+k*.112),(.125,.24,.108),iron,.006,None,car)
        if k==4:box((-.3+i*.15,.38,.057+k*.112+.055),(.03,.10,.008),yel,.002,None,car)
# kapılar
DR=.4;cd=[box((0,-.775,1.06),(.448,.03,2.1),door,.003,None,car) for q in(-1,1)];ld={}
for o,q in zip(cd,(-1,1)):[cyl(.022,.012,rub,'y',(e,-.0,1.12),24,.002,o) for e in(-.13,.13)];box((0,0,1.08),(.36,.006,.08),galv,.001,None,o)
for i in range(6):ld[i]=[box((q*.225,-.875,i*3.2+1.065),(.448,.032,2.12),door,.003) for q in(-1,1)]
# --- Karşı ağırlık
cw=E('cw')
for q in(-1,1):channel((q*.465,1.0,1.3),2.6,'z',beam,cw,.15,.05);[box((q*.512,1.0,z),(.05,.05,.1),galv,.004,None,cw) for z in(.06,2.54)]
for z in(.04,2.56):box((0,1.0,z),(.93,.15,.09),beam,.004,None,cw)
for i in range(16):box((0,1.0,.085+.04+i*.08),(.88,.143,.077),blue if i%4==3 else iron,.004,None,cw)
for i in range(5):x=(i-2)*.02;cyl(.0045,.18,bolt,'z',(x,1.0,2.68),16,.0005,cw);lathe([(0,2.76),(.0065,2.76),(.0088,2.80),(.0062,2.85),(0,2.85)],chrome,'z',(x,1.0,0),24,cw)
# --- Makine dairesi (kasnak merkezi y=.2, z=21.25)
M0=V3((0,.4,20.1));mc=V3((0,.2,21.25));DC=V3((0,.8,20.45))
box((1,.6,20.0),(6.2,6.0,.2),conc,0);mw=Mat('mduvar',(.16,.20,.26),0,.6).m
grab(lambda:[box((1,3.65,21.6),(6.4,.1,3.2),mw,0),box((4.15,.6,21.6),(.1,6,3.2),mw,0)],'makine','kasnak','regulator')
for y in(0,1.0):box((0,y,20.105),(.24,.16,.012),yel,.002)
rot=E('rot',mc);R=F.R;pr=[(.05,-.075),(R+.022,-.075),(R+.022,-.062)]
for i in range(5):
    z=(i-2)*.02;pr.append((R+.002,z-.0072));pr+=[(R+.002-sin(pi*k/8)*.0056,z-cos(pi*k/8)*.0056) for k in range(9)];pr.append((R+.002,z+.0072))
pr+=[(R+.022,.062),(R+.022,.075),(.165,.075),(.162,.05),(.075,.05),(.07,.085),(0,.085)];lathe([(r,-x) for r,x in pr][::-1],turned,'x',(0,0,0),256,rot,0,30)
fc=curve([[(.16*cos(a*pi/64),.16*sin(a*pi/64)) for a in range(128)]]+[[(.113*cos(j*pi/3)+.03*cos(a*pi/24),.113*sin(j*pi/3)+.03*sin(a*pi/24)) for a in range(48)] for j in range(6)],rose,.006,.0025,4,rot);fc.rotation_euler=(pi/2,0,pi/2);fc.location=(-.062,0,0)
cyl(.062,.05,chrome,'x',(-.09,0,0),96,.004,rot)
for n,r,x,b in((12,.19,-.079,.0065),(6,.14,-.074,.0075),(6,.043,-.117,.006)):
    for i in range(n):a=2*pi*i/n+.26;hexb((x,r*cos(a),r*sin(a)),b,.008,rot)
lathe([(.09,.60),(.285,.60),(.285,.618),(.09,.618)],turned,'x',(0,0,0),160,rot,.001)
for i in range(24):a=i*pi/12;cyl(.010,.0195,dark,'x',(.609,.235*cos(a),.235*sin(a)),20,.0004,rot)
lathe([(0,.10),(.235,.10),(.262,.115),(.262,.16),(.248,.165),(.248,.50),(.262,.505),(.262,.55),(.235,.575),(.12,.585),(0,.585)],blue,'x',mc,160,None,.002)
for i in range(48):
    a=2*pi*i/48
    if not -2.2<math.atan2(sin(a),cos(a))<-.95:box(mc+V3((.333,.262*cos(a),.262*sin(a))),(.325,.034,.006),blue,.002,(a,0,0))
for i in range(16):a=i*pi/8;hexb(mc+V3((.107,.249*cos(a),.249*sin(a))),.0065,.008)
pads=[]
for a in(.75,2.4):
    c=E('kal',mc);c.rotation_euler=(a,0,0);box((.609,.30,0),(.12,.05,.16),cast,.008,None,c)
    for q in(-1,1):
        p=box((.609+q*.045,.262,0),(.03,.08,.13),cast,.006,None,c);pads.append((p,q))
        cyl(.03,.03,rose,'x',(.609+q*.075,.262,0),48,.003,c)
box(mc+V3((.33,0,.30)),(.19,.13,.085),blue,.008)
for k in(-.05,.05):cyl(.014,.03,bolt,'y',mc+V3((.33+k,-.08,.30)),6,.001);tube([mc+V3((.33+k*(1-.3*t),-.09-.30*min(1,(3*t)**.6),.30-1.42*max(0,t-.06)**1.15)) for t in [j/60 for j in range(61)]],.009,rub,5)
drot=E('drot',DC);lathe([(.03,-.05),(R+.018,-.05),(R+.018,-.044),(R+.001,-.04),(R+.001,.04),(R+.018,.044),(R+.018,.05),(.03,.05)],turned,'x',(0,0,0),160,drot,.001);[cyl(.022,.104,dark,'x',(0,.11*cos(i*pi/3),.11*sin(i*pi/3)),32,.001,drot) for i in range(6)];cyl(.045,.40,chrome,'x',DC,64,.003)
for q in(-1,1):box(DC+V3((q*.18,0,.13)),(.03,.12,.34),beam,.004)
for x in(-.18,.26,.50):
    box(M0+V3((x,.05,.80)),(.10,1.5,.014),beam,.003);box(M0+V3((x,.05,.71)),(.012,1.5,.17),beam,.002);box(M0+V3((x,.05,.62)),(.10,1.5,.014),beam,.003)
    for y in(-.62,.72):box(M0+V3((x,y,.31)),(.09,.09,.62),beam,.005);box(M0+V3((x,y,.02)),(.17,.17,.035),rub,.003)
for x in(.24,.50):box(mc+V3((x,0,-.29)),(.05,.36,.12),blue,.008)
box(mc+V3((-.17,0,-.22)),(.05,.16,.27),cast,.01);cyl(.085,.055,cast,'x',mc+V3((-.17,0,0)),64,.008)
# kumanda panosu
box((1.9,3.35,21.0),(.8,.35,1.8),st,.008);box((1.9,3.17,21.35),(.3,.01,.18),emit('hmi',(.15,.4,1),2),.002)
# hız regülatörü
GX,GY,GZ=.80,.35,20.52;gov=E('gov',(GX,GY,GZ));rg=F.GOVR
lathe([(.02,-.012),(rg+.008,-.012),(rg-.002,-.004),(rg-.002,.004),(rg+.008,.012),(.02,.012)],turned,'x',(0,0,0),128,gov);cyl(.018,.09,chrome,'x',(0,0,0),40,.002,gov)
fly=[]
for a in(0,pi):p=E('fp',(.022,.045*cos(a),.045*sin(a)),gov);box((0,.0,.0),(.014,.028,.075),rose,.004,None,p);fly.append((p,a))
for i in range(24):a=i*pi/12;box((.0,(rg-.018)*cos(a),(rg-.018)*sin(a)),(.026,.006,.006),chrome,.001,(a,0,0),gov)
box((GX,GY,20.13),(.16,.34,.03),beam,.003);[box((GX+q*.05,GY,20.33),(.01,.09,.42),galv,.002) for q in(-1,1)];jaw=E('jaw',(GX,GY-.20,20.40));box((0,.069,0),(.03,.05,.05),rose,.004,None,jaw);box((GX,GY-.070,20.40),(.03,.035,.06),rose,.004);[box((GX+q*.036,GY-.115,20.40),(.012,.24,.05),galv,.003) for q in(-1,1)];cyl(.010,.12,chrome,'x',(0,0,0),24,.001,jaw)
gt=E('gt',(GX,GY,-1.0));lathe([(.02,-.012),(rg+.008,-.012),(rg-.002,0),(rg+.008,.012),(.02,.012)],turned,'x',(0,0,0),96,gt);box((GX,GY,-1.22),(.10,.22,.16),iron,.006)
# --- Dinamik eğriler: halat, regülatör halatı, esnek kablo
def dyn(n,r,mat,res=2):o=tube([(0,0,0)]*n,r,mat,res);return o
def setp(o,pts):
    sp=o.data.splines[0].points
    if len(sp)!=len(pts):
        o.data.splines.clear();q=o.data.splines.new('POLY');q.points.add(len(pts)-1);q.use_smooth=True;sp=q.points
    sp.foreach_set('co',[c for p in pts for c in (*p,1)]);o.data.update_tag()
def path(z0,zc): # (y,z), normal: kabin soketi -> kasnak -> saptırma -> karşı ağırlık
    L1=mc.z-z0;w=F.WRAP;d=DC-mc;dy,dz=d.y/F.SPAN,d.z/F.SPAN;nr=(-cos(w),sin(w));tot=L1+R*pi+F.SPAN+DC.z-zc
    def P(q):
        if q<L1:return (0,z0+q),(-1,0)
        q-=L1
        if q<R*w:a=q/R;return (mc.y-R*cos(a),mc.z+R*sin(a)),(-cos(a),sin(a))
        q-=R*w
        if q<F.SPAN:return (mc.y+R*nr[0]+dy*q,mc.z+R*nr[1]+dz*q),nr
        q-=F.SPAN
        if q<R*(pi-w):a=w+q/R;return (DC.y-R*cos(a),DC.z+R*sin(a)),(-cos(a),sin(a))
        q-=R*(pi-w);return (1.0,DC.z-q),(1,0)
    return P,tot,L1
simple=[dyn(4,.005,ropeM) for i in range(5)];strand=[[dyn(4,.0016,ropeM) for j in range(8)] for i in range(5)]
grope=dyn(4,.0032,ropeM);cab=dyn(4,.011,rub,4);cab.scale=(1,1,1)
def ropes(S,shot):
    z0=(S['z'] if not S['cut'] else S['y']+S['cwd'])+SOCK-.01;zc=S['cw']+2.84;P,tot,L1=path(z0,zc);fine=shot in('makine','kasnak','aski')
    if shot=='aski':a,b=0,1.3
    elif shot in('makine','kasnak'):a,b=L1-1.35,L1+R*pi+F.SPAN+.6
    ks=sorted(set([0,L1,tot]+[L1+R*pi*k/40 for k in range(41)]+[L1+R*F.WRAP+F.SPAN*k/4 for k in range(5)]+[L1+R*F.WRAP+F.SPAN+R*(pi-F.WRAP)*k/16 for k in range(17)]))
    for i in range(5):
        x=(i-2)*.02;simple[i].hide_render=fine
        if not fine:setp(simple[i],[(x,*P(min(q,tot))[0]) for q in ks])
        for j in range(8):
            o=strand[i][j];o.hide_render=not fine
            if fine:
                n=int((b-a)/.005);pts=[]
                for k in range(n):q=a+k*.005;(y,z),nr=P(q);an=2*pi*(q/.068+j/8);pts.append((x+.0036*cos(an),y+nr[0]*.0036*sin(an),z+nr[1]*.0036*sin(an)))
                setp(o,pts)
def loops(S):
    r=rg-.0;setp(grope,[(GX,GY-r,GZ+0)]+[(GX,GY-r*cos(a*pi/20),GZ+r*sin(a*pi/20)) for a in range(21)]+[(GX,GY+r,-1.0)]+[(GX,GY+r*cos(a*pi/20),-1.0-r*sin(a*pi/20)) for a in range(21)]+[(GX,GY-r,GZ)])
    zb=F.cable(S['z']);setp(cab,[(-.86,-.3,9),(-.86,-.3,zb)]+[(-.66-.2*cos(a*pi/20),-.3,zb-.2*sin(a*pi/20)) for a in range(1,20)]+[(-.46,-.3,zb),(-.46,-.3,S['z']-.14)])
# --- Kuvvet okları (1 m = 25 kN)
def arrow(mat,x,y):
    e=E('ok',(x,y,20.95));e2=box((0,0,-.5),(.022,.022,1),mat,.002,None,e);c=lathe([(0,-.07),(.04,0),(0,0)][::-1],mat,'z',(0,0,0),32,e,0,20);return e,e2,c
aB=arrow(emit('ok1',(.02,.16,.9),1.1),-.12,0);aR=arrow(emit('ok2',(.95,.16,.03),1.1),-.12,1.0)
for g in(aB,aR):
    for o in g:only(o,'kasnak')
# --- Kıvılcımlar ve raydaki fren izi
sp=[box((0,0,0),(.0012,.0012,.012),emit('kv%d'%(i%3),((1,.45,.12),(1,.7,.35),(1,.3,.06))[i%3],90),0) for i in range(60)];seeds=[(random.random(),random.uniform(-1,1),random.uniform(.2,1),random.choice((-1,1)),random.uniform(.05,.14)) for _ in sp]
for o in sp:only(o,'fren','sonuc')
scar=box((0,0,0),(.05,.0172,1),Mat('iz',(.30,.28,.26),1,.5).m,0);scar2=box((0,0,0),(.05,.0172,1),scar.data.materials[0],0);[only(o,'fren','sonuc') for o in(scar,scar2)]
# --- Kat holü (yalnız kat çekimlerinde)
gost=D.curves.new('f','FONT');gost.size=.06;gost.align_x='CENTER';gost.align_y='CENTER';gost.extrude=.0004
def lobby():
    for z in(0,16):
        for x0,x1 in((-5,-OW-.13),(OW+.13,6)):box(((x0+x1)/2,YF-.22,z+1.5),(x1-x0,.04,3.0),wallm,0);box(((x0+x1)/2,YF-.25,z+.05),(x1-x0,.02,.1),frm,.002)
        box((0,YF-.22,z+(OH+.14+3)/2),(2*OW+.26,.04,3-OH-.14),wallm,0)
        for q in(-1,1):box((q*(OW+.055),YF-.24,z+(OH+.12)/2),(.13,.09,OH+.12),frm,.005)
        box((0,YF-.24,z+OH+.055),(2*OW-.021,.088,.13),frm,.005);box((.5,-4.7,z-.006),(12,7.1,.012),flo,0).location.z=z-.004;box((.5,-4.9,z+2.95),(12,7.3,.1),ceil,0);box((.5,YF-.34,z+3.06),(12,.05,.02),emit('kov%d'%z,(1,.74,.48),24),0);box((.5,-4.7,z+3.25),(12,7.4,.1),ceil,0)
        for x in(-5,6):box((x,-4.7,z+1.5),(.1,7.4,3.2),ceil,0)
        box((.5,-8.4,z+1.5),(12,.1,3.2),ceil,0)
        box((0,YF-.292,z+OH+.055),(.2,.008,.07),dark,.002)
        px=OW+.36;box((px,YF-.25,z+1.12),(.11,.018,.3),frm,.004);cyl(.028,.012,st,'y',(px,YF-.263,z+1.15),48,.002)
        tube([(px+.022*cos(a*pi/24),YF-.27,z+1.15+.022*sin(a*pi/24)) for a in range(48)],.0015,emit('rg',(.12,.42,1),10),3,None,True)
        area((-2.8,-4.5,z+2.4),(0,-1,z+1),(2,1.4),75,(.72,.84,1),180,False);area((2.4,-4.8,z+2.7),(.6,-1,z+1.1),(3,1.4),95,(1,.93,.86),180,False)
    t=add(D.objects.new('f',gost),emit('gost',(.2,.5,1),9));t.rotation_euler=(pi/2,0,0);return t
disp=grab(lobby,'kat0','kat5')
# --- Işıklar
def L(f,*sh):return grab(f,*sh)
def mlight():
    for l,t,z,p,c in(((-1.2,-1.5,2.9),(0,0,1),(1.6,1.0),75,(1,1,1)),((-2.3,.6,1.6),(0,0,1),(.35,1.8),42,(.55,.76,1)),((2.4,-1.4,1.5),(0,0,1),(.4,1.9),30,(1,.86,.72)),((.6,2.2,2.5),(0,0,1),(2,.3),60,(.6,.8,1))):area(V3(l)+M0,V3(t)+M0,z,p,c)
L(mlight,'makine','regulator','kasnak');L(lambda:area((-3,.4,22.6),(0,.5,20.8),(2.4,1.6),28),'kasnak')
L(lambda:[area((9,-6,3+i*6.5),(0,0,3+i*6.5),(4,5),620,(1,.97,.93)) for i in range(4)],'kesit')
L(lambda:[area((3.0,-3.0,18.2),(0,0,16.8),(1.6,1.6),95),area((3.2,2.0,17.5),(0,.3,16.6),(.5,2.5),25,(.6,.8,1))],'sonuc')
L(lambda:[area((1.5,-1.4,19.8),(0,0,18.8),(1,.8),40),area((1.7,.9,19.0),(0,0,18.8),(.3,1.4),18,(.6,.8,1))],'aski')
follow=E('follow');L(lambda:[(setattr(o,'parent',follow)) for o in(area((3.2,-1.6,5.0),(0,.2,2.4),(1.8,1.6),150),area((2.6,2.0,3.6),(0,.4,2.4),(.4,2.4),60,(.6,.8,1)))],'ustten')
L(lambda:[(setattr(o,'parent',car)) for o in(area((1.5,-.75,.35),(.67,0,-.36),(.7,.5),6),area((1.5,.6,-.6),(.67,0,-.36),(.2,.9),4,(.6,.8,1)),area((1.1,-.7,-1.2),(.67,0,-.40),(.6,.4),5,(1,.8,.6)))],'fren')
# --- Logo sahnesi
LO=V3((0,300,0));wh=Mat('beyaz',(.93,.93,.935),0,.45).m
def lg():
    box(LO+V3((0,.5,0)),(60,1,60),wh,0);logo(4,LO+V3((0,0,.18)),9)
    for l,z,p,c in(((-3.2,-4,4.6),(2,1.4),230,(1,1,1)),((4.5,-3,.8),(.8,4),50,(1,.95,.9)),((0,-6,-3.5),(7,.8),35,(.85,.92,1)),((-5,-2.5,-.5),(.5,4),40,(1,1,1))):area(LO+V3(l),LO,z,p,c)
grab(lg,'logo')
C=camera((0,-5,1),(0,0,1),30);C.data.sensor_fit='AUTO'
WORLD={'logo':((1,1,1),.42),'kesit':((.30,.42,.62),.10),'kat0':((.6,.75,1),0),'kat5':((.6,.75,1),0)};EXP={'kat0':.55,'kat5':.55,'makine':.5,'kasnak':.5,'kesit':.3,'ustten':.2,'aski':.3,'regulator':.5,'fren':.2,'sonuc':.3,'logo':.32}
ge={k:Z.sm for k in()};lp=lambda a,b,k:a+(b-a)*k
def look(p,q,lens,fo=None,f=4):
    p,q=V3(p),V3(q);C.location=p;C.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler();C.data.lens=lens;C.data.dof.use_dof=bool(fo)
    if fo:C.data.dof.focus_distance=(V3(fo)-p).length;C.data.dof.aperture_fstop=f
cur=[None]
def frame(t):
    S=Z.state(t);t0,sh=Z.shot(t);i=[c[1] for c in Z.CUTS].index(sh);t1=Z.CUTS[i+1][0] if i+1<len(Z.CUTS) else Z.END;k=(t-t0)/(t1-t0);z=S['z'];tall=s.render.resolution_y>s.render.resolution_x;m=.72 if tall else 1
    if cur[0]!=sh:
        cur[0]=sh
        for o in D.objects:
            if o.name in SH:o.hide_render=sh not in SH[o.name]
            elif o.type not in('EMPTY','CAMERA') and o.location.y<290:o.hide_render=sh=='logo'
        world(*WORLD.get(sh,((.5,.65,1),.045)));std=sh=='logo';s.view_settings.view_transform='Standard' if std else 'AgX'
        if not std:s.view_settings.look='AgX - Medium High Contrast'
        s.view_settings.exposure=EXP[sh]
    car.location.z=z;cw.location.z=S['cw'];follow.location.z=z;cwb.location.z=min(0,S['cw']-.0+.70-.2) if S['cw']<-.9 else 0
    cwb.location.z=min(0,S['cw']+.90);rot.rotation_euler.x=-S['rope']/F.R;drot.rotation_euler.x=-S['rope']/F.R;gov.rotation_euler.x=-S['gov']/F.GOVR;gt.rotation_euler.x=-S['gov']/F.GOVR
    for p,a in fly:p.location=(.022,(.045+.022*min(1,(S['v']/F.VTRIP)**2))*cos(a),(.045+.022*min(1,(S['v']/F.VTRIP)**2))*sin(a)) if not S['trip'] else (.022,.067*cos(a),.067*sin(a))
    jaw.rotation_euler.x=(0 if S['trip'] else -.55)
    for p,q in pads:p.location.x=.609+q*(.027+(.003 if S['brake'] else 0))
    d=S['door']*DR
    for o,q in zip(cd,(-1,1)):o.location.x=q*(.225+d)
    for f in(0,5):
        for o,q in zip(ld[f],(-1,1)):o.location.x=q*(.225+(d if (f==0 and t<10) or (f==5 and 10<t<20.4) else 0))
    lever.rotation_euler.y=-.30*S['lift']
    for w,q,e in wed:w.location=(q*.68,e*(.0235+.006*(1-S['lift'])),-.50+.055*S['lift']);w.rotation_euler.x=0
    ropes(S,sh);loops(S);gost.body='▲ %d'%max(1,round(S['y']/3.2)+1) if 0 else str(round(S['y']/3.2)+1);disp.location=(0,YF-.298,(0 if t<10 else 16)+OH+.055)
    for (e,b,c),f in((aB,S['car']),(aR,S['cwf'])):
        l=f/25000;b.scale.z=l;b.location.z=-l/2;c.location.z=-l
    # fren izi + kıvılcım
    s0=F.Y2;on=S['s']>s0+.002
    for o,q in((scar,-1),(scar2,1)):
        l=max(.001,S['s']-s0);o.location=(q*.68,0,S['y']-s0-.36-l/2);o.scale.z=l;o.hide_render=not(on and sh in('fren','sonuc'))
    for o,(ph,sy,ou,q,life) in zip(sp,seeds):
        u=S['tau'];n=math.floor((u-F.T2)/life-ph);b=F.T2+(n+ph)*life;age=u-b;ok=sh in('fren','sonuc') and F.T2<b<F.T3-.05 and 0<=age<life;o.hide_render=not ok
        if ok:
            sb,vb=F.drop(b);h=n*7.13+ph*31;vx=q*(.3+1.1*ou)*(.6+.4*sin(h));vy=sy*1.5*(.6+.4*cos(h));vz=-vb*.5+1.0*sin(h*1.7);o.location=(q*.70+vx*age,sy*.02+vy*age,S['y']-sb-.33+vz*age-4.9*age*age);o.rotation_euler=V3((vx,vy,vz-9.8*age)).to_track_quat('Z','Y').to_euler();vv=V3((vx,vy,vz)).length;o.scale.z=.5+vv
    # kameralar
    e=Z.sm(0,1,k)
    if sh in('kat0','kat5'):
        b=0 if sh=='kat0' else 16;a=(lp(1.75,1.0,e),lp(-5.0,-4.1,e),1.45+b) if sh=='kat0' else (lp(-1.5,-.7,e),lp(-4.5,-3.8,e),1.45+b);look(a,(.0 if tall else (.35 if sh=='kat0' else -.35),-1,1.22+b),27*m,(0,-1.1,1.2+b),5.6)
    elif sh=='makine':look(M0+V3((lp(-.95,-1.4,e),lp(-1.35,-1.55,e),lp(1.35,1.62,e))),M0+V3((.14,-.02,lp(1.12,1.0,e))),lp(44,36,e)*m,mc+V3((-.05,-.1,.05)),4)
    elif sh=='kesit':look((lp(33,16.5,e),lp(-12,-6.5,e),lp(11,11.2,e)),(0,0,lp(9.45,9.3,e)),27) if tall else look((lp(19,11.5,e),lp(-7.5,-4.6,e),lp(10.4,10,e)),(0,lp(-2.2,-1.3,e),lp(9.3,9.0,e)),27)
    elif sh=='ustten':look((lp(3.1,2.7,e),lp(-1.3,-.8,e),z+lp(4.5,4.0,e)),(0,.40,z+2.45),27*m)
    elif sh=='kasnak':look((lp(-2.7,-2.4,e),lp(-.3,.1,e),lp(21.6,21.4,e)),(0,.5 if tall else .35,20.93),34*m,(-.05,.4,21),5.6)
    elif sh=='aski':look((lp(.62,.42,e),lp(-.86,-.80,e),16+lp(3.32,3.2,e)),(0,0,16+2.87),40*m,(0,0,18.9),4)
    elif sh=='regulator':look((lp(1.65,1.5,e),lp(-.42,-.28,e),lp(20.92,20.82,e)),(GX,GY-.02,GZ-.03),52*m,(GX+.03,GY-.05,GZ),5.6)
    elif sh=='fren':look((lp(1.18,1.10,e),lp(-.85,-.74,e),z+lp(-.86,-.80,e)),(.66,0,z-.42),46*m,(.69,-.04,z-.45),5.6)
    elif sh=='sonuc':look((lp(4.9,4.6,e),lp(-3.1,-2.8,e),17.9),(0,.1 if tall else -.4,17.0),26*m)
    else:look(LO+V3((lp(-1.6,-.5,e),-8.0 if not tall else -14.5,lp(.62,.35,e))),LO+V3((0,0,.05)),58,LO+V3((-.6,0,0)),5.6)
    return S,sh
LAB={'makine':[('Dişlisiz motor',mc+V3((.33,-.1,.2))),('Tahrik kasnağı Ø400',mc+V3((-.07,-.1,.17))),('Disk fren',mc+V3((.609,-.2,.2))),('5 × Ø10 çelik halat',mc+V3((0,-.2,-.35)))],
 'kesit':[('Makine dairesi',V3((.6,0,21.3))),('Kabin',lambda S:V3((.6,0,S['z']+1.3))),('Karşı ağırlık',lambda S:V3((.5,1.0,S['cw']+1.3))),('Esnek kablo',lambda S:V3((-.66,-.3,F.cable(S['z'])-.2))),('Hidrolik tampon',V3((.06,1.0,-1.2)))],
 'ustten':[('Karşı ağırlık',lambda S:V3((.45,1.0,S['cw']+1.9))),('Askı halatları',lambda S:V3((.04,0,S['z']+3.5))),('Kılavuz ray',lambda S:V3((.68,0,S['z']+3.3)))],
 'kasnak':[('T1  kabin tarafı',V3((-.12,0,20.7))),('T2  karşı ağırlık tarafı',V3((-.12,1.0,20.7))),('Saptırma makarası',DC+V3((-.05,-.05,-.15)))],
 'regulator':[('Hız regülatörü',V3((GX,GY-.02,GZ+.1)))],'fren':[('Fren kaması',lambda S:V3((.69,-.03,S['z']-.50))),('Kılavuz ray',lambda S:V3((.72,-.02,S['z']-.12)))],
 'sonuc':[('a',lambda S:V3((.62,-.76,18.3))),('b',lambda S:V3((.62,-.76,S['z']+2.3)))]}
def info(t,S,sh):
    bpy.context.view_layer.update();r=[]
    for n,p in LAB.get(sh,[]):
        q=world_to_camera_view(s,C,p(S) if callable(p) else p);r.append((n,q.x,1-q.y,q.z))
    return dict(t=t,shot=sh,lab=r,**{k:S[k] for k in('y','v','a','s','tau','test','tq','car','cwf','ratio','door','trip')})
def setup(w,h,spp,gpu=False):
    r=s.render;r.resolution_x,r.resolution_y=w,h;r.resolution_percentage=100;r.image_settings.file_format='PNG';r.use_persistent_data=True
    c=s.cycles;c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=8;c.glossy_bounces=5;c.diffuse_bounces=3;c.sample_clamp_indirect=6;c.caustics_reflective=False;c.caustics_refractive=False;c.device='CPU'
    if gpu:
        p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
        for d in p.devices:d.use=d.type=='OPTIX'
        c.device='GPU';c.denoiser='OPTIX'
if __name__=='__main__':
    out,w,h,spp,mode=os.path.abspath(sys.argv[1]),*map(int,sys.argv[2:5]),sys.argv[5];os.makedirs(out,exist_ok=True);setup(w,h,spp,'gpu' in sys.argv)
    if mode=='at':ts=[(('t%05.2f'%float(x)),float(x)) for x in sys.argv[6].split(',')]
    else:fps=int(mode);ts=[('%04d'%i,i/fps) for i in range(int(Z.END*fps))]
    import time
    for n,t in ts:
        f=os.path.join(out,n)
        if mode!='at':
            try:os.close(os.open(f+'.lock',os.O_CREAT|os.O_EXCL))
            except FileExistsError:continue
        a=time.time();S,sh=frame(t);json.dump(info(t,S,sh),open(f+'.json','w'));s.render.filepath=f+'.png';bpy.ops.render.render(write_still=True);print('KARE',n,sh,round(time.time()-a,1),flush=True)
