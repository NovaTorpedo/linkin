"""Materials, prop builders and the Poly Haven (CC0) asset loader."""
import bpy, bmesh, math, os, random, json
from mathutils import Vector as V, Matrix, noise
PH=os.path.expanduser('~/toolchain/ph')
_M={}
def link(o,col=None): (col or bpy.context.scene.collection).objects.link(o); return o
def principled(name,color=(.8,.8,.8),rough=.5,metal=0,emit=None,es=1.,coat=0.,sheen=0.,trans=0.,ior=1.45,sss=0.,alpha=1.):
    if name in _M:
        try: _M[name].name; return _M[name]
        except ReferenceError: pass
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; i=b.inputs
    i['Base Color'].default_value=(*color[:3],1); i['Roughness'].default_value=rough; i['Metallic'].default_value=metal; i['Coat Weight'].default_value=coat; i['Sheen Weight'].default_value=sheen
    i['Transmission Weight'].default_value=trans; i['IOR'].default_value=ior; i['Subsurface Weight'].default_value=sss; i['Alpha'].default_value=alpha
    if emit: i['Emission Color'].default_value=(*emit[:3],1); i['Emission Strength'].default_value=es
    _M[name]=m; return m
def bumpy(m,scale=40,strength=.2,dist=.002,detail=4,rough_var=0.):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']; tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=strength; bp.inputs['Distance'].default_value=dist; nt.links.new(n.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal']); return m
def pbr(name,tex,scale=1.,tint=None,rough=None,nstr=1.,flat=False):
    """box-projected Poly Haven texture set in object space (metres)"""
    key=f'{name}'
    if key in _M:
        try: _M[key].name; return _M[key]
        except ReferenceError: pass
    m=principled(key); nt=m.node_tree; b=nt.nodes['Principled BSDF']; d=os.path.join(PH,'tex',tex)
    if not os.path.isdir(d): print('MISSING TEX',tex); b.inputs['Base Color'].default_value=(*(tint or (.6,.6,.6)),1); return m
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/scale,)*3; nt.links.new(tc.outputs['Object'],mp.inputs['Vector'])
    def img(f,nc):
        p=os.path.join(d,f+'.jpg')
        if not os.path.exists(p): return None
        n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(p,check_existing=True); n.projection='BOX'; n.projection_blend=.15; 
        if nc: n.image.colorspace_settings.name='Non-Color'
        nt.links.new(mp.outputs['Vector'],n.inputs['Vector']); return n
    c=img('diff',False); r=img('rough',True); nn=img('nor',True)
    if c:
        out=c.outputs['Color']
        if flat:                                      # keep only the weave: grey it, normalise to 1, then the tint is the true colour
            q=c.image.copy(); q.scale(24,24); px=list(q.pixels); m_=sum((.2126*(px[i]**2.2)+.7152*(px[i+1]**2.2)+.0722*(px[i+2]**2.2)) for i in range(0,len(px),4))/(len(px)/4); bpy.data.images.remove(q)
            bw=nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(out,bw.inputs[0]); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=1/max(.02,m_); nt.links.new(bw.outputs[0],mu.inputs[0]); mi=nt.nodes.new('ShaderNodeMath'); mi.operation='MINIMUM'; mi.inputs[1].default_value=1.5; nt.links.new(mu.outputs[0],mi.inputs[0]); out=mi.outputs[0]
        if tint:
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; nt.links.new(out,mx.inputs[6]); mx.inputs[7].default_value=(*tint,1); out=mx.outputs[2]
        nt.links.new(out,b.inputs['Base Color'])
    if r:
        if rough is not None:
            mr=nt.nodes.new('ShaderNodeMath'); mr.operation='MULTIPLY'; mr.inputs[1].default_value=rough; nt.links.new(r.outputs['Color'],mr.inputs[0]); nt.links.new(mr.outputs[0],b.inputs['Roughness'])
        else: nt.links.new(r.outputs['Color'],b.inputs['Roughness'])
    if nn: nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=nstr; nt.links.new(nn.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],b.inputs['Normal'])
    return m
