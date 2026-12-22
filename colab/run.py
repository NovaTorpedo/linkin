"""Angel's Chronicles on Google Colab.   run.py test | run.py film [standard|high]
Everything finished is kept in Google Drive, so running the same step again carries on where it stopped."""
import os,sys,subprocess as sp,time,json,hashlib,shutil,glob,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0,'film'); import timeline as T
KEEP=os.environ.get('KEEP','/content/drive/MyDrive/AngelsChronicles'); HOME=os.path.expanduser('~/toolchain'); LOG=f'{KEEP}/logs'
os.environ.setdefault('GITHUB_PATH','/dev/null'); os.environ['PATH']=f'{HOME}/blender:'+os.environ['PATH']
for d in(LOG,f'{KEEP}/build/plates','out/cast','build/plates/p_feed'): os.makedirs(d,exist_ok=True)
FAIL=[]
def say(*a): print(time.strftime('[%H:%M]'),*a,flush=True)
def sig(*fs): return hashlib.sha1(b''.join(open(f,'rb').read() for f in fs)).hexdigest()[:10]
def sh(cmd,name,show=None,env=None):
    """run a step; the whole output goes to a log in Drive, only useful lines to the screen"""
    keep=[]
    with open(f'{LOG}/{name}.txt','w') as lg:
        p=sp.Popen(cmd,shell=isinstance(cmd,str),stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors='replace',env={**os.environ,**(env or {})})
        for l in p.stdout:
            if l.startswith('Fra:'): continue
            lg.write(l); keep=(keep+[l.rstrip()])[-14:]
            if show and re.search(show,l): print('   ',l.strip(),flush=True)
        p.wait()
    if p.returncode: say('PROBLEM in',name); print('\n'.join('      '+k for k in keep),flush=True); FAIL.append(name)
    return p.returncode==0
def blender(script,args,name,show=r'RENDER DEVICE|MISSING|Error|FAIL',env=None): return sh(['blender','-b','--python-exit-code','1','--python',script,'--',*map(str,args)],name,show,env)
def stop(m): say(m); sys.exit(1)
# ------------------------------------------------------------------ setup
def setup():
    if sp.run('nvidia-smi -L',shell=True,capture_output=True).returncode: stop('No graphics card is attached. In the menu choose Runtime > Change runtime type > T4 GPU > Save, then run this again. If Google says none is free right now, try again in some hours.')
    os.makedirs('build/fonts',exist_ok=True); cs=sig('film/cast.py','film/characters.py'); K=f'{KEEP}/build/cast_{cs}'
    have=all(os.path.exists(f'{K}/{f}') for f in('angie.blend','wendy.blend'))
    if not os.path.exists(f'{HOME}/.ready'):
        say('Installing Blender and downloading the sets (about 5 to 10 minutes)')
        a=sp.Popen([sys.executable,'film/fetch.py'],stdout=open(f'{LOG}/fetch.txt','w'),stderr=sp.STDOUT)
        ok=sh('bash ci/setup.sh','setup_blender'); a.wait()
        sh('apt-get install -y -qq fonts-lato >/dev/null; curl -fsSL --retry 3 "https://github.com/google/fonts/raw/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf" -o build/fonts/Cinzel.ttf','fonts')
        if not ok: stop('Setup did not finish. Run this step again.')
        open(f'{HOME}/.ready','w').close()
    for i in range(4):
        if not os.path.exists(f'build/plates/mag{i}.jpg'): sh(f'curl -fsSL --retry 4 https://github.com/NovaTorpedo/linkin/releases/download/assets/mag{i}.jpg -o build/plates/mag{i}.jpg',f'mag{i}')
    if not have:
        say('Building Angie and Wendy (about 10 minutes, only once)')
        if not sh('bash ci/setup.sh assets','setup_characters'): stop('The character parts did not download. Run this step again.')
        os.makedirs(K,exist_ok=True)
        for w in('angie','wendy'):
            if not blender('film/cast.py',[w],f'cast_{w}') or not os.path.exists(f'build/{w}.blend'): stop(f'{w} could not be built. Please send Claude the file logs/cast_{w}.txt')
            shutil.copy(f'build/{w}.blend',K); [shutil.copy(f,KEEP) for f in glob.glob(f'out/cast/{w}_*.jpg')]
    for w in('angie','wendy'): shutil.copy(f'{K}/{w}.blend','build/')
    plates(cs)
def plates(cs):
    ps=sig('film/shots.py','film/sets.py','film/ui.py','film/rigpose.py','film/kit.py')+cs; tar=f'{KEEP}/build/screens_{ps[:10]}_{cs}.tar'
    if os.path.exists('build/plates/.ok'): return
    if os.path.exists(tar): sh(['tar','-xf',tar,'-C','build/plates'],'screens_unpack'); open('build/plates/.ok','w').close(); return
    say('Filming what appears on the phone screens (only once)'); F=os.path.abspath('out/plates'); sh([sys.executable,'film/ui.py','pages'],'pages')
    for sid,n in(('p_photo',1),('p_selfie',1),('p_feed',120)):
        if not blender('film/render.py',[sid,1,n,1,'plate'],sid,env={'FRAMES':F}): stop(f'Please send Claude the file logs/{sid}.txt')
    for f in glob.glob(f'{F}/p_feed/*.jpg'): shutil.copy(f,'build/plates/p_feed/')
    for q in('p_photo','p_selfie'): shutil.copy(f'{F}/{q}/0001.jpg',f'build/plates/{q}.jpg')
    if not sh([sys.executable,'film/ui.py','screens'],'screens'): stop('Please send Claude the file logs/screens.txt')
    sh(f'cd build/plates && tar -cf /tmp/s.tar feed *.jpg && cp /tmp/s.tar "{tar}"','screens_pack'); open('build/plates/.ok','w').close()
