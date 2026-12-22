"""Original score, ambience, foley and dialogue mix. Pure numpy; writes a 48 kHz stereo WAV."""
import numpy as np, wave, os, sys, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as T
SR=48000; rng=np.random.default_rng(7); HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
TOT=T.total(); N=int(TOT*SR)+SR
bus={k:np.zeros((N,2),np.float32) for k in('vox','music','amb','fx')}
S={s['id'][:s['id'].index('_')]:s for s in T.table()}
def at(s,o=0.): return S[s]['start']+o
END=sum(s['frames'] for s in T.table())/T.FPS
def put(b,x,t,g=1.,pan=0.):
    i=int(t*SR); x=np.asarray(x,np.float32)
    if x.ndim==1: a=(pan+1)*np.pi/4; x=np.stack([x*np.cos(a)*1.414,x*np.sin(a)*1.414],1)
    if i<0: x=x[-i:]; i=0
    e=min(N,i+len(x)); 
    if e>i: bus[b][i:e]+=g*x[:e-i]
def filt(x,lo=None,hi=None,order=2):
    X=np.fft.rfft(x,axis=0); f=np.fft.rfftfreq(len(x),1/SR); H=np.ones_like(f)
    if hi: H=H/np.sqrt(1+(f/hi)**(2*order))
    if lo: H=H*np.sqrt((f/lo)**(2*order)/(1+(f/lo)**(2*order)))
    return np.fft.irfft(X*(H if x.ndim==1 else H[:,None]),len(x),axis=0).astype(np.float32)
def noise(d,lo=None,hi=None,st=False): return filt(rng.standard_normal((int(d*SR),2) if st else int(d*SR)).astype(np.float32),lo,hi)
def env(n,a,r):
    e=np.ones(n,np.float32); a=max(1,int(a*SR)); r=max(1,int(r*SR)); a=min(a,n); r=min(r,n)
    e[:a]*=np.linspace(0,1,a)**1.5; e[-r:]*=np.linspace(1,0,r)**1.5; return e
def reverb(x,d=2.6,wet=.3,lo=180,hi=5200):
    n=int(d*SR); ir=rng.standard_normal((n,2))*np.exp(-6.2*np.arange(n)/n)[:,None]; ir=filt(ir,lo,hi); ir/=np.sqrt((ir**2).sum(0))
    m=len(x)+n; L=1<<int(np.ceil(np.log2(m)))
    y=np.fft.irfft(np.fft.rfft(x,L,axis=0)*np.fft.rfft(ir,L,axis=0),L,axis=0)[:len(x)]
    return (x*(1-wet*.4)+wet*y).astype(np.float32)
def hz(m): return 440*2**((m-69)/12)
def piano(m,d=4.,v=.5):
    n=int(d*SR); t=np.arange(n)/SR; f=hz(m); x=np.zeros(n)
    for k in range(1,11):
        fk=f*k*np.sqrt(1+.00035*k*k)
        if fk>9000: break
        for det in(-.35,.35): x+=np.sin(2*np.pi*(fk+det*.4)*t+k)*np.exp(-t*(.55+.42*k+f/900))*(.72**k)*(v**(.22*k))
    x+=filt(rng.standard_normal(n),200,1200)*np.exp(-t*90)*.06
    return (x*v*env(n,.004,.4)*.35).astype(np.float32)
def pad(ms,d,v=.2,bright=900):
    n=int(d*SR); t=np.arange(n)/SR; x=np.zeros((n,2))
    for m in ms:
        for j in range(5):
            f=hz(m)*(1+rng.uniform(-.0025,.0025)); vib=1+.0015*np.sin(2*np.pi*rng.uniform(4,5.4)*t+j)
            ph=2*np.pi*np.cumsum(f*vib)/SR; s=sum(np.sin(k*ph)/k for k in range(1,9)); p=rng.uniform(.25,.75); x+=np.stack([s*p,s*(1-p)],1)
    return filt(x,60,bright)*(v/len(ms)/2.2)*env(n,min(1.8,d*.35),min(2.2,d*.4))[:,None]
