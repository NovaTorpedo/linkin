"""Direction: blocking, performance and camera for each shot. make(id) -> update(t) called once per frame."""
import bpy, math, os
from mathutils import Vector as V, Matrix, Quaternion, noise
import kit as K, sets as S, timeline as T
from rigpose import Actor, keys, smooth, lerp, wob
X=V((1,0,0)); Y=V((0,1,0)); Z=V((0,0,1))
class Cam:
    def __init__(s):
        s.o=K.link(bpy.data.objects.new('cam',bpy.data.cameras.new('cam'))); bpy.context.scene.camera=s.o; s.o.rotation_mode='QUATERNION'; s.d=s.o.data; s.d.clip_start=.008; s.d.clip_end=900; s.d.dof.use_dof=True; s.d.dof.aperture_blades=9; s.last=None
    def set(s,t,pos,tgt,lens=50,focus=None,f=2.0,hand=1.,roll=0.,seed=1.):
        """operator-held camera: slow drift plus small tremor"""
        pos=V(pos); tgt=V(tgt); D=(tgt-pos).length; h=hand
        pos=pos+V((wob(t,seed,.55),wob(t,seed+2,.5),wob(t,seed+4,.6)))*.010*h+V((wob(t,seed+6,2.6),0,wob(t,seed+8,2.9)))*.0016*h
        tg=tgt+V((wob(t,seed+11,.7),wob(t,seed+13,.7),wob(t,seed+15,.8)))*.013*h*D
        q=(tg-pos).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(roll+.35*h*wob(t,seed+17,.6)))
        if s.last and s.last.dot(q)<0: q=-q
        s.last=q; s.o.location=pos; s.o.rotation_quaternion=q; s.d.lens=lens; s.d.dof.aperture_fstop=f; s.d.dof.focus_distance=max(.03,(V(focus)-pos).length if focus is not None and not isinstance(focus,(int,float)) else (focus or D))
    def commit(s,fr): s.o.keyframe_insert('location',frame=fr); s.o.keyframe_insert('rotation_quaternion',frame=fr); s.d.keyframe_insert('lens',frame=fr); s.d.dof.keyframe_insert('focus_distance',frame=fr); s.d.dof.keyframe_insert('aperture_fstop',frame=fr)
def actor(name):
    p=os.path.abspath(f'build/{name}.blend')
    with bpy.data.libraries.load(p) as (a,b): b.objects=a.objects
    for o in b.objects:
        if o and not o.users_scene: K.link(o)
    rig=next(o for o in b.objects if o.type=='ARMATURE'); ms=[bpy.data.objects[n] if n in bpy.data.objects else next(o for o in b.objects if o.name.startswith(n)) for n in rig['meshes'].split(',')]
    rig.rotation_mode='XYZ'; bpy.context.view_layer.update(); return Actor(name,rig,ms)
def eye(a): return a.w((a.head('eye.L')+a.head('eye.R'))/2)
class Shot:
    def __init__(s,sid):
        s.id=sid; s.cam=Cam(); s.cuts=[]; s.props=[]; s.screen=None; s.lights=[]; s.uv=None; s.t0=None
    def prop(s,o): s.props.append(o); return o
    def img(s,phone,fn): s.screen=(bpy.data.objects[phone['screen']],fn)
def P(*a): return V(a)
PLATE=os.path.abspath('build/plates')
def feed(t,base=0.): return f'{PLATE}/feed/{1+int((t+base)*T.FPS)%120:04d}.jpg'
def glow(col=(.62,.76,1),e=1.1): 
    o=K.area('glow',(0,0,1),(0,0,2),e,.075,col,.15); o.rotation_mode='QUATERNION'; return o
def setglow(o,c,n,e,dist=.012): o.location=V(c)+V(n)*dist; o.rotation_quaternion=V(n).to_track_quat('-Z','Y'); o.data.energy=e
def angie_bed(a,t,lean=6.,yaw=0.): a.reset(); a.sit(.06,.42,.445,.43,yaw); a.vary(t); a.bend(fwd=lean)
def lap(a,sd,t):
    sg=1 if sd=='L' else -1; p=a.w(a.head('spine05')); a.arm(sd,p+V((sg*.15,-.25,.115)),V((sg*.8,.5,-.3)),V((-sg*.35,-.9,-.12)),V((0,-.1,-1))); a.curl(sd,18,10)
def make(sid):
    s=Shot(sid); sh=next((q for q in T.table() if q['id']==sid),None) or dict(id=sid,start=0,frames=120,dur=5.,set='wendy' if sid!='p_selfie' else 'angie',lines=[('w01',1.7)] if sid=='p_feed' else [])
    s.sh=sh; globals()[sid](s,sh); return s
# ---------------------------------------------------------------- CITY
def s01_aerial(s,sh):
    c=S.city(); s.cam.d.dof.use_dof=False; w=c['win']
    def up(t):
        c['rain'](t); k=smooth(0,9.9,t); k2=k**1.25
        p=keys(t,(0,P(-30,-66,50)),(4.6,P(-17,-34,30)),(9.95,P(w.x+.1,w.y-2.0,w.z+.06))); m=smooth(1.,8.0,t); tg=V(lerp(P(6,78,40),P(w.x,w.y,w.z),m)); s.cam.set(t,p,tg,lerp(27,34,k),None,8,hand=lerp(.9,.35,k)*.35*(1 if t<8 else .5)); s.cam.d.dof.focus_distance=50
    s.up=up
# ---------------------------------------------------------------- ANGIE, BEDROOM
def _bed(s,dark=0.):
    e=S.angie(dark=dark); a=actor('angie'); ph=s.prop(K.phone('ph',f'{PLATE}/home.jpg',2.0,(.10,.16,.24))); g=glow(); angie_bed(a,0); s.a=a; return e,a,ph,g,eye(a)
def s02_phone(s,sh):
    e,a,ph,g,E=_bed(s); s.img(ph,lambda t: feed(t)); c0=E+P(-.02,-.33,-.17)
    def up(t):
        e['rain'](t); angie_bed(a,t,7); c=c0+P(.004*wob(t,2),0,.005*wob(t,4)); n=(E+P(0,0,-.02)-c).normalized(); a.look(c,.85); a.eyes(c); a.expr(mouthSmile=.35); a.blink(t); a.hold_phone('R',c,n,Z,P(-.5,.2,-1),press=.3*smooth(.1,.3,t)*(1-smooth(.4,.6,t))); lap(a,'L',t); K.pose_phone(ph,c,n); setglow(g,c,n,.14)
        k=smooth(.3,4.85,t); u=(Z-n*Z.dot(n)).normalized(); p=V(lerp(E+P(.25,.36,.10),c+n*.082,k**1.4)); s.cam.set(t,p,V(lerp(c+P(.03,0,.03),c+u*.012,smooth(0,3.4,t))),lerp(42,36,k),c,2.4,hand=.9*(1-k*.85))
    s.up=up
def s05_silence(s,sh):
    e,a,ph,g,E=_bed(s); s.img(ph,lambda t: feed(t,1.)); c0=E+P(.03,-.31,-.235)
    def up(t):
        e['rain'](t); angie_bed(a,t,6+3*smooth(.8,3,t)); c=c0; n=(E-c).normalized(); d=smooth(.5,2.4,t); lk=keys(t,(0,c),(2.0,c),(2.9,c+P(-.16,.03,-.16)),(3.6,c+P(-.16,.03,-.16)),(4.0,c),(5.4,c),(6.2,c+P(.18,.1,-.2)))
        a.look(lk,.62,tilt=-3*d); a.eyes(lk); sm=max(.62*(1-d),keys(t,(3.6,0.),(4.0,.42),(5.0,.34),(5.9,0.))); a.expr(mouthSmile=sm,cheekSquint=sm*.6,browInnerUp=.15+.55*d,mouthFrown=.32*smooth(2,3,t)*(1-smooth(3.5,3.8,t))+.3*smooth(5.4,6.2,t),mouthPress=.45*smooth(2.4,3,t)*(1-smooth(3.4,3.7,t)),eyeSquint=.12*d,mouthRollLower=.3*smooth(5.3,6,t)); a.blink(t,(2.15,3.45,5.35)); a.speak(sh,t,.75)
        a.hold_phone('R',c,n,Z,P(-.6,.2,-1)); lap(a,'L',t); K.pose_phone(ph,c,n); setglow(g,c,n,1.5); s.cam.set(t,E+P(-.13,lerp(-.60,-.98,smooth(0,6.6,t)),.035),E+P(.0,0,lerp(-.022,-.05,t/6.6)),68,E+P(0,-.06,0),2.0,.8,seed=4)
    s.up=up
