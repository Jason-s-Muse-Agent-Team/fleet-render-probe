#!/usr/bin/env python3
"""Real render (not probe). VoiceForge ONLY: pool_status least-used $0,
rotate inside synth on 429/403/402, fail-closed, meta generic_voice
must be False. FIT pieces trimmed exact start/stop, inserted in cue
order at exact 3840x2160. Captions generated word-for-word from script,
1 line bottom FontSize=60. Audio narration only (no SFX track at all),
two-pass loudnorm measured -14 LUFS +-0.5 and TP<=-1 or SEND_BACK.
3 Shorts standalone: own VoiceForge TTS + own pieces, 1080x1920.
Writes manifest.json with final sha256 for fresh 3-judge binding."""
import hashlib,json,os,re,subprocess,sys,urllib.request
from pathlib import Path
def run(c): subprocess.run(c,check=True)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def probe(p):
 o=subprocess.check_output(["ffprobe","-v","quiet","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0",str(p)],text=True).strip()
 w,h=o.split(","); return int(w),int(h)
def duration(p):
 return float(subprocess.check_output(["ffprobe","-v","quiet","-show_entries","format=duration","-of","csv=p=0",str(p)],text=True))
def measure_full(p):
 r=subprocess.run(["ffmpeg","-i",str(p),"-af","loudnorm=print_format=json","-f","null","-"],capture_output=True,text=True)
 m=re.findall(r"\{[^{}]*\"input_i\"[^}]*\}",r.stderr,re.S); return json.loads(m[-1])
def measure(p):
 d=measure_full(p); return float(d["input_i"]),float(d["input_tp"])
def loudnorm_af(narr):
 d=measure_full(narr)
 return (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}"
         f":measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
def tts(text,voice,out):
 vf=os.environ.get("VOICEFORGE_DIR","")
 if not vf or not (Path(vf)/"voiceforge.py").exists():
  sys.exit("SEND_BACK voiceforge_missing: checkout org voiceforge, VOICEFORGE_DIR unset")
 sys.path.insert(0,vf); import voiceforge
 st=voiceforge.pool_status()
 print(json.dumps({"voiceforge_pool":{"eligible_now":st["eligible_now"],"provisioned":st["provisioned_keys"],"policy":st["policy"],"cost_usd":0}}))
 if st["eligible_now"]<1: sys.exit(f"SEND_BACK voiceforge_pool_empty eligible=0 next_reset_ts={st['next_reset_ts']} no generic fallback")
 res=voiceforge.synth(text,voice,engine="voiceforge")
 path,meta=res if isinstance(res,tuple) else (res,{})
 if meta.get("generic_voice") or meta.get("edge_tts_used") or meta.get("flite_used"):
  sys.exit(f"SEND_BACK generic_voice_meta {meta}")
 if not str(meta.get("engine","")).startswith("voiceforge"):
  sys.exit(f"SEND_BACK non_voiceforge_engine {meta.get('engine')}")
 run(["ffmpeg","-nostats","-loglevel","error","-y","-i",str(path),"-ar","48000","-ac","2",str(out)])
 return meta
def fetch(piece,work):
 src=piece["source"]; dst=work/(piece["sha256"][:16]+Path(src.split("?")[0]).suffix or ".mp4")
 if src.startswith(("http://","https://")):
  if not dst.exists(): urllib.request.urlretrieve(src,dst)
 else:
  dst=Path(src)
  if not dst.exists(): sys.exit(f"SEND_BACK fit_source_missing {src}")
 if sha(dst)!=piece["sha256"]: sys.exit(f"SEND_BACK fit_hash_mismatch cue={piece['cue']}")
 return dst
def piece_clip(piece,work,w,h,label):
 src=fetch(piece,work); out=work/f"piece-{label}.mp4"
 run(["ffmpeg","-nostats","-loglevel","error","-y","-ss",str(piece["start_s"]),"-to",str(piece["end_s"]),"-i",str(src),
  "-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,format=yuv420p",
  "-an","-c:v","libx264","-preset","veryfast",str(out)])
 return out
def concat(clips,work,name):
 lst=work/(name+".txt"); lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
 out=work/(name+".mp4")
 run(["ffmpeg","-nostats","-loglevel","error","-y","-f","concat","-safe","0","-i",str(lst),"-c","copy",str(out)])
 return out
