import sys;sys.path.insert(0,'.')
from kit import *
which,out,w,h,spp=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6]);reset();random.seed(2)
CH=(.86,.74,.64);STEEL=(.62,.63,.65)
def lobby():
    world((.6,.75,1),.0)
    wall=marble('duvar',(.80,.77,.72),(.50,.41,.33),.9,.16,(1.6,.95,.5,(pi/2,0,0)),.02);floor=marble('zemin',(.018,.02,.024),(.30,.27,.23),.75,.06,(1.2,1.2,0),.009)
    W,H=1.0,2.15;brass=brushed('kasa',CH,.2);door=brushed('kapi',(.80,.69,.60),.27,'z',.16);st=brushed('celik',STEEL,.22);dark=Mat('koyu',(.012,.013,.015),0,.35).m;ceil=Mat('tavan',(.75,.73,.70),0,.8).m
    for a,b,c,d in((-5.5,-W/2-.03,0,3.3),(W/2+.03,9,0,3.3),(-W/2-.03,W/2+.03,H+.03,3.3)):box(((a+b)/2,.05,(c+d)/2),(b-a,.1,d-c),wall,.0)
    box((1.5,-4,-.05),(15,8,.1),floor,0);box((1.5,-4.3,3.1),(15,7.9,.1),ceil,.01);box((1.5,-4,3.35),(15,8,.1),ceil,0)
    w2=marble('duvar2',(.80,.77,.72),(.42,.33,.26),1.1,.16,(1.6,.95,.5,(pi/2,0,pi/2)),.02);box((9,-4,1.6),(.1,8,3.3),w2,0);box((-5.5,-4,1.6),(.1,8,3.3),w2,0);box((1.5,-8,1.6),(15,.1,3.3),ceil,0)
    box((1.5,-.14,3.11),(14.8,.05,.02),emit('kov',(1,.72,.45),28),0) # gizli tavan ışığı
    for a,b in((-5.4,-W/2-.112),(W/2+.112,8.9)):box(((a+b)/2,-.012,.05),(b-a,.024,.1),brass,.003)
    for s in(-1,1):box((s*(W/2+.055),.03,(H+.11)/2),(.11,.16,H+.11),brass,.006)
    box((0,.03,H+.055),(W-.001,.158,.11),brass,.006);box((0,.09,-.004),(W,.26,.012),st,.002)
    for i in range(3):box((0,.13+i*.02,.003),(W,.004,.004),dark,0)
    op=.36;panel0=brushed('panel0',(.74,.62,.52),.3,'z',.12)
    for s in(-1,1):box((s*(W/4+op),.128,H/2),(W/2-.002,.035,H),door,.004)
    for s in(-1,1):box((s*.63,.19,1.18),(.24,.02,2.36),panel0,.002)
    # kabin
    panel=brushed('panel',(.74,.62,.52),.3,'z',.12);mir=Mat('ayna',(.93,.94,.95),1,.015).m;cf=marble('kzemin',(.55,.50,.45),(.2,.15,.11),2.4,.12,None,.03)
    y0,y1=.2,1.75;box((0,(y0+y1)/2,-.02),(1.5,y1-y0,.04),cf,0);box((0,(y0+y1)/2,2.36),(1.5,y1-y0,.04),ceil,0)
    for i in range(3):
        c=(i-1)*.5;box((c,y1,1.18),(.488,.03,2.3),panel if i!=1 else mir,.003)
        for s in(-1,1):box((s*.75,y0+.26+i*.517,1.18),(.03,.505,2.3),panel,.003)
    for s in(-1,1):tube([(s*.68,.3,.95),(s*.68,1.65,.95)],.018,st,6)
    tube([(-.6,1.67,.95),(.6,1.67,.95)],.018,st,6)
    box((0,.97,2.33),(.9,1.0,.02),emit('kled',(1,.86,.70),13),0);area((0,.97,2.3),(0,.97,0),(.9,1),35,(1,.85,.68),150)
    # buton paneli ve kat göstergesi
    px=-.86;box((px,-.008,1.15),(.115,.016,.34),brass,.004)
    for z,on in((1.2,1),(1.09,0)):
        cyl(.03,.012,st,'y',(px,-.02,z),64,.002)
        ring=emit('r%d'%on,(.12,.42,1),14 if on else .15);o=tube([(px+.0235*cos(a*pi/32),-.0265,z+.0235*sin(a*pi/32)) for a in range(64)],.0016,ring,3,None,True)
        s=1 if on else -1;k=.011;q=curve([[(0,k*s),(k,0),(k*.4,0),(k*.4,-k*s),(-k*.4,-k*s),(-k*.4,0),(-k,0)]],ring,.0004,0);q.rotation_euler=(pi/2,0,0);q.location=(px,-.0268,z)
    box((0,-.052,H+.056),(.2,.006,.062),dark,.002)
    f=D.curves.new('f','FONT');f.body='5';f.size=.056;f.align_x='CENTER';f.align_y='CENTER';f.extrude=.0003;t=add(D.objects.new('f',f),emit('gost',(.2,.5,1),9));t.rotation_euler=(pi/2,0,0);t.location=(.03,-.056,H+.056)
    k=.02;q=curve([[(0,k),(k,0),(k*.4,0),(k*.4,-k),(-k*.4,-k),(-k*.4,0),(-k,0)]],emit('gost2',(.2,.5,1),9),.0003,0);q.rotation_euler=(pi/2,0,0);q.location=(-.035,-.056,H+.056)
    logo(1.62,(1.92,-.03,1.62),7)
    halo=emit('halo',(1,.8,.58),5)
    # logo aydınlatması + tavan spotları
    for x,p in((-2.6,40),(-.0,26),(1.4,48),(2.5,48)):
        l=D.lights.new('s','SPOT');l.energy=p*2.2;l.spot_size=math.radians(62);l.spot_blend=.8;l.shadow_soft_size=.03;l.color=(1,.84,.66);o=add(D.objects.new('s',l));o.location=(x,-.75,2.98);o.rotation_euler=(Vector((x,-.05,.6))-o.location).to_track_quat('-Z','Y').to_euler()
        lathe([(.0,0),(.045,0),(.055,-.004),(.055,.01)],emit('sp',(1,.84,.66),20),'z',(x,-.75,3.046),48)
    area((-4.2,-3.2,1.9),(0,-.5,1),(1.6,2.4),90,(.62,.78,1));area((1.9,-4.6,2.7),(1.9,0,1.5),(3.4,1.4),95,(1,.95,.9))
    camera((-1.35,-3.95,1.3),(.72,0,1.2),27,(0,-.0,1.2),5.6);return .35
