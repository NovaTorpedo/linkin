"""Forward-solved acting rig: every pose is computed directly (no viewport needed), then keyed per frame."""
import bpy, math, random
from mathutils import Vector, Matrix, Quaternion, noise
import timeline as T
V=Vector
def smooth(a,b,t):
    if b<=a: return float(t>=b)
    x=max(0,min(1,(t-a)/(b-a))); return x*x*x*(x*(6*x-15)+10)
def lerp(a,b,k): return a+(b-a)*k
def keys(t,*kv):
    """eased interpolation through (time,value) pairs; values may be floats or vectors"""
    if t<=kv[0][0]: return kv[0][1]
    for (t0,v0),(t1,v1) in zip(kv,kv[1:]):
        if t<=t1: return lerp(v0,v1,smooth(t0,t1,t))
    return kv[-1][1]
def wob(t,seed,f=.5): return noise.noise(V((t*f,seed*7.31,seed*1.7)))
VOW={'aa','E','I','O','U'}
def visemes(line):
    """[(time, viseme, weight)] from word timings + a small letter-to-sound table"""
    out=[]
    two={'th':'TH','sh':'CH','ch':'CH','oo':'U','ee':'I','ea':'I','ou':'O','ow':'O','ai':'E','ay':'E','ey':'I','oh':'O','ah':'aa','wh':'U','ph':'FF','ck':'kk','ng':'nn'}
    one=dict(a='aa',e='E',i='I',o='O',u='U',y='I',b='PP',p='PP',m='PP',f='FF',v='FF',s='SS',z='SS',c='SS',j='CH',t='DD',d='DD',l='DD',n='nn',r='RR',k='kk',g='kk',q='kk',x='kk',w='U')
    for w in T.words(line):
        s=''.join(c for c in w['w'].lower() if c.isalpha()); 
        if len(s)>3 and s.endswith('e') : s=s[:-1]
        seq=[];i=0
        while i<len(s):
            if s[i:i+2] in two: seq.append(two[s[i:i+2]]); i+=2; continue
            if s[i] in one and (not seq or seq[-1]!=one[s[i]]): seq.append(one[s[i]])
            i+=1
        if not seq: continue
        wt=[1.6 if v in VOW else .8 for v in seq]; tot=sum(wt); t=w['s']; d=(w['e']-w['s'])
        for v,k in zip(seq,wt):
            l=d*k/tot; out.append((t+l/2,l,v,.8 if v in VOW else(1. if v=='PP' else .6))); t+=l
    return out
def mouth(line,t):
    r={}
    for c,l,v,w in visemes(line):
        h=max(.05,l*.85); x=abs(t-c)/h
        if x<1: r['viseme_'+v]=max(r.get('viseme_'+v,0),w*(.5+.5*math.cos(math.pi*x)))
    s=sum(r.values()); return {k:v/max(1,s) for k,v in r.items()}
