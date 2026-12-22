"""The four locations. Metres; characters face -Y. Everything is lit by lights that exist in the scene (lamps, screens, windows)."""
import bpy, math, random, os
from mathutils import Vector as V, noise
import kit as K
from kit import box,cyl,ball,lathe,tube,text,cushion,drape,curtain,ph,area,point,principled as P,pbr,bumpy,mesh
PL=os.path.abspath('build/plates')
def world(hdr,strength,rot=0.,tint=(1,1,1)):
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree; b=nt.nodes['Background']; p=os.path.join(K.PH,'hdr',hdr+'.hdr'); b.inputs[1].default_value=strength
    if not os.path.exists(p): print('MISSING HDR',hdr); b.inputs[0].default_value=(.10,.13,.25,1); return
    e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(p); m=nt.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value[2]=math.radians(rot); t=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(t.outputs['Generated'],m.inputs[0]); nt.links.new(m.outputs[0],e.inputs[0])
    x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); nt.links.new(e.outputs[0],x.inputs[6]); nt.links.new(x.outputs[2],b.inputs[0])
def room(x0,x1,y0,y1,h,wall,floor,ceil,holes=()):
    """walls with rectangular openings: holes = (side, a0,a1,z0,z1)"""
    W={}
    def wallbits(side):
        ax=side[1]; lo,hi=(y0,y1) if ax=='x' else (x0,x1); hs=[q[1:] for q in holes if q[0]==side]; cuts=[]; cur=lo
        for a0,a1,z0,z1 in sorted(hs): cuts.append((cur,a0,0,h)); cuts.append((a0,a1,0,z0)); cuts.append((a0,a1,z1,h)); cur=a1
        cuts.append((cur,hi,0,h)); obs=[]
        for a0,a1,z0,z1 in cuts:
            if a1-a0<.01 or z1-z0<.01: continue
            c=(a0+a1)/2; t=.12; pos=x0-t/2 if side=='-x' else x1+t/2 if side=='+x' else y0-t/2 if side=='-y' else y1+t/2
            obs.append(box('wall'+side,(pos,c,(z0+z1)/2) if ax=='x' else (c,pos,(z0+z1)/2),(t,a1-a0,z1-z0) if ax=='x' else (a1-a0,t,z1-z0),wall,bev=0))
        return obs
    for s in('-x','+x','-y','+y'): W[s]=wallbits(s)
    W['floor']=[box('floor',((x0+x1)/2,(y0+y1)/2,-.05),(x1-x0+.3,y1-y0+.3,.1),floor,bev=0)]; W['ceil']=[box('ceil',((x0+x1)/2,(y0+y1)/2,h+.05),(x1-x0+.3,y1-y0+.3,.1),ceil,bev=0)]
    sk=P('skirting',(.55,.52,.47),.5)
    W['trim']=[box('sk',((x0+x1)/2,y1-.008,.05),(x1-x0,.016,.10),sk,.003),box('sk',(x0+.008,(y0+y1)/2,.05),(.016,y1-y0,.10),sk,.003),box('sk',(x1-.008,(y0+y1)/2,.05),(.016,y1-y0,.10),sk,.003)]
    return W
def hide(W,*sides):
    for s in sides:
        for o in W[s]: o.visible_camera=False
def rainglass(name,c,s,axis='y',drops=260,seed=2):
    """pane with modelled raindrops and runs"""
    g=P('glass',(.9,.95,1),.02,trans=1.,ior=1.05); g.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.5
    p=box(name,c,(s[0],.004,s[1]) if axis=='y' else (.004,s[0],s[1]),g,bev=0); p.visible_shadow=False; w=P('water',(1,1,1),.0,trans=1.,ior=1.33); rng=random.Random(seed); vs=[];fs=[]
    for _ in range(drops):
        u,v=rng.uniform(-.49,.49)*s[0],rng.uniform(-.49,.49)*s[1]; r=rng.choice((.0014,.002,.003,.0045))*rng.uniform(.8,1.3); st=rng.choice((1,1,1.2,1.7)); b=len(vs); 
        for i in range(5):
            for k in range(10):
                a=k/10*6.283; e=i/4*1.57; q=(u+r*math.cos(a)*math.cos(e),-.002-r*.55*math.sin(e),v+r*st*math.sin(a)*math.cos(e)); vs.append(V(q)+V(c) if axis=='y' else V((c[0]+q[1],c[1]+q[0],c[2]+q[2])))
        for i in range(4):
            for k in range(10): fs.append((b+i*10+k,b+i*10+(k+1)%10,b+(i+1)*10+(k+1)%10,b+(i+1)*10+k))
    o=mesh(name+'_drops',vs,fs,w,True); o.visible_shadow=False; return p,o
def rainfall(name,x0,x1,y0,y1,z0,z1,n,frames,speed=8.5,wind=.6,r=.0011,L=.16,seed=1,start=0):
    """falling streaks: one looping instance block moved per frame, duplicated vertically"""
    rng=random.Random(seed); H=z1-z0; m=P('rain',(.8,.88,1),.1,trans=.6,ior=1.2,emit=(.55,.65,.85),es=.10); vs=[];fs=[]
    for _ in range(n):
        x,y,z=rng.uniform(x0,x1),rng.uniform(y0,y1),rng.uniform(0,H); l=L*rng.uniform(.6,1.3); dx=wind/speed*l; b=len(vs)
        for k in range(3): a=k*2.094; vs+= [(x+r*math.cos(a),y+r*math.sin(a),z),(x+dx+r*math.cos(a),y+r*math.sin(a),z+l)]
        for k in range(3): j=(k+1)%3; fs.append((b+2*k,b+2*j,b+2*j+1,b+2*k+1))
    me=mesh(name,vs,fs,m); obs=[me]; o2=me.copy(); bpy.context.scene.collection.objects.link(o2); obs.append(o2)
    for o in obs: o.visible_shadow=False
    def upd(t): 
        d=(t*speed)%H
        for i,o in enumerate(obs): o.location=(wind*0,0,z0-d+i*H)
    return upd
