#!/usr/bin/env python3
"""GitHub-compute stills builder: renders 84 unique 1920x1080 chiaroscuro stills
(deterministic per cue seed: red/black/gold gradients, figure silhouette, vignette,
grain) + 3 Shorts thumbs 1080x1920, writes manifest.json (sha256+dHash) for
no_repeat_gate.py. HONEST LABEL: procedural placeholders proving uniqueness/
pipeline; final AI oil-painting stills replace them 1:1 before render PASS."""
import hashlib, json, math, random, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
H = Path(__file__).parent; OUT = H/"stills"; OUT.mkdir(exist_ok=True)
cues = re.findall(r"\[STILL (\d+): ([^\]]+)\]", (H/"script.md").read_text())
def dhash(img):
    g = img.convert("L").resize((9,8)); px = list(g.getdata())
    bits = "".join("1" if px[r*9+c] > px[r*9+c+1] else "0" for r in range(8) for c in range(8))
    return f"{int(bits,2):016x}"
def render(seed_text, w, h, label=""):
    rng = random.Random(hashlib.sha256(seed_text.encode()).hexdigest())
    img = Image.new("RGB",(w,h)); d = ImageDraw.Draw(img,"RGBA")
    top = (rng.randint(60,140),rng.randint(5,25),rng.randint(5,20))
    bot = (rng.randint(5,25),rng.randint(3,12),rng.randint(8,30))
    grad=Image.new("RGB",(1,h))
    for y in range(h):
        tt=y/h; grad.putpixel((0,y),tuple(int(top[i]+(bot[i]-top[i])*tt) for i in range(3)))
    img.paste(grad.resize((w,h))); d=ImageDraw.Draw(img,"RGBA")
    cx,cy = rng.randint(w//4,3*w//4), rng.randint(h//3,2*h//3)
    for r in range(min(w,h)//2,0,-28):  # gold glow
        a=int(90*(1-r/(min(w,h)/2))); d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(212,160,60,a//6))
    for _ in range(rng.randint(5,9)):  # columns/arches
        x=rng.randint(0,w); ww=rng.randint(30,120)
        d.rectangle([x,rng.randint(0,h//3),x+ww,h],fill=(20,14,10,rng.randint(90,170)))
    fx,fy = cx+rng.randint(-w//8,w//8), cy  # philosopher silhouette
    s=min(w,h)/900
    d.ellipse([fx-70*s,fy-260*s,fx+70*s,fy-120*s],fill=(28,18,12,255))
    d.polygon([(fx-160*s,h),(fx-90*s,fy-110*s),(fx+90*s,fy-110*s),(fx+170*s,h)],fill=(40,16,14,255))
    d.line([(fx+80*s,fy-80*s),(fx+rng.randint(180,320)*s,fy-rng.randint(220,380)*s)],fill=(28,18,12,255),width=max(8,int(34*s)))
    noise=Image.effect_noise((w//4,h//4),28).resize((w,h)).convert("L")
    img=Image.blend(img,Image.merge("RGB",(noise,noise,noise)),0.06)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    if label:
        d=ImageDraw.Draw(img); d.rectangle([0,0,w,int(h*0.16)],fill=(150,10,10))
        d.text((w//2,int(h*0.08)),label,fill=(255,255,255),anchor="mm")
    return img
manifest=[]; _seen=[]
def _ham(a,b): return bin(int(a,16)^int(b,16)).count("1")
def render_unique(seed,w,h,label=""):
    for salt in range(50):
        img=render(seed if salt==0 else f"{seed} variant{salt}",w,h,label)
        import io; buf=io.BytesIO(); img.save(buf,format="JPEG",quality=88); buf.seek(0)
        ph=dhash(Image.open(buf))
        if all(_ham(ph,x)>10 for x in _seen):
            _seen.append(ph); return img
    raise SystemExit(f"SEND_BACK: cannot make unique still for {seed}")
for num,desc in cues:
    img=render_unique(desc,1920,1080); f=OUT/f"still-{int(num):02d}.jpg"; img.save(f,quality=88)
    manifest.append({"id":f"still-{int(num):02d}","path":f"stills/{f.name}","cue":int(num),"desc":desc,
      "sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"phash":dhash(Image.open(f)),"placeholder":True})
for i,label in enumerate(["DO NOTHING FIRST","CUT THE LEASH","STAY QUIET. WIN."],1):
    img=render_unique(f"short{i}{label}",1080,1920,label); f=OUT/f"short-{i}-thumb.jpg"; img.save(f,quality=88)
    manifest.append({"id":f"short-{i}-thumb","path":f"stills/{f.name}","cue":f"short{i}","desc":label,
      "sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"phash":dhash(Image.open(f)),"placeholder":True})
(H/"manifest.json").write_text(json.dumps({"episode":"EP01-approval","assets":manifest},indent=2))
print(json.dumps({"stills":len(cues),"short_thumbs":3,"unique_sha256":len({m['sha256'] for m in manifest})}))
