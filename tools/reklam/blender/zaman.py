# Film zamanı -> fiziksel durum. Yolculuk gerçek zamanlı, güvenlik testi 8 kat ağır çekim.
import fizik as F
GO=4.5;ARR=GO+F.TRIP;BRK=22.6;SLOW=8;END=36.4
CUTS=[(0,'kat0'),(3.8,'makine'),(7.6,'kesit'),(10.2,'ustten'),(13.2,'kasnak'),(16.4,'kat5'),(20.4,'aski'),(23.2,'regulator'),(24.6,'fren'),(27,'sonuc'),(30.4,'logo')]
sm=lambda a,b,t:(lambda k:k*k*(3-2*k))(min(1,max(0,(t-a)/(b-a))))
def shot(t):return [c for c in CUTS if t>=c[0]-1e-6][-1]
def state(t):
    y,v,a=F.motion(t-GO);tau=(t-BRK)/SLOW;test=t>=20.4
    s,sv=F.drop(tau) if test else (0,0)
    st=min(s,F.G*F.T1**2/2) # regülatör atana kadar halatla döner
    lift=min(1,max(0,(tau-F.T1)/F.DELAY)) if test else 0
    door=1-sm(.7,3.3,t) if t<10 else sm(ARR+.5,ARR+2.7,t) if t<20.4 else 0
    f=F.forces(y,a)
    return dict(t=t,z=y-s,y=y,v=sv if test else v,a=a,s=s,tau=tau,test=test,cut=test and tau>0,door=door,brake=4.15<t<ARR+.1,rope=y,gov=y-st,lift=lift,trip=test and tau>=F.T1,cw=15.3-y-(F.cwdrop(tau) if test else 0),cwd=F.cwdrop(tau) if test else 0,car=f[0],cwf=f[1],tq=f[2] if 4.15<t<ARR+.1 else 0,ratio=f[3])
