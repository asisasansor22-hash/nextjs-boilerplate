# yazi.py girdi_klasoru cikti_klasoru fps : başlıklar, parça etiketleri ve canlı fizik göstergesi
import sys,json,glob,os
from PIL import Image,ImageDraw,ImageFont
import fizik as F,zaman as Z
from concurrent.futures import ProcessPoolExecutor
TIT=[(.6,3.6,'Gerçek ölçüler.','Gerçek fizik.'),(4.1,7.4,'Fren açılır,','kasnak döner.'),(7.8,10.1,'Kabin çıkar,','karşı ağırlık iner.'),(10.5,13.1,'Kabinde 625 kg yük.','Motora düşen fark 310 kg.'),(13.5,16.3,'Halat kaymaz.','Kuvvet oranı sınırın altında.'),(16.8,20.2,'Önce kata oturur.','Kapı ancak o zaman açılır.'),(20.7,23.1,'Ya halatlar','olmasaydı?'),(23.35,24.55,'Regülatör','aşırı hızı yakalar.'),(24.8,26.95,'Frenler','raya kenetlenir.'),(28.4,30.3,'0,91 metrede','durur.')]
tr=lambda v,n=2:f'{v:.{n}f}'.replace('.',',')
PLAN={}
CAND=[(a*q,b) for a in(.09,.16,.24,.32) for b in(-.045,.05,-.12,.12,-.2,.2) for q in(1,-1)]
def plan(src,W,H):
    if src in PLAN:return PLAN[src]
    m=min(W,H);f=ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)),'Sora600.ttf'),max(8,int(m*.027)));by={}
    for q in sorted(glob.glob(src+'/*.json')):
        j=json.load(open(q))
        if j['lab'] and j['shot']!='sonuc':by.setdefault(j['shot'],[]).append(j)
    r={}
    for sh,js in by.items():
        js=js[::max(1,len(js)//6)];done={};tb=[max(f.getlength(t) for t in T[2:])*2.35 for T in TIT if T[0]<js[-1]['t'] and T[1]>js[0]['t']];tw=W*.055+max(tb or [0])
        for k,(n,*_) in enumerate(js[0]['lab']):
            w=f.getlength(n);best=None
            def box(l,c):X=l[1]*W+c[0]*m;Y=l[2]*H+c[1]*m;X=X if c[0]>0 else X-w;return X-m*.015,Y-m*.03,X+w+m*.015,Y+m*.03
            for ci,c in enumerate(CAND):
                cost=ci*.02
                for j in js:
                    l=j['lab'][k]
                    if l[3]<0:continue
                    b=box(l,c);cost+=5*(b[0]<W*.02 or b[2]>W*.98 or b[1]<H*.03 or b[3]>H*.86)+5*(b[0]<tw and b[1]<H*.24)
                    for o in js[0]['lab']:
                        if o[0] in done:
                            u=done[o[0]](j);cost+=4*(b[0]<u[2] and u[0]<b[2] and b[1]<u[3] and u[1]<b[3])
                    for i2,o in enumerate(j['lab']):cost+=1.5*(i2!=k and b[0]<o[1]*W<b[2] and b[1]<o[2]*H<b[3])
                if best is None or cost<best[0]:best=(cost,c)
            c=best[1];r.setdefault(sh,{})[n]=c
            def fn(j,k=k,c=c,w=w):
                l=j['lab'][k];X=l[1]*W+c[0]*m;Y=l[2]*H+c[1]*m;X=X if c[0]>0 else X-w;return X-m*.015,Y-m*.03,X+w+m*.015,Y+m*.03
            done[n]=fn
    PLAN[src]=r;return r
def one(a):
    p,out,W2=a;im=Image.open(p).convert('RGB');k=W2/im.width
    if k!=1:im=im.resize((W2,round(im.height*k)),3)
    W,H=im.size;j=json.load(open(p[:-4]+'.json'));t=j['t'];sh=j['shot'];tall=H>W;m=min(W,H);ov=Image.new('RGBA',im.size);d=ImageDraw.Draw(ov);fo=lambda w,s:ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)),f'Sora{w}.ttf'),max(8,int(s)))
    al=lambda a,b:min(1,max(0,(t-a)/.35),1)*min(1,max(0,(b-t)/.25))
    x0=W*.055
    # okunurluk için kenar karartması
    if sh!='logo':
        g=Image.new('L',(64,64));g.putdata([int(max(225*max(0,1-Y/23)**.8*max(0,1-X/(60 if tall else 38))**.6,110*max(0,1-Y/18),225*max(0,(Y-47)/17)**.7)) for Y in range(64) for X in range(64)]);im.paste((4,9,17),(0,0),g.resize(im.size,3))
    for a,b,l1,l2 in TIT:
        if a<=t<=b:
            o=int(255*al(a,b));z=m*.062;y=H*.06;d.text((x0,y),l1,font=fo(600,z),fill=(255,255,255,o));d.text((x0,y+z*1.25),l2,font=fo(300,z),fill=(255,255,255,o))
    t0=Z.shot(t)[0];la=min(1,max(0,(t-t0-.45)/.4))
    if sh=='sonuc':
        (_,ax,ay,_),(_,bx,by,_)=j['lab'];ax*=W;ay*=H;bx*=W;by*=H;c=(255,190,90,int(255*la));lw=max(1,int(m*.003));d.line((ax,ay,bx,by),fill=c,width=lw)
        for x,y in((ax,ay),(bx,by)):d.line((x-m*.02,y,x+m*.02,y),fill=c,width=lw)
        if j['s']>.05:
            s=tr(j['s'])+' m';f=fo(600,m*.042);w=d.textlength(s,font=f);X,Y=ax-w-m*.045,(ay+by)/2-m*.028;d.rounded_rectangle((X-m*.015,Y-m*.006,X+w+m*.015,Y+m*.058),m*.01,fill=(6,12,22,int(200*la)));d.text((X,Y),s,font=f,fill=c)
    else:
        pl=plan(os.path.dirname(p),W,H)
        for n,x,y,z in j['lab']:
            if n not in pl.get(sh,{}) or z<0 or not(.02<x<.98 and .14<y<.86):continue
            px,py=x*W,y*H;f=fo(600,m*.027);w=d.textlength(n,font=f);dx,dy=pl[sh][n];ex=px+dx*m;ey=py+dy*m;bx=ex if dx>0 else ex-w
            o=int(255*la);lw=max(1,int(m*.0025));d.line((px,py,ex,ey),fill=(150,200,255,o),width=lw);rr=m*.006;d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=(150,200,255,o))
            d.rounded_rectangle((bx-m*.01,ey-m*.022,bx+w+m*.01,ey+m*.02),m*.008,fill=(6,14,26,int(205*la)));d.text((bx,ey),n,font=f,fill=(235,244,255,o),anchor='lm')
    # canlı gösterge
    if 4.1<t<20.4:it=[('Hız',tr(j['v'])+' m/s'),('Yükseklik',tr(j['y'],1)+' m'),('Motor momenti',f"{j['tq']:.0f} N·m"),('T1 / T2 oranı',tr(j['ratio']) if j['v']>0 else '–'),('Kayma sınırı',tr(F.LIMIT))]
    elif 20.4<=t<30.4:it=[('8× ağır çekim','Güvenlik testi'),('Süre',tr(max(0,min(j['tau'],F.T3)))+' s'),('Hız',tr(j['v'])+' m/s'),('Regülatör','Attı' if j['trip'] else 'İzliyor'),('Düşme',tr(j['s'])+' m')]
    else:it=[]
    n=3 if tall else 5
    for i,(a,b) in enumerate(it):
        X=x0+(i%n)*(W*.89/n);Y=H*(.885 if not tall else .87)+(i//n)*m*.10;d.text((X,Y),a,font=fo(300,m*.026),fill=(185,205,228,255));d.text((X,Y+m*.034),b,font=fo(600,m*.036),fill=(255,190,90,255) if b=='Attı' else (255,255,255,255))
    if sh=='logo':
        o=int(255*min(1,max(0,(t-31.6)/.7)));d.text((W/2,H*(.80 if not tall else .68)),'Güvenle yükselin.',font=fo(300,m*.058),fill=(35,64,95,o),anchor='mm')
        q=max(0,1-(t-30.4)/.5)
        if q:im=Image.blend(im,Image.new('RGB',im.size,(255,255,255)),q)
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB');im.save(os.path.join(out,os.path.basename(p)[:-4]+'.jpg'),quality=94)
if __name__=='__main__':
    os.makedirs(sys.argv[2],exist_ok=True);W=int(sys.argv[3])
    with ProcessPoolExecutor(4) as e:list(e.map(one,[(p,sys.argv[2],W) for p in sorted(glob.glob(sys.argv[1]+'/*.png')) if 'sheet' not in p]))