def boom(v=.8,d=3.5):
    n=int(d*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*(34*t+9*(1-np.exp(-t*7))))*np.exp(-t*1.5)*v).astype(np.float32)
# ---------------- dialogue
def ff():
    if shutil.which('ffmpeg'): return 'ffmpeg'
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
def voice(l):
    st=T.json.load(open(os.path.join(HERE,'script.json'),encoding='utf8'))['voices'][T.SCRIPT[l]['who']]['semitones']; r=2**(st/12)
    p=os.path.join(ROOT,'audio','voice',l+'.wav')
    raw=subprocess.run([ff(),'-v','error','-i',p,'-af',f'asetrate={int(SR*r)},aresample={SR},atempo={1/r:.5f}','-f','f32le','-ac','1','-'],capture_output=True,check=True).stdout
    x=np.frombuffer(raw,np.float32).copy(); x=filt(x,95,13000)
    loud=np.sqrt(np.mean(x[np.abs(x)>.02]**2)); return x*(.13/loud)
def phone(x):
    y=filt(x,380,3300,4); y=np.tanh(y*3.2)/2.3; return y+noise(len(y)/SR,500,3000)[:len(y)]*.0025
PHONE={'s02'}                                   # Wendy heard through Angie's phone
QUIET={'a01':.8,'a04':.85,'a06':.72,'a07':.62}
duck=np.zeros(N,np.float32)
for s in T.table():
    k=s['id'].split('_')[0]
    for l,o in s['lines']:
        x=voice(l); t=s['start']+o; w=T.SCRIPT[l]['who']
        if w=='W' and s['set'] in('angie','bath'): x=phone(x)*1.05
        x=np.concatenate([x,np.zeros(SR,np.float32)]); st=np.stack([x,x],1)
        rv={'bath':(1.1,.30),'angie':(.45,.13),'wendy':(.5,.10)}[s['set']]
        put('vox',reverb(st,rv[0],rv[1],250,6500),t,QUIET.get(l,1.))
        i=int(t*SR); duck[i:i+len(x)-SR]=1
# ---------------- ambience
def span(a,b,o=0.,e=0.): return S[a]['start']+o, S[b]['start']+S[b]['dur']+e
def bed(x,t0,t1,g,a=.25,r=.35): x=x[:int((t1-t0)*SR)]; put('amb',x*env(len(x),a,r)[:,None],t0,g)
rain=noise(TOT,500,7500,True); rain*= (1+.25*filt(rng.standard_normal(len(rain)),None,.4)[:,None]*30).clip(.6,1.4)
city=noise(TOT,35,260,True)*2.6
t0,t1=span('s01','s01'); bed(rain,t0,t1+.8,.05,2,1); bed(city,t0,t1+.8,.085,2.5,1)
for s in T.table():
    a,b=s['start'],s['start']+s['dur']
    if s['set']=='angie': bed(filt(rain[:int((b-a+1)*SR)],None,1400),a-.1,b+.1,.075,.12,.15); bed(city[:int((b-a+1)*SR)],a-.1,b+.1,.028,.12,.15)
    if s['set']=='bath':  bed(filt(rain[:int((b-a+1)*SR)],None,700),a-.1,b+.1,.05,.12,.15); h=np.arange(int((b-a+1)*SR))/SR; hum=np.sin(2*np.pi*100*h)*.5+np.sin(2*np.pi*200*h)*.3; bed(np.stack([hum,hum],1),a-.1,b+.1,.0045,.12,.15)
    if s['set']=='wendy': bed(noise(b-a+1,80,900,True),a-.1,b+.1,.006,.12,.15)
def thunder(t,g,d=6.): 
    n=int(d*SR); q=np.arange(n)/SR; x=noise(d,24,150,True)*(np.exp(-q*.7)*(1-np.exp(-q*5))*(1+.6*np.sin(q*7+np.sin(q*3))))[:,None]; put('amb',x,t,g)