def s06_sweater(s,sh):
    e,a,ph,g,E=_bed(s); g.data.energy=.0; K.pose_phone(ph,P(-.35,.50,.475),Z,Y); s.img(ph,lambda t: feed(t,2.)); s.cuts=[1.9];
    k1=K.area('soft',(-1.0,-1.3,1.7),(.2,-.5,.9),20,.8,(1,.78,.58),glossy=False)
    def up(t):
        e['rain'](t); a.reset(); a.place(.22,-.42,0,0 if t<1.9 else 0); a.vary(t); a.bend(fwd=5+3*smooth(.3,1.2,t)); a.stand(); p=a.w(a.head('spine05')); q=smooth(.3,.95,t); r=smooth(2.1,3.0,t); pull=q*(1-.0)*(.045+.02*math.sin(t*3.2))*(1-r)
        for sd,sg in(('L',1),('R',-1)): a.arm(sd,p+V((sg*lerp(.17,.135,q),-.235-pull-.01*r,.05+.055*r)),V((sg*1,.55,-.25)),V((-sg*.75,-.35,-.55+.3*r)),V((-sg*.35,1,.0))); a.curl(sd,[34*q+8]*4,18)
        d=a.w(a.head('spine03'))+P(0,-.33,-.12); a.look(d,.9); a.eyes(d); a.expr(browInnerUp=.6,mouthFrown=.3,mouthPress=.3); a.blink(t,(2.5,)); En=eye(a)
        if t<1.9: s.cam.set(t,p+P(-.34,-.98,.16),p+P(0,-.1,.10+.03*t),62,p+P(0,-.22,.1),2.4,.9,seed=7)
        else: k=smooth(1.9,3.8,t); s.cam.set(t,p+P(-1.25,-.18,.30),p+P(0,-.07,lerp(.20,.34,k)),55,p+P(-.12,-.05,.3),2.6,.8,seed=9)
    s.up=up
def _zoomuv(z,cx,cy):
    h=.5/z; cx=min(1-h,max(h,cx)); cy=min(1-h,max(h,cy)); return [(cx-h,cy-h),(cx+h,cy-h),(cx+h,cy+h),(cx-h,cy+h)]
def s19_compare(s,sh):
    e,a,ph,g,E=_bed(s,.55); s.img(ph,lambda t: f'{PLATE}/ui_wendy.jpg'); c0=E+P(-.01,-.30,-.18); s.uvf=lambda t:_zoomuv(keys(t,(.6,1.),(1.5,1.55),(2.2,1.55),(3.2,2.3),(3.7,2.3),(5.2,2.6)),keys(t,(.6,.5),(3.2,.5)),keys(t,(.6,.5),(1.5,.60),(2.2,.60),(3.2,.42),(3.7,.42),(5.2,.62)))
    def up(t):
        e['rain'](t); angie_bed(a,t,12); c=c0+P(.003*wob(t,2),0,.004*wob(t,4)); n=(E+P(0,-.04,-.04)-c).normalized(); a.look(c,.9); a.eyes(c); a.expr(browInnerUp=.5,mouthFrown=.25); a.blink(t); a.hold_phone('R',c,n,Z,P(-.5,.2,-1)); u=(Z-n*Z.dot(n)).normalized(); pi=.03*math.sin(min(1,max(0,(t-.6)/.9))*3.14)+.03*math.sin(min(1,max(0,(t-2.2)/1.))*3.14)
        a.arm('L',c+n*.062+X*(.120+pi)-u*.075,P(.8,.1,-1),V((-.75,-.05,.6)),-n); a.curl('L',[16,44,58,64],16); K.pose_phone(ph,c,n); setglow(g,c,n,.13); k=smooth(0,6,t); s.cam.set(t,V(lerp(E+P(-.27,.30,.10),E+P(-.15,.10,.055),k)),c+P(0,0,lerp(.02,.0,k)),55,c,2.2,.9,seed=3)
    s.up=up
def s20_selfie(s,sh):
    e,a,ph,g,E=_bed(s,.55); s.img(ph,lambda t: f'{PLATE}/ui_selfcam.jpg'); fl=glow((1,.97,.92),0); s.lights=[fl]
    def up(t):
        e['rain'](t); r=smooth(.1,1.0,t)*(1-.8*smooth(3.0,3.9,t)); angie_bed(a,t,8-5*r); c=V(lerp(E+P(-.02,-.30,-.20),E+P(-.07,-.255,-.02),r)); n=(E-c).normalized(); a.look(c,.8,tilt=5*r); a.eyes(c); sm=keys(t,(.9,0.),(1.7,.72),(2.75,.72),(3.3,.0)); a.expr(mouthSmile=sm,cheekSquint=sm*.35,eyeWide=.25*r,browInnerUp=lerp(.55,.3,r),mouthFrown=.4*smooth(3.2,3.8,t),eyeSquint=.5*smooth(2.6,2.64,t)*(1-smooth(2.7,2.95,t)),jawOpen=.05*sm); a.blink(t,(2.72,)); a.hold_phone('R',c,n,Z,P(-.6,.1,-1),press=.8*smooth(2.4,2.58,t)*(1-smooth(2.7,2.9,t))); lap(a,'L',t); K.pose_phone(ph,c,n); f=1. if 2.58<=t<2.70 else 0.; setglow(g,c,n,1.4); setglow(fl,c+n*.004,n,3.2*f); s.cam.set(t,E+P(.40,-.80,-.02)+P(-.06,.05,0)*smooth(0,4,t),E+P(-.045,-.09,-.03),58,E+P(.02,-.05,0),2.2,.9,seed=12)
    s.up=up
def s21_disgusting(s,sh):
    e,a,ph,g,E=_bed(s,.6); s.cuts=[2.3,4.25]; c0=E+P(0,-.29,-.17)
    s.img(ph,lambda t: f'{PLATE}/ui_selfie.jpg' if t<4.55 else f'{PLATE}/ui_delete.jpg' if t<4.80 else f'{PLATE}/ui_empty.jpg'); s.uvf=lambda t:_zoomuv(keys(t,(.65,1.),(1.5,2.1),(4.2,2.1)) if t<4.25 else 1.,.5,keys(t,(.65,.5),(1.5,.60)) if t<4.25 else .5)
    def up(t):
        e['rain'](t); angie_bed(a,t,12+3*smooth(2.5,4,t)); c=c0; n=(E+P(0,-.04,-.03)-c).normalized(); u=(Z-n*Z.dot(n)).normalized(); a.look(c,.75,tilt=-4,drop=3*smooth(3.2,4.2,t)); a.eyes(c); a.expr(browInnerUp=.75,browDown=.25,mouthFrown=.5,noseSneer=.45*smooth(2.4,2.8,t)*(1-smooth(3.4,4,t)),eyeSquint=.35,mouthPress=.4*smooth(3.5,4,t),mouthShrugLower=.35*smooth(3.4,4,t)); a.blink(t,(3.55,)); a.speak(sh,t,.8); a.hold_phone('R',c,n,Z,P(-.5,.2,-1))
        tap=smooth(4.35,4.52,t)*(1-smooth(4.62,4.85,t))+.6*smooth(.4,.62,t)*(1-smooth(1.5,1.8,t)); a.arm('L',c+n*(.086-.024*tap)+X*.11-u*lerp(.10,.13,smooth(4.2,4.5,t)),P(.8,.1,-1),V((-.70,-.12,.55)),-n); a.curl('L',[10,48,62,66],20); K.pose_phone(ph,c,n); setglow(g,c,n,((1.5 if 2.3<=t<4.25 else .10) if t<4.8 else .05))
        sv=(E+P(-.21,-.03,.05)-c).normalized()
        if t<2.3: s.cam.set(t,c+sv*lerp(.29,.245,t/2.3)+u*.02,c,50,c,2.8,.35,seed=2)
        elif t<4.25: s.cam.set(t,E+P(-.08,lerp(-.60,-.52,smooth(2.3,4.2,t)),-.05),E+P(0,0,-.02),80,E+P(0,-.06,0),1.8,.6,seed=6)
        else: s.cam.set(t,c+sv*lerp(.26,.32,smooth(4.7,6.5,t))+u*.02,c,50,c,2.8,.35,seed=2)
    s.up=up