def imgmat(name,path,emit=0.,rough=.4):
    m=principled(name,rough=rough); nt=m.node_tree; b=nt.nodes['Principled BSDF']; n=nt.nodes.new('ShaderNodeTexImage'); n.name='IMG'
    if path and os.path.exists(path): n.image=bpy.data.images.load(path,check_existing=True)
    else: print('MISSING IMG',path)
    n.extension='EXTEND'
    if emit: b.inputs['Base Color'].default_value=(0,0,0,1); nt.links.new(n.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    else: nt.links.new(n.outputs[0],b.inputs['Base Color'])
    return m
def mesh(name,verts,faces,mat=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.update(); o=link(bpy.data.objects.new(name,me))
    if mat: me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def box(name,c,s,mat=None,bev=.004,seg=2,rot=0.):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=s,verts=bm.verts); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=link(bpy.data.objects.new(name,me)); o.location=c; o.rotation_euler.z=math.radians(rot)
    if mat: me.materials.append(mat)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=min(bev,min(s)*.45); b.segments=seg; b.limit_method='ANGLE'; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); b.harden_normals=False
    return o
def cyl(name,c,r,h,mat=None,seg=40,r2=None,axis=None,bev=0.):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=h); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=link(bpy.data.objects.new(name,me)); o.location=c
    if axis: o.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth=len(p.vertices)==4
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'
    return o
def ball(name,c,r,mat=None,s=(1,1,1),seg=24):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2,radius=r); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=link(bpy.data.objects.new(name,me)); o.location=c; o.scale=s
    if mat: me.materials.append(mat)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return o
def lathe(name,prof,c,mat=None,seg=48,axis=None):
    vs=[];fs=[]
    for r,z in prof:
        for k in range(seg): a=2*math.pi*k/seg; vs.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(len(prof)-1):
        for k in range(seg): j=(k+1)%seg; fs.append((i*seg+k,i*seg+j,(i+1)*seg+j,(i+1)*seg+k))
    o=mesh(name,vs,fs,mat,True); o.location=c
    if axis: o.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
    return o
def tube(name,pts,r,mat=None,res=3):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; sp=cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u=True; sp.order_u=min(4,len(pts))
    for p,q in zip(sp.points,pts): p.co=(*q,1)
    o=link(bpy.data.objects.new(name,cu)); 
    if mat: cu.materials.append(mat)
    return o
def text(name,s,c,size,mat,rot=(90,0,0),ext=.004,bev=.001,align='CENTER',font=None):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=s; cu.size=size; cu.extrude=ext; cu.bevel_depth=bev; cu.align_x=align; cu.align_y='CENTER'
    if font and os.path.exists(font): cu.font=bpy.data.fonts.load(font,check_existing=True)
    o=link(bpy.data.objects.new(name,cu)); o.location=c; o.rotation_euler=[math.radians(a) for a in rot]; cu.materials.append(mat); return o
def cushion(name,c,s,mat,rot=(0,0,0),puff=1.,seed=0):
    n=26; vs=[];fs=[]
    for side in(1,-1):
        for i in range(n+1):
            for j in range(n+1):
                u,v=i/n*2-1,j/n*2-1; e=max(0,(1-u**4)*(1-v**4))**.5; pin=1-.07*(1-abs(u)**2)*abs(v)**8-.0; 
                vs.append((u*s[0]/2*(1-.06*(1-v*v)),v*s[1]/2*(1-.06*(1-u*u)),side*e*s[2]/2*puff*(1+.16*noise.noise(V((u*2+seed,v*2,side)))))) 
    N=(n+1)**2
    for k in(0,1):
        for i in range(n):
            for j in range(n):
                a=k*N+i*(n+1)+j; q=(a,a+n+1,a+n+2,a+1); fs.append(q if k==0 else q[::-1])
    o=mesh(name,vs,fs,mat,True); o.location=c; o.rotation_euler=[math.radians(a) for a in rot]; return o