thunder(3.2,.75); thunder(at('s05',.4),.35); thunder(at('s22',.2),.8,7)
def horn(t,f,d,g,p): 
    n=int(d*SR); q=np.arange(n)/SR; x=filt(np.sign(np.sin(2*np.pi*f*q))+np.sign(np.sin(2*np.pi*f*1.26*q)),200,1100)*env(n,.03,.08); y=reverb(np.stack([x,x],1),2.5,.8,200,1500); put('amb',np.concatenate([y,np.zeros((SR,2))]),t,g,p)
horn(1.6,390,.35,.02,-.5); horn(2.1,390,.5,.02,-.5); horn(6.0,310,.6,.014,.6)
for i in range(3):  # passing cars, wet tyres
    n=int(4*SR); q=np.linspace(-1,1,n); x=noise(4,300,2600)*np.exp(-(q*2.4)**2); p=(q*(1 if i%2 else -1)+1)*np.pi/4; put('amb',np.stack([x*np.cos(p),x*np.sin(p)],1),.4+i*2.7,.05)
# ---------------- foley
def click(f=2500,d=.03,v=.5): n=int(d*SR); q=np.arange(n)/SR; return (np.sin(2*np.pi*f*q)+rng.standard_normal(n)*.5)*np.exp(-q*6/d)*v
def thud(f=90,d=.18,v=.6): n=int(d*SR); q=np.arange(n)/SR; return (np.sin(2*np.pi*f*q*(1-q))*np.exp(-q*22)+filt(rng.standard_normal(n),200,1800)*np.exp(-q*60)*.5)*v
def cloth(d=.5,v=.06): return noise(d,900,6000)*env(int(d*SR),d*.4,d*.5)*(1+.5*np.sin(np.arange(int(d*SR))/SR*60))*v
def tone(fs,d,v=.1): 
    n=int(d*SR); q=np.arange(n)/SR; return sum(np.sin(2*np.pi*f*q)+.3*np.sin(4*np.pi*f*q) for f in fs)*np.exp(-q*5/d)*env(n,.004,.05)*v
