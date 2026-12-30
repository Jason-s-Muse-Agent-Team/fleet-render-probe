#!/usr/bin/env python3
"""EP01 full-mode render — VoiceForge ONLY (vendored ../../voiceforge.py,
started in-job on 127.0.0.1:8765). No generic voice, no Gemini-direct,
no flite/edge, no SFX between words. Fail-closed SEND_BACK on any
missing part. Keys: GEMINI_KEY_*/GEMINI_API_KEY* env names (repo secrets)
written to a 0600 tmp keys file for VoiceForge's pool (least-used-first
rotation $0 inside VoiceForge); values never logged.
Voice profile: en-US-EricNeural (Eric, male deep -> Algenib inside
VoiceForge), the named preset for this lane; package names no other.
Captions: 1 line, bottom, 60px at 1920x1080 grade, word-for-word.
Shorts: standalone, sentence-boundary, captions middle-top 110px.
Audio: -14 LUFS, TP <= -1 (two-pass loudnorm, verified).
Video: 84 stills no-repeat, built 1920x1080, upscaled exact 3840x2160.
"""
import base64, hashlib, json, os, re, subprocess, sys, tempfile, time
import urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANE = HERE.parent.parent
VF = LANE / "voiceforge.py"
VOICE_ID = "en-US-EricNeural"  # named VoiceForge preset, never generic
KEY_ENV_NAMES = [f"GEMINI_KEY_{i}" for i in range(1, 8)] + \
    ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(2, 6)]
OUT = HERE / "render-out"
WORK = Path(tempfile.mkdtemp(prefix="ep01-"))

def die(msg):
    print(f"SEND_BACK: {msg}", flush=True); sys.exit(2)

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        die(f"cmd failed {cmd[0]} {cmd[1] if len(cmd)>1 else ''}: {r.stderr[-800:]}")
    return r

def dur(p):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(p)])
    return float(r.stdout.strip())

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]

def parse_script():
    """-> [([still_no,...], [sentence,...]), ...] script order.
    Visual-only cues (no spoken lines, e.g. closing montage) group into
    the next spoken segment; segment duration splits across its stills,
    so all 84 stills show exactly once, no-repeat."""
    raw, cur = [], None
    for line in (HERE / "script.md").read_text().splitlines():
        line = line.strip()
        m = re.match(r"\[STILL (\d+):", line)
        if m:
            cur = (int(m.group(1)), []); raw.append(cur); continue
        if not line or line.startswith(("#", "Seat:", "Cue lines")):
            continue
        if cur is None:
            die("spoken line before first STILL cue")
        cur[1].extend(sentences(line))
    if len(raw) != 84 or [n for n, _ in raw] != list(range(1, 85)):
        die(f"script STILL cues {len(raw)}/84 or out of order")
    segs, pending = [], []
    for n, sents in raw:
        pending.append(n)
        if sents:
            segs.append((pending, sents)); pending = []
    if pending:
        die(f"trailing visual-only stills {pending} with no spoken segment")
    return segs

def parse_shorts():
    text = (HERE / "shorts.md").read_text()
    parts = re.split(r"^## Short (\d+) —", text, flags=re.M)[1:]
    shorts = []
    for i in range(0, len(parts), 2):
        body = [l.strip() for l in parts[i + 1].splitlines()
                if l.strip() and not l.strip().startswith(("[VISUAL", '"'))]
        # drop the title remainder line (contains thumb spec)
        body = [l for l in body if "thumb:" not in l]
        sents = []
        for l in body:
            sents.extend(sentences(l))
        shorts.append((int(parts[i]), sents))
    if [n for n, _ in shorts] != [1, 2, 3] or any(not s for _, s in shorts):
        die(f"shorts parse {[n for n,_ in shorts]}/3")
    return shorts