# ------------------------------------------------------------------ ANGIE'S BEDROOM
def angie(scene_t=0.,dark=0.):
    wl=pbr('a_wall','beige_wall_001',1.7,(.36,.46,.48),flat=True); fl=pbr('a_floor','concrete_floor_02',1.5,(.62,.50,.44)); W=room(-1.75,1.75,-2.3,1.25,2.55,wl,fl,P('a_ceil',(.55,.55,.53),.9),[('+y',-.75,.55,1.12,2.12)])
    fr=P('a_frame',(.16,.13,.10),.5); 
    for x in(-.75,-.10,.55): box('mull',(x,1.27,1.62),(.045,.05,1.0),fr)
    for z in(1.12,2.12): box('mull',(-.10,1.27,z),(1.34,.05,.05),fr)
    box('sill',(-.10,1.20,1.09),(1.44,.17,.035),P('a_sill',(.5,.48,.44),.6)); rainglass('ag',(-.10,1.30,1.62),(1.3,1.0),drops=620)
    for k in range(5): cyl('burglar',(-.62+k*.26,1.36,1.62),.006,1.0,P('iron',(.03,.03,.03),.4,1.))       # window bars, Nairobi style
    ct=bumpy(P('a_curtain',(.22,.27,.33),.9,sheen=.4),220,.25,.002); curtain('ac1',-1.10,-.72,.80,2.24,1.13,ct,6,.03); curtain('ac2',.50,.92,.80,2.24,1.13,ct,6,.03,2); tube('rail',[(-1.15,1.13,2.26),(0,1.13,2.265),(.98,1.13,2.26)],.009,P('brass',(.6,.42,.2),.35,1.))
    wd=pbr('a_wood','wooden_floor_02',.9,(.55,.40,.30)); box('bedbase',(0,.74,.15),(2.0,.98,.18),wd,.008); box('head',(-1.02,.74,.45),(.05,1.0,.78),wd,.012)
    for x in(-.95,.95):
        for y in(.30,1.18): box('leg',(x,y,.03),(.06,.06,.12),wd)
    cushion('matt',(0,.74,.335),(1.99,.97,.24),pbr('a_sheet','rough_linen',.5,(.85,.83,.80)),puff=1.); 
    drape('duvet',-.52,.985,.262,1.20,.415,pbr('a_duvet','cotton_jersey',.35,(.30,.36,.52)),.030,.20,(0,1,1,0),4,130,.032)
    pc=pbr('a_pillow','rough_linen',.4,(.80,.74,.70)); cushion('pil1',(-.76,.80,.50),(.62,.42,.17),pc,(8,-14,82),seed=2); cushion('pil2',(-.86,.62,.60),(.50,.36,.14),pbr('a_pillow2','knitted_fleece',.4,(.62,.36,.32)),(4,-38,96),seed=5)
    ph('painted_wooden_nightstand',(1.32,.95,0),180); L=ph('desk_lamp_arm_01',(1.40,1.0,.62),215,h=.62); lamp=point('lamp',(1.22,.86,1.02),5.5*(1-.85*dark),.045,(1,.62,.30)); ball('bulb',(1.22,.86,1.02),.022,P('bulb',(1,.8,.5),.3,emit=(1,.62,.28),es=22*(1-.95*dark)))
    ph('alarm_clock_01',(1.18,.80,.62),200,.62); cyl('mug',(1.46,.80,.665),.038,.09,P('mug',(.75,.72,.66),.25,coat=.5),bev=.003)
    ph('SchoolDesk_01',(-1.35,-1.35,0),90); ph('SchoolChair_01',(-.80,-1.45,0),-75); ph('book_encyclopedia_set_01',(-1.42,-1.30,.76),90,.7); ph('stationery_supplies',(-1.36,-1.62,.76),30)
    ph('wicker_basket_01',(1.40,-.2,0),20,1.2); cushion('laundry',(1.40,-.2,.13),(.36,.28,.20),pbr('a_laundry','polar_fleece',.4,(.5,.25,.25)),(10,5,30),seed=8)
    # wall: taped-up drawings and magazine cut-outs she measures herself against
    for i,(x,z,r) in enumerate(((-1.30,1.62,-4),(1.12,1.70,3),(1.36,1.42,-6),(-1.45,1.28,5))):
        if os.path.exists(f'{PL}/mag{i}.jpg'):
            m=K.imgmat(f'cut{i}',f'{PL}/mag{i}.jpg',0,.55); s=mesh('cut',[(-.10,0,-.135),(.10,0,-.135),(.10,-.004,.135),(-.10,-.006,.135)],[(0,1,2,3)],m); uv=s.data.uv_layers.new()
            for q,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[q].uv=c
            s.location=(x,1.236,z); s.rotation_euler.y=math.radians(r); box('tape',(x,1.231,z+.135),(.05,.001,.018),P('tape',(.8,.75,.55),.4,alpha=.75),0,rot=0)
    rg=mesh('rug',[(-.9,-.95,.006),(.9,-.95,.006),(.9,.12,.006),(-.9,.12,.006)],[(0,1,2,3)],pbr('a_rug','wool_boucle',.5,(.52,.35,.30))); rg.modifiers.new('s','SOLIDIFY').thickness=.012
    for k in range(7): cushion('slip',(-.55+.13*(k%2),-.35,.03),(.10,.24,.05),P('slip',(.55,.30,.32),.9,sheen=.4),(0,0,8-16*(k%2))) if k<2 else None
    # dusk spill + the city's sodium glow beyond the glass
    area('dusk',(-.10,1.95,1.95),(0,.0,.8),16*(1-.35*dark),1.4,(.42,.58,1.),1.1,glossy=False); area('hall',(1.45,-2.0,2.1),(-.5,-1.2,.5),20*(1-.72*dark),.7,(1,.66,.40),glossy=False); area('night',(-1.3,-.2,2.45),(.1,-.4,.5),7*(1-.3*dark),1.6,(.50,.64,1.),glossy=False); point('desk',(-1.45,-1.75,1.25),5*(1-.75*dark),.05,(1,.68,.38)); area('sodium',(-1.6,3.2,.6),(0,1.,1.3),9,1.0,(1,.55,.22),glossy=False); world('qwantani_dusk_2_puresky',.16*(1-.6*dark),60,(.55,.70,1.))
    rng=random.Random(5)
    for k in range(70): x=rng.uniform(-9,9); ball('bk',(x,rng.uniform(16,34),rng.uniform(-4.5,4.0)),rng.uniform(.05,.13),P(f'bk{k%5}',(0,0,0),.5,emit=((1,.55,.2),(1,.75,.45),(.6,.8,1),(1,.3,.2),(1,.85,.6))[k%5],es=16),seg=10)
    rain=rainfall('ar',-1.6,1.4,1.6,4.5,0,4,900,0,8.5); return dict(W=W,rain=rain,lamp=lamp)
