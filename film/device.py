"""Use the graphics card when there is one, otherwise the processor."""
import bpy, os
def setup(scene):
    c=scene.cycles; c.device='CPU'
    try: p=bpy.context.preferences.addons['cycles'].preferences
    except KeyError: print('RENDER DEVICE CPU'); return False
    for kind in(os.environ.get('RENDER_WITH') or 'OPTIX,CUDA').split(','):
        try:
            p.compute_device_type=kind; p.refresh_devices(); g=[d for d in p.devices if d.type==kind]
            if g:
                for d in p.devices: d.use=d.type==kind
                c.device='GPU'; print('RENDER DEVICE',kind,g[0].name,flush=True)
                if hasattr(c,'denoising_use_gpu'): c.denoising_use_gpu=True
                return True
        except Exception as e: print('no',kind,e)
    p.compute_device_type='NONE'; print('RENDER DEVICE CPU',flush=True); return False