def chunk_sentences(sents, max_chars=1500):
    """Whole-sentence chunks only; never split a sentence."""
    chunks, cur = [], ""
    for s in sents:
        if cur and len(cur) + 1 + len(s) > max_chars:
            chunks.append(cur); cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        chunks.append(cur)
    return chunks

def start_voiceforge():
    if not VF.exists():
        die("vendored voiceforge.py missing in lane")
    present = [n for n in KEY_ENV_NAMES if os.environ.get(n)]
    print(f"key env names present {len(present)}/{len(KEY_ENV_NAMES)}: {present}", flush=True)
    if not present:
        die("no GEMINI_KEY_*/GEMINI_API_KEY* env present; no substitute voice")
    lines = [f"{n}={os.environ[n]}" for n in present]
    extra = os.environ.get("GEMINI_KEYS_ENV", "")
    extra_names = [l.split("=", 1)[0].strip() for l in extra.splitlines()
                   if "=" in l and l.split("=", 1)[1].strip()]
    if extra_names:
        print(f"GEMINI_KEYS_ENV names {len(extra_names)}: {extra_names}", flush=True)
        lines += [l.strip() for l in extra.splitlines() if "=" in l and l.strip()]
    keys_file = WORK / "keys.env"
    keys_file.write_text("\n".join(lines) + "\n")
    keys_file.chmod(0o600)
    env = {**os.environ, "VF_GEMINI_KEYS_FILE": str(keys_file), "VF_PORT": "8765"}
    proc = subprocess.Popen([sys.executable, str(VF)], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8765/api/pool", timeout=3) as r:
                pool = json.load(r)
            print(f"VoiceForge up 127.0.0.1:8765 pool eligible "
                  f"{pool.get('eligible_now')}/{pool.get('provisioned_keys')} "
                  f"names={pool.get('eligible_accounts')}", flush=True)
            if not pool.get("eligible_now"):
                proc.terminate(); die("VoiceForge pool eligible 0; fail-closed")
            return proc
        except SystemExit:
            raise
        except Exception:
            time.sleep(1)
    proc.terminate(); die("VoiceForge did not start on 127.0.0.1:8765")

def synth(text, dest):
    body = json.dumps({"text": text, "voice_id": VOICE_ID,
                       "engine": "voiceforge", "format": "mp3"}).encode()
    req = urllib.request.Request("http://127.0.0.1:8765/api/tts", data=body,
                                 headers={"Content-Type": "application/json"})
    meta = None
    for attempt in (1, 2):
        try:
            req = urllib.request.Request("http://127.0.0.1:8765/api/tts", data=body,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                meta = json.load(r)
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="ignore")[:300]  # statuses only, secret-safe
            print(f"synth attempt {attempt} HTTP {e.code}: {detail}", flush=True)
            if attempt == 1:
                time.sleep(90)  # paced once for rate window; never hammer
        except Exception as e:
            die(f"VoiceForge synth failed (no substitute): {e}")
    if meta is None:
        die("VoiceForge synth failed after paced retry (no substitute)")
    if meta.get("generic_voice") or meta.get("edge_tts_used") or meta.get("flite_used"):
        die(f"generic/fallback voice reported: {meta.get('engine')}")
    dest.write_bytes(base64.b64decode(meta["audio_base64"]))
    if dest.stat().st_size < 1000:
        die("synth audio too small")
    return meta.get("engine", "")

def ass_time(t):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def write_ass(path, cues, play_w, play_h, font, align, margin_v):
    """cues: [(start,end,text)] word-for-word, 1 line each."""
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {play_w}\nPlayResY: {play_h}\n"
            f"[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,"
            f"BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\n"
            f"Style: Cap,DejaVu Sans,{font},&H00FFFFFF,&H00000000,&H64000000,1,1,3,0,"
            f"{align},60,60,{margin_v}\n[Events]\n"
            f"Format: Layer,Start,End,Style,Text\n")
    lines = [head] + [f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,"
                      f"{t.replace(chr(10),' ')}\n" for a, b, t in cues]
    path.write_text("".join(lines))