class Actor:
    def __init__(s,name,rig,meshes):
        s.name=name; s.rig=rig; s.meshes=meshes; s.B={b.name:b for b in rig.data.bones}
        s.rest={n:b.matrix_local.copy() for n,b in s.B.items()}
        s.loc_rest={n:(s.rest[b.parent.name].inverted()@s.rest[n] if b.parent else s.rest[n].copy()) for n,b in s.B.items()}
        s.used=set(); s.lastq={}; s.facekeys=set(); s.reset()
        for pb in rig.pose.bones: pb.rotation_mode='QUATERNION'
        rng=random.Random(len(name)*31+ord(name[0])); s.blinks=[]; t=.9
        while t<200: s.blinks.append(t); t+=rng.uniform(2.1,4.6)
    def reset(s): s.q={}; s.rootloc=V((0,0,0)); s.cache={}; s.f={}
    def M(s,n):
        if n in s.cache: return s.cache[n]
        b=s.B[n]; m=(s.M(b.parent.name) if b.parent else Matrix.Identity(4))@s.loc_rest[n]
        if n=='root': m=m@Matrix.Translation(s.rootloc)
        if n in s.q: m=m@s.q[n].to_matrix().to_4x4()
        s.cache[n]=m; return m
    def head(s,n): return s.M(n).to_translation()
    def _set(s,n,q): s.q[n]=q; s.used.add(n); s.cache={}
    def set_rot(s,n,Q):
        b=s.B[n]; m=(s.M(b.parent.name) if b.parent else Matrix.Identity(4))@s.loc_rest[n]; s._set(n,(m.to_quaternion().inverted()@Q).normalized())
    def rot(s,n,axis,deg): s.set_rot(n,Quaternion(V(axis).normalized(),math.radians(deg))@s.M(n).to_quaternion())
    # spaces -------------------------------------------------
    def place(s,x,y,z=0.,yaw=0.): s.rig.location=(x,y,z); s.rig.rotation_euler=(0,0,math.radians(yaw)); sc=s.rig.scale[0]; s.W=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Scale(sc,4); s.Wi=s.W.inverted(); s.sc=sc
    def a(s,p): return s.Wi@V(p)
    def ad(s,d): return (s.Wi.to_3x3()@V(d)).normalized()
    def w(s,p): return s.W@p
    def pelvis(s,world):
        """move the whole body so the pelvis joint sits at a world point"""
        s.rootloc=V((0,0,0)); s.cache={}; d=s.a(world)-s.head('spine05'); s.rootloc=s.M('root').to_3x3().inverted()@d; s.cache={}
    def bend(s,fwd=0,side=0,twist=0):
        for n in('spine05','spine04','spine03','spine02','spine01'):
            if fwd: s.rot(n,(1,0,0),fwd/5)
            if side: s.rot(n,(0,1,0),side/5)
            if twist: s.rot(n,(0,0,1),twist/5)
    def look(s,world,amt=1.,tilt=0.,drop=0.):
        d=s.ad(V(world)-s.w(s.head('eye.L')*.5+s.head('eye.R')*.5)); f=(s.M('head').to_quaternion()@s.rest['head'].to_quaternion().inverted())@V((0,-1,0))
        yaw=math.degrees(math.atan2(d.x,-d.y)-math.atan2(f.x,-f.y)); yaw=(yaw+180)%360-180; pit=math.degrees(math.asin(max(-1,min(1,d.z)))-math.asin(max(-1,min(1,f.z))))
        yaw=max(-70,min(70,yaw))*amt; pit=max(-42,min(38,pit))*amt-drop
        for n,k in(('neck01',.2),('neck02',.2),('head',.6)):
            s.rot(n,(0,0,1),yaw*k); q=(s.M(n).to_quaternion()@s.rest[n].to_quaternion().inverted()); s.rot(n,q@V((-1,0,0)),pit*k)
            if tilt: s.rot(n,q@V((0,1,0)),tilt*k)
    def eyes(s,world,jx=0.,jz=0.):
        mid=(s.head('eye.L')+s.head('eye.R'))/2; g=s.a(world)-mid; tg=mid+g*max(1.,.80/max(.05,g.length))      # soften convergence: close targets otherwise read as cross-eyed
        for e in('eye.L','eye.R'):
            p=s.head(e); d=(tg-p).normalized(); base=s.M('head').to_quaternion()@s.rest['head'].to_quaternion().inverted(); f=base@V((0,-1,0)); q=f.rotation_difference(d); ax,an=q.to_axis_angle(); an=min(an,math.radians(27))
            s.set_rot(e,Quaternion(ax,an)@base@s.rest[e].to_quaternion()); 
            loc=base.inverted()@(Quaternion(ax,an)@f)
        s.f['eyeLookDownLeft']=s.f['eyeLookDownRight']=max(0,min(1,-loc.z*1.9)); s.f['eyeLookUpLeft']=s.f['eyeLookUpRight']=max(0,min(1,loc.z*1.6))
    # limbs --------------------------------------------------
    def _aim(s,bone,tipname,target):
        h=s.head(bone); v=s.head(tipname)-h; s.set_rot(bone,v.rotation_difference(target-h)@s.M(bone).to_quaternion())
    def _ik(s,a,b,c,target,hint):
        S=s.head(a); L1=(s.head(b)-S).length; L2=(s.head(c)-s.head(b)).length; d=target-S; D=max(abs(L1-L2)+1e-4,min(d.length,(L1+L2)*.998)); u=d.normalized()
        x=(L1*L1-L2*L2+D*D)/(2*D); h=math.sqrt(max(0,L1*L1-x*x)); n=(hint-u*hint.dot(u)).normalized(); s._aim(a,b,S+u*x+n*h); s._aim(b,c,S+u*D)
    def handframe(s,sd):
        w=s.head('wrist.'+sd); f=(s.head('finger3-1.'+sd)-w).normalized(); t=(s.head('finger2-1.'+sd)-s.head('finger5-1.'+sd)); n=f.cross(t).normalized()*(1 if sd=='L' else -1); return w,f,n
    def arm(s,sd,wrist,elbow=(0,0,-1),fingers=None,palm=None,shrug=0.):
        """world wrist target, world elbow direction, world finger direction, world palm normal"""
        sg=1 if sd=='L' else -1
        if shrug: s.rot('clavicle.'+sd,(0,-sg,0),shrug)
        s._ik('upperarm01.'+sd,'lowerarm01.'+sd,'wrist.'+sd,s.a(wrist),s.ad(elbow))
        if fingers is None: return
        F=s.ad(fingers); P=s.ad(palm); P=(P-F*P.dot(F)).normalized()
        def fr(f,n): n=(n-f*n.dot(f)).normalized(); return Matrix((f,n,f.cross(n))).transposed()
        def dq():
            w,f,n=s.handframe(sd); return (fr(F,P)@fr(f,n).transposed()).to_quaternion()
        ax=(s.head('wrist.'+sd)-s.head('lowerarm02.'+sd)).normalized(); q=dq(); tw=2*math.atan2(V((q.x,q.y,q.z)).dot(ax),q.w); tw=(tw+math.pi)%(2*math.pi)-math.pi
        s.rot('lowerarm02.'+sd,ax,math.degrees(tw)*.62); s.set_rot('wrist.'+sd,dq()@s.M('wrist.'+sd).to_quaternion())
    def curl(s,sd,c,thumb=None,spread=0.):
        """c: degrees per joint, number or list for index..pinky"""
        c=[c]*4 if isinstance(c,(int,float)) else c
        for i,k in enumerate(c):
            for j in(1,2,3):
                n=f'finger{i+2}-{j}.{sd}'; _,_,pn=s.handframe(sd); b=s.B[n]; d=(s.M(n).to_3x3()@V((0,1,0))).normalized(); s.rot(n,d.cross(pn),k*(1. if j<3 else .75))
        if thumb is not None:
            for j in(1,2,3):
                n=f'finger1-{j}.{sd}'; _,f,pn=s.handframe(sd); d=(s.M(n).to_3x3()@V((0,1,0))).normalized(); s.rot(n,d.cross(pn*.6+f*.4),thumb*(.6 if j==1 else 1.))
    def point(s,n,d):
        """turn a bone so it runs along a world direction"""
        v=(s.M(n).to_3x3()@V((0,1,0))).normalized(); s.set_rot(n,v.rotation_difference(s.ad(d))@s.M(n).to_quaternion())
    def leg(s,sd,ankle,knee=(0,-1,0),toe=None):
        fq=s.rest['foot.'+sd].to_quaternion(); s._ik('upperleg01.'+sd,'lowerleg01.'+sd,'foot.'+sd,s.a(ankle),s.ad(knee))
        q=fq
        if toe is not None: q=Quaternion((0,0,1),math.radians(toe))@fq
        s.set_rot('foot.'+sd,q)
    def stand(s,sway=0.):
        for sd,sg in(('L',1),('R',-1)): p=s.rest['foot.'+sd].to_translation(); s.leg(sd,s.w(V((p.x*.72,p.y,p.z))),s.W.to_3x3()@V((sg*.12,-1,0)),sg*6)
    def sit(s,x,y,seat,feet=.42,yaw=0.):
        s.place(x,y,0,yaw); s.pelvis((x,y,seat+.085*s.sc)); d=s.W.to_3x3()@V((0,-1,0)); d.normalize(); r=s.W.to_3x3()@V((1,0,0)); r.normalize(); z=s.rest['foot.L'].to_translation().z*s.sc
        for sd,sg in(('L',1),('R',-1)): s.leg(sd,V((x,y,z))+d*feet+r*(.095*sg),d+V((0,0,.5))+r*.12*sg,sg*8)
    def relax(s,sd,t=0.):
        sg=1 if sd=='L' else -1; r=s.W.to_3x3(); sh=s.w(s.head('upperarm01.'+sd)); s.arm(sd,sh+r@V((sg*.10,-.05,-.44)),r@V((sg*.5,1,0)),r@V((0,-.12,-1)),r@V((-sg,.2,0))); s.curl(sd,14,8)
    def hold_phone(s,sd,c,normal,up=(0,0,1),elbow=(0,0,-1),press=0.):
        """wrap a hand round a phone whose centre/normal/up are given in world space"""
        c=V(c); n=V(normal).normalized(); u=V(up); u=(u-n*u.dot(n)).normalized(); r=u.cross(n)       # r: towards the viewer's right of the screen
        sg=1 if sd=='L' else -1; side=s.W.to_3x3()@V((sg,0,0)); side=r*(1 if r.dot(side)>0 else -1)
        f=(u*.80-side*.60).normalized(); s.arm(sd,c-f*.088*s.sc/1.1-u*.018+side*.012-n*.035,elbow,f,n)
        for i,sp in enumerate((.16,.05,-.05,-.16)):                          # fingers lie flat behind the phone; only the tips wrap past its far edge
            d=(f+(u*.6+side*.8)*sp).normalized()
            for j,k in((1,.01),(2,.02),(3,.05)): s.point(f'finger{i+2}-{j}.{sd}',d+n*k)
        for j,d in((1,u*.66+side*.46+n*.75),(2,u*.72+side*.08+n*.85),(3,u*(.88-.25*press)-side*(.38+.35*press)+n*(.22-.2*press))): s.point(f'finger1-{j}.{sd}',d)
    def vary(s,t,k=1.):
        """life: breathing and tiny postural drift"""
        s.bend(fwd=(.7*math.sin(t*1.75)+1.2*wob(t,3,.4))*k,side=1.3*wob(t,5,.33)*k,twist=1.4*wob(t,9,.3)*k)
    # face ---------------------------------------------------
    def expr(s,**k):
        for n,v in k.items():
            if n in('mouthSmile','mouthFrown','cheekSquint','eyeSquint','eyeWide','browDown','browOuterUp','mouthPress','mouthStretch','mouthDimple','eyeBlink','noseSneer','mouthLowerDown','mouthUpperUp'):
                for sd in('Left','Right'): s.f[n+sd]=max(s.f.get(n+sd,0),v)
            else: s.f[n]=max(s.f.get(n,0),v)
    def blink(s,t,extra=()):
        for b in list(s.blinks)+list(extra):
            x=(t-b)/.085
            if -1<x<1.7: s.expr(eyeBlink=(1-abs(x)) if x<0 else 1-x/1.7)
    def speak(s,shot,t,gain=1.):
        for l,o in shot['lines']:
            if T.SCRIPT[l]['who'].lower()==s.name[0]:
                for k,v in mouth(l,t-o).items(): s.f[k]=v*gain; 
        tot=sum(v for k,v in s.f.items() if k.startswith('viseme'))
        if tot>0:
            for k in('mouthSmileLeft','mouthSmileRight','mouthFrownLeft','mouthFrownRight'): 
                if k in s.f: s.f[k]*=1-.35*min(1,tot)
    def commit(s,fr):
        for n in s.used:
            pb=s.rig.pose.bones[n]; q=s.q.get(n,Quaternion())
            if n in s.lastq and s.lastq[n].dot(q)<0: q=-q
            s.lastq[n]=q.copy(); pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=fr)
        pb=s.rig.pose.bones['root']; pb.location=s.rootloc; pb.keyframe_insert('location',frame=fr)
        s.rig.keyframe_insert('location',frame=fr); s.rig.keyframe_insert('rotation_euler',frame=fr)
        s.facekeys|={k for k,v in s.f.items() if v>.001}
        for o in s.meshes:
            sk=o.data.shape_keys
            if not sk: continue
            for k in s.facekeys:
                kb=sk.key_blocks.get(k)
                if kb: kb.value=min(1,max(0,s.f.get(k,0))); kb.keyframe_insert('value',frame=fr)