fx=lambda x,t,g=1.,p=0.: put('fx',x,t,g,p)
for k,m in enumerate((76,81,84)): fx(tone([hz(m)],.5,.09),at('s02',.25+.11*k))     # call connects
fx(cloth(.7),at('s02',.9),.6)
fx(cloth(.35,.05),at('s03',.8)); fx(cloth(.35,.05),at('s03',1.9)); fx(click(3400,.05,.22),at('s03',4.55),1,.3); fx(thud(140,.1,.18),at('s03',4.58),1,.3); fx(cloth(.4),at('s03',4.9))
for k in range(5): fx(thud(75,.16,.13),at('s04',.35+k*.72),1,-.3+.12*k)
fx(cloth(.9,.07),at('s06',.5)); fx(cloth(.6,.06),at('s06',2.0))
for o in(.35,1.25,2.05): n=int(.42*SR); q=np.arange(n)/SR; fx(noise(.42,1200,9000)*np.exp(-((q-.2)/.09)**2)*.16+np.pad(click(1500,.05,.09),(int(.3*SR),0))[:n] if False else noise(.42,1200,9000)*np.exp(-((q-.2)/.09)**2)*.16,at('s07a',o),1,.2)
fx(cloth(.4),at('s08a',.4)); fx(thud(320,.09,.35),at('s08a',1.75)); fx(click(1900,.04,.25),at('s08a',1.76))
for k in range(5): fx(thud(70,.15,.16),at('s09',.05+k*.34),1,-.4+.15*k)
fx(np.concatenate([click(900,.05,.25),np.zeros(int(.05*SR)),thud(160,.16,.25)]),at('s09',1.1))                # door handle
def water(d): x=noise(d,350,8000,True); m=(1+.35*filt(rng.standard_normal(len(x)),None,14)*12).clip(.5,1.6); return x*m[:,None]*env(len(x),.12,.25)[:,None]*.055
put('fx',water(4.0),at('s11',0)); fx(click(1200,.06,.22),at('s11',3.75))
for o in(.6,2.4): fx(tone([2100,3300],.12,.02),at('s14',o))
n=int(1.1*SR); q=np.arange(n)/SR; fx(noise(1.1,1500,9000)*env(n,.3,.4)*(1+np.sign(np.sin(2*np.pi*19*q))*.35)*.11,at('s13',.35)); fx(cloth(.9,.1),at('s13',.5))
for k in range(9): fx(click(rng.uniform(2200,4200),.025,.16),at('s17',2.1+k*.045+rng.uniform(0,.03)))       # pill bottle rattle
fx(tone([480],.18,.09),at('s17',4.75)); fx(tone([380],.28,.09),at('s17',4.93))                                 # call ends
for k in range(12): fx(click(rng.uniform(2000,4300),.025,.22),at('s18',.35+k*.05+rng.uniform(0,.04)))
fx(click(700,.07,.3),at('s18',.95)); fx(thud(120,.14,.18),at('s18',3.35)); fx(noise(.7,300,1500)*env(int(.7*SR),.25,.4)*.05,at('s18',3.9))
for o in(.6,2.2,3.6): fx(click(1800,.018,.1),at('s19',o))
fx(np.concatenate([click(3200,.03,.5),np.zeros(int(.05*SR)),click(2100,.05,.45)]),at('s20',2.6))               # shutter
fx(click(1800,.018,.1),at('s21',.7)); fx(click(1800,.018,.1),at('s21',1.4)); fx(click(1500,.03,.2),at('s21',4.6))
n=int(.45*SR); q=np.arange(n)/SR; fx(noise(.45,400,5000)*np.exp(-q*7)*env(n,.02,.1)*.2,at('s21',4.75))         # delete
fx(click(900,.04,.35),at('s22',1.2))                                                                            # phone locks
for o in(1.0,3.4): fx(noise(1.3,250,2200)*env(int(1.3*SR),.6,.6)*.022,at('s05',o))                               # breaths
# ---------------- score:  Angie = sparse piano, D minor;  Wendy = bright groove, F major
def P(t,m,d=4.5,v=.5,p=0.): put('music',piano(m,d,v),t,1,p)
put('music',pad([38,50,57,62],11.5,.26,700),.2)
for t,m,v in((1.4,74,.42),(2.5,72,.36),(3.6,69,.42),(5.4,65,.4),(6.5,64,.36),(7.6,62,.46),(8.8,57,.4)): P(t,m,5,v,.1)
P(3.6,38,6,.4); P(7.6,46,6,.4)
put('music',boom(.35),5.2)
bpm=98; bt=60/bpm
def groove(a,b,g=1.):
    t0,t1=span(a,b); n=int((t1-t0)*SR); x=np.zeros((n+4*SR,2),np.float32)
    ch=[(53,57,60,64),(50,53,57,60),(55,58,62,65),(48,52,55,58)]; c0=0
    def add(y,t,v,p=0.):
        i=int(t*SR); 
        if i>=n: return
        L=np.stack([y*(1-p),y*(1+p)],1)*v; e=min(len(x),i+len(L)); x[i:e]+=L[:e-i]
    for i in range(int((t1-t0)/bt*2)+1):
        t=i*bt/2+(.018 if i%2 else 0); c=ch[(i//8)%4]
        add(noise(.05,6000,14000)*np.exp(-np.arange(int(.05*SR))/SR*90),t,.07 if i%2 else .04,.25)
        if i%8 in(0,5): q=np.arange(int(.3*SR))/SR; add(np.sin(2*np.pi*(48*q+4*(1-np.exp(-q*30))))*np.exp(-q*13),t,.42)
        if i%4==2: add(noise(.18,900,7000)*np.exp(-np.arange(int(.18*SR))/SR*26),t,.11)
        if i%8==0:
            for m in c: add(piano(m+12,2.4,.35),t,.5,-.15)
        if i%8 in(3,6): add(piano(c[(i*3)%4]+24,1.2,.4),t,.55,.2)
        if i%8 in(0,3,5): q=np.arange(int(.34*SR))/SR; add(np.sin(2*np.pi*hz(c[0]-24+12*(i%8==5))*q)*np.exp(-q*5)*env(len(q),.005,.06),t,.26)
    x=x[:n]*env(n,.05,.12)[:,None]; put('music',filt(x,60,7000),t0,g)
groove('s03','s04',.55); groove('s07a','s08b',.55); groove('s10','s10',.5); groove('s12','s13',.55); groove('s15','s15',.5)
put('music',pad([50,57,65],7.5,.13,600),at('s05',.2)); 
for o,m in((.7,69),(2.2,65),(5.0,62)): P(at('s05',o),m,5,.36)
for o,m in((.4,64),(1.9,62)): P(at('s06',o),m,4.5,.36)
P(at('s06',.4),38,5,.4)
put('music',pad([46,53,62],7,.10,560),at('s09')); P(at('s09',.3),65,4,.33); P(at('s09',4.9),64,4,.33)
put('music',pad([43,55,58],5,.09,560),at('s11')); P(at('s11',.2),62,4,.3)
put('music',pad([45,52,61],5,.09,560),at('s14')); P(at('s14',.2),61,4,.33); P(at('s14',2.6),64,4,.3)
put('music',pad([38,50,57],9,.12,520),at('s16')); P(at('s16',.1),57,5,.36); P(at('s16',2.4),53,5,.34)
put('music',pad([34,46,53,58],11,.17,620),at('s18')); P(at('s18',.2),58,5,.34); P(at('s18',3.35),50,6,.4); put('music',boom(.4),at('s18',3.35))
for o,m,v in((1.2,74,.36),(2.5,72,.34),(3.8,69,.36),(5.2,65,.36)): P(at('s19',o),m,5,v)
put('music',pad([43,50,58,62],8,.16,760),at('s19',1.5)); put('music',pad([45,52,57,61],7.5,.17,900),at('s20',1.))
for o,m,v in((.2,64,.36),(1.5,62,.34)): P(at('s20',o),m,5,v)
P(at('s21',4.75),38,7,.55); P(at('s21',4.75),50,7,.4); put('music',boom(.65,4.5),at('s21',4.75)); put('music',pad([38,45,50,53],8,.15,520),at('s21',4.9))
C=END+T.BLACK                                      # end card: motif returns, resolves to F major (hope)
put('music',pad([41,48,57,60,65],T.CARD+.6,.24,1100),C-.3); put('music',boom(.5,4),C)
for o,m,v in((.0,74,.45),(.8,72,.4),(1.6,69,.45),(2.7,72,.42),(3.5,77,.5)): P(C+o,m,5,v,.1)
P(C,41,6,.45); P(C+3.5,53,5,.4)
# ---------------- mix
k=int(.12*SR); dk=np.convolve(duck,np.ones(k)/k,'same')
wet=reverb(bus['music'],3.2,.42)*(1-.45*dk)[:,None]
mix=bus['vox']*1.25+wet*.62+bus['amb']*(1-.25*dk)[:,None]+reverb(bus['fx'],.7,.16)*.95
mix=mix[:int(TOT*SR)]; mix[-int(1.6*SR):]*=np.linspace(1,0,int(1.6*SR))[:,None]**1.4
pk=np.percentile(np.abs(mix),99.97); mix=np.tanh(mix/pk*.92)*.89
out=sys.argv[1] if len(sys.argv)>1 else 'out/soundtrack.wav'; os.makedirs(os.path.dirname(out) or '.',exist_ok=True)
with wave.open(out,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes())
r=lambda x: round(20*np.log10(np.sqrt(np.mean(x**2))+1e-9),1)
print('wrote',out,round(TOT,2),'s  RMS dB',r(mix),{k:r(v) for k,v in bus.items()})
for s in T.table():
    a,b=int(s['start']*SR),int((s['start']+s['dur'])*SR); print(s['id'],r(mix[a:b]),'vox',r(bus['vox'][a:b]),'mus',r(wet[a:b]*.62),'amb',r(bus['amb'][a:b]),'fx',r(bus['fx'][a:b]))