def caption_cues(chunk_bounds, max_words=7):
    """chunk_bounds: [(start,end,chunk_text)] -> 1-line cues, word timing
    proportional inside the chunk, never ahead of chunk start."""
    cues = []
    for a, b, text in chunk_bounds:
        words = text.split()
        groups = [words[i:i + max_words] for i in range(0, len(words), max_words)]
        total = sum(len(g) for g in groups) or 1
        t = a
        for g in groups:
            span = (b - a) * len(g) / total
            cues.append((t, t + span, " ".join(g))); t += span
    return cues

def loudnorm_two_pass(src, dst):
    r = subprocess.run(["ffmpeg", "-i", str(src), "-af",
                        "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        die("loudnorm measure failed")
    s = json.loads(m.group(0))
    af = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={s['input_i']}:"
          f"measured_TP={s['input_tp']}:measured_LRA={s['input_lra']}:"
          f"measured_thresh={s['input_thresh']}:offset={s['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", af,
         "-ar", "48000", "-ac", "2", str(dst)])
    r = subprocess.run(["ffmpeg", "-i", str(dst), "-af",
                        "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    v = json.loads(m.group(0))
    lufs, tp = float(v["input_i"]), float(v["input_tp"])
    print(f"loudness {lufs} LUFS TP {tp} dBTP", flush=True)
    if not (-15.0 <= lufs <= -13.0) or tp > -0.9:
        die(f"loudness out of spec {lufs} LUFS TP {tp}")
    return {"lufs": lufs, "true_peak_dbtp": tp}

def concat_audio(parts, dst):
    lst = WORK / f"concat-{dst.stem}.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-ar", "48000", "-ac", "2", str(dst)])

