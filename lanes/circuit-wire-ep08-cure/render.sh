#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out segs
render_seg(){
  i=$1; img=$2; dur=$3
  if [ $((i%2)) -eq 0 ]; then Z="min(1+0.00035*on,1.08)"; else Z="max(1.08-0.00035*on,1.0)"; fi
  ffmpeg -y -v error -loop 1 -framerate 24 -t "$dur" -i "visuals/$img" \
   -vf "scale=3840:2160,zoompan=z='$Z':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=3840x2160:fps=24,ass=ass/seg$(printf %02d $i).ass,format=yuv420p" \
   -c:v libx264 -preset veryfast -crf 20 -an "segs/seg$(printf %02d $i).mp4"
  echo "seg $i done"
}
export -f render_seg
python3 -c "
import json
for i,p in enumerate(json.load(open('plan.json'))): print(i,p['img'],round(p['end']-p['start'],3))
" | xargs -P 4 -L 1 bash -c 'render_seg "$@"' _
printf "file 'segs/seg%02d.mp4'\n" $(seq 0 13) > concat.txt
ffmpeg -y -v error -f concat -safe 0 -i concat.txt -i audio/ep08-master-cure.mp3 \
 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 379.615 -movflags +faststart out/ep08-circuit-wire-cure-4k.mp4
for n in 1 2 3; do
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 audio/short$n-cure.mp3)
  start=$(python3 -c "print(max(0,$dur-3.5))")
  img=$(ls visuals/s0$n-*.jpg)
  ffmpeg -y -v error -loop 1 -framerate 30 -t "$dur" -i "$img" -i audio/short$n-cure.mp3 \
   -filter_complex "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=40[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,ass=ass/short$n.ass,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='THE CIRCUIT WIRE ep08 - full episode link in description':fontsize=40:fontcolor=white:box=1:boxcolor=black@0.7:boxborderw=16:x=(w-text_w)/2:y=h-220:enable='gte(t,$start)',format=yuv420p[v]" \
   -map "[v]" -map 1:a -c:v libx264 -preset veryfast -crf 20 -c:a aac -b:a 160k -t "$dur" -movflags +faststart out/ep08-short$n-1080x1920.mp4
done
# probe + loudness + contact sheet (12 timestamps)
{ for f in out/*.mp4; do echo "== $f"; ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels -of default=nw=1 "$f"; done
  echo "== loudnorm main"; ffmpeg -i out/ep08-circuit-wire-cure-4k.mp4 -vn -af loudnorm=print_format=json -f null - 2>&1 | tail -15
} > out/probe.txt; cat out/probe.txt
ffmpeg -y -v error -i out/ep08-circuit-wire-cure-4k.mp4 -vf "select='eq(n\,240)+eq(n\,1200)+eq(n\,2400)+eq(n\,3600)+eq(n\,4800)+eq(n\,6000)+eq(n\,7200)+eq(n\,8000)+eq(n\,8600)+eq(n\,8900)+eq(n\,9050)+eq(n\,9080)',scale=480:270,tile=4x3" -vsync vfr -frames:v 1 out/contact-sheet.jpg || true
ls -lh out/
