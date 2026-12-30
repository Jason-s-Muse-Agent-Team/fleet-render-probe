#!/usr/bin/env python3
# THE CIRCUIT WIRE ep08 CURE4 render - Walter Murch seat, 2026-12-30
# Footage full-bleed (upscaled 3840x2160) + document evidence lower-third overlay
# (crop x300..3540 y840..1900 of visuals-cure2 card, scaled 2592x848, gold border,
#  placed x620 y996 -> bottom 1852, clear of cure4 caption band y1906-2006).
# Footage speed: clip>=beat -> 1.0 trim; speed_factor>=0.75 -> slow to fill beat;
# speed_factor<0.75 -> 0.75x then document card full-bleed remainder (bottom-anchored
# push-in <=1.06 via zoompan, bottom edge fixed). Never loop. Captions cure4 ASS as-is
# (main split per beat, times shifted/clipped only; style untouched).
import json, os, re, subprocess, sys, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out"); SEG = os.path.join(ROOT, "seg"); FOOT = os.path.join(ROOT, "footage")
for d in (OUT, SEG, FOOT): os.makedirs(d, exist_ok=True)
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL", " ".join(cmd[:6]), r.stderr[-3000:], flush=True); sys.exit(1)
    return r

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

fm = json.load(open(os.path.join(ROOT, "manifest-footage-cure.json")))
cm = json.load(open(os.path.join(ROOT, "manifest-cure2.json")))
pieces, visuals = fm["pieces"], cm["pieces"]
assert len(pieces) == 27 and len(visuals) == 27

# --- download footage from manifest source URLs, sha-verify fail-closed ---
def dl(p):
    dst = os.path.join(FOOT, os.path.basename(p["file"]))
    if not os.path.exists(dst):
        urllib.request.urlretrieve(p["source_url"], dst)
    got = sha(dst)
    assert got == p["sha256"], f"sha mismatch {p['beat']} {got} != {p['sha256']}"
    return p["beat"]
with ThreadPoolExecutor(8) as ex:
    print("footage downloaded+sha OK:", len(list(ex.map(dl, pieces))), "/27", flush=True)

# --- split main cure4 ASS per beat (times shifted/clipped only) ---
ass = open(os.path.join(ROOT, "captions/ep08-cure4-main-captions.ass")).read().splitlines()
head = [l for l in ass if not l.startswith("Dialogue:")]
events = []
for l in ass:
    if l.startswith("Dialogue:"):
        parts = l.split(",", 9)
        def t(s):
            h, m, s2 = s.split(":"); return int(h) * 3600 + int(m) * 60 + float(s2)
        events.append((t(parts[1]), t(parts[2]), parts))
def fmt(x):
    return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
print("main caption events:", len(events), flush=True)

plan = []
for i, (p, v) in enumerate(zip(pieces, visuals)):
    assert v["visual"].startswith(p["beat"] + "-"), (p["beat"], v["visual"])
    start, end = p["episode_start_s"], p["episode_end_s"]
    beat_frames = round(end * 24) - round(start * 24)
    sf = p["speed_factor_to_fill_beat"]
    if sf >= 1.0: speed, foot_frames = 1.0, beat_frames
    elif sf >= 0.75: speed, foot_frames = sf, beat_frames
    else:
        speed = 0.75
        foot_frames = min(beat_frames, round(p["clip_duration_s"] / 0.75 * 24))
    seg_ass = os.path.join(SEG, f"{p['beat']}.ass")
    lines = list(head)
    for s, e, parts in events:
        if e <= start or s >= end: continue
        q = list(parts)
        q[1] = fmt(max(s, start) - start); q[2] = fmt(min(e, end) - start)
        lines.append(",".join(q))
    open(seg_ass, "w").write("\n".join(lines) + "\n")
    plan.append(dict(beat=p["beat"], start=start, end=end, beat_frames=beat_frames,
                     foot_frames=foot_frames, rem_frames=beat_frames - foot_frames,
                     speed=speed, fit=p["fit_score"], visual=v["visual"],
                     clip=os.path.basename(p["file"]), ass=seg_ass))
json.dump(plan, open(os.path.join(OUT, "render-plan-cure4.json"), "w"), indent=1)
print("plan: beats 27, remainder-card beats", sum(1 for x in plan if x["rem_frames"] > 0),
      "total frames", sum(x["beat_frames"] for x in plan), flush=True)

