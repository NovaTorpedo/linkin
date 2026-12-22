"""Builds the finished cast (film-grade skin, eyes, hair, fabric), saves build/cast.blend, renders close-ups and magazine portraits."""
import bpy, sys, os, math, random, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import characters as C, device
from mathutils import Vector as V, noise
MODE=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'cast'
os.makedirs('build/plates',exist_ok=True); os.makedirs('out/cast',exist_ok=True)
C.CAST['angie'].update(hair='elvs_braided_rows',clothes=['mindfront_knitted_sweater_02','toigo_wool_pants','elvs_flatshoe_plain1'])
C.CAST['angie']['macro'].update(weight=1.0,age=.215)
C.CAST['angie']['targets'].update({'stomach/stomach-tone-decr':.5,'neck/neck-double-incr':.35,'head/head-age-decr':.45,'mouth/mouth-upperlip-volume-decr':.55,'mouth/mouth-lowerlip-volume-decr':.55,'mouth/mouth-scale-vert-decr':.35,'mouth/mouth-scale-horiz-decr':.2})
C.CAST['wendy'].update(hair='elvs_hazel_hair',clothes=['mindfront_knitted_sweater_01','punkduck_female_tight_jeans','elvs_flatshoe_gemmed1'])
C.CAST['wendy']['macro'].update(age=.232)
C.CAST['wendy']['targets'].update({'head/head-age-decr':.55,'head/head-round':.25,'head/head-oval':.25,'cheek/l-cheek-bones-incr':.05,'cheek/r-cheek-bones-incr':.05,'cheek/l-cheek-volume-incr':.3,'cheek/r-cheek-volume-incr':.3,'mouth/mouth-upperlip-volume-decr':.7,'mouth/mouth-lowerlip-volume-decr':.7,'mouth/mouth-scale-vert-decr':.45,'mouth/mouth-scale-horiz-decr':.2})
class G:
    """tiny node-graph helper"""
    def __init__(s,m): s.nt=m.node_tree; s.b=next(n for n in s.nt.nodes if n.type=='BSDF_PRINCIPLED')
    def n(s,t,**k):
        x=s.nt.nodes.new('ShaderNode'+t); 
        for a,v in k.items(): setattr(x,a,v)
        return x
    def l(s,a,b): s.nt.links.new(a,b)
    def math(s,op,a,b=None,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.l(v,x.inputs[i])
        return x.outputs[0]
    def noise(s,vec,scale,detail=4,rough=.55): x=s.n('TexNoise'); x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=detail; x.inputs['Roughness'].default_value=rough; s.l(vec,x.inputs['Vector']); return x.outputs['Fac']
    def vor(s,vec,scale,feature='F1'): x=s.n('TexVoronoi',feature=feature); x.inputs['Scale'].default_value=scale; s.l(vec,x.inputs['Vector']); return x.outputs['Distance']
    def ramp(s,f,a,b,ca=(0,0,0,1),cb=(1,1,1,1)): x=s.n('ValToRGB'); e=x.color_ramp.elements; e[0].position=a; e[0].color=ca; e[1].position=b; e[1].color=cb; s.l(f,x.inputs[0]); return x.outputs[0]
    def mix(s,mode,f,a,b):
        x=s.n('Mix',data_type='RGBA',blend_type=mode)
        for i,v in((0,f),(6,a),(7,b)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            elif isinstance(v,tuple): x.inputs[i].default_value=v
            else: s.l(v,x.inputs[i])
        return x.outputs[2]
    def set(s,**k):
        for a,v in k.items(): 
            i=s.b.inputs[a.replace('_',' ')]
            for l in list(i.links): s.nt.links.remove(l)
            i.default_value=v
def skin_image(body):
    p=C.find(C.CAST[body.name]['skin'],'.mhmat'); d=os.path.dirname(p)
    for l in open(p,encoding='utf8',errors='replace'):
        if l.lower().startswith('diffusetexture'): return os.path.join(d,l.split(None,1)[1].strip())
def skin(body,sat=.92,val=1.25,lip=None,nail=None):
    body.add_rest_position_attribute=True; img=bpy.data.images.load(skin_image(body))
    def make(name,kind):
        m=bpy.data.materials.new(name); m.use_nodes=True; g=G(m); t=g.n('TexImage'); t.image=img; at=g.n('Attribute',attribute_name='rest_position'); P=at.outputs['Vector']
        hs=g.n('HueSaturation'); hs.inputs['Saturation'].default_value=sat; hs.inputs['Value'].default_value=val; g.l(t.outputs[0],hs.inputs['Color']); c=hs.outputs[0]
        blot=g.ramp(g.noise(P,17,5),.32,.70,(.84,.80,.80,1),(1.10,1.08,1.05,1)); c=g.mix('MULTIPLY',.75,c,blot)
        red=g.ramp(g.noise(P,42,3),.48,.72); c=g.mix('MIX',g.math('MULTIPLY',red,.07),c,(.42,.10,.07,1))
        spots=g.ramp(g.vor(P,190),.05,.13,(.62,.52,.48,1),(1,1,1,1)); c=g.mix('MULTIPLY',g.math('MULTIPLY',g.ramp(g.noise(P,24,2),.52,.66),.45),c,spots)
        if kind=='lips' and lip: c=g.mix('MIX',.30,c,(*lip,1))
        if kind=='nail': c=(g.mix('MIX',.96 if nail else .35,c,(*(nail or (.62,.40,.34)),1)))
        g.l(c,g.b.inputs['Base Color'])
        pores=g.ramp(g.vor(P,1050),.02,.42); cells=g.ramp(g.vor(P,620,'DISTANCE_TO_EDGE'),0.,.16); fine=g.noise(P,2600,3); broad=g.noise(P,210,4)
        h=g.math('ADD',g.math('MULTIPLY',pores,.42),g.math('MULTIPLY',cells,.10)); h=g.math('ADD',h,g.math('MULTIPLY',fine,.28)); h=g.math('ADD',h,g.math('MULTIPLY',broad,.55))
        if kind=='lips': 
            sc=g.n('Mapping'); sc.inputs['Scale'].default_value=(1,.16,.16); g.l(P,sc.inputs['Vector']); h=g.math('ADD',g.math('MULTIPLY',g.noise(sc.outputs[0],820,2),1.5),g.math('MULTIPLY',fine,.2))
        if kind!='nail':
            bp=g.n('Bump'); bp.inputs['Strength'].default_value=.34 if kind!='lips' else .4; bp.inputs['Distance'].default_value=.00042 if kind!='lips' else .0006; g.l(h,bp.inputs['Height']); g.l(bp.outputs[0],g.b.inputs['Normal'])
        ro=g.math('ADD',g.math('MULTIPLY',g.noise(P,75,4),.20),.44 if kind=='body' else (.26 if kind=='lips' else .12)); ro=g.math('SUBTRACT',ro,g.math('MULTIPLY',pores,-.05)); g.l(ro,g.b.inputs['Roughness'])
        g.set(Specular_IOR_Level=.42 if kind=='body' else .55,Subsurface_Weight=0. if kind=='nail' and nail else .16,Subsurface_Radius=(1.,.32,.16),Subsurface_Scale=.0075,Coat_Weight=0. if kind=='body' else (.18 if kind=='lips' else .8),Coat_Roughness=.22 if kind=='lips' else .06,Sheen_Weight=.05,Sheen_Roughness=.4)
        return m
    B=make(body.name+'_skin','body'); L=make(body.name+'_lips','lips'); N=make(body.name+'_nail','nail')
    for i,m in enumerate(body.data.materials): body.data.materials[i]=L if 'lips' in m.name else N if 'fingernails' in m.name else B
def eyes(o):
    """matt eyeball and iris inside, one clear wet cornea outside: highlights sit on the convex surface as in a real eye"""
    import numpy as np; me=o.data; img=None
    for m in list(me.materials):
        g=G(m); bc=g.b.inputs['Base Color']; img=next(n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
        s=bc.links[0].from_socket; h=g.n('HueSaturation'); h.inputs['Saturation'].default_value=.80; g.l(s,h.inputs['Color']); ga=g.n('Gamma'); ga.inputs['Gamma'].default_value=1.3; g.l(h.outputs[0],ga.inputs['Color']); g.l(g.mix('MULTIPLY',1.,ga.outputs[0],(.96,.91,.85,1)),bc)
        g.set(Roughness=.65,Specular_IOR_Level=.08,Coat_Weight=0.,Subsurface_Weight=.05,Subsurface_Scale=.003)
    w,hh=img.size; px=np.empty(w*hh*4,np.float32); img.pixels.foreach_get(px); al=px.reshape(hh,w,4)[...,3]; uv=me.uv_layers.active.data
    c=bpy.data.materials.new(o.name+'_cornea'); c.use_nodes=True; nt=c.node_tree; nt.nodes.clear(); N=lambda t:nt.nodes.new('ShaderNode'+t); ou,mx,fr,tr,gl=N('OutputMaterial'),N('MixShader'),N('Fresnel'),N('BsdfTransparent'),N('BsdfGlossy'); fr.inputs['IOR'].default_value=1.40; gl.inputs['Roughness'].default_value=.03
    nt.links.new(fr.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(gl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0]); me.materials.append(c); k=len(me.materials)-1; n=0
    for p in me.polygons:
        q=[uv[i].uv for i in p.loop_indices]; u,v=sum(x.x for x in q)/len(q),sum(x.y for x in q)/len(q)
        if al[int(v%1*(hh-1)),int(u%1*(w-1))]<.1: p.material_index=k; n+=1
        p.use_smooth=True
    print('CORNEA faces',n,'of',len(me.polygons))
def cloth(o,tint=None,keep=.0,weave=1500,sheen=.35,rough=.85,val=1.6,thread=.25):
    o.add_rest_position_attribute=True
    for m in o.data.materials:
        g=G(m); bc=g.b.inputs['Base Color']; P=g.n('Attribute',attribute_name='rest_position').outputs['Vector']
        c=bc.links[0].from_socket if bc.links else None
        if c is not None:
            if tint:
                hs=g.n('HueSaturation'); hs.inputs['Saturation'].default_value=keep; hs.inputs['Value'].default_value=val; g.l(c,hs.inputs['Color']); c=g.mix('MULTIPLY',1.,hs.outputs[0],(*tint,1))
            c=g.mix('MULTIPLY',.5,c,g.ramp(g.noise(P,9,5),.3,.7,(.78,.77,.76,1),(1.08,1.07,1.06,1))); g.l(c,bc)
        w=g.n('TexWave',wave_type='BANDS',bands_direction='DIAGONAL'); w.inputs['Scale'].default_value=weave/6.28; w.inputs['Distortion'].default_value=1.5; g.l(P,w.inputs['Vector'])
        h=g.math('ADD',g.math('MULTIPLY',w.outputs['Fac'],.6),g.noise(P,1900,3)); bp=g.n('Bump'); bp.inputs['Strength'].default_value=thread; bp.inputs['Distance'].default_value=.0006; g.l(h,bp.inputs['Height'])
        n=g.b.inputs['Normal']
        if n.links: g.l(n.links[0].from_socket,bp.inputs['Normal'])
        g.l(bp.outputs[0],n); g.set(Roughness=rough,Sheen_Weight=sheen,Sheen_Roughness=.5,Specular_IOR_Level=.25)
def hairmat(o,rough=.36,mult=None):
    for m in o.data.materials:
        try: g=G(m)
        except StopIteration: continue
        bc=g.b.inputs['Base Color']
        if mult and bc.links: g.l(g.mix('MULTIPLY',1.,bc.links[0].from_socket,(*mult,1)),bc)
        g.set(Roughness=rough,Specular_IOR_Level=.4,Sheen_Weight=.15); 
        if 'Anisotropic' in g.b.inputs: g.b.inputs['Anisotropic'].default_value=.6
def strands(name,surface,rig,count,length,curl,radius,color,up=.35,pick=None,seed=3,droop=0.):
    """real hair fibres rooted on a surface and carried by the head bone"""
    rng=random.Random(seed); me=surface.data; mw=surface.matrix_world; me.calc_loop_triangles(); tr=[t for t in me.loop_triangles if pick is None or pick(mw@t.center,(mw.to_3x3()@t.normal).normalized())]
    if not tr: print('no roots for',name); return None
    cum=[];a=0
    for t in tr: a+=t.area; cum.append(a)
    import bisect; NP=9; pos=[];rad=[]
    for _ in range(count):
        t=tr[min(len(tr)-1,bisect.bisect(cum,rng.random()*a))]; u,v=rng.random(),rng.random()
        if u+v>1: u,v=1-u,1-v
        p=[mw@me.vertices[i].co for i in t.vertices]; q=p[0]+(p[1]-p[0])*u+(p[2]-p[0])*v; n=(mw.to_3x3()@t.normal).normalized(); d=(n*up+V((rng.gauss(0,.6),rng.gauss(0,.6),rng.gauss(.1,.6)))).normalized(); L=length*rng.uniform(.35,1.25); s=d.orthogonal().normalized(); b=d.cross(s); ph=rng.random()*6.28; w=rng.uniform(.7,1.3)
        for k in range(NP):
            x=k/(NP-1); an=ph+x*curl*w; r=L*.16*x**.6*(1 if curl else 0); pos.extend(q+d*L*x*(.75 if curl else 1)+(s*math.cos(an)+b*math.sin(an))*r+V((0,0,-droop*L*x*x))); rad.append(radius*(1-.75*x))
    cu=bpy.data.hair_curves.new(name); cu.add_curves([NP]*count); cu.points.foreach_set('position',pos); cu.points.foreach_set('radius',rad)
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); h=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization='COLOR'; h.inputs['Color'].default_value=(*color,1); h.inputs['Roughness'].default_value=.32; h.inputs['Radial Roughness'].default_value=.45; h.inputs['Random Roughness'].default_value=.2; ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(h.outputs[0],ou.inputs[0]); cu.materials.append(m)
    o=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); o.parent=rig; o.parent_type='BONE'; o.parent_bone='head'; bpy.context.view_layer.update(); o.matrix_world=__import__('mathutils').Matrix.Identity(4); return o
def fade(o,k):
    """thin out a painted hair card so it reads as shadow between real hairs"""
    for m in o.data.materials:
        try: g=G(m)
        except StopIteration: continue
        a=g.b.inputs['Alpha']
        if a.links: g.l(g.math('MULTIPLY',a.links[0].from_socket,k),a)
def browhair(name,parts,rig,count=900,seed=11):
    """real eyebrow hairs as fine geometry; they copy the brow card's expressions so they still act"""
    o=parts.get('Eyebrows')
    if not o: return
    fade(o,.35); me=o.data; mw=o.matrix_world; R=mw.to_3x3(); me.calc_loop_triangles(); rng=random.Random(seed); img=None
    for m in me.materials:
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image and n.image.channels==4: img=n.image
    if not img or not me.uv_layers: print('NO BROW TEXTURE'); return
    import numpy as np; w,h=img.size; px=np.empty(w*h*4,np.float32); img.pixels.foreach_get(px); al=px.reshape(h,w,4)[...,3]; uv=me.uv_layers.active.data
    tr=list(me.loop_triangles); cum=[];a=0
    for t in tr: a+=t.area; cum.append(a)
    import bisect; roots=[]; tries=0
    while len(roots)<count and tries<count*80:
        tries+=1; t=tr[min(len(tr)-1,bisect.bisect(cum,rng.random()*a))]; u,v=rng.random(),rng.random()
        if u+v>1: u,v=1-u,1-v
        k=(1-u-v,u,v); q=sum((uv[l].uv*c for l,c in zip(t.loops,k)),uv[0].uv*0)
        if al[int(q.y%1*(h-1)),int(q.x%1*(w-1))]>.25: roots.append((t,k))
    if not roots: print('NO BROW ROOTS'); return
    mid=sum(((mw@me.vertices[i].co).x for t,_ in roots for i in t.vertices))/(3*len(roots)); vs=[];fs=[];src=[]
    for t,k in roots:
        p=sum(((mw@me.vertices[i].co)*c for i,c in zip(t.vertices,k)),V()); n=(R@t.normal).normalized(); n=n if n.y<0 else -n
        sd=1 if p.x>mid else -1; up=(V((0,0,1))-n*n.z).normalized(); out=(V((sd,0,0))-n*n.x*sd).normalized(); inner=max(0,1-abs(p.x-mid)/.022)
        p=p+up*rng.gauss(0,.0011); d=(out*(1-.75*inner)+up*(.25+.8*inner)+n*.10+V((rng.gauss(0,.12),0,rng.gauss(0,.12)))).normalized(); L=rng.uniform(.0035,.0065); s=d.cross(n).normalized(); b=len(vs)
        for j in range(4):
            x=j/3; c=p+d*L*x+n*(.0004+.0006*math.sin(x*3.14))-up*(.0010*x*x); r=.000042*(1-.8*x)
            for q in(s*r,(-s*.5+n*.87)*r,(-s*.5-n*.87)*r): vs.append(c+q); src.append((t,k))
        for j in range(3):
            for q in range(3): fs.append((b+j*3+q,b+j*3+(q+1)%3,b+(j+1)*3+(q+1)%3,b+(j+1)*3+q))
    bm=bpy.data.meshes.new(name+'_browhair'); bm.from_pydata([tuple(v) for v in vs],[],fs); bm.polygons.foreach_set('use_smooth',[True]*len(fs)); b=bpy.data.objects.new(name+'_browhair',bm); bpy.context.scene.collection.objects.link(b)
    m=bpy.data.materials.new(name+'_browhair'); m.use_nodes=True; i=m.node_tree.nodes['Principled BSDF'].inputs; i['Base Color'].default_value=(.014,.009,.007,1); i['Roughness'].default_value=.45; bm.materials.append(m)
    if me.shape_keys:
        b.shape_key_add(name='Basis'); ks=me.shape_keys.key_blocks; base=ks[0].data
        for kb in ks[1:]:
            d=[kb.data[j].co-base[j].co for j in range(len(base))]
            if max((x.length for x in d),default=0)<1e-5: continue
            nk=b.shape_key_add(name=kb.name,from_mix=False)
            for j,(t,k) in enumerate(src): nk.data[j].co=vs[j]+R@sum((d[i]*c for i,c in zip(t.vertices,k)),V())
    bpy.context.view_layer.update(); b.parent=rig; b.parent_type='BONE'; b.parent_bone='head'; bpy.context.view_layer.update(); b.matrix_world=__import__('mathutils').Matrix.Identity(4); parts['BrowHair']=b
    if 'Eyelashes' in parts: fade(parts['Eyelashes'],.8 if name=='angie' else .7)
def finish(name):
    body,rig,parts=C.build(name); bpy.context.view_layer.update()
    te=parts.get('Teeth')
    if te:                                          # keep molars from poking through the mouth corners
        for blk in ([k.data for k in te.data.shape_keys.key_blocks] if te.data.shape_keys else [te.data.vertices]):
            for v in blk: v.co.x*=.90; v.co.y+=.0015
    eyes(parts['Eyes']); ez=[(parts['Eyes'].matrix_world@v.co) for v in parts['Eyes'].data.vertices]; e=sum(ez,V())/len(ez); extra=[]
    if name=='angie':
        skin(body,.88,1.45,lip=(.36,.13,.11)); cloth(parts['c_mindfront_knitted_sweater_02'],(.40,.50,.60),val=1.9); cloth(parts['c_toigo_wool_pants'],(.16,.16,.20),val=1.5); hairmat(parts['Hair'],.5)
        extra+= [strands('angie_frizz',parts['Hair'],rig,5200,.016,9.,.000045,(.012,.008,.006),.55,lambda c,n:c.z>e.z-.01 and n.z>-.3),
                 strands('angie_babyhair',body,rig,1500,.017,5.,.00004,(.014,.009,.007),.12,lambda c,n:e.z+.052<c.z<e.z+.088 and c.y<e.y+.075 and n.y<.4,seed=5)]
    else:
        skin(body,.92,1.75,lip=(.42,.15,.16),nail=(.86,.05,.28)); cloth(parts['c_mindfront_knitted_sweater_01'],(.95,.42,.55),val=1.5); cloth(parts['c_punkduck_female_tight_jeans'],None,thread=.2); hairmat(parts['Hair'],.38,(.34,.24,.20))
        extra+= [strands('wendy_flyaway',parts['Hair'],rig,1500,.028,1.2,.00003,(.05,.026,.018),.12,lambda c,n:c.z>e.z-.05 and n.z>-.2,droop=.7)]
    browhair(name,parts,rig)
    for k in('Eyebrows','Eyelashes'):
        if k in parts:
            for m in parts[k].data.materials:
                try: G(m).set(Roughness=.6,Specular_IOR_Level=.15)
                except StopIteration: pass
    sc={'angie':1.10,'wendy':1.09}[name]; rig.scale=(sc,)*3
    rig['meshes']=','.join(o.name for o in [body]+list(parts.values())); rig['extra']=','.join(o.name for o in extra if o)
    return body,rig,parts,e*sc
def stage():
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=96; s.cycles.use_denoising=True; device.setup(s); s.cycles.denoising_prefilter='ACCURATE'; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('w'); s.world.use_nodes=True; b=s.world.node_tree.nodes['Background']; b.inputs[0].default_value=(.10,.12,.17,1); b.inputs[1].default_value=.5
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam; return s,cam
def lights(t,k=1.):
    for loc,e,sz,col in(((-.9,-1.1,.55),16*k,.55,(1,.84,.68)),((1.3,-.5,.1),4*k,.9,(.55,.70,1)),((.7,1.0,.7),16*k,.35,(1,.80,.72)),((-.8,.9,.5),7*k,.3,(.6,.75,1))):
        l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=sz; l.color=col; o=bpy.data.objects.new('l',l); bpy.context.scene.collection.objects.link(o); o.location=t+V(loc); o.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False
def shoot(s,cam,path,t,d,lens,ang,w,h,f=None,up=0.):
    a=math.radians(ang); cam.location=t+V((math.sin(a)*d,-math.cos(a)*d,up)); cam.data.lens=lens; cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler(); s.render.resolution_x=w; s.render.resolution_y=h
    if f: cam.data.dof.use_dof=True; cam.data.dof.focus_distance=d-.03; cam.data.dof.aperture_fstop=f
    s.render.filepath=os.path.abspath(path); s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=93; bpy.ops.render.render(write_still=True)
if MODE in('angie','wendy'):
    bpy.ops.wm.read_homefile(use_empty=True); body,rig,parts,e=finish(MODE); bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f'build/{MODE}.blend'),compress=True)
    s,cam=stage(); lights(e); 
    for o in [body]+list(parts.values()):
        if o.data.shape_keys:
            for k,v in {'mouthSmileLeft':.12,'mouthSmileRight':.12,'browInnerUp':.25}.items():
                if k in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[k].value=v
    shoot(s,cam,f'out/cast/{MODE}_portrait.jpg',e+V((0,0,-.03)),1.15,85,-24,900,1100,2.8)
    shoot(s,cam,f'out/cast/{MODE}_zoom.jpg',e+V((-.012,0,-.022)),.62,100,-18,1100,900,5.6)