def s22_dark(s,sh):
    e,a,ph,g,E=_bed(s,.92); s.img(ph,lambda t: f'{PLATE}/ui_empty.jpg' if t<1.2 else None); bolt=K.area('bolt',(-.1,2.6,2.6),(0,.2,.6),0,1.6,(.70,.80,1),1.2)
    def up(t):
        e['rain'](t); lo=smooth(1.3,2.8,t); angie_bed(a,t,13+7*lo); c=E+P(0,-.29,-.19)+P(0,.03,-.16)*lo; n=(E-c).normalized(); a.look(c,.85,drop=9*lo); a.eyes(c); a.expr(browInnerUp=.7,mouthFrown=.5,eyeBlink=.35*lo); a.blink(t); a.hold_phone('R',c,n,Z,P(-.5,.2,-1)); lap(a,'L',t); K.pose_phone(ph,c,n); setglow(g,c,n,1.0 if t<1.2 else 0.); fl=max(0,1-abs(t-.32)/.06)+.6*max(0,1-abs(t-.50)/.10); bolt.data.energy=170*fl; bolt.data.keyframe_insert('energy',frame=round(t*T.FPS)+1); s.cam.set(t,P(1.25,-1.95-.10*t/3.6,1.28),P(-.05,.55,.98),33,E,2.8,.5,seed=8)
    s.up=up
# ---------------------------------------------------------------- ANGIE, BATHROOM (she faces +Y, the mirror)
SHELF=P(.27,.892,1.172); SN=P(0,-.965,.26)
def bottle():
    r=K.link(bpy.data.objects.new('bottle',None)); am=K.principled('amber',(.85,.32,.05),.06,trans=.85,ior=1.45); w=K.principled('capw',(.88,.88,.86),.35); b=K.lathe('bo',[(0,0),(.0185,0),(.0195,.002),(.0195,.052),(.016,.057),(.016,.062)],(0,0,0),am); c=K.cyl('bc',(0,0,.066),.0185,.018,w,40,bev=.002); l=K.cyl('blab',(0,0,.028),.0198,.030,K.principled('lab',(.82,.80,.74),.7),40); ps=[]
    for i in range(16): p=K.ball('pil',(.010*math.cos(i*2.4)*(i%3)/2,.010*math.sin(i*2.4)*(i%3)/2,.006+.0021*i),.0042,K.principled('pill',(.93,.92,.88),.45,sss=.2),(1,1,.55),12); p.parent=r
    for o in(b,c,l): o.parent=r
    r.rotation_mode='QUATERNION'; r['cap']=c.name; return r
def _bath(s,phone=True):
    e=S.bath(); a=actor('angie'); a.reset(); a.place(0,.17,0,180); a.stand(); s.a=a; ph=s.prop(K.phone('ph',f'{PLATE}/home.jpg',1.7,(.10,.16,.24))); K.pose_phone(ph,SHELF,SN); g=glow(e=.4); setglow(g,SHELF,SN,.35); s.bot=s.prop(bottle()); s.bot.location=P(.12,.875,1.094); return e,a,ph,g,eye(a)
def _sink(a,t,fwd=4.,y=.17): a.reset(); a.place(0,y,0,180); a.vary(t); a.bend(fwd=fwd); a.stand()
def refl(p): return P(p.x,2*.939-p.y,p.z)
def s09_doorway(s,sh):
    e,a,ph,g,E=_bath(s); s.img(ph,lambda t: feed(t,.5))
    for n in('mirror','mframe','shelf'): 
        for o in bpy.data.objects:
            if o.name.startswith(n): o.visible_camera=False
    def up(t):
        k=smooth(0,2.1,t); y=lerp(-2.25,-.42,1-(1-min(1,t/2.1))**1.6); st=1-smooth(1.7,2.1,t); a.reset(); a.place(-.10,y,0,180); a.vary(t); a.bend(fwd=4+3*st); d=y+2.25; a.pelvis(a.w(a.rest['spine05'].to_translation())+P(.012*math.sin(d/.46*3.14)*st,0,-.012-.012*abs(math.sin(d/.46*3.14))*st))
        for sd,sg,o in(('L',-1,0.),('R',1,.5)):
            f=(d/.92+o)%1; r=a.rest['foot.'+sd].to_translation(); off=(.27-f*.92) if f<.6 else lerp(-.28,.27,smooth(.6,1.,f)); lift=.07*math.sin((f-.6)/.4*3.14) if f>.6 else 0; a.leg(sd,P(-.10+sg*.075,y+off*st-r.y*a.sc,r.z*a.sc+lift*st),P(sg*.1,1,0),(-sg)*6)
        En=eye(a); c=En+P(.13,.31,-.17); n=(En-c).normalized(); q=smooth(1.9,2.4,t)*(1-smooth(4.2,4.9,t)); a.look(c+P(0,.1,.02),.7,tilt=6*q*math.sin(t*5)); a.eyes(c); sm=keys(t,(.8,.05),(1.7,.68),(4.9,.72),(5.8,.25)); a.expr(mouthSmile=sm,cheekSquint=.25*sm,browInnerUp=.45,browOuterUp=.2*q,mouthStretch=.15*sm); a.blink(t,(2.0,4.9)); a.speak(sh,t); a.hold_phone('R',c,n,Z,P(.6,-.2,-1)); K.pose_phone(ph,c,n); setglow(g,c,n,.7)
        if q<.02: a.relax('L',t)
        else:
            sh_=a.w(a.head('upperarm01.L')); w=25*math.sin(t*9.5)*q; pn=Quaternion(P(0,1,0),math.radians(w))@P(0,0,-1); a.arm('L',V(lerp(sh_+P(-.10,.05,-.46),En+P(-.17,.26,-.28),q)),P(-.7,-.3,-1),P(.25,.95,.05+.15*q),pn); a.curl('L',6,5)
        z=smooth(2.5,5.0,t); s.cam.set(t,V(lerp(P(.34,.86,1.18),P(.10,.62,En.z+.03),z)),V(lerp(P(-.08,y,lerp(.90,1.20,smooth(.5,2.1,t))),En+P(0,0,-.03),smooth(1.4,3.4,t))),lerp(24,52,z),En+P(0,.05,0),2.6,.9,seed=5)
    s.up=up
