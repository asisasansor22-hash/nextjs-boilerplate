# public/reklam/fizik.js ile aynı model (testfizik2.py ikisini karşılaştırır). SI birimleri.
from math import *
G=9.81;Q,LOAD,P=630,625,950;V,A,J,H=1.6,.7,.9,16.;R=.2;CW=P+Q/2;GOVR=.1;VTRIP=2.;DELAY=.06;DEC=.6*G
S=(-.2,21.25);DF=(-.8,20.45)
_tj=A/J;_ta=V/A-_tj;_tc=(H-V*(2*_tj+_ta))/V
SEG=[(_tj,J),(_ta,0),(_tj,-J),(_tc,0),(_tj,-J),(_ta,0),(_tj,J)];TRIP=sum(x[0] for x in SEG)
def motion(t):
    y=v=a=0;t=min(max(t,0),TRIP)
    for d,j in SEG:
        k=min(t,d);y+=v*k+a*k*k/2+j*k**3/6;v+=a*k+j*k*k/2;a+=j*k;t-=k
        if t<=0:break
    return y,v,a
_l=hypot(DF[0]-S[0],DF[1]-S[1]);WRAP=atan2(-(DF[0]-S[0])/_l,(DF[1]-S[1])/_l);SPAN=_l
_b,_g=radians(95),radians(30);FRIC=.1*4*(cos(_g/2)-sin(_b/2))/(pi-_b-_g-sin(_b)+sin(_g));LIMIT=exp(FRIC*WRAP)
def forces(y,a,load=LOAD):
    lin=5*.35;up=S[1]-2.6;c=(P+load+lin*(up-y))*(G+a);w=(CW+lin*(up-(H-y)-1.9))*(G-a);return c,w,(c-w)*R,max(c,w)/min(c,w)
T1=VTRIP/G;T2=T1+DELAY;V2=G*T2;Y2=G*T2*T2/2;T3=T2+V2/DEC;DIST=Y2+V2*V2/2/DEC
def drop(t):
    if t<=0:return 0,0
    if t<T2:return G*t*t/2,G*t
    k=min(t,T3)-T2;return Y2+V2*k-DEC*k*k/2,max(0,V2-DEC*k)
def cwdrop(t):
    if t<=0:return 0
    f=G*t*t/2
    if f<.2:return f
    t0=sqrt(.4/G);return .2+.1*(1-exp(-(t-t0)*G*t0/.1))
def cable(y):return (9+y-.3+pi*.2-11.5)/2