elif MODE.startswith('model'):
    i=int(MODE[-1]); R=[dict(african=1.,asian=0.,caucasian=0.),dict(african=0.,asian=1.,caucasian=0.),dict(african=0.,asian=0.,caucasian=1.),dict(african=.45,asian=.25,caucasian=.3)][i]
    C.CAST['mag']=dict(macro=dict(gender=0.,age=.52,muscle=.5,weight=.42,proportions=.7,height=.6,cupsize=.4,firmness=.5,race=R),targets={'head/head-oval':.4,'cheek/l-cheek-bones-incr':.4,'cheek/r-cheek-bones-incr':.4},skin=['young_african_female','young_asian_female','young_caucasian_female','young_african_female'][i],hair=['elvs_braid_bun','punkduck_alpha7_long','elvs_adrienne_hair','o4saken_curly01'][i],clothes=[['toigo_fisherman_sweater','toigo_wool_pants'],['mindfront_cardigan_long_open_front','mindfront_knitted_sweater_02','toigo_wool_pants'],['mindfront_knitted_sweater_01','toigo_wool_pants'],['mindfront_knitted_sweater_02','toigo_wool_pants']][i])
    bpy.ops.wm.read_homefile(use_empty=True); body,rig,parts=C.build('mag',face=False); bpy.context.view_layer.update(); ez=[parts['Eyes'].matrix_world@v.co for v in parts['Eyes'].data.vertices]; e=sum(ez,V())/len(ez)
    skin(body,.95,[1.4,1.05,1.05,2.0][i],lip=[(.45,.05,.08),(.6,.1,.12),(.55,.12,.12),(.5,.12,.1)][i]); eyes(parts['Eyes']); s,cam=stage(); s.cycles.samples=48; s.world.node_tree.nodes['Background'].inputs[0].default_value=[(.75,.32,.10,1),(.10,.35,.40,1),(.65,.52,.42,1),(.45,.10,.25,1)][i]; s.world.node_tree.nodes['Background'].inputs[1].default_value=.8; lights(e,1.3); shoot(s,cam,f'build/plates/mag{i}.jpg',e+V((0,0,-.10)),1.35,75,[-30,15,28,-12][i],600,820)
print('CAST DONE',MODE)
