import numpy as np,wave
SR=48000;D=33.;N=int(SR*D);rg=np.random.default_rng(4);L=np.zeros((N+SR*6,2));WET=np.zeros_like(L)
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
# armoni: Am F C G ... final C
CH={0:[45,52,57],4:[45,52,57,60],6:[41,53,57,60],8:[48,52,55,60],10:[43,50,55,59],12:[45,52,57,60],14:[41,53,57,60],16:[36,48,55,64,67],18:[43,50,59,62,67],20:[45,52,60,64,69],22:[41,53,57,60,65],23:[41,53,57,60],24.5:[43,50,55,62],26:[36,48,55,60,64,67]}
ks=sorted(CH);
for a,b in zip(ks,ks[1:]+[33]):
    big=16<=a<23 or a==26
    for i,m in enumerate(CH[a]):put(pad(m,b-a+.9,.75 if big else .35),a-.05 if a else 0,(.05 if big else .036)*(1.4 if i==0 else 1),(i%3-1)*.5,.5)
# nabız
for t in np.arange(4,15.5,.5):put(kick(),t,.5 if t%1==0 else .22,0,.05)
for t in np.arange(16,22.9,.5):put(kick(),t,.55 if t%2 in(0,1.5) else .15,0,.05)
for t in np.arange(4,23,.25):
    root=CH[max(k for k in ks if k<=t)][0];root+=12 if root<40 else 0;u=T(.24);x=sum(np.sin(2*np.pi*hz(root)*k*u)/k for k in range(1,6))*np.exp(-u*13)*np.minimum(1,u/.004);put(x,t,.13+.05*(t%1==0),0,.1)
    put(noise(.06,6000,14000)*np.exp(-T(.06)*80),t,.035*(1.6 if t%.5 else .8),.3,.2)
for i,t in enumerate(np.arange(8,16,.5)):c=CH[max(k for k in ks if k<=t)];put(pluck(c[1+i%3]+12),t,.09,.5*(-1)**i,.6)
for t,m in((16,76),(17,79),(18,74),(19.5,71),(20,72),(21,76),(22,77),(22.5,76),(26,79),(27,76),(28,72),(28.5,79),(29,84),(30,88)):put(pluck(m,3),t,.2,0,.8);put(pluck(m-12,3),t,.1,0,.6)
# efektler
put(noise(.05,900,6000)*np.exp(-T(.05)*110),1.5,.5,.2,.4);put(kick(),1.52,.5);t=T(2.2);put(sum(np.sin(2*np.pi*f*t)*np.exp(-t*3) for f in(880,1320)),1.56,.09,.2,.8)
put(riser(1.6),2.4,.16);put(riser(2),14,.2);put(riser(1.6),24.4,.17)
for a,g in((4,.55),(8,.45),(12,.45),(16,.75),(26,.7)):put(boom(),a,g,0,.4)
for i,a in enumerate((4.7,5.4,6.0,6.45,6.85,7.2,7.5,7.75)):put(whoosh(.45,250,2200),a-.2,.16,(-1)**i*.7,.3)
u=T(4.1);put((noise(4.1,60,420)*.5+.3*np.sin(2*np.pi*np.cumsum(70+14*u)/SR))*env(u,.2,.3),8,.13,0,.2)
for i in range(10):put(clank(420+(i*137)%400),12+.35+.25*i-.12,.13,(-1)**i*.5,.5)
put(noise(.03,2000,9000),14.95,.1);put(noise(.03,2000,9000),15.12,.13)
u=T(7);put(noise(7,200,1400)*env(u,1,1.5),16,.05,0,.3)
for a,f in((23.8,1318.5),(24.02,1046.5)):u=T(2.2);put(sum(np.sin(2*np.pi*f*r*u)*np.exp(-u*q)*g for r,q,g in((1,2.6,1),(2.01,5,.3),(3.9,9,.15))),a,.24,0,.7)
put(whoosh(1.5,120,1500),24,.2,0,.3);put(whoosh(1.1,120,1500),26.3,.18,0,.3);put(kick(),27.4,.45)
put(whoosh(.8,300,3500),27.4,.24,-.6);put(whoosh(.8,300,3500),27.65,.24,.6);put(clank(330),27.95,.12,-.4,.6);put(clank(440),28.2,.12,.3,.6)
for i in range(4):put(clank(560+90*i),28.85+.16*i,.075,-.2+.25*i,.6)
put(whoosh(1.7,2500,9000),29.6,.05,0,.6)
# yankı
n=int(SR*3);ir=np.stack([filt(rg.normal(size=n),150,5200)*np.exp(-np.arange(n)/SR*2.1) for _ in(0,1)],1);ir/=np.sqrt((ir**2).sum(0))
M=len(L)+n;Y=L+np.stack([np.fft.irfft(np.fft.rfft(WET[:,c],M)*np.fft.rfft(ir[:,c],M),M)[:len(L)] for c in(0,1)],1)*.9
Y=Y[:N];Y[-int(1.8*SR):]*=np.linspace(1,0,int(1.8*SR))[:,None]**1.4;Y=np.tanh(Y/np.percentile(abs(Y),99.7)*.85);Y*=.9/abs(Y).max()
w=wave.open('a.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((Y*32767).astype('<i2').tobytes());w.close()
for s in range(0,33,3):print(s,round(20*np.log10(np.sqrt((Y[s*SR:(s+3)*SR]**2).mean())+1e-9),1),end=' | ')