# ------------------------------------------------------------------ BATHROOM
def bath():
    tl=pbr('b_tile','long_white_tiles',1.1,(.70,.80,.78),.75); fl=pbr('b_floor','blue_floor_tiles_01',.9,(.75,.78,.80),.6); W=room(-1.05,1.05,-1.35,.95,2.4,tl,fl,P('b_ceil',(.6,.6,.58),.9),[('-y',-.55,.30,0,2.02)])
    cer=P('ceramic',(.86,.86,.83),.10,coat=.6); ch=P('chrome',(.75,.76,.78),.12,1.)
    # counter + basin
    ct=pbr('b_counter','concrete_wall_007',.9,(.78,.74,.68),.6); 
    for x0,x1 in((-.95,-.27),(.27,.95)): box('counter',((x0+x1)/2,.69,.80),(x1-x0,.52,.05),ct,.006)
    box('counterF',(0,.465,.80),(.56,.07,.05),ct,.006); box('counterB',(0,.90,.80),(.56,.10,.05),ct,.006); box('cab',(0,.72,.33),(1.86,.44,.66),pbr('b_cab','wooden_floor_02',1.2,(.50,.44,.38)),.004)
    lathe('basin',[(0,.0),(.05,.002),(.15,.018),(.215,.07),(.238,.135),(.262,.148),(.268,.140),(.250,.118),(.22,.03),(.05,-.02)],(0,.68,.70),cer,64); cyl('drain',(0,.68,.705),.022,.006,ch,bev=.001)
    tube('tap',[(0,.885,.82),(0,.885,1.00),(0,.86,1.055),(0,.79,1.06),(0,.745,1.03),(0,.742,1.0)],.0125,ch,5); cyl('tapb',(0,.885,.835),.024,.03,ch,bev=.003); tube('lever',[(.0,.885,1.05),(.03,.89,1.075),(.075,.895,1.08)],.006,ch)
    # mirror with aged edge, shelf
    mr=P('mirror',(.86,.88,.87),.012,1.); bumpy(mr,1.5,.02,.002,2); box('mirror',(0,.943,1.52),(.86,.008,.80),mr,.002); box('mframe',(0,.949,1.52),(.91,.006,.85),P('mframe',(.18,.15,.12),.4),.002)
    box('shelf',(0,.875,1.085),(1.10,.13,.018),P('shelfglass',(.80,.9,.88),.05,trans=.85,ior=1.45),.003)
    strip=cyl('tubelight',(0,.90,2.06),.014,.60,P('tube',(1,1,1),.3,emit=(.80,1,.90),es=9),axis=(1,0,0)); area('tubel',(0,.84,2.04),(0,-.2,1.2),11,.60,(.80,1.,.90),.05)
    # things that live on a sink
    tm=P('tooth',(.25,.55,.60),.3); cyl('cup',(-.42,.87,1.14),.034,.09,P('cupm',(.75,.45,.40),.35,coat=.3),bev=.003); tube('brush1',[(-.43,.87,1.12),(-.445,.875,1.25),(-.45,.88,1.29)],.0042,tm); tube('brush2',[(-.41,.87,1.12),(-.392,.86,1.25),(-.386,.855,1.285)],.0042,P('tooth2',(.85,.35,.45),.3))
    cushion('soap',(-.33,.60,.838),(.08,.052,.03),P('soap',(.82,.70,.52),.35,sss=.3),(0,0,20)); ph('multi_cleaner_bottle',(.82,.84,.825),20); ph('rubber_duck_toy',(-.80,.80,.825),150,.28)
    lathe('lotion',[(0,0),(.026,0),(.028,.004),(.028,.10),(.02,.115),(.009,.12),(.009,.14),(.0,.14)],(.60,.80,.825),P('lotion',(.80,.62,.68),.3,coat=.4)); 
    tw=pbr('b_towel','terry_cloth',.3,(.66,.42,.36)); curtain('towel',-.0,.42,.95,1.55,-.0,tw,4,.02); t=bpy.context.scene.collection.objects['towel']; t.rotation_euler.z=math.radians(90); t.location=(1.0,-.30,0); tube('tr',[(1.0,-.36,1.56),(1.0,-.05,1.56),(1.0,.18,1.56)],.008,ch)
    # shower curtain behind her, for depth
    sc=P('scurt',(.60,.72,.74),.5,trans=.15); bumpy(sc,14,.3,.01); curtain('sc',-1.0,-.60,.15,1.95,-.75,sc,5,.035)
    # door frame, open door, warm bedroom light behind
    dw=pbr('b_door','wooden_floor_02',1.4,(.62,.55,.46)); 
    for x in(-.57,.32): box('jamb',(x,-1.41,1.01),(.05,.16,2.04),dw)
    box('lintel',(-.125,-1.41,2.05),(.94,.16,.06),dw); d=box('door',(-.98,-1.80,1.0),(.04,.84,2.0),dw,.004); d.rotation_euler.z=math.radians(-8); box('hall',(-.12,-3.6,1.2),(3,.05,2.6),pbr('b_hall','beige_wall_001',1.8,(.62,.50,.38),flat=True),0); box('hallc',(-.12,-2.5,2.42),(3,2.3,.06),P('hallc',(.55,.50,.44),.9),0); box('hallf',(-.12,-2.5,-.05),(3,2.2,.1),fl,0)
    area('face',(0,.80,1.98),(0,.12,1.32),13,.45,(1.,.97,.90),glossy=False); area('halll',(.5,-2.5,2.1),(-.1,-1.6,.9),26,.5,(1,.62,.32)); world('qwantani_dusk_2_puresky',.025,0,(.6,.75,1.))
    # condensation runs on the mirror
    w=P('water',(1,1,1),.0,trans=1.,ior=1.33); rng=random.Random(4)
    for k in range(40): ball('dr',(rng.uniform(-.4,.4),.9385,rng.uniform(1.14,1.36)),rng.uniform(.0012,.003),w,(1,.5,1.3),10)
    return dict(W=W,rain=lambda t:None)