def render_beat(x):
    clip = os.path.join(FOOT, x["clip"]); card = os.path.join(ROOT, "visuals", x["visual"])
    out = os.path.join(SEG, x["beat"] + ".mp4")
    dur = x["beat_frames"] / 24
    fc = (f"[0:v]setpts=PTS/{x['speed']:.6f},fps=24,trim=end_frame={x['foot_frames']},"
          f"setpts=PTS-STARTPTS,scale=3840:2160:flags=lanczos,setsar=1[bg];"
          f"[1:v]split=2[ca][cb];"
          f"[ca]crop=3240:1060:300:840,scale=2592:848:flags=lanczos,"
          f"pad=2600:856:4:4:color=0xE8B33C,format=yuva420p,fade=t=in:st=0:d=0.4:alpha=1[ov];"
          f"[bg][ov]overlay=620:996,"
          f"drawtext=fontfile={FONT}:text='Footage\\: Coverr':fontsize=36:fontcolor=white:"
          f"borderw=2:bordercolor=black:x=w-tw-48:y=1860[foot];")
    if x["rem_frames"] > 0:
        fc += (f"[cb]trim=end_frame=1,setpts=PTS-STARTPTS,scale=3840:2160:flags=lanczos,"
               f"zoompan=z='1+0.06*on/{x['rem_frames']}':x='iw/2-(iw/zoom/2)':y='ih-ih/zoom':"
               f"d={x['rem_frames']}:s=3840x2160:fps=24,setsar=1[card];"
               f"[foot][card]concat=n=2:v=1:a=0,")
    else:
        fc += "[foot]"
    fc += f"subtitles={x['ass']},format=yuv420p[v]"
    run(["ffmpeg", "-v", "error", "-y", "-i", clip,
         "-loop", "1", "-framerate", "24", "-t", f"{dur:.3f}", "-i", card,
         "-filter_complex", fc, "-map", "[v]", "-frames:v", str(x["beat_frames"]),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "24",
         "-threads", "2", "-an", out])
    print("seg done", x["beat"], x["beat_frames"], "rem", x["rem_frames"], flush=True)
    return out

with ThreadPoolExecutor(4) as ex:
    segs = list(ex.map(render_beat, plan))

concat = os.path.join(SEG, "concat.txt")
open(concat, "w").write("".join(f"file '{s}'\n" for s in segs))
main_out = os.path.join(OUT, "ep08-circuit-wire-cure4-4k.mp4")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", concat,
     "-i", os.path.join(ROOT, "audio/master.mp3"),
     "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", main_out])
print("main done", flush=True)

# --- Shorts: static card, cure4 captions + endCTA shifted to final 3.5s ---
shorts = [("short1", "short1-missing-word.jpg", 22.271667),
          ("short2", "short2-material-in-writing.jpg", 22.471667),
          ("short3", "short3-what-google-denied.jpg", 21.701667)]
endcta = open(os.path.join(ROOT, "captions/ep08-cure4-endcta.ass")).read().splitlines()
for name, img, dur in shorts:
    shift = dur - 3.5
    lines = []
    for l in endcta:
        if l.startswith("Dialogue:"):
            q = l.split(",", 9)
            def t(s):
                h, m, s2 = s.split(":"); return int(h) * 3600 + int(m) * 60 + float(s2)
            q[1] = fmt(t(q[1]) + shift); q[2] = fmt(t(q[2]) + shift)
            l = ",".join(q)
        lines.append(l)
    eass = os.path.join(SEG, name + "-endcta.ass"); open(eass, "w").write("\n".join(lines) + "\n")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i",
         os.path.join(ROOT, "visuals", img), "-i", os.path.join(ROOT, f"audio/{name}.mp3"),
         "-filter_complex",
         f"[0:v]scale=1080:1920:flags=lanczos,subtitles={ROOT}/captions/ep08-cure4-{name}-captions.ass,"
         f"subtitles={eass},format=yuv420p[v]",
         "-map", "[v]", "-map", "1:a", "-frames:v", str(round(dur * 30)),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", "30",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
         os.path.join(OUT, f"ep08-{name}-cure4-1080x1920.mp4")])
    print(name, "done", flush=True)

# --- probe + loudness + contact sheets + sha ---
report = {}
for f in sorted(os.listdir(OUT)):
    if f.endswith(".mp4"):
        p = os.path.join(OUT, f)
        pr = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
                             "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames",
                             "-show_entries", "format=duration,size", "-of", "json", p]).stdout)
        report[f] = dict(probe=pr, sha256=sha(p))
r = subprocess.run(["ffmpeg", "-i", main_out, "-vn", "-af",
                    "loudnorm=print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True)
m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
report["loudness_main"] = json.loads(m.group(0)) if m else {"error": r.stderr[-500:]}
json.dump(report, open(os.path.join(OUT, "probe-cure4.json"), "w"), indent=1)
with open(os.path.join(OUT, "sha256.txt"), "w") as f:
    for k, v in report.items():
        if k.endswith(".mp4"): f.write(f"{v['sha256']}  {k}\n")
# contact sheets: main 12 frames, shorts mid+end
times = [5, 40, 80, 120, 170, 220, 270, 320, 370, 410, 445, 465]
for i, t in enumerate(times):
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", main_out,
         "-frames:v", "1", "-vf", "scale=640:360", os.path.join(SEG, f"cs{i:02d}.jpg")])
run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(SEG, "cs%02d.jpg"),
     "-filter_complex", "tile=3x4:margin=4:padding=4", "-frames:v", "1",
     os.path.join(OUT, "contact-sheet-cure4.jpg")])
for i, (name, img, dur) in enumerate(shorts):
    for j, t in enumerate([dur / 2, dur - 1.0]):
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i",
             os.path.join(OUT, f"ep08-{name}-cure4-1080x1920.mp4"),
             "-frames:v", "1", "-vf", "scale=270:480", os.path.join(SEG, f"sc{i}{j}.jpg")])
run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", os.path.join(SEG, "sc*.jpg"),
     "-filter_complex", "tile=3x2:margin=4:padding=4", "-frames:v", "1",
     os.path.join(OUT, "shorts-contact-cure4.jpg")])
print(json.dumps({k: (v["probe"]["format"] if k.endswith(".mp4") else v)
                  for k, v in report.items()}, indent=1), flush=True)
print("ALL DONE", flush=True)