def drape(name,x0,x1,y0,y1,z,mat,amp=.018,drop=.28,edge=(1,1,1,1),seed=1,n=110,thick=.02):
    """a blanket lying on a bed with folds and overhanging sides; edge flags: -x,+x,-y,+y"""
    vs=[];fs=[]; ex=drop
    X0=x0-(ex if edge[0] else 0); X1=x1+(ex if edge[1] else 0); Y0=y0-(ex if edge[2] else 0); Y1=y1+(ex if edge[3] else 0)
    for i in range(n+1):
        for j in range(n+1):
            u=X0+(X1-X0)*i/n; v=Y0+(Y1-Y0)*j/n; ox=max(0,x0-u,u-x1); oy=max(0,y0-v,v-y1); o=max(ox,oy); R=.035
            p=V((u*2.1+seed,v*2.1,seed)); h=amp*(noise.noise(p)+.55*noise.noise(p*2.3)+.35*abs(noise.noise(p*1.4+V((9,3,1)))))
            px,py=min(max(u,x0),x1),min(max(v,y0),y1); fold=.018*math.sin((u if oy>ox else v)*26+3*noise.noise(p))*min(1,o/.1)
            k=min(1,o/R); out=R*math.sin(k*math.pi/2)+fold; dz=R*(1-math.cos(k*math.pi/2))+max(0,o-R)
            if ox>=oy and ox>0: px+=out*(1 if u>x1 else -1)
            elif oy>0: py+=out*(1 if v>y1 else -1)
            vs.append((px,py,z+h*(1-min(1,o/.12))+thick-dz))
    for i in range(n):
        for j in range(n): a=i*(n+1)+j; fs.append((a,a+n+1,a+n+2,a+1))
    o=mesh(name,vs,fs,mat,True); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=thick; s.offset=-1; return o
def curtain(name,x0,x1,z0,z1,y,mat,folds=9,depth=.045,seed=0):
    nx,nz=folds*14,24; vs=[];fs=[]
    for i in range(nx+1):
        for k in range(nz+1):
            u=i/nx; w=k/nz; a=2*math.pi*folds*u+1.2*noise.noise(V((u*3,w*.8,seed))); d=depth*(.55+.45*(1-w)); vs.append((x0+(x1-x0)*u+.25*d*math.sin(2*a),y+d*math.sin(a),z0+(z1-z0)*w))
    for i in range(nx):
        for k in range(nz): a=i*(nz+1)+k; fs.append((a,a+nz+1,a+nz+2,a+1))
    return mesh(name,vs,fs,mat,True)
def ph(name,c,rot=0.,scale=1.,h=None):
    """place a Poly Haven model with its base at c; returns root empty"""
    p=os.path.join(PH,'model',name,name+'.gltf')
    if not os.path.exists(p): print('MISSING MODEL',name); return None
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); new=[o for o in bpy.data.objects if o not in before]
    root=link(bpy.data.objects.new('ph_'+name,None)); bpy.context.view_layer.update()
    pts=[o.matrix_world@V(b) for o in new if o.type=='MESH' for b in o.bound_box]; mn=V([min(p[i] for p in pts) for i in range(3)]); mx=V([max(p[i] for p in pts) for i in range(3)])
    if h: scale=h/(mx.z-mn.z)
    for o in new:
        if o.parent is None: o.parent=root; o.matrix_parent_inverse=Matrix.Translation((-(mn.x+mx.x)/2,-(mn.y+mx.y)/2,-mn.z))
    root.location=c; root.rotation_euler.z=math.radians(rot); root.scale=(scale,)*3; return root
def area(name,loc,target,e,size,col=(1,1,1),sy=None,spread=None,cam=False,glossy=True):
    l=bpy.data.lights.new(name,'AREA'); l.energy=e; l.size=size; l.color=col
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    if spread: l.spread=math.radians(spread)
    o=link(bpy.data.objects.new(name,l)); o.location=loc; o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; o.visible_glossy=glossy; o.visible_transmission=False; return o