def main():
    dry = "--dry-run" in sys.argv
    for f in ["script.md", "shorts.md", "metadata.md", "thumbnail.jpg", "make_stills.py"]:
        if not (HERE / f).exists():
            die(f"package missing {f}")
    segs, shorts = parse_script(), parse_shorts()
    words = sum(len(s.split()) for _, ss in segs for s in ss)
    print(f"script {words}w segments {len(segs)}/84 shorts {len(shorts)}/3", flush=True)
    if dry:
        print("dry-run parse OK"); return
    stills = [HERE / "stills" / f"still-{n:02d}.jpg" for n in range(1, 85)]
    thumbs = [HERE / "stills" / f"short-{i}-thumb.jpg" for i in (1, 2, 3)]
    missing = [str(p) for p in stills + thumbs if not p.exists()]
    if missing:
        die(f"stills missing {len(missing)}/87 e.g. {missing[:3]} (run make_stills.py first)")
    shas = [hashlib.sha256(p.read_bytes()).hexdigest() for p in stills]
    if len(set(shas)) != 84:
        die(f"still repeat: unique {len(set(shas))}/84")
    OUT.mkdir(exist_ok=True)
    proc = start_voiceforge()
    engines = set()
    try:
        # --- main episode: synth per still-segment, sentence chunks ---
        seg_videos, all_audio, bounds, t_cursor = [], [], [], 0.0
        for still_nos, sents in segs:
            n = still_nos[-1]
            parts = []
            for ci, chunk in enumerate(chunk_sentences(sents)):
                p = WORK / f"s{n:02d}-{ci}.mp3"
                engines.add(synth(chunk, p)); parts.append(p)
                d = dur(p); bounds.append((t_cursor, t_cursor + d, chunk)); t_cursor += d
            seg_audio = WORK / f"seg{n:02d}.wav"; concat_audio(parts, seg_audio)
            all_audio.append(seg_audio)
            seg_dur = dur(seg_audio)
            sub_dur = seg_dur / len(still_nos)
            for sn in still_nos:
                seg_v = WORK / f"seg{sn:02d}.mp4"
                frames = max(1, int(sub_dur * 30))
                run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(stills[sn - 1]),
                     "-vf", (f"scale=1920:1080:force_original_aspect_ratio=increase,"
                             f"crop=1920:1080,zoompan=z='min(zoom+0.0004,1.08)':d={frames}"
                             f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30"),
                     "-t", f"{sub_dur:.3f}", "-c:v", "libx264", "-preset", "veryfast",
                     "-crf", "19", "-pix_fmt", "yuv420p", str(seg_v)])
                seg_videos.append(seg_v)
            print(f"segment stills {still_nos} done t={t_cursor:.1f}s", flush=True)
        video1080 = WORK / "ep01-1080.mp4"
        lst = WORK / "vconcat.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in seg_videos))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
             "-c", "copy", str(video1080)])
        raw_audio = WORK / "ep01-raw.wav"; concat_audio(all_audio, raw_audio)
        final_audio = WORK / "ep01-audio.wav"
        loud = loudnorm_two_pass(raw_audio, final_audio)
        cues = caption_cues(bounds)
        ass = WORK / "ep01.ass"; write_ass(ass, cues, 1920, 1080, 60, 2, 48)
        (OUT / "ep01-captions.ass").write_text(ass.read_text())
        final = OUT / "EP01-3840x2160.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-i", str(video1080), "-i", str(final_audio),
             "-filter_complex", f"[0:v]ass={ass},scale=3840:2160:flags=lanczos[v]",
             "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
             "-shortest", str(final)])
        probe = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                     "stream=width,height", "-of", "csv=p=0", str(final)]).stdout.strip()
        if probe != "3840,2160":
            die(f"final dims {probe} != 3840,2160")
        print(f"EP01 final {final.name} {probe} dur {dur(final):.1f}s", flush=True)
        # --- 3 standalone Shorts, sentence-boundary, middle-top 110 ---
        short_info = []
        for n, sents in shorts:
            parts, sb, tc = [], [], 0.0
            for ci, chunk in enumerate(chunk_sentences(sents)):
                p = WORK / f"short{n}-{ci}.mp3"
                engines.add(synth(chunk, p)); parts.append(p)
                d = dur(p); sb.append((tc, tc + d, chunk)); tc += d
            sa_raw, sa = WORK / f"short{n}-raw.wav", WORK / f"short{n}.wav"
            concat_audio(parts, sa_raw); sloud = loudnorm_two_pass(sa_raw, sa)
            sass = WORK / f"short{n}.ass"
            write_ass(sass, caption_cues(sb, 5), 1080, 1920, 110, 8, 640)
            sout = OUT / f"EP01-short{n}-1080x1920.mp4"
            run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(thumbs[n - 1]),
                 "-i", str(sa), "-vf",
                 f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={sass}",
                 "-map", "0:v", "-map", "1:a", "-t", f"{dur(sa):.3f}",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                 "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", str(sout)])
            short_info.append({"short": n, "file": sout.name, "duration_s": round(dur(sout), 2),
                               **sloud})
            print(f"short {n}/3 done {dur(sout):.1f}s", flush=True)
    finally:
        proc.terminate()
    manifest = {
        "episode": "EP01-approval", "voice_id": VOICE_ID, "engine": sorted(engines),
        "generic_voice": False, "sfx_between_words": False,
        "voiceforge_sha256": hashlib.sha256(VF.read_bytes()).hexdigest(),
        "script_words": words, "stills": "84/84 unique sha256",
        "captions": "1-line bottom 60 @1920x1080 grade, word-for-word",
        "shorts_captions": "middle-top 110 @1080x1920, sentence-boundary standalone",
        "final": {"file": "EP01-3840x2160.mp4", "width": 3840, "height": 2160, **loud},
        "shorts": short_info,
    }
    (OUT / "render-manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(manifest), flush=True)

if __name__ == "__main__":
    main()