def s11_tap(s,sh):
    e,a,ph,g,E=_bath(s); s.img(ph,lambda t: feed(t,1.5)); w=S.tapwater()
    def up(t):
        _sink(a,t,15,.205); on=1-smooth(3.6,3.8,t); w(t,.90,on); r=t*7.5
        for sd,sg in(('L',-1),('R',1)): a.arm(sd,P(sg*(.062+.010*math.sin(r)),.704+.016*math.sin(r+(1.6 if sg>0 else 0)),.925+.008*math.cos(r)),P(sg,-.5,-.4),V((-sg*.42,.88,-.18)),V((-sg*.75,.05,-.5 if sg>0 else .5))); a.curl(sd,16+6*math.sin(r),10)
        En=eye(a); k=smooth(.7,1.7,t); lk=V(lerp(P(0,.72,.9),SHELF,k)); a.look(lk,.8); a.eyes(lk); a.expr(browOuterUp=.4*k,browInnerUp=.4,mouthSmile=.25*k); a.blink(t); a.speak(sh,t); m=smooth(.5,2.0,t); s.cam.set(t,V(lerp(P(.44,.60,1.13),P(.40,.36,1.30),m)),V(lerp(P(0,.73,.93),SHELF+P(-.10,.0,.03),m)),lerp(50,46,m),V(lerp(P(0,.72,.92),SHELF,smooth(.9,1.8,t))),2.4,.9,seed=3)
    s.up=up
def s14_try(s,sh):
    e,a,ph,g,E=_bath(s); s.img(ph,lambda t: feed(t,2.))
    def up(t):
        _sink(a,t,4); En=eye(a); h=smooth(1.6,2.4,t)*(1-smooth(3.5,4.2,t)); m=refl(En); a.look(V(lerp(SHELF,m,smooth(1.1,1.7,t))),.75,tilt=5*h); a.eyes(V(lerp(SHELF,m,smooth(1.,1.5,t)))); sm=keys(t,(.3,.1),(.8,.62),(1.5,.5),(2.4,.12)); a.expr(mouthSmile=sm,cheekSquint=.5*sm,browInnerUp=.3+.4*smooth(1.6,2.4,t),jawOpen=.10*sm); a.blink(t); a.speak(sh,t); a.relax('L',t); sd=a.w(a.head('upperarm01.R')); a.arm('R',V(lerp(sd+P(.10,.05,-.46),En+P(.155,-.02,.0),h)),P(1,.1,-.7),V(lerp(P(0,.1,-1),P(-.45,-.35,.85),h)).normalized(),V(lerp(P(-1,0,0),P(-.9,0,-.3),h)).normalized()); a.curl('R',14+16*h,8)
        f=smooth(.4,1.2,t); s.cam.set(t,P(-.33,-.44,En.z+.10)+P(.05,.05,0)*(t/4),V(lerp(En+P(.02,.10,.02),m+P(-.02,-.3,-.03),.55)),52,lerp((En-P(-.33,-.44,En.z+.1)).length-.08,(m-P(-.33,-.44,En.z+.10)).length-.06,f),2.0,.9,seed=14)
    s.up=up
def s16_forced(s,sh):
    e,a,ph,g,E=_bath(s); s.img(ph,lambda t: feed(t,3.))
    def up(t):
        _sink(a,t,5+3*smooth(2.2,3.4,t)); En=eye(a); m=refl(En); lk=V(lerp(SHELF,m,smooth(1.7,2.3,t))); a.look(lk,.8); a.eyes(lk); sm=keys(t,(.2,.2),(.6,.85),(1.5,.7),(2.0,.55),(2.9,0.)); a.expr(mouthSmile=sm,cheekSquint=.12*sm,browInnerUp=.5+.3*smooth(1.8,2.8,t),mouthFrown=.45*smooth(2.4,3.2,t),jawOpen=.12*sm*(t<1.6),eyeSquint=.2*smooth(2.2,3,t)); a.blink(t,(2.05,)); a.speak(sh,t); a.relax('L',t); a.relax('R',t); p=P(.20,-.26,En.z+.07); p=p+P(0,.12,0)*smooth(0,3.6,t); s.cam.set(t,p,V(lerp(p,m,.97)),lerp(70,82,t/3.6),(m-p).length-.02,3.2,.7,seed=15)
    s.up=up
def s17_phonepov(s,sh):
    e,a,ph,g,E=_bath(s); ph.hide_render=True; [setattr(o,'hide_render',True) for o in bpy.data.objects if o.parent==ph]; g.data.energy=.8; B0=P(.12,.875,1.094)
    def up(t):
        _sink(a,t,5); En=eye(a); sm=keys(t,(.1,.3),(.6,.6),(2.3,.5),(3.9,.35),(4.5,0.)); lk=V(lerp(SHELF,B0+P(0,0,.04),smooth(1.7,2.0,t)*(1-smooth(2.7,3.0,t)))); a.look(lk,.75); a.eyes(lk); a.expr(mouthSmile=sm,cheekSquint=.2*sm,browInnerUp=.45); a.blink(t); a.speak(sh,t,.85); sd=a.w(a.head('upperarm01.L')); r=smooth(1.6,2.15,t); bk=smooth(2.35,2.9,t); rest=sd+P(-.10,.06,-.42); hold=P(-.11,.47,1.20); w=V(lerp(V(lerp(rest,B0+P(-.03,-.105,.02),r)),hold,bk)); a.arm('L',w,P(-1,-.3,-.7),V(lerp(P(0,.3,-1),P(.25,.95,.05),r)).normalized(),V(lerp(P(1,0,0),P(.95,-.2,-.1),r)).normalized()); a.curl('L',[12+26*r]*4,8+14*r)
        gr=a.w(a.head('finger3-2.L')); wf,ff,nn=a.handframe('L'); s.bot.location=B0 if t<2.3 else gr+(a.W.to_3x3()@nn).normalized()*.026-P(0,0,.03); s.bot.rotation_quaternion=Quaternion((1,0,0),0); h=smooth(4.05,4.85,t); sr=a.w(a.head('upperarm01.R')); a.arm('R',V(lerp(sr+P(.10,.05,-.46),SHELF+P(.03,-.125,-.03),h)),P(1,-.2,-.8),V(lerp(P(0,.1,-1),P(-.10,.95,.25),h)).normalized(),V(lerp(P(-1,0,0),P(-.2,-.1,-1),h)).normalized()); a.curl('R',[6,40*h+14,52*h+14,56*h+14],10); s.cam.set(t,SHELF+P(0,-.012,.045),En+P(.03,0,-.07),25,En,5.6,.10,seed=2)
    s.up=up
