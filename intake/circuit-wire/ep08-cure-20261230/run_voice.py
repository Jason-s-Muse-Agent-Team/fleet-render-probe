#!/usr/bin/env python3
"""THE CIRCUIT WIRE ep08 cure voicing ON GITHUB (Mitchell Hashimoto seat).
VoiceForge ONLY (repo default/pipeline-core/voiceforge, Gemini 3.8 inside).
Keys from workflow secrets -> keys.env (names only logged). Fail-closed per
segment; statuses recorded, never secret values. Assembles master + 3 Shorts
(-14 LUFS, TP<=-1, 500ms silence gaps, NO SFX) + timing JSON."""
import json, pathlib, subprocess, sys
ROOT = pathlib.Path.cwd()
sys.path.insert(0, str(ROOT/'intake/circuit-wire/ep08-cure-20261230'))
import voiceforge
Q = json.loads((ROOT/'intake/circuit-wire/ep08-cure-20261230/cure-queue.json').read_text())['items']
OUT = ROOT/'ep08-voice-out'; OUT.mkdir(exist_ok=True)

def dur(p):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'format=duration','-of','csv=p=0',str(p)]).decode().strip())
def measure(p):
    r = subprocess.run(['ffmpeg','-nostdin','-i',str(p),'-af',
        'loudnorm=I=-14:TP=-1:LRA=11:print_format=json','-f','null','-'],
        capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}')+1])
    return {'lufs':float(m['input_i']),'tp':float(m['input_tp']),
            'lra':float(m['input_lra']),'duration_s':round(dur(p),3)}
def loudnorm_master(src_wav, dst_mp3):
    tmp = OUT/'_norm.wav'
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-i',str(src_wav),'-ar','48000',
        '-af','loudnorm=I=-14:TP=-1.2:LRA=11','-c:a','pcm_s16le',str(tmp)],check=True)
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-i',str(tmp),'-ar','48000',
        '-codec:a','libmp3lame','-b:a','192k',str(dst_mp3)],check=True)
    tmp.unlink(missing_ok=True)
    return measure(dst_mp3)

print('pool', json.dumps({k:voiceforge.pool_status()[k] for k in
      ('provisioned_keys','eligible_now','eligible_accounts','cooling_down','models')}))
segs, failures = [], []
for it in Q:
    f = OUT/f"{it['id']}-{it['sha256_text'][:12]}.mp3"
    try:
        out, meta = voiceforge.synth(it['text'], it['voice_id'], engine='voiceforge')
        pathlib.Path(out).replace(f)
        segs.append({**it,'file':f.name,'duration_s':round(dur(f),3),
                     'engine':meta.get('engine'),'statuses':meta.get('gemini_statuses',[])})
        print(it['id'],'OK',segs[-1]['duration_s'],meta.get('gemini_statuses'),flush=True)
    except Exception as e:
        failures.append({'id':it['id'],'error':str(e)[:300]})
        print(it['id'],'FAIL',str(e)[:200],flush=True)
result = {'voiced':len(segs),'total':len(Q),'segments':segs,'failures':failures,
          'pool_after':{k:voiceforge.pool_status()[k] for k in
          ('provisioned_keys','eligible_now','eligible_accounts','cooling_down')}}
main = [s for s in segs if s['kind'].startswith('main')]
if len(main) == 15:
    sil = OUT/'silence-500ms.mp3'
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-f','lavfi','-i',
        'anullsrc=r=48000:cl=mono','-t','0.5','-codec:a','libmp3lame',str(sil)],check=True)
    lines=[]
    for i,s in enumerate(main):
        if i: lines.append(f"file '{OUT/s['file']}'" if False else f"file '{sil}'")
        lines.append(f"file '{OUT/s['file']}'")
    lst = OUT/'concat-cure.txt'; lst.write_text('\n'.join(lines)+'\n')
    raw = OUT/'_raw.wav'
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-f','concat','-safe','0',
        '-i',str(lst),'-ar','48000','-c:a','pcm_s16le',str(raw)],check=True)
    result['master_measure'] = loudnorm_master(raw, OUT/'ep08-master-cure.mp3')
    raw.unlink(missing_ok=True)
    # timing with 0.5s gaps
    t=0.0; timing=[]
    for i,s in enumerate(main):
        if i: t+=0.5
        timing.append({'id':s['id'],'start_s':round(t,3),
                       'end_s':round(t+s['duration_s'],3),'duration_s':s['duration_s']})
        t+=s['duration_s']
    result['timing']=timing
shorts={}
for s in [x for x in segs if x['kind']=='short']:
    wav = OUT/f"_{s['id']}.wav"
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-i',str(OUT/s['file']),
        '-ar','48000','-c:a','pcm_s16le',str(wav)],check=True)
    shorts[s['id']] = loudnorm_master(wav, OUT/f"{s['id']}-cure.mp3")
    wav.unlink(missing_ok=True)
result['shorts']=shorts
(OUT/'cure-master.json').write_text(json.dumps(result,indent=1))
print('RESULT voiced',len(segs),'/',len(Q),'failures',len(failures))
print(json.dumps({'master_measure':result.get('master_measure'),'shorts':shorts},indent=1))
if len(segs) < len(Q): sys.exit(2)
