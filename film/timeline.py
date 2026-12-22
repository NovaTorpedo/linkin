"""Single source of truth for the edit: shot order, length, and where each line lands."""
import json, os
FPS = 24
HERE = os.path.dirname(os.path.abspath(__file__))
# id, seconds, set, [(line id, offset)]
SHOTS = [
 ('s01_aerial',   10.0,'city', []),
 ('s02_phone',     5.0,'angie',[('w01',1.7)]),
 ('s03_vanity',    7.4,'wendy',[('w02',0.2),('w03',5.0)]),
 ('s04_weight',    4.0,'wendy',[('w04',0.2)]),
 ('s05_silence',   6.6,'angie',[('a01',3.7)]),
 ('s06_sweater',   3.8,'angie',[]),
 ('s07a_magazine', 2.6,'wendy',[]),
 ('s07b_honest',   3.2,'wendy',[('w05',0.3)]),
 ('s08a_heel',     2.4,'wendy',[]),
 ('s08b_slay',     3.0,'wendy',[('w06',0.3)]),
 ('s09_doorway',   6.0,'bath', [('a02',1.5)]),
 ('s10_nails',     6.0,'wendy',[('w07',0.6)]),
 ('s11_tap',       4.0,'bath', [('a03',1.2)]),
 ('s12_everyone',  4.6,'wendy',[('w08',0.2)]),
 ('s13_curtains',  5.6,'wendy',[('w09',0.5)]),
 ('s14_try',       4.0,'bath', [('a04',0.7)]),
 ('s15_hair',      5.4,'wendy',[('w10',0.2)]),
 ('s16_forced',    3.6,'bath', [('a05',0.6)]),
 ('s17_phonepov',  5.2,'bath', [('w11',0.2),('a06',2.7)]),
 ('s18_pill',      5.0,'bath', []),
 ('s19_compare',   6.0,'angie',[]),
 ('s20_selfie',    4.0,'angie',[]),
 ('s21_disgusting',6.5,'angie',[('a07',2.7)]),
 ('s22_dark',      3.6,'angie',[]),
]
BLACK, CARD = 1.4, 7.0
def table():
    t, out = 0.0, []
    for sid,d,st,ls in SHOTS:
        n = round(d*FPS); out.append(dict(id=sid,start=t,frames=n,dur=n/FPS,set=st,lines=ls)); t += n/FPS
    return out
def total(): return sum(s['frames'] for s in table())/FPS + BLACK + CARD
def shot(sid): return next(s for s in table() if s['id'].startswith(sid))
def words(line):
    return json.load(open(os.path.join(HERE,'..','audio','voice',line+'.json')))
SCRIPT = {l['id']:l for l in json.load(open(os.path.join(HERE,'script.json'),encoding='utf8'))['lines']}
if __name__=='__main__':
    for s in table(): print(f"{s['start']:7.2f} {s['frames']:4d} {s['id']}")
    print('total',total(),'s', sum(s['frames'] for s in table()),'frames')