def tapwater(t0=0.):
    """a wobbling stream plus splash beads; returns per-time updater"""
    w=P('water',(1,1,1),.0,trans=1.,ior=1.33); n,m=40,12; vs=[(0,0,0)]*((n+1)*m); fs=[(i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k) for i in range(n) for k in range(m)]; o=mesh('stream',vs,fs,w,True); beads=[ball('sp',(0,0,0),.0013,w,seg=8) for _ in range(46)]
    def upd(t,hit=.885,on=1.):
        co=[]; T0,B0=1.0,(hit if hit else .71)
        for i in range(n+1):
            z=T0+(B0-T0)*i/n
            for k in range(m): a=k/m*6.283; r=(.0078-.0022*i/n)*on*(1+.18*noise.noise(V((a*1.3,z*30+t*26,t*3)))); co+= [r*math.cos(a)+.0012*noise.noise(V((z*9,t*7,2))),.742+r*math.sin(a),z]
        o.data.vertices.foreach_set('co',co); o.data.update(); o.hide_render=on<.02
        for k,b in enumerate(beads): f=(t*2.6+k*.137)%1; a=k*2.4; r=.012+.075*f*(.5+(k%5)/6); b.location=(r*math.cos(a),.742+r*math.sin(a)*.7,B0+.055*math.sin(f*3.14)*(.4+(k%3)/3)-.05*f*f); b.hide_render=on<.02
    return upd
