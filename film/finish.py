"""Final conform: grade, grain, titles, call overlay, end card, subtitles, sound. finish.py FRAMES_DIR SOUND.wav OUT.mp4 [draft]"""
import sys,os,subprocess,glob,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import timeline as T
FR,SND,OUT=sys.argv[1:4]; W,H,VH=1920,816,1080; rng=np.random.default_rng(3)
def font(names,s,wght=None):
    for p in names:
        if os.path.exists(p):
            f=ImageFont.truetype(p,s)
            if wght:
                try: f.set_variation_by_axes([wght])
                except Exception: pass
            return f
    return ImageFont.load_default(s)
CZ=['build/fonts/Cinzel.ttf']; LA='/usr/share/fonts/truetype/lato/Lato-%s.ttf'
yy,xx=np.mgrid[0:H,0:W]; VIG=(1-.30*np.clip(((xx/W-.5)**2*2.0+(yy/H-.5)**2*1.5)*1.55,0,1)**1.25)[...,None].astype(np.float32)
GR=[rng.standard_normal((H+64,W+64)).astype(np.float32) for _ in range(6)]; _b=lambda g,x:.24*np.roll(g,1,x)+.52*g+.24*np.roll(g,-1,x); GR=[_b(_b(g,0),1)*2.4 for g in GR]
LOOK=dict(city=((.97,1.,1.05),(1.03,1.,.95)),angie=((.93,1.,1.07),(1.05,1.,.93)),bath=((.94,1.03,1.03),(1.01,1.01,.95)),wendy=((1.0,.97,1.02),(1.05,1.,.96)))
def grade(a,k,i):
    lo,hi=LOOK[k]; l=a.mean(2,keepdims=True); a=a*(np.array(lo,np.float32)*(1-l)+np.array(hi,np.float32)*l); a=np.clip(a,0,1); a=a*(1-.16)+.16*(a*a*(3-2*a)); a=a*VIG; a=.012+a*.988
    g=GR[i%6]; ox,oy=rng.integers(0,64,2); n=g[oy:oy+H,ox:ox+W,None]; return a+n*.017*(1.1-l)
def track(d,x,y,s,f,sp,fill,anchor='c'):
    w=[d.textlength(c,font=f)+sp for c in s]; t=sum(w)-sp; x0=x-t/2 if anchor=='c' else x
    for c,q in zip(s,w): d.text((x0,y),c,font=f,fill=fill,anchor='lm'); x0+=q
    return t
def ease(a,b,t): x=min(1,max(0,(t-a)/(b-a))); return x*x*(3-2*x)
def over(a,L,al):
    m=np.asarray(L,np.float32)/255; k=m[...,3:]*al; return a*(1-k)+m[...,:3]*k
def title(t):
    L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L); al=ease(.9,1.9,t)*(1-ease(4.0,4.8,t))
    if al>0: track(d,W/2,H/2-14,"ANGEL’S CHRONICLES",font(CZ,92,600),14+t*2.2,(246,236,220,255)); track(d,W/2,H/2+66,'THE COMPARISON',font([LA%'Regular'],24),13+t*1.2,(236,214,184,235)); g=L.filter(ImageFilter.GaussianBlur(14)); return Image.alpha_composite(g,L),al
    al=ease(5.4,6.0,t)*(1-ease(8.0,8.7,t))
    if al>0: track(d,96,H-108,'KITTENE CITY',font([LA%'Bold'],30),9,(255,255,255,255),'l'); track(d,96,H-66,'6:39 PM',font([LA%'Light'],30),6,(255,214,160,255),'l'); return L,al
    return None,0
def callui(i,t):
    L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L); al=1-ease(4.78,4.95,t)
    d.rounded_rectangle((40,30,W-40,H-30),46,outline=(255,255,255,46),width=2); d.text((96,82),'Wendy',font=font([LA%'Bold'],40),fill='white',anchor='lm'); d.ellipse((96,112,108,124),fill=(90,230,120)); d.text((120,118),f'00:{52+int(t):02d}',font=font([LA%'Regular'],26),fill=(235,235,235),anchor='lm')
    fs=sorted(glob.glob('build/plates/feed/*.jpg'))
    if fs: p=Image.open(fs[(i+40)%len(fs)]).convert('RGB').crop((0,250,720,1330)).resize((200,300),Image.LANCZOS); m=Image.new('L',p.size,0); ImageDraw.Draw(m).rounded_rectangle((0,0,199,299),24,fill=255); L.paste(p,(W-290,72),m)
    pr=ease(4.55,4.72,t); r=44-5*pr; d.ellipse((W/2-r,H-110-r,W/2+r,H-110+r),fill=(232,52,60,255)); d.arc((W/2-26,H-122,W/2+26,H-78),205,335,fill='white',width=11); return L,al
