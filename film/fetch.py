"""Downloads the CC0 Poly Haven models, textures and skies used by the sets (runs on Colab)."""
import json,os,urllib.request,concurrent.futures as F,hashlib
PH=os.path.expanduser('~/toolchain/ph'); UA={'User-Agent':'blender-render-script/1.0'}
MODELS='painted_wooden_nightstand desk_lamp_arm_01 potted_plant_02 potted_plant_04 book_encyclopedia_set_01 alarm_clock_01 SchoolDesk_01 SchoolChair_01 wicker_basket_01 standing_picture_frame_01 standing_picture_frame_02 hanging_picture_frame_01 fancy_picture_frame_01 ornate_mirror_01 Chandelier_03 modern_arm_chair_01 Ottoman_01 ceramic_vase_01 brass_vase_01 potted_plant_01 GothicCommode_01 ClassicNightstand_01 painted_wooden_stool chinese_stool exterior_aircon_unit street_lamp_01 covered_car painted_wooden_shelves stationery_supplies multi_cleaner_bottle rubber_duck_toy throw_pillows_01 ceiling_fan wall_clock'.split()
TEX='wooden_floor_02 herringbone_parquet beige_wall_001 painted_concrete worn_plaster_wall long_white_tiles blue_floor_tiles_01 cotton_jersey velour_velvet rough_linen curly_teddy_natural crepe_satin wool_boucle asphalt_02 concrete_wall_001 concrete_wall_007 white_plaster_02 grey_tiles terry_cloth polar_fleece knitted_fleece concrete_floor_02'.split()
HDR=['qwantani_dusk_2_puresky','modern_buildings_night']
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
def save(u,p,md5=None):
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p),exist_ok=True); 
    for k in range(4):
        try: d=get(u); break
        except Exception as e: err=e
    else: print('FAIL',u,err); return
    if md5 and hashlib.md5(d).hexdigest()!=md5: print('BAD MD5',u); return
    open(p,'wb').write(d)
def files(n): return json.loads(get('https://api.polyhaven.com/files/'+n))
def model(n):
    try:
        g=files(n)['gltf']; g=(g.get('1k') or next(iter(g.values())))['gltf']; b=f'{PH}/model/{n}'; save(g['url'],f'{b}/{n}.gltf',g['md5'])
        for r,i in g['include'].items(): save(i['url'],f'{b}/{r}',i['md5'])
    except Exception as e: print('MODEL FAIL',n,e)
def tex(n):
    try:
        d=files(n)
        for k,o in(('Diffuse','diff'),('Rough','rough'),('nor_gl','nor')):
            if k in d: f=(d[k].get('2k') or d[k]['1k'])['jpg']; save(f['url'],f'{PH}/tex/{n}/{o}.jpg',f['md5'])
    except Exception as e: print('TEX FAIL',n,e)
def hdr(n):
    try: f=files(n)['hdri']['2k']['hdr']; save(f['url'],f'{PH}/hdr/{n}.hdr',f['md5'])
    except Exception as e: print('HDR FAIL',n,e)
with F.ThreadPoolExecutor(8) as ex: list(ex.map(lambda a:a[0](a[1]),[(model,m) for m in MODELS]+([] if os.environ.get('ONLY')=='models' else [(tex,t) for t in TEX]+[(hdr,h) for h in HDR])))
print('fetched',sum(len(f) for _,_,f in os.walk(PH)),'files')
