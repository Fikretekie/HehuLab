import numpy as np,wave
R=44100;D=24;N=R*D;o=np.zeros(N+R*3);rg=np.random.default_rng(3)
def add(s,at,g):
    i=int(at*R);o[i:i+len(s)]+=s*g
def T(d):return np.arange(int(d*R))/R
def lp(x,k):
    return np.convolve(x,np.ones(k)/k,'same')
def kick():
    t=T(.32);return np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*28))))*np.exp(-t*11)
def hat():
    t=T(.06);n=rg.normal(size=len(t));return (n-lp(n,6))*np.exp(-t*70)
def clap():
    t=T(.2);n=rg.normal(size=len(t));return (lp(n,3)-lp(n,14))*np.exp(-t*24)
def tone(f,d,dec=5,h=(1,.35,.15)):
    t=T(d);return sum(a*np.sin(2*np.pi*f*(k+1)*t) for k,a in enumerate(h))*np.exp(-t*dec)*np.minimum(1,t/.004)
def whoosh():
    t=T(.55);n=rg.normal(size=len(t));return (lp(n,8)-lp(n,60))*np.sin(np.pi*t/.55)**2
b=.5;ch=[(110,[220,261.63,329.63]),(87.31,[174.61,220,261.63]),(130.81,[261.63,329.63,392]),(98,[196,246.94,293.66])]
for bar in range(12):
    r,c=ch[bar%4];t0=bar*2
    t=T(2.1);e=np.minimum(1,t/.15)*np.minimum(1,(2.1-t)/.2)
    add(sum(np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*1.004*t) for f in c)*e,t0,.035)
    if bar>=1:
        for k in range(4):add(kick(),t0+k*b,.5)
        for k in range(8):add(tone(r/1,.24,9,(1,.5,.25)),t0+k*b/2,.16 if k%2 else .1)
        for k in range(4):add(hat(),t0+k*b+.25,.1)
        add(clap(),t0+b,.35);add(clap(),t0+3*b,.35)
    if bar>=2:
        for k,j in enumerate([0,1,2,1,0,2,1,2]):add(tone(c[j]*2,.4,8),t0+k*b/2,.05)
for x in [3.4,7.8,12,15.6,20]:add(whoosh(),x-.25,.9)
for i in range(4):add(tone(880*[1,1.125,1.25,1.5][i],.35,10),9.35+i*.28,.12)
for x in [15.9,16.5,17.1]:add(lp(rg.normal(size=int(.12*R)),5)*np.exp(-T(.12)*40),x+.12,.9)
add(tone(1318.5,.9,5),13.75,.13);add(tone(1760,.9,5),13.87,.1)
t=np.arange(N)/R;road=np.interp(t,[0,.8,7.6,8,19.8,20.2,23.4,24],[0,1,1,0,0,1,.4,0]);n=rg.normal(size=N)
o[:N]+=(lp(n,220)*1.1+.05*np.sin(2*np.pi*62*t+.5*np.sin(2*np.pi*7*t)))*road
for f,a in [(311,.05),(370,.05),(415,.04)]:
    h=T(.9);add(sum(np.sin(2*np.pi*f*k*h)/k for k in range(1,6))*np.minimum(1,h/.05)*np.minimum(1,(.9-h)/.15),.55,a*.7)
o=o[:N]*np.interp(t,[0,23,24],[1,1,0]);o=np.tanh(o*1.3);o*=.85/abs(o).max()
w=wave.open('m.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(R);w.writeframes((o*32767).astype('<i2').tobytes())