def s18_pill(s,sh):
    e,a,ph,g,E=_bath(s); s.img(ph,lambda t: f'{PLATE}/home.jpg'); pill=s.prop(K.ball('onepill',(0,0,0),.0045,K.principled('pill',(.93,.92,.88),.45,sss=.2),(1,1,.55),16)); cap=bpy.data.objects[s.bot['cap']]; cap.hide_render=True
    def up(t):
        up_=smooth(1.9,2.75,t); dn=smooth(3.0,3.7,t); _sink(a,t,7-6*up_,.12); En=eye(a); H=P(-.045,.44,En.z-.27); mo=En+P(-.01,.155,-.105); w=V(lerp(V(lerp(H+P(-.09,-.01,-.01),mo+P(-.075,.05,-.045),up_)),P(-.25,.35,En.z-.42),dn)); a.arm('L',w,P(-1,-.1,-.8),V(lerp(P(.93,.15,.05),P(.72,-.42,.42),up_)).normalized(),V(lerp(P(0,.12,1),P(.15,-.85,.35),up_)).normalized()); a.curl('L',[14+18*up_]*4,8)
        wf,ff,nn=a.handframe('L'); R=a.W.to_3x3(); ff=(R@ff).normalized(); nn=(R@nn).normalized(); pp=a.w(wf)+ff*.082+nn*.020; tilt=smooth(.2,.7,t)*(1-smooth(1.2,1.7,t)); aw=smooth(1.4,2.1,t); bp=V(lerp(H+P(.085,-.0,.055),P(.24,.52,En.z-.40),aw)); ax=V(lerp(P(.15,.1,1),P(-.93,.05,-.36),tilt)).normalized(); s.bot.rotation_quaternion=Z.rotation_difference(ax); s.bot.location=bp; a.arm('R',bp+P(.085,-.045,0)-ax*(-.02),P(1,-.2,-.7),P(-.80,.45,.15),P(-.45,-.80,.1)); a.curl('R',38,20)
        dp=smooth(.85,1.0,t); mouthp=bp+ax*.066; pill.location=V(lerp(mouthp,pp,dp)) if t<2.7 else mo+P(0,-.03,0); pill.hide_render=t<.82 or t>2.74; pill.keyframe_insert('hide_render',frame=round(t*T.FPS)+1)
        lk=V(lerp(H,En+P(0,.6,.10),smooth(2.9,3.3,t)*(1-smooth(3.8,4.4,t)))); lk=V(lerp(lk,refl(En),smooth(3.9,4.5,t))); a.look(lk,.72); a.eyes(lk); gu=smooth(3.25,3.4,t)*(1-smooth(3.5,3.8,t)); a.expr(jawOpen=.38*smooth(2.2,2.6,t)*(1-smooth(2.75,2.95,t)),mouthPress=.6*gu+.25*smooth(3.8,4.4,t),eyeBlink=.85*gu,browInnerUp=.5,mouthFrown=.35*smooth(3.6,4.4,t)); a.blink(t,(4.5,)); m=smooth(1.8,2.8,t); c0,c1=P(.13,.83,En.z-.06),P(.10,.80,En.z+.0); s.cam.set(t,V(lerp(c0,c1,m)),V(lerp(H+P(.01,0,.01),En+P(0,0,-.045),m)),lerp(50,46,m),V(lerp(H,En+P(0,.06,0),m)),2.4,.7,seed=16)
    for o in bpy.data.objects:
        if o.name.startswith(('mirror','mframe','shelf','cup','brush')): o.visible_camera=False
    s.up=up
# ---------------------------------------------------------------- WENDY
def _w(s,phone=True):
    e=S.wendy(); cu,L,R=S.wcurtains(); cu(.35); a=actor('wendy'); s.a=a; ph=s.prop(K.phone('wph',f'{PLATE}/ui_angiecall.jpg',1.6,(.85,.35,.5))); g=glow((1,.82,.86),.5); return e,a,ph,g,cu
def brush():
    r=K.link(bpy.data.objects.new('brush',None)); r.rotation_mode='QUATERNION'; b=K.cyl('bh',(0,0,-.05),.0045,.12,K.principled('bhm',(.9,.35,.5),.2,coat=1.),16,.0065); f=K.cyl('bf',(0,0,.018),.0075,.022,K.principled('gold',(.90,.62,.30),.22,1.),20); h=K.ball('bb',(0,0,.045),.0145,K.bumpy(K.principled('bbm',(.16,.07,.06),.95,sheen=.8),700,.8,.002),(1,1,1.45)); [setattr(o,'parent',r) for o in(b,f,h)]; return r
def _vanity(a,t,E0=None): a.reset(); a.sit(-.2,-.70,.475,.36); a.vary(t); a.bend(fwd=7)
def _dab(s,a,br,t,E,amt):
    """right hand works a blush brush along the cheek"""
    c=E+P(-.050,-.062,-.050)+P(-.010*math.sin(t*8.5),.004*math.sin(t*8.5),.012*math.cos(t*8.5)); tipaxis=P(.45,.55,.62).normalized(); h=c-tipaxis*.062; rest=P(-.42,-1.14,.86); w=V(lerp(rest,h,amt)); a.arm('R',w+P(-.055,-.045,-.055),P(-1,.1,-.7),V(lerp(P(.1,-.9,-.1),P(.50,.32,.75),amt)).normalized(),V(lerp(P(0,0,-1),P(.55,.45,-.55),amt)).normalized()); a.curl('R',[26,34,44,50],24); wf,ff,nn=a.handframe('R'); gp=(a.w(a.head('finger2-3.R'))+a.w(a.head('finger1-3.R')))*.5; return gp,tipaxis
def _brushpose(br,gp,ax,amt): br.location=gp+ax*.012; br.rotation_quaternion=Z.rotation_difference(ax)
VPH=P(-.20,-1.44,.850)
def p_feed(s,sh):
    e,a,ph,g,cu=_w(s); br=s.prop(brush()); _vanity(a,0); E=eye(a); ph.hide_render=True; [setattr(o,'hide_render',True) for o in bpy.data.objects if o.parent==ph]; s.cam.d.sensor_fit='VERTICAL'
    def up(t):
        _vanity(a,t); En=eye(a); lens=P(-.18,-1.36,1.06); lk=V(lerp(P(-.2,-1.66,1.25),lens,smooth(1.2,1.6,t))); a.look(lk,.85,tilt=4*math.sin(t*1.1)); a.eyes(lk); a.expr(browOuterUp=.4,mouthSmile=.15,noseSneer=.35*smooth(1.8,2.1,t)*(1-smooth(3.6,4,t)),browDown=.25*smooth(1.8,2.2,t)); a.blink(t); a.speak(sh,t); gp,ax=_dab(s,a,br,t,En,1.); _brushpose(br,gp,ax,1.); a.arm('L',P(.02,-1.10,.80),P(1,.2,-.5),P(-.4,-.9,-.05),P(0,0,-1)); a.curl('L',14,8); s.cam.set(t,lens,En+P(0,0,-.045),29,En,4,.15)
    s.up=up
def p_photo(s,sh):
    e,a,ph,g,cu=_w(s); ph.hide_render=True; [setattr(o,'hide_render',True) for o in bpy.data.objects if o.parent==ph]; s.cam.d.sensor_fit='VERTICAL'; k=K.area('key',(-1.4,-.9,2.0),(.3,.5,1.35),30,.8,(1,.86,.76))
    def up(t):
        a.reset(); a.place(.35,.45,0,-14); a.bend(side=5,twist=-10); a.stand(); E=eye(a); c=E+P(-.10,-1.25,.05); a.look(c,.95,tilt=8); a.eyes(c); a.expr(mouthSmile=.62,cheekSquint=.35,browOuterUp=.25,jawOpen=.05); p=a.w(a.head('spine05')); a.arm('R',p+P(-.20,-.03,.10),P(-1,.5,.1),P(.75,-.35,-.45),P(.6,.2,.3)); a.curl('R',20,12); a.arm('L',E+P(.155,.02,-.03),P(1,-.2,-.8),P(-.35,.30,.9),P(-.9,.0,-.2)); a.curl('L',24,10); s.cam.set(0,c,E+P(.01,0,-.17),58,E,2.2,0)
    s.up=up
def p_selfie(s,sh):
    e,a,ph,g,E=_bed(s,.55); ph.hide_render=True; [setattr(o,'hide_render',True) for o in bpy.data.objects if o.parent==ph]; s.cam.d.sensor_fit='VERTICAL'; f=glow((1,.97,.92),2.6)
    def up(t):
        angie_bed(a,0,3); c=E+P(-.13,-.50,.085); n=(E-c).normalized(); a.look(c,.8,tilt=5); a.eyes(c); a.expr(mouthSmile=.62,browInnerUp=.30,eyeWide=.05,eyeSquint=.12); a.arm('R',c+P(-.09,.07,-.12),P(-.6,.1,-1),P(.4,-.3,.8),n); lap(a,'L',0); setglow(f,c+P(.0,0,.06),n,2.6); s.cam.set(0,c,E+P(.01,0,-.055),29,E,5.6,0)
    s.up=up
