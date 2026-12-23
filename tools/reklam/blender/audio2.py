import numpy as np,wave
SR=48000;D=36.4;N=int(SR*D);rg=np.random.default_rng(4);L=np.zeros((N+SR*6,2));WET=np.zeros_like(L)
T=lambda d:np.arange(int(SR*d))/SR
def put(x,t,g=1,pan=0,wet=.3):
    i=int(t*SR);x=np.asarray(x)*g;e=min(len(L),i+len(x));x=x[:e-i]
    s=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.41;L[i:e]+=s;WET[i:e]+=s*wet
def filt(x,lo,hi):
    F=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(F/(1+(f/hi)**4)*((f/max(lo,1))**4/(1+(f/max(lo,1))**4)),len(x))
def noise(d,lo,hi):x=filt(rg.normal(size=int(SR*d)),lo,hi);return x/abs(x).max()
hz=lambda m:440*2**((m-69)/12)
def env(t,a,r):return np.minimum(1,t/a)*np.clip((t[-1]-t)/r,0,1)
def pad(m,d,br):
    t=T(d);y=0
    for det in(-.07,.05,.0):
        for k in range(1,8):y=y+np.sin(2*np.pi*hz(m+det)*k*t+rg.random()*6)/k**(2.6-br)
    return y*env(t,min(.8,d/3),min(1.2,d/3))
def pluck(m,d=1.8):t=T(d);f=hz(m);return sum(np.sin(2*np.pi*f*k*t*(1+.0004*k*k))*np.exp(-t*(2.2+k*1.6))/k**1.3 for k in range(1,7))*np.minimum(1,t/.004)
def kick(g=1):t=T(.5);return np.sin(2*np.pi*(46*t+22*(1-np.exp(-t*28))/6))*np.exp(-t*8)*g
def boom():t=T(3);return(np.sin(2*np.pi*(34*t+10*(1-np.exp(-t*6))))*np.exp(-t*1.5)+.25*noise(3,40,900)*np.exp(-t*5))
def clank(p):t=T(.7);return sum(np.sin(2*np.pi*p*r*t)*np.exp(-t*q) for r,q in((1,9),(2.76,14),(5.4,22),(8.9,30)))*.4+noise(.7,1500,9000)*np.exp(-t*60)
def riser(d):t=T(d);k=t/d;return noise(d,300,7000)*k**3+.25*np.sin(2*np.pi*np.cumsum(180+900*k**2)/SR)*k**3
def whoosh(d,lo,hi):t=T(d);return noise(d,lo,hi)*np.sin(np.pi*t/d)**2

import fizik as F,zaman as Z
CH={0:[45,52,57],4:[45,52,57,60],8:[41,53,57,60],12:[48,52,55,60],16:[43,50,55,59],20.4:[40,47,52],24.6:[41,48,53],27:[45,52,57],30.4:[36,48,55,60,64,67]}
ks=sorted(CH)
for a,b in zip(ks,ks[1:]+[36.4]):
    big=a==30.4
    for i,m in enumerate(CH[a]):put(pad(m,b-a+.9,.75 if big else .3),max(0,a-.05),(.05 if big else .034)*(1.4 if i==0 else 1),(i%3-1)*.5,.5)
for t in np.arange(4,17.4,.5):put(kick(),t,.45 if t%1==0 else .18,0,.05)
for t in np.arange(4,17.4,.25):
    root=CH[max(k for k in ks if k<=t)][0];u=T(.24);put(sum(np.sin(2*np.pi*hz(root)*k*u)/k for k in range(1,6))*np.exp(-u*13)*np.minimum(1,u/.004),t,.11,0,.1);put(noise(.06,6000,14000)*np.exp(-T(.06)*80),t,.03,.3,.2)
for i,t in enumerate(np.arange(8,16.4,.5)):c=CH[max(k for k in ks if k<=t)];put(pluck(c[1+i%3]+12),t,.08,.5*(-1)**i,.6)
# motor: kasnak hızı v/r ile orantılı perde (kutup geçişi + tahrik tıslaması)
t=T(14);v=np.interp(t,np.arange(0,14,.02),[F.motion(x)[1] for x in np.arange(0,14,.02)]);ph=np.cumsum(v/F.R/(2*np.pi)*20)/SR*2*np.pi
near=np.interp(t+4.5,[4,7.5,7.7,13.1,13.3,16.3,16.5,18.5],[1,1,.35,.35,1,1,.25,.25])
put((np.sin(ph)+.5*np.sin(2*ph)+.25*np.sin(3*ph)+.18*noise(14,200,900))*np.clip(v/.5,0,1)*near,4.5,.10,0,.25)
def door(t0,d=2.4):put(whoosh(d,120,1400),t0,.16,0,.3)
def thunk(t0,g=.4):put(kick(),t0,g);put(clank(210),t0,.10*g/.4,0,.4)
door(.7);thunk(3.25,.3);thunk(4.15,.45);thunk(Z.ARR+.1,.45);door(Z.ARR+.5)
for a,f in((Z.ARR+.2,1318.5),(Z.ARR+.42,1046.5)):u=T(2.2);put(sum(np.sin(2*np.pi*f*r*u)*np.exp(-u*q)*g for r,q,g in((1,2.6,1),(2.01,5,.3),(3.9,9,.15))),a,.2,0,.7)
for a in(7.6,10.2,13.2,16.4):put(whoosh(.7,250,2500),a-.35,.10,0,.3)
# test: kopuş, düşüş, regülatör, sürtünme (8 kat ağır çekim)
put(riser(1.8),20.8,.15);put(boom(),22.6,.6,0,.5);put(clank(150),22.6,.3,0,.6)
B=lambda x:22.6+8*x
put(clank(520),B(F.T1),.3,.3,.6);put(kick(),B(F.T1),.5);put(boom(),B(F.T2),.55,0,.4)
u=T(8*(F.T3-F.T2));q=u/u[-1];put(noise(len(u)/SR+.001,500,5200)[:len(u)]*(1-q)**.7*np.minimum(1,u/.05)*(1+.4*np.sin(2*np.pi*np.cumsum(38*(1-.7*q))/SR)),B(F.T2),.22,.1,.35)
thunk(B(F.T3),.5);put(riser(1.4),29,.13);put(boom(),30.4,.7,0,.4)
for t,m in((30.4,79),(31.4,76),(32.4,72),(32.9,79),(33.4,84),(34.4,88)):put(pluck(m,3),t,.2,0,.8);put(pluck(m-12,3),t,.1,0,.6)
# yankı
n=int(SR*3);ir=np.stack([filt(rg.normal(size=n),150,5200)*np.exp(-np.arange(n)/SR*2.1) for _ in(0,1)],1);ir/=np.sqrt((ir**2).sum(0))
M=len(L)+n;Y=L+np.stack([np.fft.irfft(np.fft.rfft(WET[:,c],M)*np.fft.rfft(ir[:,c],M),M)[:len(L)] for c in(0,1)],1)*.9
Y=Y[:N];Y[-int(1.8*SR):]*=np.linspace(1,0,int(1.8*SR))[:,None]**1.4;Y=np.tanh(Y/np.percentile(abs(Y),99.7)*.85);Y*=.9/abs(Y).max()
w=wave.open('a2.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((Y*32767).astype('<i2').tobytes());w.close()
for s in range(0,36,4):print(s,round(20*np.log10(np.sqrt((Y[s*SR:(s+3)*SR]**2).mean())+1e-9),1),end=' | ')
