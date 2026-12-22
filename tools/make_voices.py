"""Generate dialogue with AssemblyAI. Reads the key from .env; never prints it.
usage: make_voices.py [outdir] [who=voice ...] [only=id,id]"""
import base64, json, pathlib, sys, wave, re
from concurrent.futures import ThreadPoolExecutor
import truststore; truststore.inject_into_ssl()  # honour the OS certificate store (Avast web shield)
import requests
ROOT = pathlib.Path(__file__).resolve().parent.parent
def key():
    for l in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in l and 'assembly' in l.split('=',1)[0].lower():
            return l.split('=',1)[1].strip().strip('"\'')
    sys.exit('no AssemblyAI key in .env')
def speak(text, voice, k):
    r = requests.post('https://tts.us.assemblyai.com/v1/speech/events', timeout=50,
        headers={'Authorization': k}, json={'text': text, 'voice_id': voice, 'sample_rate': 48000})
    r.encoding = 'utf-8'
    if r.status_code != 200: raise RuntimeError(f'{r.status_code} {r.text[:300]}')
    pcm, words = b'', []
    for l in r.text.splitlines():
        if not l.startswith('data:'): continue
        d = json.loads(l[5:])
        if d['type'] == 'Audio': pcm += base64.b64decode(d['audio'])
        elif d['type'] == 'WordBoundaries':
            o = d.get('audio_start_ms', 0)
            words += [{'w': w['word'], 's': (w['start']+o)/1000, 'e': (w['end']+o)/1000} for w in d['words']]
        elif d['type'] == 'Error': raise RuntimeError(d)
    return pcm, words
def main():
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'audio/voice'
    opt = dict(a.split('=',1) for a in sys.argv[2:])
    S = json.loads((ROOT/'film/script.json').read_text(encoding='utf8'))
    out.mkdir(parents=True, exist_ok=True); k = key()
    L = [l for l in S['lines'] if 'only' not in opt or l['id'] in opt['only'].split(',')]
    def one(l):
        pcm, words = speak(l['say'], opt.get(l['who'], S['voices'][l['who']]['id']), k)
        with wave.open(str(out/f"{l['id']}.wav"), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(pcm)
        (out/f"{l['id']}.json").write_text(json.dumps(words))
        return f"{l['id']} {len(pcm)/96000:.2f}s {len(words)} words"
    with ThreadPoolExecutor(4) as ex:
        for x in ex.map(one, L): print(x)
main()