def s03_vanity(s,sh):
    e,a,ph,g,cu=_w(s); br=s.prop(brush()); _vanity(a,0); E=eye(a); K.pose_phone(ph,VPH,P(0,.96,.27)); rest=P(-.52,-1.24,.772); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg')
    def up(t):
        _vanity(a,t); En=eye(a); down=smooth(4.1,4.5,t); pick=smooth(4.75,5.3,t); lift=smooth(5.3,6.0,t); mir=P(-.2,-1.66,1.28); lk=V(lerp(mir,VPH+P(0,0,.05),smooth(.5,.8,t)*(1-smooth(1.9,2.3,t))+smooth(3.3,3.6,t))); c=V(lerp(VPH,En+P(.13,-.34,-.13),lift)); lk=V(lerp(lk,c,pick)); a.look(lk,.8,tilt=5*math.sin(t*1.3)); a.eyes(lk); a.expr(browOuterUp=.45*smooth(.8,1.2,t)*(1-smooth(4,4.4,t)),noseSneer=.3*smooth(2.4,2.8,t)*(1-smooth(4.2,4.6,t)),mouthSmile=.45*smooth(4.9,5.3,t),browDown=.25*smooth(2.4,2.8,t)*(1-smooth(4.3,4.6,t)),eyeSquint=.2); a.blink(t); a.speak(sh,t)
        gp,ax=_dab(s,a,br,t,En,1-down)
        if t<4.45: _brushpose(br,gp,ax,1); s.br=br.location.copy()
        else: br.location=V(lerp(getattr(s,'br',rest),rest,smooth(4.45,4.6,t))); br.rotation_quaternion=Z.rotation_difference(P(.95,.3,.0))
        n0=P(0,.96,.27); n=V(lerp(n0,(En-c).normalized(),lift)).normalized()
        if pick<.98 and lift<.01: a.arm('L',V(lerp(P(.05,-1.08,.80),VPH+P(.055,.05,-.05),pick)),P(1,.2,-.5),V(lerp(P(-.4,-.9,-.05),P(-.45,-.45,.75),pick)).normalized(),V(lerp(P(0,0,-1),P(-.2,.9,.1),pick)).normalized()); a.curl('L',16+10*pick,8)
        else: a.hold_phone('L',c,n,Z,P(.8,.2,-1))
        K.pose_phone(ph,c,n); setglow(g,c,n,.35); k=smooth(4.0,7.3,t); k0=smooth(0,4.2,t); s.cam.set(t,V(lerp(V(lerp(P(-.86,-1.17,E.z+.03),P(-.74,-1.27,E.z+.05),k0)),P(.62,-1.36,E.z+.24),k)),V(lerp(E+P(-.0,-.02,-.035),P(-.75,.30,1.05),k)),lerp(62,25,smooth(3.9,6.6,t)),V(lerp(E+P(0,-.05,0),E+P(-.1,.1,0),k)),lerp(2.0,4.0,k),.9,seed=21)
    s.up=up
def s04_weight(s,sh):
    e,a,ph,g,cu=_w(s); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg')
    def up(t):
        k=min(1,t/4.); x=lerp(-1.05,.42,k); y=lerp(1.05,.30,k); st=t*3.0/1.44*3.14/1.; a.reset(); a.place(x,y,abs(math.sin(st))*.016,8); a.vary(t); a.bend(side=1.6*math.sin(st),twist=3*math.sin(st)); a.stand(); En=eye(a); c=En+P(-.10,-.36,-.13); n=(En-c).normalized(); a.look(c,.8,tilt=5*math.sin(t*1.5)+3); a.eyes(c if t<2.2 or t>3.0 else c+P(.25,0,.22)); a.expr(browOuterUp=.55*smooth(.3,.7,t),mouthSmile=.25+.2*smooth(3.2,3.7,t),noseSneer=.45*smooth(2.1,2.5,t)*(1-smooth(3.1,3.5,t)),browInnerUp=.25,eyeWide=.3*smooth(2.2,2.5,t)*(1-smooth(3.,3.3,t))); a.blink(t); a.speak(sh,t); a.hold_phone('R',c,n,Z,P(-.7,.2,-1)); q=smooth(1.6,2.1,t); a.arm('L',En+P(.25,-.20,lerp(-.40,-.20,q)+.03*math.sin(t*7)*q),P(.8,.4,-1),P(.45,-.35,.75),P(-.35,-.25,.75)); a.curl('L',[8,14,20,26],8); K.pose_phone(ph,c,n); setglow(g,c,n,.4); s.cam.set(t,En+P(.20,-1.02,.0),En+P(.0,0,-.055),56,En+P(0,-.06,0),2.0,1.2,seed=22)
    s.up=up
def magazine():
    """an open magazine with three pages that turn"""
    r=K.link(bpy.data.objects.new('mag',None)); r.rotation_mode='QUATERNION'; W,H=.20,.275; fl=[]
    def page(nm,img,flip=False):
        n=14; vs=[(W*i/n,(-H/2 if j==0 else H/2),0) for i in range(n+1) for j in(0,1)]; fs=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]; o=K.mesh(nm,vs,fs,K.imgmat(nm,f'{PLATE}/{img}.jpg',0,.22),True); uv=o.data.uv_layers.new(); b=o.data.materials[0].node_tree.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value=.35; b.inputs['Coat Roughness'].default_value=.12
        for p in o.data.polygons:
            for li in p.loop_indices: v=o.data.vertices[o.data.loops[li].vertex_index].co; u=v.x/W; uv.data[li].uv=((1-u) if flip else u,(v.y+H/2)/H)
        o.parent=r; return o
    def shape(o,th,z,lag=0.):
        n=14; co=[]; x=zz=0.; pts=[(0,0)]
        for i in range(n): u=(i+.5)/n; a=th-lag*math.sin(th)*u*1.0+ (.30*(1-u)**3)*(1 if th<1.57 else -1)*(abs(math.cos(th))); x+=W/n*math.cos(a); zz+=W/n*math.sin(a); pts.append((x,zz))
        for px,pz in pts: co+=[px,-H/2,pz+z,px,H/2,pz+z]
        o.data.vertices.foreach_set('co',co); o.data.update()
    L=page('pgL','page0',True); shape(L,math.pi,.0); R=page('pgR','page7'); shape(R,0,.0)
    for k in range(3): fl.append((page(f'pf{k}',f'page{2*k+1}'),page(f'pb{k}',f'page{2*k+2}',True)))
    def upd(t,times):
        for k,(f,b) in enumerate(fl): q=smooth(times[k],times[k]+.44,t); th=max(.0,min(math.pi,q*math.pi)); z=lerp(.0012*(3-k),.0012*(k+1),q); shape(f,th,z+.0002*math.cos(th),.75); shape(b,th,z-.0002*math.cos(th),.75)
    for o,s_ in((L,1),(R,1)): pass
    K.box('stk',(0,0,-.003),(.40,.275,.005),K.principled('paper',(.85,.83,.80),.6),.001).parent=r; return r,upd,fl