def sound():
    w=f"{KEEP}/build/soundtrack_{sig('film/soundtrack.py','film/timeline.py','film/script.json')}.wav"
    if not os.path.exists(w):
        say('Mixing voices, music, rain and effects'); os.makedirs('out',exist_ok=True)
        if not sh([sys.executable,'film/soundtrack.py','out/soundtrack.wav'],'soundtrack'): stop('Please send Claude the file logs/soundtrack.txt')
        shutil.copy('out/soundtrack.wav',w)
    return w
# ------------------------------------------------------------------ test
def test():
    from PIL import Image,ImageDraw,ImageFont
    F=f"{KEEP}/test_{sig(*sorted(glob.glob('film/*.py')))}"; tb=T.table()
    for i,s in enumerate(tb): say(f"Test {i+1}/{len(tb)}: {s['id']}"); blender('film/render.py',[s['id'],1,s['frames'],max(1,s['frames']//3),'test'],'test_'+s['id'],r'MISSING|Error|NO SCREEN',{'FRAMES':F})
    ft=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',22); out=[]
    for k in range(0,len(tb),6):
        im=Image.new('RGB',(4*480,6*234),(12,12,14)); d=ImageDraw.Draw(im)
        for r,s in enumerate(tb[k:k+6]):
            d.text((8,r*234+4),s['id'],font=ft,fill=(240,200,120))
            for c,f in enumerate(sorted(glob.glob(f"{F}/{s['id']}/*.jpg"))[:4]): im.paste(Image.open(f).resize((480,204)),(c*480,r*234+30))
        p=f'{KEEP}/TEST_{k//6+1}.jpg'; im.save(p,quality=90); out.append(p)
    say('Timing the finished look'); T0={}
    for st,sid in(('city','s01_aerial'),('angie','s05_silence'),('bath','s14_try'),('wendy','s12_everyone')):
        D=f'out/timing/{sid}'; shutil.rmtree(D,ignore_errors=True); blender('film/render.py',[sid,40,42,1,'standard'],'time_'+sid,'zzz',{'FRAMES':os.path.abspath('out/timing')})
        x=[float(v) for v in re.findall(r'FRAME \S+ \d+ ([\d.]+)s',open(f'{LOG}/time_{sid}.txt').read())]
        if len(x)>1: T0[st]=sum(x[1:])/len(x[1:])
    if len(T0)==4: h=sum(s['frames']*T0[s['set']] for s in tb)/3600; say(f'Seconds per frame: { {k:round(v,1) for k,v in T0.items()} }. The whole film at STANDARD needs about {h:.1f} hours of graphics card time.')
    finish(F,'ROUGH_CUT','draft'); say('Test finished. In your Google Drive folder AngelsChronicles: TEST_1 to TEST_4, the portraits, and ROUGH_CUT.mp4 (stills with the full sound).')
# ------------------------------------------------------------------ film
def count(F,s): return len(glob.glob(f"{F}/{s['id']}/[0-9]*.jpg"))
def film(q='standard'):
    F=f'{KEEP}/frames_{q}'; tb=T.table(); tot=sum(s['frames'] for s in tb)
    for i,s in enumerate(tb):
        n=count(F,s); say(f"Shot {i+1}/{len(tb)} {s['id']}: {n} of {s['frames']} frames done, film {100*sum(count(F,x) for x in tb)//tot}%")
        blender('film/render.py',[s['id'],1,s['frames'],1,q],'film_'+s['id'],r'MISSING|Error|FRAME \S+ \d*0 ',{'FRAMES':F})
    left=tot-sum(count(F,s) for s in tb)
    if left: stop(f'{left} frames are still missing. Run this step again.')
    finish(F,'ANGELS_CHRONICLES_Scene1',''); say('Finished. Your film is ANGELS_CHRONICLES_Scene1.mp4 in the Google Drive folder AngelsChronicles.')
def finish(F,name,mode):
    w=sound(); say('Putting the film together'); 
    if sh([sys.executable,'film/finish.py',F,w,f'out/{name}.mp4']+([mode] if mode else []),name,'missing'): shutil.copy(f'out/{name}.mp4',KEEP); shutil.copy(f'out/{name}.srt',KEEP)
if __name__=='__main__':
    m=sys.argv[1]; q=sys.argv[2] if len(sys.argv)>2 else 'standard'; assert m in('test','film') and q in('standard','high')
    setup(); test() if m=='test' else film(q)
    if FAIL: say('Steps with problems:',', '.join(FAIL),'- please send Claude those files from the logs folder.')