# ------------------------------------------------------------------ WENDY'S ROOM
def wendy():
    wl=pbr('w_wall','white_plaster_02',1.4,(.80,.52,.55),flat=True); fl=pbr('w_floor','herringbone_parquet',1.3,(.95,.76,.62),.6); W=room(-2.7,2.7,-1.70,3.0,2.85,wl,fl,P('w_ceil',(.85,.78,.76),.8),[('+y',-2.15,-.45,.55,2.35)])
    gold=P('gold',(.90,.62,.30),.22,1.); pink=pbr('w_velvet','velour_velvet',.4,(.72,.22,.36),flat=True); cream=pbr('w_cream','curly_teddy_natural',.35,(1,.93,.88)); satin=pbr('w_satin','crepe_satin',.5,(.82,.58,.62),.7,flat=True); wh=P('lacq',(.88,.84,.82),.18,coat=.6)
    # wall panelling
    for x in(.35,1.35,2.35):
        for z0,z1 in((.25,2.45),): 
            for q in((x-.42,2.985,(z0+z1)/2,.02,z1-z0),(x+.42,2.985,(z0+z1)/2,.02,z1-z0)): box('pan',q[:3],(.022,.018,q[4]),wh,.004)
            for z in(z0,z1): box('pan',(x,2.985,z),(.86,.018,.022),wh,.004)
    # vanity on the -Y wall
    box('vtop',(-.2,-1.40,.745),(1.45,.52,.035),wh,.008); 
    for x in(-.78,.38): box('vd',(x,-1.41,.45),(.28,.48,.55),wh,.006); [cyl('kn',(x,-1.16,z),.011,.02,gold,axis=(0,1,0)) for z in(.35,.53,.66)]
    for x in(-.88,-.68,.28,.48): cyl('vl',(x,-1.25,.09),.013,.18,gold)
    box('vm',(-.2,-1.672,1.32),(1.05,.02,.86),P('mirrorw',(.92,.92,.92),.008,1.),.004); box('vmf',(-.2,-1.684,1.32),(1.17,.02,.98),wh,.01); bl=P('vbulb',(1,.9,.75),.3,emit=(1,.78,.52),es=13)
    for i in range(6): ball('vb',(-.2-.50+i*.20,-1.65,1.785),.026,bl); 
    for i in range(4):
        for x in(-.76,.36): ball('vb',(x,-1.65,1.0+i*.22),.026,bl)
    area('vl1',(-.2,-1.60,1.45),(-.2,0,1.15),17,1.0,(1,.80,.60),.7)
    # cosmetics
    rng=random.Random(11); cols=[(.75,.10,.25),(.9,.45,.5),(.95,.75,.6),(.12,.1,.12),(.8,.6,.3),(.5,.12,.35)]
    for i in range(22):
        x=rng.uniform(-.85,.48); y=rng.uniform(-1.60,-1.34)+(0 if abs(x+.2)>.22 else -.0); c=cols[i%6]
        if abs(x+.2)<.24 and y>-1.5: continue
        k=i%4; h=rng.uniform(.05,.10)
        if k==0: cyl('lip',(x,y,.763+.022),.0088,.044,gold); cyl('lip2',(x,y,.763+.055),.0075,.024,P(f'lp{i}',c,.35),bev=.002)
        elif k==1: box('perf',(x,y,.763+h/2),(.045,.028,h),P(f'pf{i%3}',c,.03,trans=.8,ior=1.45),.006,3); cyl('pcap',(x,y,.763+h+.014),.011,.028,gold,bev=.002)
        elif k==2: cyl('jar',(x,y,.763+.018),.027,.036,P(f'jr{i%3}',(.92,.86,.84),.15,coat=.6),bev=.004); cyl('jl',(x,y,.763+.043),.0275,.014,gold,bev=.002)
        else: cyl('nail',(x,y,.763+.02),.013,.04,P(f'nl{i}',c,.05,coat=1),bev=.003); cyl('nc',(x,y,.763+.06),.0065,.04,P('blk',(.02,.02,.02),.3))
    cyl('bpot',(.30,-1.50,.763+.05),.036,.10,P('bpotm',(.95,.6,.66),.2,coat=.6),bev=.003)
    for i in range(6): a=i*1.05; tube('br',[(.30,-1.50,.80),(.30+.028*math.cos(a),-1.50+.028*math.sin(a),.90),(.30+.05*math.cos(a),-1.50+.05*math.sin(a),.965)],.0035,gold); ball('brh',(.30+.053*math.cos(a),-1.50+.053*math.sin(a),.98),.014,P('bristle',(.12,.06,.05),.9,sheen=.6),(1,1,1.4),12)
    ph('ornate_mirror_01',(-1.45,-1.66,1.25),180) ; ph('potted_plant_04',(.42,-1.30,.763),0,.9)
    # stool
    cyl('stool',(-.2,-.72,.40),.22,.12,pink,56,bev=.03); cyl('stb',(-.2,-.72,.33),.215,.02,gold,56,bev=.004); [cyl('stl',(-.2+.16*math.cos(a),-.72+.16*math.sin(a),.16),.010,.32,gold) for a in(.8,2.4,3.9,5.5)]
    # bed
    box('wbase',(1.45,1.90,.17),(1.75,2.05,.24),pink,.03,4); cushion('wmat',(1.45,1.90,.40),(1.76,2.04,.30),satin); drape('wduv',.60,2.31,.88,2.35,.515,satin,.034,.24,(1,1,1,0),7,140,.035)
    for i in range(7): cushion('hb',(.75+i*.235,2.93,.95),(.25,1.15,.16),pink,(90,0,0),seed=i)
    for i,(x,y,s,m,r) in enumerate(((1.05,2.66,(.66,.44,.20),cream,(62,0,4)),(1.85,2.66,(.66,.44,.20),cream,(62,0,-5)),(1.25,2.44,(.48,.38,.17),pink,(55,0,10)),(1.68,2.42,(.46,.36,.17),satin,(50,0,-12)))): cushion('wp',(x,y,.75-.03*(i>1)),s,m,r,seed=i)
    drape('throw',.60,2.31,.80,1.30,.548,cream,.022,.30,(1,1,1,0),12,90,.03)
    ph('ClassicNightstand_01',(.28,2.70,0),0); lathe('wl',[(.0,0),(.07,0),(.07,.012),(.012,.03),(.010,.26),(0,.26)],(.28,2.70,.70),gold); lathe('shade',[(.085,.0),(.14,-.18)],(.28,2.70,1.13),P('shade',(1,.85,.75),.8,trans=.3,emit=(1,.62,.40),es=1.6)); point('wlamp',(.28,2.70,1.03),7,.05,(1,.70,.45))
    # window + curtains are added by the shot (they move); frame here
    fr=wh
    for x in(-2.15,-1.30,-.45): box('wm',(x,3.03,1.45),(.05,.06,1.8),fr)
    for z in(.55,2.35): box('wm',(-1.30,3.03,z),(1.75,.06,.05),fr)
    box('wsill',(-1.30,2.94,.53),(1.85,.18,.035),wh); tube('wrail',[(-2.45,2.86,2.48),(-1.3,2.86,2.485),(-.15,2.86,2.48)],.013,gold); area('wdusk',(-1.3,3.7,1.7),(-1.0,1.2,.8),16,1.6,(.45,.58,1.),1.6,glossy=False); area('wfill',(-.5,-1.0,2.6),(.2,1.0,1.0),30,1.5,(1,.90,.84),glossy=False)
    # shoe + bag shelves on the -X wall
    for z in(.35,.75,1.15,1.55,1.95): box('sh',(-2.55,.75,z),(.28,1.9,.025),wh,.004); area('shl',(-2.52,.75,z-.02),(-2.52,.75,0),1.3,1.6,(1,.80,.62),.03) if z>.4 else None
    for y in(-.2,1.7): box('shs',(-2.55,y,1.12),(.28,.025,1.75),wh,.004)
    hc=[P('hp',(.86,.06,.30),.12,coat=1.),P('hr',(.55,.03,.05),.15,coat=1.),P('hb',(.03,.03,.035),.15,coat=1.),gold,P('hw',(.90,.86,.82),.2,coat=.8),P('hl',(.55,.35,.65),.2,coat=.8)]; sole=P('sole',(.5,.32,.2),.5)
    for r,z in enumerate((.365,.765,1.165)):
        for c in range(5):
            h1=K.heel(f'h{r}{c}',hc[(r*2+c)%6],sole)
            for dy in(0,): h1.location=(-2.54,.02+c*.36,z+.003); h1.rotation_euler.z=math.radians(90+8*((c%3)-1))
    for c in range(4):
        y=.05+c*.45; m=[pink,hc[2],hc[4],hc[5]][c]; box('bag',(-2.54,y,1.565+.10),(.10,.26,.19),m,.03,4); tube('bagh',[(-2.54,y-.08,1.74),(-2.54,y-.07,1.86),(-2.54,y+.07,1.86),(-2.54,y+.08,1.74)],.006,gold); box('bagc',(-2.487,y,1.67),(.008,.03,.022),gold,.003)
    for c in range(3): cyl('hat',(-2.54,.15+c*.6,1.975+.06),.12,.11,[cream,pink,satin][c],48,bev=.02)
    # neon
    f=bpy.data.curves.new('nf','FONT'); neon=P('neon',(1,.3,.55),.3,emit=(1,.10,.38),es=13); text('neonT','DIVA',(1.45,2.96,1.98),.42,neon,(90,0,0),.0,.0085,font='/usr/share/fonts/truetype/pacifico/Pacifico.ttf'); area('neonl',(1.45,2.80,1.95),(1.4,.5,1.),9,1.1,(1,.18,.45),.3)
    # fairy lights along the ceiling line, chandelier, chair, plant, rug, frames
    fl_=P('fairy',(1,.8,.5),.3,emit=(1,.70,.35),es=24)
    for i in range(46): x=-2.6+i*.115; ball('f',(x,2.93,2.62-.09*abs(math.sin(i*.42))),.0075,fl_,seg=8)
    ph('Chandelier_03',(0,.9,1.95),0,.86); point('chl',(0,.9,2.12),20,.18,(1,.80,.62)); ph('modern_arm_chair_01',(-1.75,2.05,0),-35,.92); ph('potted_plant_01',(-2.35,2.62,0),20,.95); ph('fancy_picture_frame_01',(2.66,.6,1.45),-90); ph('hanging_picture_frame_01',(2.66,1.45,1.3),-90)
    for i in range(3):
        if os.path.exists(f'{PL}/mag{i}.jpg'):
            s=mesh('post',[(0,-.25,-.34),(0,.25,-.34),(0,.25,.34),(0,-.25,.34)],[(0,1,2,3)],K.imgmat(f'post{i}',f'{PL}/mag{i}.jpg',0,.25)); uv=s.data.uv_layers.new(); s.location=(2.685,-.95+i*.62,1.62)
            for q,c in enumerate(((1,0),(0,0),(0,1),(1,1))): uv.data[q].uv=c
            box('postf',(2.694,-.95+i*.62,1.62),(.012,.54,.72),gold,.003)
    rug=cyl('wrug',(-.35,.85,.012),1.25,.03,cream,96,bev=.012); ph('Ottoman_01',(-.75,1.55,0),10,.8); cushion('fur',(-.75,1.55,.50),(.62,.44,.12),cream,(0,0,10))
    world('qwantani_dusk_2_puresky',.14,60,(.6,.72,1.))
    return dict(W=W,rain=lambda t:None)
