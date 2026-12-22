"""Plays shots without rendering: finds crashes, blocked cameras and hands that miss their props. dryrun.py SHOT...  Stops itself if the PC runs low on memory."""
import bpy,sys,os,traceback,threading,time,ctypes,math
sys.path.insert(0,'film'); from mathutils import Vector as V
class MS(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in('tp','ap','tf','af','tv','av','x')]
def free(): m=MS(); m.l=ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap/1e6,m.af/1e6
def guard():
    while True:
        p,f=free()
        if p<250 or f<900: print(f'STOPPED: low memory {p:.0f}/{f:.0f} MB',flush=True); os._exit(3)
        time.sleep(.3)
threading.Thread(target=guard,daemon=True).start(); ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
import shots,timeline as T,kit as K
from bpy_extras.object_utils import world_to_camera_view as w2c
for sid in sys.argv[1:]:
    t0=time.time()
    try:
        bpy.ops.wm.read_homefile(use_empty=True); s=bpy.context.scene; s.render.fps=24
        if s.world is None: s.world=bpy.data.worlds.new('w0')
        S=shots.make(sid); n=S.sh['frames']; pl=sid.startswith('p_'); s.render.resolution_x,s.render.resolution_y=(720,1560) if pl else (1920,816); A=getattr(S,'a',None)
        for q in(1,n//4,n//2,3*n//4,n):
            f=max(1,q); t=(f-1)/24; S.up(t); S.cam.commit(f); 
            if A: A.commit(f)
            for p in S.props: K.key(p,f)
            s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); c=S.cam.o; cp=c.matrix_world.translation; r=[]
            if A:
                e=shots.eye(A); pe=A.rig.evaluated_get(dg).pose.bones['head'].head; d=((A.rig.matrix_world@pe)-A.w(A.head('head'))).length; v=w2c(s,c,e); r.append(f'eye=({v.x:.2f},{v.y:.2f},{v.z:.2f}m)'); r.append(f'solve_err={d*1000:.1f}mm')
            fd=c.data.dof.focus_distance; fw=c.matrix_world.to_quaternion()@V((0,0,-1)); o=cp.copy(); left=60.; hits=[]
            for _ in range(6):
                h,l,_n,_i,ob,_m=s.ray_cast(dg,o,fw,distance=left)
                if not h: break
                hits.append(f"{ob.name}@{(l-cp).length:.2f}{'' if ob.visible_camera and not ob.hide_render else '(unseen)'}"); 
                if ob.visible_camera and not ob.hide_render: break
                o=l+fw*.002
            def see(p,own=()):                           # first thing really standing between the lens and a point
                o=cp.copy()
                for _ in range(9):
                    v=p-o; h,l,_n,_i,ob,_m=s.ray_cast(dg,o,v.normalized(),distance=max(0,v.length-.012))
                    if not h: return 'clear'
                    if ob.visible_camera and not ob.hide_render and not any(k in ob.name for k in('glass','wg','ag','_drops','rain','wr','rail_g')): return f'{ob.name}@{(l-cp).length:.2f}'
                    o=l+v.normalized()*.002
                return '?'
            def spot(nm,p): v=w2c(s,c,p); r.append(f'{nm}({v.x:.2f},{v.y:.2f}) {see(p)}' if v.z>0 and 0<v.x<1 and 0<v.y<1 else f'{nm} out')
            if A:
                M=A.W.to_3x3(); fw_=(A.W.to_quaternion()@A.M('head').to_quaternion()@A.rest['head'].to_quaternion().inverted())@V((0,-1,0)); spot('eyeL',A.w(A.head('eye.L'))+fw_*.022); spot('eyeR',A.w(A.head('eye.R'))+fw_*.022)
            for nm in('hero','ph','wph','mag','bottle'):
                ob=bpy.data.objects.get(nm)
                if ob and not ob.hide_render: spot(nm,ob.matrix_world@V((0,0,.012 if nm!='hero' else .10)))
            for nm,sd in(('gripR','R'),('gripL','L')):
                ph_=bpy.data.objects.get('ph') or bpy.data.objects.get('wph')
                if A and ph_: r.append(f"{nm}={(A.w(A.head('finger2-2.'+sd))-ph_.matrix_world.translation).length*100:.0f}cm")
            for sd in('R','L'):
                ph_=bpy.data.objects.get('ph') or bpy.data.objects.get('wph')
                if A and ph_ and not ph_.hide_render and (A.w(A.head('finger2-2.'+sd))-ph_.matrix_world.translation).length<.09:
                    bad=[]
                    for i in range(1,6):
                        for j in(1,2,3):
                            nm=f'finger{i}-{j}.{sd}'; m=A.M(nm)
                            for q_ in(0,.5,1): 
                                w=ph_.matrix_world.inverted()@A.w(m@V((0,A.B[nm].length*q_,0))); 
                                if abs(w.x)<.043 and abs(w.y)<.084 and -.011<w.z<.012: bad.append(f'{nm}@{w.x*100:.1f},{w.y*100:.1f},{w.z*100:.1f}')
                    r.append(f'FINGERS{sd} '+(' '.join(bad) or 'clean'))
            print(f'  {sid} f{f} cam=({cp.x:.2f},{cp.y:.2f},{cp.z:.2f}) focus={fd:.2f} centre:',' > '.join(hits),*r,flush=True)
            if S.screen:
                p=S.screen[1](t)
        print(f'OK {sid} {time.time()-t0:.0f}s objs={len(bpy.data.objects)} free={free()[0]:.0f}MB',flush=True)
    except Exception: print('FAILED',sid); traceback.print_exc()
sys.stdout.flush(); os._exit(0)