def card(t):
    a=np.zeros((H,W,3),np.float32); a[:]=(.010,.010,.014); R=np.random.default_rng(9)
    for k in range(34):
        x,y,r,p,c=R.uniform(0,W),R.uniform(0,H),R.uniform(16,70),R.uniform(0,6.28),R.integers(0,3); x+=t*R.uniform(-14,14); y-=t*R.uniform(3,12); b=.05*(.6+.4*math.sin(t*.8+p))*ease(0,2,t); x0,x1,y0,y1=int(max(0,x-r)),int(min(W,x+r)),int(max(0,y-r)),int(min(H,y+r))
        if x1>x0 and y1>y0: q=np.hypot(xx[y0:y1,x0:x1]-x,yy[y0:y1,x0:x1]-y); a[y0:y1,x0:x1]+=(np.clip((r-q)/6,0,1)*b)[...,None]*np.array(((1,.62,.30),(1,.45,.55),(.45,.62,1))[c],np.float32)
    L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L); track(d,W/2,H/2-30,'Coming Soon',font(CZ,120,600),12+t*1.6,(248,226,186,255)); M=Image.new('RGBA',(W,H),(0,0,0,0)); track(ImageDraw.Draw(M),W/2,H/2+84,'By R&D studios',font([LA%'Regular'],38),8+t*.7,(235,230,224,255)); g=L.filter(ImageFilter.GaussianBlur(20))
    lw=int(260*ease(1.2,2.6,t)); ImageDraw.Draw(M).line((W/2-lw,H/2+40,W/2+lw,H/2+40),fill=(214,160,96,210),width=2)
    al=ease(.2,1.5,t); a=over(a,g,al*.8); a=over(a,L,al); a=over(a,M,ease(1.3,2.4,t)); sw=np.exp(-((xx-(-300+(t-1.4)*900))/120.)**2)[...,None]*(np.asarray(L,np.float32)[...,3:]/255)*.45; return (a+sw)*(1-ease(T.CARD-1.4,T.CARD-.15,t))
def srt(p):
    f=lambda t:f'{int(t//3600):02d}:{int(t//60)%60:02d}:{int(t)%60:02d},{int(t%1*1000):03d}'; o=[];n=1
    for s in T.table():
        for l,q in s['lines']:
            w=T.words(l); o.append(f"{n}\n{f(s['start']+q+w[0]['s'])} --> {f(s['start']+q+w[-1]['e']+.45)}\n{'WENDY' if l[0]=='w' else 'ANGIE'}: {T.SCRIPT[l]['text']}\n"); n+=1
    open(p,'w',encoding='utf8').write('\n'.join(o))
srt(OUT[:-4]+'.srt'); tb=T.table(); total=sum(s['frames'] for s in tb)+round((T.BLACK+T.CARD)*T.FPS)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(T.FPS),'-i','-','-i',SND,'-i',OUT[:-4]+'.srt','-map','0:v','-map','1:a','-map','2:s','-vf',f'pad={W}:{VH}:0:{(VH-H)//2}:black,format=yuv420p','-c:v','libx264','-preset','veryfast' if 'draft' in sys.argv else 'slow','-crf','23' if 'draft' in sys.argv else '17','-profile:v','high','-c:a','aac','-b:a','256k','-c:s','mov_text','-metadata:s:s:0','language=eng','-movflags','+faststart','-t',f'{total/T.FPS:.3f}',OUT],stdin=subprocess.PIPE)
put=lambda a:p.stdin.write((np.clip(a,0,1)*255+.5).astype(np.uint8).tobytes()); miss=[]; last=None; prev=None
for s in tb:
    for i in range(1,s['frames']+1):
        t=(i-1)/T.FPS; f=f"{FR}/{s['id']}/{i:04d}.jpg"
        if os.path.exists(f):
            im=Image.open(f).convert('RGB'); im=im if im.size==(W,H) else im.resize((W,H),Image.LANCZOS); last=np.asarray(im,np.float32)/255
        else: miss.append(f)
        a=last if last is not None else np.zeros((H,W,3),np.float32)
        if s['id']=='s02_phone' and i<=12 and prev is not None: k=ease(0,13,i); a=prev*(1-k)+a*k
        if s['set']=='city' and i==s['frames']: prev=last
        a=grade(a,s['set'],i)
        if s['id']=='s01_aerial': L,al=title(t); a=over(a,L,al) if al>0 else a; a=a*ease(0,1.1,t)
        if s['id']=='s17_phonepov': L,al=callui(i,t); a=over(a,L,al)*(1-ease(4.95,5.1,t))
        if s['id']=='s22_dark': a=a*(1-ease(2.75,3.5,t))
        put(a)
for _ in range(round(T.BLACK*T.FPS)): put(np.zeros((H,W,3),np.float32))
for i in range(round(T.CARD*T.FPS)): put(card(i/T.FPS)+rng.standard_normal((H,W,1))*.006)
p.stdin.close(); print('ffmpeg',p.wait(),'frames',total,'missing',len(miss),miss[:12])