def wcurtains():
    m=pbr('w_curt','crepe_satin',.6,(.74,.36,.46),flat=True); L=curtain('cl',0,1,.05,2.46,2.86,m,8,.05,1); R=curtain('cr',0,1,.05,2.46,2.86,m,8,.05,3)
    def upd(o,t=0.):
        w=.98-.62*o; L.scale.x=w; L.location.x=-2.42; R.scale.x=w; R.location.x=-.16-w
        for c,s in((L,1),(R,2)): c.scale.y=1; c.location.y=2.86*(1-c.scale.y)+.012*math.sin(t*5+s)*(o>.02)*(o<.98)
    upd(1.); return upd,L,R
# ------------------------------------------------------------------ KITENE CITY
def windows(name,wall,rows=3.0,cols=2.2,lit=.42,seed=0.):
    """procedural facade: recessed windows, some lit, each with its own colour and curtain level"""
    m=P(name,wall,.8); nt=m.node_tree; b=nt.nodes['Principled BSDF']; N=nt.nodes.new; L=nt.links.new
    tc=N('ShaderNodeTexCoord'); ge=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0]); sn=N('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'],sn.inputs[0])
    def M(op,a,c=None,cl=False):
        x=N('ShaderNodeMath'); x.operation=op; x.use_clamp=cl
        for i,v in enumerate((a,c)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: L(v,x.inputs[i])
        return x.outputs[0]
    side=M('GREATER_THAN',M('ABSOLUTE',sn.outputs[0]),.5); u=M('ADD',M('MULTIPLY',sp.outputs[1],side),M('MULTIPLY',sp.outputs[0],M('SUBTRACT',1,side))); u=M('ADD',M('DIVIDE',u,cols),50.5); v=M('DIVIDE',M('ADD',sp.outputs[2],300.),rows)
    fu,fv=M('FRACT',u),M('FRACT',v); inx=M('MULTIPLY',M('GREATER_THAN',fu,.24),M('LESS_THAN',fu,.76)); inz=M('MULTIPLY',M('GREATER_THAN',fv,.32),M('LESS_THAN',fv,.78)); up=M('LESS_THAN',M('ABSOLUTE',sn.outputs[2]),.5); win=M('MULTIPLY',M('MULTIPLY',inx,inz),up)
    cb=N('ShaderNodeCombineXYZ'); L(M('FLOOR',u),cb.inputs[0]); L(M('FLOOR',v),cb.inputs[1]); L(M('ADD',M('MULTIPLY',side,7.),seed),cb.inputs[2]); wn=N('ShaderNodeTexWhiteNoise'); L(cb.outputs[0],wn.inputs[0]); r=wn.outputs['Value']; on=M('MULTIPLY',win,M('LESS_THAN',r,lit))
    rp=N('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].color=(1,.42,.13,1); e[1].color=(.55,.78,1,1); e[1].position=1.; q=e.new(.72); q.color=(1,.72,.40,1); L(wn.outputs['Color'],rp.inputs[0]); L(rp.outputs[0],b.inputs['Emission Color']); L(M('MULTIPLY',on,M('ADD',.7,M('MULTIPLY',M('FRACT',M('MULTIPLY',r,17.3)),2.6))),b.inputs['Emission Strength'])
    oi=N('ShaderNodeObjectInfo'); nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=.35; nz.inputs['Detail'].default_value=8; L(tc.outputs['Object'],nz.inputs[0]); mx=N('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(*[c*.45 for c in wall],1); mx.inputs[7].default_value=(*wall,1); L(nz.outputs[0],mx.inputs[0]); m2=N('ShaderNodeMix'); m2.data_type='RGBA'; L(win,m2.inputs[0]); L(mx.outputs[2],m2.inputs[6]); m2.inputs[7].default_value=(.015,.02,.03,1); L(m2.outputs[2],b.inputs['Base Color']); L(M('SUBTRACT',.85,M('MULTIPLY',win,.78)),b.inputs['Roughness']); return m
def city():
    world('qwantani_dusk_2_puresky',.42,150,(.62,.74,1.)); rng=random.Random(21)
    as_=pbr('road','asphalt_02',4.,(.45,.47,.52)); nt=as_.node_tree; b=nt.nodes['Principled BSDF']; tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.22; n.inputs['Detail'].default_value=5; nt.links.new(tc.outputs['Object'],n.inputs[0]); r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.42; r.color_ramp.elements[0].color=(.03,)*3+(1,); r.color_ramp.elements[1].position=.60; r.color_ramp.elements[1].color=(.42,)*3+(1,); nt.links.new(n.outputs[0],r.inputs[0]); [nt.links.remove(l) for l in list(b.inputs['Roughness'].links)]; nt.links.new(r.outputs[0],b.inputs['Roughness']); b.inputs['Coat Weight'].default_value=.6; b.inputs['Coat Roughness'].default_value=.06
    box('ground',(0,60,-.5),(900,900,1.),as_,0)
    FM=[windows(f'fac{i}',c,3.0,cw,l,i*3.1) for i,(c,cw,l) in enumerate((((.42,.36,.30),2.2,.45),((.30,.32,.36),1.8,.36),((.50,.42,.32),2.6,.5),((.24,.27,.30),1.5,.55),((.46,.30,.24),2.4,.4)))]
    conc=pbr('conc','concrete_wall_001',3.); tank=P('tank',(.02,.025,.03),.5); tankb=P('tankb',(.05,.16,.38),.5)
    for gx in range(-9,10):
        for gy in range(-2,17):
            x,y=gx*25+rng.uniform(-1.5,1.5),gy*27+22
            if abs(gx)<=0 and gy<=0: continue
            if gx in(-3,4) or gy in(3,9): continue              # avenues
            far=max(0,gy-6); hgt=rng.choice((4,5,6,6,7,8))*3 if rng.random()<.72 or gy<2 else rng.choice((12,16,22,30))*3*(1 if gy>2 else .5)
            hgt=round(hgt/3)*3; w,d=rng.uniform(14,20),rng.uniform(14,20); o=box('bld',(x,y,hgt/2),(w,d,hgt),FM[rng.randrange(5)],0)
            box('par',(x,y,hgt+.35),(w+.3,d+.3,.7),conc,0)
            if gy<8:
                for k in range(rng.randint(1,3)): cyl('tk',(x+rng.uniform(-w/3,w/3),y+rng.uniform(-d/3,d/3),hgt+1.7),.9,1.9,rng.choice((tank,tank,tankb)),20)
                if rng.random()<.4: box('stair',(x+w*.2,y,hgt+1.5),(3.2,3.6,3),conc,0)
            if hgt>40: ball('avi',(x,y,hgt+3.4),.35,P('avi',(1,0,0),.3,emit=(1,.05,.03),es=40),seg=8); cyl('mast',(x,y,hgt+1.8),.08,3.4,tank,8)
    # story signage across the skyline
    F='/usr/share/fonts/truetype/lato/Lato-Black.ttf'
    def sign(s,c,sz,col,es): text('sg',s,c,sz,P('sg'+s[:4],col,.3,emit=col,es=es),(90,0,0),.15,0,font=F)
    box('wia',(-37,72,36),(22,20,72),windows('wiaf',(.16,.20,.27),3.0,1.4,.7,9.),0); sign('W.I.A',(-37,61.7,66),6.5,(1.,.72,.25),9); sign("WIYA'S INSURANCE AGENCY",(-37,61.7,61),1.35,(1.,.85,.6),7)
    cyl('abzu',(47,96,45),12,90,windows('abzf',(.10,.16,.20),3.0,1.3,.75,5.),48); sign('ABZU',(47,83.6,83),6.,(.25,.95,1.),11); sign('LINK TECHNOLOGIES',(47,83.6,78),1.5,(.5,.95,1.),7)
    box('bill',(19,30.2,16.5),(10,.4,5),P('billb',(.05,.12,.10),.4,emit=(.02,.10,.07),es=1.4),.05); sign('DASHI',(19,29.9,17.6),1.9,(1,.85,.25),6); sign('FOR MAYOR OF ZOONE',(19,29.9,15.6),.72,(1,1,1),5); [cyl('bp',(x,30.4,8),.14,16,tank,10) for x in(16,22)]
    # ----- Angie's block: six floors, open walkways, door 3 on the third
    A=(0,14.); wl=pbr('blk','worn_plaster_wall',3.,(.95,.80,.58)); dr=[P(f'dr{i}',c,.45) for i,c in enumerate(((.10,.22,.26),(.30,.10,.07),(.09,.18,.12)))]; rail=P('iron',(.05,.05,.055),.45,.8); box('blkcore',(0,A[1]+5.6,9.3),(18,9,18.6),wl,.05); lit={}
    curt=P('wcurt',(.9,.6,.35),.8,emit=(1,.48,.16),es=2.2); drk=P('wdark',(.02,.025,.035),.08,coat=1); cold=P('wcold',(.6,.7,.8),.8,emit=(.45,.72,1),es=1.6)
    for f in range(6):
        z=f*3.0+.35; box('slab',(0,A[1]+.40,z-.15),(18.4,1.9,.22),conc,.02)
        for k in range(37): cyl('rl',(-9+k*.5,A[1]-.48,z+.52),.012,1.0,rail,6)
        box('rt',(0,A[1]-.48,z+1.04),(18.2,.05,.05),rail,.01)
        for u in range(4):
            x=-6.6+u*4.4; num=u+1; ang=(f==2 and u==2); box('dr',(x-.95,A[1]+1.10,z+1.03),(.92,.08,2.06),dr[(f+u)%3] if not ang else dr[0],.015); box('drf',(x-.95,A[1]+1.13,z+1.06),(1.06,.06,2.18),conc,.01); ball('dk',(x-.62,A[1]+1.03,z+1.0),.035,P('brass',(.6,.42,.2),.35,1.),seg=10)
            g=curt if ang else rng.choice((curt,drk,drk,cold,curt)); box('wn',(x+.65,A[1]+1.11,z+1.35),(1.5,.05,1.15),g,0); box('wnf',(x+.65,A[1]+1.13,z+1.35),(1.66,.06,1.31),P('wfr',(.75,.72,.65),.5),.01); [box('wmu',(x+.65+q,A[1]+1.07,z+1.35),(.04,.04,1.15),P('wfr',(.75,.72,.65),.5),0) for q in(-.375,0,.375)]
            if (f*3+u)%4!=1: ball('bl',(x-.2,A[1]+.6,z+2.45),.06,P('walkb',(1,.8,.5),.3,emit=(1,.66,.30),es=38 if ang or (f+u)%2 else 14),seg=10)
            if ang: text('num','3',(x-.95,A[1]+1.045,z+1.62),.26,P('brass',(.6,.42,.2),.35,1.),(90,0,0),.008,.002,font=F); point('dl',(x-.3,A[1]+.35,z+2.35),34,.08,(1,.66,.34)); area('wg',(x+.65,A[1]+.98,z+1.35),(x+.65,A[1]-2,z+.4),16,1.4,(1,.55,.25),1.0); lit['win']=V((x+.65,A[1]+1.08,z+1.35)); lit['door']=V((x-.95,A[1]+1.05,z+1.3))
            if rng.random()<.55:
                yy=A[1]-.42; m=P(f'cl{rng.randrange(6)}',rng.choice(((.7,.2,.2),(.2,.35,.6),(.8,.7,.3),(.75,.75,.72),(.3,.5,.35))),.9)
                for q in range(rng.randint(2,4)): curtain('wash',x-.9+q*.55,x-.5+q*.55,z+.30,z+1.02,yy-.10,m,2,.03,q)
            if rng.random()<.5: cushion('pl',(x+1.7,A[1]-.2,z+.35),(.4,.4,.6),P('leaf',(.05,.14,.04),.6),seed=u); cyl('pt',(x+1.7,A[1]-.2,z+.10),.16,.28,P('terra',(.45,.18,.09),.8),20,.2)
    for x in(-5,-2.5,3.,5.5): cyl('tk',(x,A[1]+5,19.8),1.0,2.1,tank,28,bev=.1)
    box('roofp',(0,A[1]+5.6,18.9),(18.4,9.4,.6),conc,.03)
    for x in range(-60,61,20):
        cyl('lp',(x+4,3.,3.6),.07,7.2,rail,10); box('la',(x+4,2.2,7.2),(.12,1.8,.08),rail,.02); ball('lb',(x+4,1.4,7.1),.16,P('sod',(1,.6,.2),.3,emit=(1,.50,.14),es=60),seg=10); point('ll',(x+4,1.4,6.9),520,.15,(1,.55,.20))
    # moving traffic
    cars=[]; body=[P(f'car{i}',c,.18,.4,coat=1.) for i,c in enumerate(((.55,.56,.58),(.05,.05,.06),(.40,.04,.04),(.70,.68,.62),(.05,.12,.28)))]
    for i in range(16):
        d=1 if i%2 else -1; y=-2.6 if d>0 else -6.2; r=K.link(bpy.data.objects.new('car',None)); m=body[i%5]; big=i%5==3
        for o in(box('cb',(0,0,.62),(4.3 if not big else 5.,1.75,.62),m,.16,4),box('cc',(-.15*d,0,1.18 if not big else 1.45),(2.3 if not big else 4.5,1.52,.62 if not big else 1.15),P('cglass',(.02,.025,.03),.05,coat=1),.22,4),*[box('hl',(2.12*d,q,.66),(.10,.34,.14),P('head',(1,1,1),.2,emit=(1,.93,.78),es=70),.02) for q in(-.6,.6)],*[box('tl',(-2.13*d,q,.72),(.08,.36,.12),P('tail',(1,0,0),.2,emit=(1,.03,.02),es=16),.02) for q in(-.6,.6)],*[cyl('wh',(e,q,.32),.32,.2,tank,20,axis=(0,1,0)) for e in(-1.35,1.35) for q in(-.82,.82)]): o.parent=r
        sp=bpy.data.lights.new('hl','SPOT'); sp.energy=900; sp.spot_size=.9; sp.spot_blend=.6; sp.color=(1,.92,.78); so=K.link(bpy.data.objects.new('hl',sp)); so.location=(2.3*d,0,.7); so.rotation_euler=(math.radians(82),0,math.radians(-90 if d>0 else 90)); so.parent=r; cars.append((r,d,y,rng.uniform(-70,70),rng.uniform(7,11)))
    rain=rainfall('cr',-26,34,-34,13,0,34,15000,0,9.,.9,.0045,.42,3)
    def upd(t):
        rain(t)
        for r,d,y,x0,s in cars: r.location=(((x0+d*s*t+75)%150)-75,y,0)
    return dict(rain=upd,win=lit['win'],door=lit['door'])