def studio_logo():
    world((1,1,1),.42);wh=Mat('beyaz',(.93,.93,.935),0,.45).m;box((0,.5,0),(40,1,40),wh,0)
    logo(4,(0,0,.18),9);area((-3.2,-4,4.6),(0,0,0),(2,1.4),230);area((4.5,-3,.8),(0,0,0),(.8,4),50,(1,.95,.9));area((0,-6,-3.5),(0,0,0),(7,.8),35,(.85,.92,1));area((-5,-2.5,-.5),(0,0,0),(.5,4),40)
    camera((-1.25,-8.0,.5),(0,0,.13),58,(-.6,0,0),5.6);return .32
def machine():
    world((.5,.65,1),.12);R=.2;S=Vector((0,-.2,1.15));Dv=Vector((0,-.8+.0,.35)) # x: eksen, y: derinlik
    blue=Mat('boya',srgb('1c4f8e'),0,.42,Coat_Weight=.35,Coat_Roughness=.16);blue.bump(blue.noise(blue.coord(),420,2),.10,.0004);blue=blue.m
    turned=Mat('torna',(.60,.61,.63),1,.2,Anisotropic=.75);turned.m;wv=turned.noise(turned.coord((900,1,1)),1,2);turned.bump(wv,.10,.0003);turned=turned.m
    cast=Mat('dokum',(.17,.18,.20),.85,.45);cast.bump(cast.noise(cast.coord(),160,6),.35,.001);cast=cast.m
    bolt=Mat('civata',(.55,.55,.56),1,.24).m;ch=Mat('krom',(.8,.8,.82),1,.08).m;rose=brushed('gul',(.80,.62,.52),.25,'x');ropeM=Mat('halat',(.46,.45,.43),1,.33);n=ropeM.noise(ropeM.coord(),240,3);ropeM.to(ropeM.ramp(n,[(.3,(.22,.21,.2)),(.7,(.58,.57,.55))]),'Base Color');ropeM=ropeM.m
    beam=Mat('kiris',(.05,.055,.062),.2,.42);beam.bump(beam.noise(beam.coord(),300,3),.12,.0004);beam=beam.m
    conc=Mat('beton',(.32,.32,.32),0,.35,Coat_Weight=.3,Coat_Roughness=.18);nn=conc.noise(conc.coord(),2.2,10,.6);conc.to(conc.ramp(nn,[(.3,(.17,.18,.195)),(.7,(.21,.22,.24))]),'Base Color');conc.bump(conc.noise(conc.coord(),60,8),.12,.002);conc=conc.m
    pitch=.02;prof=[(.05,-.075),(R+.022,-.075),(R+.022,-.062)]
    for i in range(5):
        z=(i-2)*pitch;prof.append((R+.002,z-.0072))
        for k in range(9):a=pi*k/8;prof.append((R-.0+.002-sin(a)*.0056,z-cos(a)*.0056))
        prof.append((R+.002,z+.0072))
    prof+=[(R+.022,.062),(R+.022,.075),(.165,.075),(.162,.05),(.075,.05),(.07,.085),(.0,.085)];prof=[(r,-x) for r,x in prof][::-1]
    lathe(prof,turned,'x',S,256,None,0,30)
    face=curve([[(.16*cos(a*pi/64),.16*sin(a*pi/64)) for a in range(128)]]+[[(.113*cos(j*pi/3)+.03*cos(a*pi/24),.113*sin(j*pi/3)+.03*sin(a*pi/24)) for a in range(48)] for j in range(6)],rose,.006,.0025);face.rotation_euler=(pi/2,0,pi/2);face.location=S+Vector((-.062,0,0))
    cyl(.062,.05,ch,'x',S+Vector((-.09,0,0)),96,.004)
    def hexb(p,r=.009,h=.008):cyl(r*1.45,.0022,bolt,'x',Vector(p)+Vector((h*.6,0,0)),32,.0006);o=lathe([(0,-h/2),(r*.86,-h/2),(r,-h/2+.0012),(r,h/2),(0,h/2)],bolt,'x',p,6,None,0,10);o.rotation_euler=(random.random(),0,0)
    for i in range(12):a=i*pi/6+.26;hexb(S+Vector((-.079,.19*cos(a),.19*sin(a))),.0065,.007)
    for i in range(6):a=i*pi/3;hexb(S+Vector((-.117,.043*cos(a),.043*sin(a))),.006,.007)
    for i in range(6):a=i*pi/3+pi/6;hexb(S+Vector((-.074,.14*cos(a),.14*sin(a))),.0075,.008)
    # dişlisiz motor
    lathe([(0,.10),(.235,.10),(.262,.115),(.262,.16),(.248,.165),(.248,.50),(.262,.505),(.262,.55),(.235,.575),(.12,.585),(0,.585)],blue,'x',S,160,None,.002)
    for i in range(48):
        a=2*pi*i/48
        if -2.2<math.atan2(sin(a),cos(a))<-.95:continue
        o=box(S+Vector((.333,.262*cos(a),.262*sin(a))),(.325,.034,.006),blue,.002);o.rotation_euler=(a,0,0)
    for i in range(16):a=i*pi/8;hexb(S+Vector((.107,.249*cos(a),.249*sin(a))),.0065,.008)
    # disk fren + iki kaliper
    lathe([(.09,.60),(.285,.60),(.285,.618),(.09,.618)],turned,'x',S,160,None,.001)
    for a in(.75,2.4):
        o=box(S+Vector((.609,.265*cos(a),.265*sin(a))),(.12,.11,.17),cast,.012);o.rotation_euler=(a,0,0);cyl(.034,.05,ch,'x',S+Vector((.52,.265*cos(a),.265*sin(a))),48,.003)
    box(S+Vector((.33,.0,.30)),(.19,.13,.085),blue,.008) # klemens kutusu
    for k in(-.05,.05):cyl(.014,.03,bolt,'y',S+Vector((.33+k,-.08,.30)),6,.001);tube([S+Vector((.33+k*(1-.3*t),-.09-.30*min(1,(3*t)**.6),.30-1.40*max(0,t-.06)**1.15)) for t in [j/60 for j in range(61)]],.009,Mat('kbl',(.01,.01,.012),0,.45).m,5)
    # saptırma makarası
    lathe([(.03,-.05),(R+.018,-.05),(R+.018,-.044)]+[(R+.001,-.04)]+[(R+.001,.04),(R+.018,.044),(R+.018,.05),(.03,.05)],turned,'x',(0,.6-.2,.35),160,None,.001);ctr=Vector((0,.4,.35))
    cyl(.045,.36,ch,'x',ctr,64,.003)
    # halatlar: sarımlı gerçek kordonlar. Yol: önden iner, kasnağa sarılır, saptırmadan geçip iner
    C1=(S.y,S.z);C2=(ctr.y,ctr.z);dy,dz=C2[0]-C1[0],C2[1]-C1[1];L=math.hypot(dy,dz);wrap=math.atan2(dy/L,-dz/L)
    def P(s):
        if s<1.4:return (C1[0]-R,C1[1]-1.4+s),(-1,0)
        s-=1.4
        if s<R*wrap:a=s/R;return (C1[0]-R*cos(a),C1[1]+R*sin(a)),(-cos(a),sin(a))
        s-=R*wrap;nrm=(-cos(wrap),sin(wrap))
        if s<L:return (C1[0]+R*nrm[0]+dy/L*s,C1[1]+R*nrm[1]+dz/L*s),nrm
        s-=L
        if s<R*(pi-wrap):a=wrap+s/R;return (C2[0]-R*cos(a),C2[1]+R*sin(a)),(-cos(a),sin(a))
        s-=R*(pi-wrap);return (C2[0]+R,C2[1]-s),(1,0)
    tot=1.4+R*pi+L+.6;N=int(tot/.004)
    for i in range(5):
        x=(i-2)*pitch
        for j in range(8):
            pts=[]
            for k in range(N):
                s=k*.004;(y,z),nr=P(s);a=2*pi*(s/.068+j/8);r=.0036;pts.append((x+r*cos(a),y+nr[0]*r*sin(a),z+nr[1]*r*sin(a)))
            tube(pts,.0016,ropeM,2)
    # şase
    for x in(-.16,.24,.50):
        box((x,.05,.80),(.10,1.5,.014),beam,.003);box((x,.05,.71),(.012,1.5,.17),beam,.002);box((x,.05,.62),(.10,1.5,.014),beam,.003)
        for y in(-.6,.7):box((x,y,.31),(.09,.09,.62),beam,.005);box((x,y,.012),(.17,.17,.02),beam,.003)
    for x in(.24,.50):box((x,S.y,.86),(.05,.36,.12),blue,.008)
    box((-.16,S.y,.93),(.05,.16,.27),cast,.01);cyl(.085,.055,cast,'x',(-.16,S.y,S.z),64,.008)
    box((0,0,-.05),(30,14,.1),conc,0);wl=Mat('arka',(.05,.075,.11),0,.6).m;box((0,3.2,2),(30,.1,8),wl,0)
    area((-1.2,-1.5,2.9),(0,0,1),(1.6,1.0),75);area((-2.3,.6,1.6),(0,0,1),(.35,1.8),42,(.55,.76,1));area((2.4,-1.4,1.5),(0,0,1),(.4,1.9),30,(1,.86,.72));area((.6,2.2,2.5),(0,0,1),(2,.3),60,(.6,.8,1))
    camera((-1.3,-1.5,1.5),(.14,-.02,1.02),37,(-.07,-.36,1.2),4);return .5
e={'lobi':lobby,'logo':studio_logo,'makine':machine}[which]()
render(out,w,h,spp,e,**({'view':'Standard'} if which=='logo' else {}))