MAG=P(1.15,.52,.725)
def _bedw(a,t,lean=6): a.reset(); a.sit(1.15,.80,.545,.40); a.vary(t); a.bend(fwd=lean)
def _magpose(m,MAG=MAG): n=P(0,.42,.91).normalized(); u=P(0,-1,0); u=(u-n*u.dot(n)).normalized(); r=u.cross(n); M=Matrix((r,u,n)).transposed(); m.location=MAG; m.rotation_quaternion=M.to_quaternion(); return r,u,n
def s07a_magazine(s,sh):
    MAG=P(1.15,.37,.735); e,a,ph,g,cu=_w(s); m,pg,fl=magazine(); r,u,n=_magpose(m,MAG); tt=(.35,1.25,2.05); ph.location=(2.0,1.6,.6); _bedw(a,0,6); E=eye(a); K.area('mk',(.6,.2,1.9),MAG,16,.7,(1,.86,.76))
    def up(t):
        _bedw(a,t,6); En=eye(a); a.look(MAG,.9); a.eyes(MAG); a.blink(t); pg(t,tt); q=0.
        for x in tt: q=max(q,smooth(x-.18,x,t)*(1-smooth(x+.40,x+.62,t)))
        ph_=0.
        for x in tt:
            if x-.02<=t<x+.5: ph_=smooth(x,x+.44,t)
        th=ph_*math.pi; edge=MAG+r*(.185*math.cos(th)*(1 if q>.02 else 1))+n*(.185*math.sin(th)+.012)-u*.07; rest=MAG+r*.17-u*.10+n*.02; w=V(lerp(rest,edge,q)); a.arm('R',w+(P(0,.0,0)-u*.085+r*.03+n*.03),P(-1,.3,-.4),(u*.85-r*.35).normalized(),(-n*.8-r*.4*(1-ph_)).normalized()); a.curl('R',[14,20,26,30],16); a.arm('L',MAG-r*.215-u*.10+n*(-.012),P(1,.3,-.5),(u*.9+r*.3).normalized(),n); a.curl('L',12,-6); s.cam.set(t,V(lerp(E+P(.05,-.13,.02),E+P(-.02,-.15,-.05),t/2.6)),MAG+P(0,.0,.01),44,MAG,2.8,.8,seed=23)
    s.up=up
def s07b_honest(s,sh):
    e,a,ph,g,cu=_w(s); m,pg,fl=magazine(); r,u,n=_magpose(m); pg(3,(0,.1,.2)); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg'); _bedw(a,0,8); E=eye(a); K.area('bk',(.55,-.2,1.95),E,15,.7,(1,.88,.80),glossy=False)
    def up(t):
        _bedw(a,t,8); En=eye(a); c=En+P(.135,-.075,-.135); nn=P(-.45,-.75,.35).normalized(); cam=E+P(-.30,-1.02,-.05); k=smooth(.5,.9,t)*(1-smooth(2.3,2.8,t)); lk=V(lerp(MAG,cam+P(.1,0,0),k)); a.look(lk,.8,tilt=-7); a.eyes(lk); a.expr(browOuterUp=.55*k,mouthSmile=.2+.25*smooth(1.6,2.1,t),browInnerUp=.35*k,mouthShrugLower=.35*smooth(2.2,2.5,t)); a.blink(t,(.55,)); a.speak(sh,t); a.hold_phone('L',c,nn,P(-.2,.1,1),P(1,.0,-.8)); K.pose_phone(ph,c,nn,P(-.2,.1,1)); a.arm('R',MAG+r*.19-u*.13+n*.035,P(-1,.3,-.4),(u*.9-r*.3).normalized(),-n); a.curl('R',14,10); s.cam.set(t,cam+P(.10,.06,0)*(t/3.2),En+P(.03,0,-.075),52,E+P(0,-.06,0),2.0,1.,seed=24)
    s.up=up
HL=P(.80,.86,.578)
def _hero(s): h=s.prop(K.heel('hero',K.principled('hotpink',(.92,.05,.32),.10,coat=1.,sheen=.0),K.principled('sole',(.75,.5,.25),.35))); h.rotation_mode='QUATERNION'; return h
def s08a_heel(s,sh):
    e,a,ph,g,cu=_w(s); h=_hero(s); _bedw(a,0,8); q0=Quaternion((0,0,1),math.radians(38)); ph.location=(2.0,1.6,.6); K.area('hk',(.1,.2,1.5),HL,7,.35,(1,.9,.82)); ti=K.area('hr',(1.3,1.5,1.2),HL,8,.3,(1,.45,.65))
    def up(t):
        _bedw(a,t,9); a.bend(side=-6*smooth(.3,1.1,t)); r=smooth(.35,1.25,t); l=smooth(1.6,2.4,t); p=HL+P(-.03,-.05,.16)*l; h.location=p; h.rotation_quaternion=q0@Quaternion((1,0,0),-.35*l); top=p+q0@P(0,.085,.075); a.look(HL,.9); a.eyes(HL); a.blink(t); start=a.w(a.head('upperarm01.R'))+P(-.05,-.22,-.22); a.arm('R',V(lerp(start,top+P(.030,.050,.062),r)),P(-1,.35,.1),V(lerp(P(-.2,-.8,-.4),P(-.35,-.45,-.80),r)).normalized(),V(lerp(P(0,0,-1),P(.45,-.80,.0),r)).normalized()); a.curl('R',12+24*smooth(1.0,1.45,t),6+20*smooth(1.0,1.45,t)); a.arm('L',a.w(a.head('spine05'))+P(.17,-.24,.12),P(1,.4,-.3),P(-.3,-.9,-.1),P(0,0,-1)); a.curl('L',14,8); s.cam.set(t,HL+P(-.36,-.42,.10)+P(.05,.0,.02)*(t/2.4),HL+P(.0,-.0,.050+.155*l),52,HL+P(-.02,-.04,.05),2.6,.8,seed=25)
    s.up=up
def s08b_slay(s,sh):
    e,a,ph,g,cu=_w(s); h=_hero(s); _bedw(a,0,4); E=eye(a); K.area('bk',(.55,-.2,1.95),E,12,.7,(1,.88,.80),glossy=False); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg')
    def up(t):
        _bedw(a,t,3); En=eye(a); r=smooth(0,.6,t); c=En+P(.18,-.34,-.17); nn=(En-c).normalized(); hp=En+P(-.185,-.13,lerp(-.24,-.095,r)+.008*math.sin(t*6)); ro=Quaternion((0,0,1),math.radians(-62+8*math.sin(t*3)))@Quaternion((1,0,0),math.radians(-12)); h.location=hp; h.rotation_quaternion=ro; st=hp+ro@P(0,.085,.02); a.look(c+P(-.1,0,.03),.8,tilt=9*smooth(.4,1.2,t)); a.eyes(c); a.expr(mouthSmile=.68,cheekSquint=.4,browOuterUp=.45*smooth(.4,.9,t)); a.blink(t,(2.35,)); a.speak(sh,t); a.hold_phone('L',c,nn,Z,P(1,.2,-1)); K.pose_phone(ph,c,nn); a.arm('R',st+P(-.01,.045,-.075),P(-1,.1,-.9),P(.15,-.45,.85),P(.75,-.5,-.1)); a.curl('R',44,24); setglow(g,c,nn,.4); s.cam.set(t,E+P(-.07,lerp(-1.0,-.90,t/3),-.015),E+P(-.035,0,-.06),58,E+P(0,-.06,0),2.2,.9,seed=26)
    s.up=up
def _std(a,t,x,y,yaw=0.,**k): a.reset(); a.place(x,y,0,yaw); a.vary(t); a.bend(**k); a.stand()
def s10_nails(s,sh):
    e,a,ph,g,cu=_w(s); _std(a,0,-.45,.35); E=eye(a); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg')
    def up(t):
        _std(a,t,-.45,.35,0,side=2*math.sin(t*.9)); En=eye(a); H=E+P(.135,-.33,-.09)+P(.012*math.sin(t*1.3),0,.01*math.sin(t*1.7)); tr=smooth(1.5,2.3,t); th=math.pi*tr; pn=P(-math.sin(th)*.95,-math.cos(th),.12); fa=4.0; lk=V(lerp(H+P(0,0,.08),E+P(.05,-1.,-.05),smooth(3.1,3.5,t))); a.look(lk,.7,tilt=-4); ro=smooth(.3,.6,t)*(1-smooth(1.0,1.4,t)); a.eyes(V(lerp(lk,E+P(-.35,-.6,.5),ro))); a.expr(noseSneer=.4*ro,browOuterUp=.35+.3*ro,mouthSmile=.18+.3*smooth(3,3.6,t),eyeSquint=.18,mouthPucker=.25*ro); a.blink(t,(1.25,)); a.speak(sh,t); a.arm('L',H+P(.01,.0,-.075),P(.8,.4,-1),P(-.10,-.02,1),pn); fl=[5+7*math.sin(t*4.2+i*.8)*smooth(2.2,2.8,t)+4 for i in range(4)]; a.curl('L',fl,4); c=En+P(-.24,-.26,-.30); n=(En-c).normalized(); a.hold_phone('R',c,n,Z,P(-.8,.3,-1)); K.pose_phone(ph,c,n); setglow(g,c,n,.35); s.cam.set(t,E+P(.06,-.86,-.015)+P(-.03,.05,0)*(t/6),V(lerp(H+P(-.03,0,.02),E+P(.05,0,-.06),smooth(2.7,3.6,t))),64,V(lerp(H+P(0,-.01,.05),E+P(0,-.06,0),smooth(2.8,3.4,t))),2.0,.8,seed=27)
    s.up=up
