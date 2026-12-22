import bpy, sys, os, math, traceback
sys.path.insert(0, os.path.dirname(__file__))
import characters as C
from mathutils import Vector
who = sys.argv[sys.argv.index('--')+1]; out = os.path.abspath('out/audition'); os.makedirs(out, exist_ok=True)
HAIR = {'angie':['elvs_micky_afro','afro01','elvs_braided_rows','punkduck_alpha7_curly2','o4saken_curly01','elvs_braid_bun'],
        'wendy':['o4saken_long01','long01','punkduck_alpha7_long','elvs_ashley_may_hair','elvs_adrienne_hair','elvs_hazel_hair']}[who]
WEAR = {'angie':[['elvs_hooded_sweat_jacket1','elvs_jeans_straight_leg','culturalibre_sneakers'],['mindfront_knitted_sweater_01','elvs_jeans_straight_leg','elvs_flatshoe_plain1'],['mindfront_knitted_sweater_02','toigo_wool_pants','elvs_flatshoe_plain1']],
        'wendy':[['elvs_ruffle_sleeve_peasant_blouse_1','elvs_jeans_bootcut','elvs_flatshoe_bow1'],['mindfront_knitted_sweater_02','punkduck_female_tight_jeans','elvs_flatshoe_gemmed1'],['ews_striped_shirt','elvs_jeans_bootcut','elvs_flatshoe_bow1']]}[who]
def stage():
    bpy.ops.wm.read_homefile(use_empty=True)
    s = bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=24; s.cycles.use_denoising=True; s.view_settings.view_transform='AgX'
    s.world = bpy.data.worlds.new('w'); s.world.use_nodes=True; s.world.node_tree.nodes['Background'].inputs[0].default_value=(.25,.27,.32,1); s.world.node_tree.nodes['Background'].inputs[1].default_value=.5
    for loc,e,sz,col in (((-2,-2.5,2.6),130,1.5,(1,.86,.72)),((2.5,-1.5,1.6),45,2,(.7,.8,1)),((.8,2.2,2.6),120,1,(1,.9,.95))):
        l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=sz; l.color=col; o=bpy.data.objects.new('a',l); s.collection.objects.link(o); o.location=loc
        o.rotation_euler=(Vector((0,0,1.2))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam; return s,cam
def shoot(s,cam,name,target,dist,lens,ang,w,h):
    a=math.radians(ang); cam.location=target+Vector((math.sin(a)*dist,-math.cos(a)*dist,.02)); cam.data.lens=lens
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); s.render.resolution_x=w; s.render.resolution_y=h
    s.render.filepath=f'{out}/{who}_{name}.png'; bpy.ops.render.render(write_still=True)
for i in range(6):
    try:
        s,cam=stage(); wear=WEAR[i%3]
        body,rig,parts=C.build(who,hair=HAIR[i],clothes=wear,face=(i==0))
        eye=parts['Eyes']; bpy.context.view_layer.update()
        z=sum((eye.matrix_world@v.co).z for v in eye.data.vertices)/len(eye.data.vertices); y=sum((eye.matrix_world@v.co).y for v in eye.data.vertices)/len(eye.data.vertices)
        print('BUILT',who,i,HAIR[i],wear,'eye z',round(z,3),'y',round(y,3),{k:len(o.data.vertices) for k,o in parts.items()})
        shoot(s,cam,f'h{i}_{HAIR[i]}',Vector((0,y,z-.03)),1.15,70,-22,460,560)
        if i<3: shoot(s,cam,f'w{i}_{wear[0]}',Vector((0,0,z*.52)),4.2,70,-22,380,640)
        if i==0:
            kb=body.data.shape_keys.key_blocks; print('KEYS',[k.name for k in kb])
            print('MATS',[(o.name,[m.name for m in o.data.materials]) for o in [body]+list(parts.values())])
            for n,d in {'smile':{'mouthSmileLeft':.8,'mouthSmileRight':.8,'cheekSquintLeft':.5,'cheekSquintRight':.5,'jawOpen':.15},'aa':{'viseme_aa':1},'sad':{'mouthFrownLeft':.7,'mouthFrownRight':.7,'browInnerUp':.8},'blink':{'eyeBlinkLeft':1,'eyeBlinkRight':1}}.items():
                for o in [body]+list(parts.values()):
                    if o.data.shape_keys:
                        for k in o.data.shape_keys.key_blocks[1:]: k.value=d.get(k.name,0)
                shoot(s,cam,'f_'+n,Vector((0,y,z-.04)),.8,70,-15,380,440)
    except Exception: traceback.print_exc()
