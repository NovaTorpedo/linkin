"""blender -b --python film/render.py -- SHOT START END STEP QUALITY   (frames are 1-based inside the shot)"""
import bpy, sys, os, time, traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import shots, timeline as T, kit as K
sid,a,b,step,q=sys.argv[sys.argv.index('--')+1:][:5]; a,b,step=int(a),int(b),int(step)
bpy.ops.wm.read_homefile(use_empty=True); s=bpy.context.scene; s.render.fps=T.FPS
if s.world is None: s.world=bpy.data.worlds.new('w0')
S=shots.make(sid); n=S.sh['frames']; b=min(b,n); plate=sid.startswith('p_')
r=s.render; r.engine='CYCLES'; c=s.cycles; c.device='CPU'; r.use_persistent_data=True
W,H=((540,1170) if sid=='p_feed' else (810,1755)) if plate else (1920,816)
sc,sm,th={'test':(.5,20,.08),'final':(1.,88,.022),'plate':(1.,40,.05)}[q]
r.resolution_x=int(W*sc)//2*2; r.resolution_y=int(H*sc)//2*2; c.samples=sm; c.use_adaptive_sampling=True; c.adaptive_threshold=th; c.adaptive_min_samples=12; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE'
c.max_bounces=7; c.diffuse_bounces=3; c.glossy_bounces=4; c.transmission_bounces=6; c.transparent_max_bounces=24; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4.; c.sample_clamp_direct=20.; c.blur_glossy=.6; c.use_light_tree=True
r.use_motion_blur=not plate; r.motion_blur_shutter=.5; c.motion_blur_position='CENTER'
v=s.view_settings; v.view_transform='AgX'; v.look='AgX - Medium High Contrast'; v.exposure=dict(city=.55,angie=.55,bath=.25,wendy=-.15).get(S.sh['set'],0)
# bloom, as a lens would give
s.use_nodes=True; nt=s.node_tree; nt.nodes.clear(); rl=nt.nodes.new('CompositorNodeRLayers'); gl=nt.nodes.new('CompositorNodeGlare'); co=nt.nodes.new('CompositorNodeComposite')
try:
    gl.glare_type='BLOOM'; gl.quality='HIGH'
    for k,val in(('Threshold',1.1),('Strength',.32 if S.sh['set']!='city' else .5),('Size',.55)):
        if k in gl.inputs: gl.inputs[k].default_value=val
except Exception as e: print('glare',e)
nt.links.new(rl.outputs['Image'],gl.inputs['Image']); nt.links.new(gl.outputs['Image'],co.inputs['Image'])
r.image_settings.file_format='JPEG'; r.image_settings.quality=96; out=os.path.abspath(f'out/frames/{sid}'); os.makedirs(out,exist_ok=True)
acts=[S.a] if hasattr(S,'a') else []
t0=time.time()
def pose(f):
    S.up((f-1)/T.FPS); S.cam.commit(f)
    for A in acts: A.commit(f)
    for p in S.props: K.key(p,f)
frames=list(range(a,b+1,step))
need=sorted({g for f in frames for g in(f-1,f,f+1)})
for A in acts:                                   # discover every face shape used so each gets a clean track
    for f in need: S.up((f-1)/T.FPS); A.facekeys|={k for k,v_ in A.f.items() if v_>.001}
for f in need: pose(f)
print(f'POSED {sid} {len(need)} in {time.time()-t0:.1f}s objects {len(bpy.data.objects)}',flush=True)
cut={round(x*T.FPS)+1 for x in S.cuts}
for f in frames:
    t1=time.time(); t=(f-1)/T.FPS; S.up(t); s.frame_set(f); 
    r.use_motion_blur=not plate and not any(abs(f-k)<=1 for k in cut); c.seed=f
    if S.screen:
        o,fn=S.screen; p=fn(t); nd=o.data.materials[0].node_tree; bs=nd.nodes['Principled BSDF']
        if p and os.path.exists(p):
            im=bpy.data.images.load(p,check_existing=True); nd.nodes['IMG'].image=im; bs.inputs['Emission Strength'].default_value=1.7
        else: bs.inputs['Emission Strength'].default_value=0.; (print('NO SCREEN',p) if p else None)
        if S.__dict__.get('uvf'):
            for i,uv in enumerate(S.uvf(t)): o.data.uv_layers[0].data[i].uv=uv
    r.filepath=f'{out}/{f:04d}.jpg'; bpy.ops.render.render(write_still=True); print(f'FRAME {sid} {f} {time.time()-t1:.1f}s',flush=True)
