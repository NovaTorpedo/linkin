"""Phone screens and magazine pages, drawn over the rendered plates (Pillow). ui.py pages | ui.py screens"""
import sys,os,glob
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageEnhance
PL='build/plates'; F='/usr/share/fonts/truetype/lato/Lato-%s.ttf'
def ft(n,s):
    for p in(F%n,'/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p,s)
    return ImageFont.load_default()
def cover(im,w,h,cy=.5): return ImageOps.fit(im.convert('RGB'),(w,h),Image.LANCZOS,centering=(.5,cy))
W,H=720,1560
def shade(im,top=260,bot=420):
    g=Image.new('L',(1,H),0)
    for y in range(H): g.putpixel((0,y),int(max(0,1-y/top)*150+max(0,(y-H+bot)/bot)*190))
    im.paste(Image.new('RGB',(W,H),(0,0,0)),(0,0),g.resize((W,H))); return im
def bar(d,t='6:39',c='white'):
    d.text((56,30),t,font=ft('Bold',34),fill=c); d.rounded_rectangle((608,36,656,60),7,outline=c,width=3); d.rectangle((613,41,634,55),fill=c); d.rectangle((658,44,662,52),fill=c)
    for i in range(4): d.rectangle((548+i*11,58-6*(i+1),555+i*11,60),fill=c)
def call(im,name,sub,pip=None):
    im=shade(im); d=ImageDraw.Draw(im); bar(d); d.text((W/2,128),name,font=ft('Bold',52),fill='white',anchor='mm'); d.text((W/2,184),sub,font=ft('Regular',32),fill=(225,225,225),anchor='mm')
    if pip is not None: p=cover(pip,170,250,.35); m=Image.new('L',p.size,0); ImageDraw.Draw(m).rounded_rectangle((0,0,169,249),26,fill=255); im.paste(p,(W-206,232),m)
    for i,c in enumerate(((255,255,255,60),(255,255,255,60),(255,255,255,60),(232,52,60,255))):
        x=126+i*156; o=Image.new('RGBA',(120,120),(0,0,0,0)); q=ImageDraw.Draw(o); q.ellipse((0,0,119,119),fill=c)
        if i==0: q.rounded_rectangle((30,44,72,78),8,fill='white'); q.polygon([(76,60),(92,46),(92,76)],fill='white')
        if i==1: q.rounded_rectangle((49,28,71,68),11,fill='white'); q.arc((38,44,82,82),0,180,fill='white',width=5); q.line((60,82,60,94),fill='white',width=5)
        if i==2: q.polygon([(34,50),(50,50),(66,36),(66,84),(50,70),(34,70)],fill='white'); q.arc((56,42,86,78),-60,60,fill='white',width=5)
        if i==3: q.arc((26,46,94,110),205,335,fill='white',width=14)
        im.paste(o,(x-60,H-210),o)
    return im
def pages():
    m=[Image.open(f'{PL}/mag{i}.jpg') if os.path.exists(f'{PL}/mag{i}.jpg') else Image.new('RGB',(600,820),(150,90,100)) for i in range(4)]; w,h=800,1100
    def words(d,x,y,wd,n,c=(60,55,55)): 
        import random; r=random.Random(x*y+n)
        for i in range(n): d.rectangle((x,y+i*15,x+wd*(1 if i<n-1 else .6)*r.uniform(.93,1),y+i*15+5),fill=c)
    T=['BARE\nBOLD','THE NEW\nGLOW','SOFT\nPOWER','LAGOS\nTO SEOUL','OWN\nTHE ROOM','LESS IS\nLUXE','AFTER\nDARK','VELVET\nHOUR']
    for i in range(8):
        im=m[(i*3+i//4)%4]; p=Image.new('RGB',(w,h),(247,243,238)); d=ImageDraw.Draw(p)
        if i%3!=2: p.paste(cover(im,w,h,.3)); d=ImageDraw.Draw(p); d.multiline_text((48,h-300),T[i],font=ft('Black',104),fill='white',spacing=0); d.text((50,54),'DIVA · KITTENE',font=ft('Bold',28),fill='white')
        else: p.paste(cover(im,w-120,640,.3),(60,60)); d.multiline_text((60,730),T[i].replace('\n',' '),font=ft('Black',62),fill=(190,30,80)); [words(d,60+k*235,830,205,14) for k in range(3)]
        d.text((w-60,h-46),str(24+i),font=ft('Regular',24),fill='white' if i%3!=2 else (90,90,90),anchor='rm'); p.save(f'{PL}/page{i}.jpg',quality=93)
def screens():
    os.makedirs(PL+'/feed',exist_ok=True); sel=Image.open(f'{PL}/p_selfie.jpg'); ph=Image.open(f'{PL}/p_photo.jpg'); dim=ImageEnhance.Brightness(sel).enhance(.62)
    for i,f in enumerate(sorted(glob.glob(PL+'/p_feed/*.jpg'))): call(cover(Image.open(f),W,H),'Wendy',f'00:{i//24+7:02d}',dim).save(f'{PL}/feed/{i+1:04d}.jpg',quality=88)
    call(cover(dim,W,H),'Angie','00:24',ph).save(PL+'/ui_angiecall.jpg',quality=90)
    a=cover(ph,W,H,.4); shade(a,200,460); d=ImageDraw.Draw(a); bar(d,'6:47'); d.ellipse((36,100,108,172),fill=(220,120,150)); a.paste(cover(ph,64,64,.25),(40,104)); d.text((126,112),'wendy.wiya',font=ft('Bold',34),fill='white'); d.text((126,150),'Kittene City',font=ft('Regular',26),fill=(230,230,230)); d.text((40,H-210),'2,481 likes',font=ft('Bold',36),fill='white'); d.text((40,H-160),'wendy.wiya  born to slay',font=ft('Regular',34),fill='white'); d.text((40,H-108),'View all 312 comments',font=ft('Regular',28),fill=(200,200,200)); a.save(PL+'/ui_wendy.jpg',quality=93)
    c=cover(dim,W,H); shade(c,180,380); d=ImageDraw.Draw(c); bar(d,'6:48'); d.ellipse((W/2-64,H-230,W/2+64,H-102),outline='white',width=8); d.ellipse((W/2-50,H-216,W/2+50,H-116),fill='white'); c.save(PL+'/ui_selfcam.jpg',quality=92)
    b=cover(sel,W,H); g=b.copy(); shade(g,170,260); d=ImageDraw.Draw(g); bar(d,'6:48'); d.text((W/2,118),'Today  6:48 PM',font=ft('Bold',32),fill='white',anchor='mm')
    def bin_(d,x,y,c): d.rectangle((x-18,y-16,x+18,y+26),outline=c,width=5); d.line((x-27,y-18,x+27,y-18),fill=c,width=5); d.line((x-8,y-26,x+8,y-26),fill=c,width=5)
    bin_(d,W-90,H-92,'white'); d.polygon([(70,H-84),(90,H-112),(110,H-84)],outline='white',width=5); d.line((90,H-112,90,H-64),fill='white',width=5); g.save(PL+'/ui_selfie.jpg',quality=93)
    x=g.filter(ImageFilter.GaussianBlur(14)); x=ImageEnhance.Brightness(x).enhance(.5); d=ImageDraw.Draw(x); d.rounded_rectangle((40,H-420,W-40,H-250),34,fill=(44,44,48)); d.text((W/2,H-335),'Delete Photo',font=ft('Bold',44),fill=(255,70,66),anchor='mm'); d.rounded_rectangle((40,H-230,W-40,H-110),34,fill=(58,58,62)); d.text((W/2,H-170),'Cancel',font=ft('Bold',42),fill='white',anchor='mm'); x.save(PL+'/ui_delete.jpg',quality=92)
    e=Image.new('RGB',(W,H),(10,10,12)); d=ImageDraw.Draw(e); bar(d,'6:48',(150,150,150)); d.text((W/2,H/2-20),'No Photos',font=ft('Bold',46),fill=(120,120,126),anchor='mm'); e.save(PL+'/ui_empty.jpg',quality=92)
    o=Image.new('RGB',(W,H)); d=ImageDraw.Draw(o); [d.line((0,y,W,y),fill=(20+y//30,26+y//40,58+y//22)) for y in range(H)]; bar(d,'6:46'); d.text((W/2,330),'6:46',font=ft('Light',170),fill='white',anchor='mm'); d.text((W/2,450),'Tuesday',font=ft('Regular',42),fill=(225,225,235),anchor='mm'); o.save(PL+'/home.jpg',quality=92)
{'pages':pages,'screens':screens}[sys.argv[1]]()
