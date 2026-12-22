"""Builds the cast from MakeHuman/MPFB parts. Every character is always fully dressed."""
import bpy, sys, importlib, os, json
def mp(mod, key):
    for m in list(sys.modules):
        if m.endswith(mod): return getattr(importlib.import_module(m), key)
    raise RuntimeError('MPFB not loaded: '+mod)
DATA = os.path.expanduser('~/toolchain/mhdata')
def link_data():
    """point MPFB's user data directory at the downloaded packs"""
    ud = mp('mpfb.services.locationservice','LocationService').get_user_data()
    if os.path.islink(ud): return
    os.makedirs(os.path.dirname(ud), exist_ok=True)
    if os.path.isdir(ud):
        for f in os.listdir(DATA):
            d = os.path.join(ud,f)
            if os.path.isdir(d) and not os.path.islink(d) and not os.listdir(d): os.rmdir(d)
            if not os.path.exists(d): os.symlink(os.path.join(DATA,f), d)
    else: os.symlink(DATA, ud)
def find(name, ext='.mhclo'):
    for r,_,fs in os.walk(DATA):
        for f in fs:
            if f.lower()==(name+ext).lower(): return os.path.join(r,f)
    # folder name match
    for r,_,fs in os.walk(DATA):
        if os.path.basename(r).lower()==name.lower():
            for f in fs:
                if f.endswith(ext): return os.path.join(r,f)
    return None
CAST = {
 'angie': dict(
   macro=dict(gender=0.0, age=0.225, muscle=0.38, weight=0.93, proportions=0.45, height=0.45, cupsize=0.0, firmness=0.5,
              race=dict(african=0.85, asian=0.08, caucasian=0.07)),
   targets={'head/head-round':.45,'head/head-fat-incr':.45,'eyes/l-eye-scale-incr':.45,'eyes/r-eye-scale-incr':.45,
            'cheek/l-cheek-volume-incr':.5,'cheek/r-cheek-volume-incr':.5,'mouth/mouth-scale-horiz-decr':.1},
   skin='young_african_female', hair='elvs_micky_afro',
   clothes=['mindfront_knitted_sweater_01','elvs_jeans_straight_leg','elvs_flatshoe_plain1']),
 'wendy': dict(
   macro=dict(gender=0.0, age=0.255, muscle=0.48, weight=0.40, proportions=0.6, height=0.55, cupsize=0.0, firmness=0.5,
              race=dict(african=0.72, asian=0.1, caucasian=0.18)),
   targets={'head/head-oval':.5,'eyes/l-eye-scale-incr':.4,'eyes/r-eye-scale-incr':.4,
            'cheek/l-cheek-bones-incr':.3,'cheek/r-cheek-bones-incr':.3},
   skin='young_african_female', hair='o4saken_long01',
   clothes=['elvs_ruffle_sleeve_peasant_blouse_1','elvs_jeans_bootcut','elvs_flatshoe_bow1']),
}
def add(path, body, kind, **k):
    HS = mp('mpfb.services.humanservice','HumanService')
    return HS.add_mhclo_asset(path, body, asset_type=kind, **k)
def build(name, hair=None, clothes=None, face=True):
    HS = mp('mpfb.services.humanservice','HumanService'); TS = mp('mpfb.services.targetservice','TargetService')
    LS = mp('mpfb.services.locationservice','LocationService'); FS = mp('mpfb.services.faceservice','FaceService')
    link_data(); c = CAST[name]
    body = HS.create_human(macro_detail_dict=c['macro'], feet_on_ground=True); body.name = name
    root = LS.get_mpfb_data('targets')
    for t,w in c['targets'].items():
        p = os.path.join(root, t+'.target.gz')
        if os.path.exists(p): TS.load_target(body, p, weight=w)
        else: print('MISSING TARGET', t)
    TS.bake_targets(body)
    rig = HS.add_builtin_rig(body, 'default'); rig.name = name+'_rig'
    sk = find(c['skin'], '.mhmat'); print('SKIN', sk)
    HS.set_character_skin(sk, body, skin_type='ENHANCED_SSS')
    parts = {}
    for kind,n in (('Eyes','high-poly'),('Eyebrows','eyebrow006'),('Eyelashes','eyelashes02'),('Teeth','teeth_base'),('Tongue','tongue01')):
        p = find(n)
        if p: parts[kind] = add(p, body, kind)
        else: print('MISSING PART', n)
    worn = 0
    for n in (clothes or c['clothes']):
        p = find(n)
        if not p: print('MISSING CLOTHES', n); continue
        o = add(p, body, 'Clothes'); parts['c_'+n] = o; worn += 1
    if worn < 2 and not any('dress' in n for n in (clothes or c['clothes'])): raise RuntimeError('refusing to continue without a full outfit')
    p = find(hair or c['hair'])
    if p: parts['Hair'] = add(p, body, 'Hair')
    else: print('MISSING HAIR', hair or c['hair'])
    if face:
        FS.load_targets(body, load_microsoft_visemes=False, load_meta_visemes=True, load_arkit_faceunits=True)
        FS.interpolate_targets(body)
    s = body.modifiers.new('sub','SUBSURF'); s.levels = 0; s.render_levels = 1
    return body, rig, parts
