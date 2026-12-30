#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out seg capseg
python3 - <<'PY'
import re
def parse(t):
    h,m,s=t.split(":"); return int(h)*3600+int(m)*60+float(s)
def fmt(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
lines=open("captions/main.ass").read().splitlines()
header=[l for l in lines if not l.startswith("Dialogue:")]
events=[]
for l in lines:
    if l.startswith("Dialogue:"):
        parts=l.split(",",9); events.append((parse(parts[1]),parse(parts[2]),parts))
for row in open("plan.tsv"):
    idx,vis,start,dur,motion=row.rstrip("\n").split("\t"); start=float(start); dur=float(dur); end=start+dur
    out=[]
    for a,b,parts in events:
        if b>start and a<end:
            p=list(parts); p[1]=fmt(max(a,start)-start); p[2]=fmt(min(b,end)-start); out.append(",".join(p))
    open(f"capseg/{idx}.ass","w").write("\n".join(header+out)+"\n")
    print(idx,len(out))
PY
render_seg() {
  IFS=$'\t' read -r idx vis start dur motion <<< "$1"
  case "$motion" in
    panright) CROP="crop=w=3623:h=2038:x='217*min(t/${dur},1)':y=61";;
    panleft)  CROP="crop=w=3623:h=2038:x='217*(1-min(t/${dur},1))':y=61";;
    pandown)  CROP="crop=w=3623:h=2038:x=108:y='122*min(t/${dur},1)'";;
    *)        CROP="crop=w='3840-217*min(t/${dur},1)':h='2160-122*min(t/${dur},1)':x='108.5*min(t/${dur},1)':y='61*min(t/${dur},1)'";;
  esac
  ffmpeg -v error -y -loop 1 -framerate 24 -t "$dur" -i "visuals/$vis" \
    -vf "${CROP},scale=3840:2160:flags=lanczos,fps=24,ass=capseg/${idx}.ass,format=yuv420p" \
    -c:v libx264 -preset veryfast -crf 19 -r 24 -an "seg/${idx}.mp4"
  echo "seg $idx done"
}
export -f render_seg
cat plan.tsv | xargs -P 4 -I{} bash -c 'render_seg "$@"' _ {}
for f in seg/*.mp4; do echo "file '$PWD/$f'"; done > concat.txt
ffmpeg -v error -y -f concat -safe 0 -i concat.txt -i audio/main.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest \
  -movflags +faststart out/ep08-circuit-wire-cure3-4k.mp4
render_short() {
  n=$1; img=$2; dur=$3
  ffmpeg -v error -y -loop 1 -framerate 30 -t "$dur" -i "visuals/$img" -i "audio/short${n}.mp3" \
    -vf "crop=w='1080-51*min(t/${dur},1)':h='1920-91*min(t/${dur},1)':x='25.5*min(t/${dur},1)':y='45.5*min(t/${dur},1)',scale=1080:1920:flags=lanczos,fps=30,ass=captions/short${n}.ass,ass=captions/short${n}-endcta.ass,format=yuv420p" \
    -map 0:v -map 1:a -c:v libx264 -preset veryfast -crf 19 -r 30 -c:a aac -b:a 160k -ar 48000 -shortest \
    -movflags +faststart "out/ep08-short${n}-cure3-1080x1920.mp4"
}
render_short 1 short1-missing-word.jpg 22.271667 &
render_short 2 short2-material-in-writing.jpg 22.471667 &
render_short 3 short3-what-google-denied.jpg 21.701667 &
wait
for f in out/*.mp4; do ffprobe -v error -show_entries stream=width,height,r_frame_rate,codec_name -show_entries format=duration,size -of compact "$f"; done | tee out/probe.txt
ffmpeg -i out/ep08-circuit-wire-cure3-4k.mp4 -vn -af loudnorm=print_format=json -f null - 2> out/loudness.txt || true
grep -A14 'Parsed_loudnorm' out/loudness.txt | tail -15 > out/loudness.json.txt || true
(cd out && sha256sum *.mp4 > sha256.txt && cat sha256.txt)