def point(name,loc,e,r=.03,col=(1,.8,.6)): l=bpy.data.lights.new(name,'POINT'); l.energy=e; l.shadow_soft_size=r; l.color=col; o=link(bpy.data.objects.new(name,l)); o.location=loc; o.visible_camera=False; return o
def phone(name,screen=None,emit=2.2,case=(.02,.02,.025)):
    root=link(bpy.data.objects.new(name,None)); b=box(name+'_b',(0,0,0),(.0745,.156,.0085),principled(name+'_case',case,.35,coat=.5),bev=.0040,seg=4); b.parent=root
    # rounded corners
    bm=bmesh.new(); bm.from_mesh(b.data); es=[e for e in bm.edges if abs((e.verts[0].co-e.verts[1].co).z)>.005]; bmesh.ops.bevel(bm,geom=es,offset=.010,segments=6,affect='EDGES',profile=.5); bm.to_mesh(b.data); bm.free(); b.modifiers[0].width=.0016
    s=mesh(name+'_s',[(-.0345,-.0745,.0046),(.0345,-.0745,.0046),(.0345,.0745,.0046),(-.0345,.0745,.0046)],[(0,1,2,3)]); uv=s.data.uv_layers.new(); 
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
    m=imgmat(name+'_scr',screen,emit,.12); s.data.materials.append(m); s.parent=root
    for i in range(2): l=lathe(name+f'_l{i}',[(0,0),(.0052,0),(.0058,-.0004),(.0058,-.0015)],(-.022,.060-.017*i,-.0043),principled('lens',(.01,.01,.015),.05,coat=1)); l.scale.z=-1; l.rotation_euler.x=math.pi; l.parent=root
    root['screen']=s.name; return root
def pose_phone(ph,c,normal,up=(0,0,1)):
    n=V(normal).normalized(); u=V(up); u=(u-n*u.dot(n)).normalized(); r=u.cross(n); m=Matrix((r,u,n)).transposed().to_4x4(); m.translation=V(c); ph.matrix_world=m; ph.rotation_mode='QUATERNION'; ph.location=V(c); ph.rotation_quaternion=m.to_quaternion(); ph.scale=(1,1,1)
def key(o,fr,*paths):
    for p in paths or('location','rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler'): o.keyframe_insert(p,frame=fr)
def heel(name,mat,mat2):
    """a pink stiletto pump, toe towards -Y, 24 cm long"""
    root=link(bpy.data.objects.new(name,None)); n=48; m=22; H=.085; vs=[];fs=[]
    ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(max(0,min(1,(x-a)/(b-a))))
    def sect(s):
        """one slice: along, sole height, half width, upper height, how far the upper closes over the foot"""
        y=.115-.235*s; z=H*(1/(1+math.exp((s-.42)*11))-.012); w=.026+.013*math.exp(-((s-.70)/.19)**2)-.004*math.exp(-((s-.35)/.15)**2); h=.056*math.exp(-(s/.27)**2)+.017+.015*math.exp(-((s-.76)/.13)**2)
        if s>.74: k=(s-.74)/.26; w*=math.sqrt(max(0,1-k**2.2))*.97+.03; h*=1-.72*k**1.7
        if s<.10: w*=math.sqrt(max(0,1-((.10-s)/.10)**2*.985))
        return y,z,w,h,math.radians(96+88*ss(.58,.78,s))
    for i in range(n+1):
        y,z,w,h,am=sect(i/n)
        for j in range(m+1): a=(j/m*2-1)*am; vs.append((w*math.sin(a),y,z+h*(1-math.cos(a))/(1-math.cos(am))))
    for i in range(n):
        for j in range(m): a=i*(m+1)+j; fs.append((a,a+m+1,a+m+2,a+1))
    o=mesh(name+'_u',vs,fs,mat,True); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.0022; so.offset=0; su=o.modifiers.new('u','SUBSURF'); su.levels=0; su.render_levels=1; o.parent=root
    sv=[];sf=[]
    for i in range(n+1):
        y,z,w,_,_a=sect(i/n)
        for q in(-1,-.5,0,.5,1): sv.append((w*.93*q,y,z-.0015-.002*(1-q*q)))
    for i in range(n):
        for j in range(4): a=i*5+j; sf.append((a,a+1,a+6,a+5))
    so=mesh(name+'_s',sv,sf,mat2,True); so.modifiers.new('s','SOLIDIFY').thickness=.003; so.parent=root
    h=lathe(name+'_h',[(.0,-.0),(.0045,0),(.0048,.012),(.0055,.035),(.010,.062),(.019,.086)],(0,.098,0),mat); h.parent=root; return root