def captions_srt(script,dur,path):
 toks=script.split(); chunks=[]; cur=""
 for t in toks:
  if len(cur)+1+len(t)>42 and cur: chunks.append(cur); cur=t
  else: cur=(cur+" "+t).strip()
 if cur: chunks.append(cur)
 total=sum(len(c.split()) for c in chunks); t0=0.0; lines=[]
 def ts(x): return f"{int(x//3600):02d}:{int(x%3600//60):02d}:{x%60:06.3f}".replace(".",",")
 for i,c in enumerate(chunks,1):
  d=dur*len(c.split())/total; lines.append(f"{i}\n{ts(t0)} --> {ts(min(dur,t0+d))}\n{c}\n"); t0+=d
 path.write_text("\n".join(lines)); return len(chunks)
def assemble(video,narr,srt,final,w,h):
 # pass1 measure narration, pass2 linear loudnorm to -14 / TP-1.5 target
 af=loudnorm_af(narr)
 vf=f"subtitles={srt}:force_style='FontSize=60,Alignment=2,MarginV=40,BorderStyle=1,Outline=2'" if srt else "null"
 run(["ffmpeg","-nostats","-loglevel","error","-y","-i",str(video),"-i",str(narr),
  "-vf",vf,"-af",af,"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",
  "-c:a","aac","-b:a","192k","-shortest",str(final)])
 lufs,ftp=measure(final)
 if abs(lufs+14)>0.5 or ftp>-1.0:
  sys.exit(f"SEND_BACK loudness lufs={lufs} tp={ftp} need -14+-0.5 TP<=-1")
 return lufs,ftp
def render(packet_path,outdir):
 p=json.loads(Path(packet_path).read_text()); out=Path(outdir); work=out/"work"
 work.mkdir(parents=True,exist_ok=True)
 narr=work/"narration.wav"; meta=tts(p["script"],p["voice_id"],narr); dur=duration(narr)
 clips=[piece_clip(x,work,3840,2160,f"main{i}") for i,x in enumerate(p["fit_pieces"])]
 vid=concat(clips,work,"fit-main")
 if duration(vid)+0.05<dur:
  sys.exit(f"SEND_BACK fit_coverage pieces={duration(vid):.1f}s narration={dur:.1f}s no loop/reuse")
 srt=out/"captions.srt"; ncap=captions_srt(p["script"],dur,srt)
 final=out/f"{p['episode_id']}-4k.mp4"; lufs,tp=assemble(vid,narr,srt,final,3840,2160)
 w,h=probe(final)
 if (w,h)!=(3840,2160): sys.exit(f"SEND_BACK not_exact_4k {w}x{h}")
 shorts=[]
 for i,s in enumerate(p["shorts"],1):
  sn=work/f"short{i}.wav"; tts(s["script"],p["voice_id"],sn); sd=duration(sn)
  sclips=[piece_clip(x,work,1080,1920,f"s{i}-{j}") for j,x in enumerate(s["pieces"])]
  sv=concat(sclips,work,f"fit-short{i}")
  if duration(sv)+0.05<sd: sys.exit(f"SEND_BACK short{i}_fit_coverage")
  ssrt=work/f"short{i}.srt"; captions_srt(s["script"],sd,ssrt)
  sf=out/f"{p['episode_id']}-short{i}.mp4"
  # Shorts captions middle-top 110 inside safe margins
  run(["ffmpeg","-nostats","-loglevel","error","-y","-i",str(sv),"-i",str(sn),
   "-vf",f"subtitles={ssrt}:force_style='FontSize=110,Alignment=8,MarginV=220,BorderStyle=1,Outline=2'",
   "-af",loudnorm_af(sn),"-c:v","libx264","-preset","veryfast",
   "-pix_fmt","yuv420p","-c:a","aac","-shortest",str(sf)])
  sl,stp=measure(sf)
  if abs(sl+14)>0.5 or stp>-1.0: sys.exit(f"SEND_BACK short{i}_loudness {sl} {stp}")
  shorts.append({"file":sf.name,"sha256":sha(sf),"lufs":sl,"tp":stp,"duration_s":round(sd,2)})
 manifest={"episode_id":p["episode_id"],"final":final.name,"final_sha256":sha(final),
  "width":w,"height":h,"lufs":lufs,"tp":tp,"duration_s":round(dur,2),
  "captions":{"file":"captions.srt","cues":ncap,"font_size":60,"alignment":"bottom","lines":1,"word_for_word":True},
  "voiceforge":{"engine":meta.get("engine"),"voice_id":p["voice_id"],"generic_voice":False,"cost_usd":0,"pool":"least-used"},
  "fit_pieces":[{"cue":x["cue"],"sha256":x["sha256"],"start_s":x["start_s"],"end_s":x["end_s"],"credit":x["credit"]} for x in p["fit_pieces"]],
  "sfx_between_words":[],"shorts":shorts}
 (out/"manifest.json").write_text(json.dumps(manifest,indent=1))
 print(json.dumps(manifest)); return final
if __name__=="__main__":
 render(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else "out")