def s12_everyone(s,sh):
    e,a,ph,g,cu=_w(s); _std(a,0,.25,.35); E=eye(a); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg')
    def up(t):
        b=abs(math.sin(t*6.5))*.022*(1-smooth(1.2,2.0,t)); a.reset(); a.place(.25,.35,b,6*math.sin(t*1.2)); a.vary(t); a.bend(side=2.5*math.sin(t*2.1)); a.stand(); En=eye(a); c=En+P(-.20,-.33,-.17); n=(En-c).normalized(); a.look(c,.75,tilt=6*math.sin(t*2.2)); a.eyes(c); y=smooth(.1,.4,t); a.expr(mouthSmile=.72*y,cheekSquint=.45*y,browOuterUp=.65*y,eyeWide=.45*y*(1-smooth(2,3,t)),browInnerUp=.35); a.blink(t); a.speak(sh,t,1.1); a.hold_phone('R',c,n,Z,P(-.7,.2,-1)); q=smooth(0,.35,t); q2=smooth(1.8,2.3,t); w=V(lerp(En+P(.30,-.22,-.12+.03*math.sin(t*11)),En+P(.08,-.13,-.24),q2)); a.arm('L',w,P(.9,.3,-.9),V(lerp(P(.35,-.2,.9),P(-.75,.1,.45),q2)).normalized(),V(lerp(P(-.5,-.8,.1),P(-.1,.95,.0),q2)).normalized()); a.curl('L',[8,10,12,14],5); K.pose_phone(ph,c,n); setglow(g,c,n,.4); an=lerp(-.06,.42,smooth(0,4.6,t)); s.cam.set(t,E+P(math.sin(an)*1.18,-math.cos(an)*1.18,-.03),E+P(.0,0,-.10),50,En+P(0,-.05,0),2.0,1.2,seed=28)
    s.up=up
def s13_curtains(s,sh):
    e,a,ph,g,cu=_w(s); K.pose_phone(ph,P(-.86,2.885,.632),P(0,-.94,.34)); S.rainglass('wg',(-1.30,3.03,1.45),(1.66,1.76),drops=520,seed=9); r=S.rainfall('wr',-3.2,.6,3.2,4.6,0,3.2,700,0,8.5,r=.0005,seed=6); [setattr(o,'visible_camera',False) for o in bpy.data.objects if o.name.startswith('wall+y')] if False else None; _std(a,0,-1.30,2.44,180); E=eye(a); K.area('face',(-1.9,4.0,2.2),E,30,.9,(.72,.80,1.),glossy=False); K.area('face2',(-.6,2.7,2.1),E,7,.5,(1,.82,.70),glossy=False)
    def up(t):
        o=smooth(.30,1.35,t); r(t); cu(o,t); a.reset(); a.place(-1.30,2.44,0,180); a.vary(t); a.bend(fwd=2+3*smooth(2,3,t)); a.stand(); En=eye(a); hx=.07+.57*o; dn=smooth(1.6,2.4,t)
        for sd,sg in(('L',-1),('R',1)): 
            w=V(lerp(P(-1.30+sg*hx,2.795,1.42),P(-1.30+sg*.20,2.80,.62) if sg<0 else En+P(.20,.24,-.27+.02*math.sin(t*5)),dn)); a.arm(sd,w,P(sg,-.4,-.7),V(lerp(P(0,.45,.9),P(0,.95,-.1) if sg<0 else P(.25,.5,.75),dn)).normalized(),V(lerp(P(-sg*.85,.45,0),P(0,0,-1) if sg<0 else P(-.5,.3,.8),dn)).normalized()); a.curl(sd,lerp(42,12,dn),lerp(20,8,dn))
        lk=V(lerp(P(-1.3,4.6,1.35),P(-.95,3.1,.85),smooth(2.4,2.8,t)*(1-smooth(3.3,3.7,t)))); a.look(lk,.8,tilt=6*smooth(1.8,2.4,t)); a.eyes(lk); a.expr(browInnerUp=.75*smooth(.8,1.4,t),browDown=.2,mouthFrown=.18,mouthSmile=.22*smooth(3.9,4.5,t)); a.blink(t); a.speak(sh,t); s.cam.set(t,V(lerp(P(-.50,4.50,1.42),P(-.74,4.02,E.z+.02),smooth(.2,5.4,t))),V(lerp(P(-1.3,2.8,1.38),E+P(0,0,-.07),smooth(.6,2.,t))),lerp(38,50,smooth(.5,5.4,t)),En+P(0,.05,0),2.6,.9,seed=29)
    s.up=up
def s15_hair(s,sh):
    e,a,ph,g,cu=_w(s); _std(a,0,-.15,.45); E=eye(a); s.img(ph,lambda t: f'{PLATE}/ui_angiecall.jpg'); K.area('hrim',(-.9,1.5,2.1),E,16,.4,(1,.80,.66))
    def up(t):
        la=smooth(3.6,3.85,t); q=smooth(.2,.8,t)*(1-smooth(2.4,3.,t)); tw=22*math.sin(min(1,max(0,(t-.9)/1.1))*6.283)*(1 if .9<t<2. else 0)*.6; _std(a,t,-.15,.45,0,twist=tw*.3,fwd=-4*la+1.5*la*math.sin(t*22)); En=eye(a); c=En+P(-.16,-.36,-.14); n=(En-c).normalized(); lk=V(lerp(c,E+P(.1,-1.2,.02),smooth(.2,.6,t)*(1-smooth(2.2,2.6,t)))); a.look(lk,.75,tilt=9*q-5*la); a.eyes(lk); a.expr(mouthSmile=.45+.4*la,cheekSquint=.3+.4*la,browOuterUp=.4,jawOpen=.22*la*(.6+.4*math.sin(t*22)),eyeSquint=.3*la); a.blink(t); a.speak(sh,t); a.hold_phone('R',c,n,Z,P(-.7,.2,-1)); K.pose_phone(ph,c,n); f=smooth(.9,1.6,t); a.arm('L',V(lerp(En+P(.21,-.22,-.36),En+P(.165+.05*f,-.02,-.02-.12*f),q)),P(1,-.1,-.7),V(lerp(P(-.3,-.5,.6),P(-.35,.45,.8),q)).normalized(),V(lerp(P(-.3,.7,.3),P(-.85,-.2,-.2),q)).normalized()); a.curl('L',12+14*q,8); k=smooth(.5,4.2,t); s.cam.set(t,V(lerp(E+P(.40,-.42,.02),E+P(.10,-1.30,.0),k)),V(lerp(E+P(.085,.03,-.05),E+P(0,0,-.10),k)),lerp(72,50,k),V(lerp(E+P(.09,-.0,-.05),E+P(0,-.06,0),smooth(.8,2.,t))),2.0,.9,seed=30)
    s.up=up
