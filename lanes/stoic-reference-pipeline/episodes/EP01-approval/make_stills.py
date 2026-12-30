#!/usr/bin/env python3
"""EP01 final stills, own-tool painted scenes (Derral Eves seat 2026-12-29).
84 cue-specific chiaroscuro oil-painting-style stills 1920x1080 + 3 Short thumbs
1080x1920, drawn per-cue from named scene elements (no generic placeholder, no
name tags), sha256+dHash manifest, NO-REPEAT hamming>10 enforced fail-closed.
Honest label: own-tool procedural painting, NOT AI-generated; judge gate decides.
Caption contract (owner law, supersedes lane phrase-chunk): 1 line, bottom, 60,
word-for-word, never ahead."""
import hashlib, io, json, math, random, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
H = Path(__file__).parent; OUT = H / "stills"; OUT.mkdir(exist_ok=True)
SS = 2  # supersample factor base 960x540 -> 1920x1080

def dhash(img):
    g = img.convert("L").resize((9, 8)); px = list(g.getdata())
    bits = "".join("1" if px[r*9+c] > px[r*9+c+1] else "0" for r in range(8) for c in range(8))
    return f"{int(bits, 2):016x}"

def lerp(a, b, t): return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))

class Scene:
    def __init__(self, seed, w, h):
        self.rng = random.Random(hashlib.sha256(seed.encode()).hexdigest())
        self.w, self.h = w, h
        r = self.rng
        dawn = any(k in seed for k in ("dawn", "sunrise", "morning"))
        self.dawn = dawn
        top = (r.randint(90,150), r.randint(20,45), r.randint(15,35)) if dawn else (r.randint(55,110), r.randint(5,22), r.randint(8,28))
        mid = (r.randint(120,180), r.randint(45,80), r.randint(20,45)) if dawn else (r.randint(35,70), r.randint(8,25), r.randint(12,35))
        bot = (r.randint(10,30), r.randint(6,16), r.randint(8,22))
        horizon = int(h * r.uniform(0.62, 0.78)); self.horizon = horizon
        strip = Image.new("RGB", (1, h))
        for y in range(h):
            strip.putpixel((0, y), lerp(top, mid, y/horizon) if y < horizon else lerp(mid, bot, (y-horizon)/max(h-horizon,1)))
        img = strip.resize((w, h))
        self.img = img; self.d = ImageDraw.Draw(img, "RGBA")
        self.lx = int(w * r.uniform(0.25, 0.75)); self.ly = int(h * r.uniform(0.3, 0.55))
        # gold light glow
        for rad in range(int(min(w,h)*0.55), 0, -18):
            a = int(70 * (1 - rad/(min(w,h)*0.55)))
            self.d.ellipse([self.lx-rad, self.ly-rad, self.lx+rad, self.ly+rad], fill=(216,164,64,a//5))
        if dawn:  # sun disc low
            sr = int(min(w,h)*0.09)
            self.d.ellipse([self.lx-sr, horizon-sr*2, self.lx+sr, horizon], fill=(240,190,90,235))
            self.d.ellipse([self.lx-sr//2, horizon-int(sr*1.5), self.lx+sr//2, horizon-sr//2], fill=(252,224,150,255))
    def arch(self, n=None):
        r, d, w, h = self.rng, self.d, self.w, self.h
        n = n or r.randint(4, 7)
        for i in range(n):
            x = int(w * (i+0.5)/n) + r.randint(-20,20); cw = int(w/n*0.34)
            shade = (18+r.randint(0,22), 12+r.randint(0,14), 10+r.randint(0,12), r.randint(150,215))
            d.rectangle([x-cw//2, int(h*0.16), x+cw//2, self.horizon+int(h*0.06)], fill=shade)
            d.rectangle([x-cw//2-6, int(h*0.13), x+cw//2+6, int(h*0.17)], fill=(60,42,26,220))
            d.line([(x-cw//4, int(h*0.18)), (x-cw//4, self.horizon)], fill=(212,160,60,60), width=3)
        d.rectangle([0, int(h*0.09), w, int(h*0.13)], fill=(24,16,12,225))
    def fog(self):
        for i in range(5):
            y = int(self.h*(0.45+0.09*i)) + self.rng.randint(-12,12)
            self.d.rectangle([0, y, self.w, y+int(self.h*0.05)], fill=(200,190,175,26))
    def figure(self, x=None, scale=1.0, pose="stand", tone=(30,20,16)):
        r, d, h = self.rng, self.d, self.h
        x = x if x is not None else int(self.w*r.uniform(0.3,0.7))
        base = int(h*0.94); s = min(self.w,h)/540*scale
        robe = (tone[0]+r.randint(0,25), tone[1]+r.randint(0,12), tone[2]+r.randint(0,10), 255)
        if pose == "kneel":
            d.polygon([(x-95*s,base),(x-45*s,base-150*s),(x+55*s,base-150*s),(x+105*s,base)], fill=robe)
            hy = base-205*s
        elif pose == "sit":
            d.polygon([(x-90*s,base),(x-55*s,base-170*s),(x+55*s,base-170*s),(x+95*s,base)], fill=robe)
            hy = base-225*s
        else:
            d.polygon([(x-78*s,base),(x-42*s,base-265*s),(x+42*s,base-265*s),(x+82*s,base)], fill=robe)
            hy = base-320*s
        # sash + rim light
        d.line([(x-40*s,base-250*s),(x+45*s,base-120*s)], fill=(150,28,24,230), width=max(3,int(13*s)))
        d.line([(x+42*s,base-262*s),(x+80*s,base-4*s)], fill=(232,180,84,200), width=max(2,int(5*s)))
        # head + beard
        d.ellipse([x-34*s,hy-38*s,x+34*s,hy+38*s], fill=(196,150,110,255))
        d.polygon([(x-30*s,hy+8*s),(x+30*s,hy+8*s),(x+12*s,hy+72*s),(x-12*s,hy+72*s)], fill=(70,58,48,255))
        d.arc([x-36*s,hy-42*s,x+36*s,hy+30*s], 180, 360, fill=(90,76,60,255), width=max(3,int(10*s)))
        d.ellipse([x-19*s,hy-12*s,x-7*s,hy-2*s], fill=(34,26,20,255))
        d.ellipse([x+7*s,hy-12*s,x+19*s,hy-2*s], fill=(34,26,20,255))
        d.line([(x-22*s,hy-20*s),(x-4*s,hy-17*s)], fill=(70,56,44,255), width=max(2,int(5*s)))
        d.line([(x+4*s,hy-17*s),(x+22*s,hy-20*s)], fill=(70,56,44,255), width=max(2,int(5*s)))
        d.line([(x,hy-6*s),(x-4*s,hy+14*s)], fill=(150,108,76,255), width=max(2,int(4*s)))
        for fx_ in (-46,-20,8,36):
            d.line([(x+fx_*s*0.55,base-238*s),(x+fx_*s,base-8*s)], fill=(0,0,0,90), width=max(2,int(6*s)))
            d.line([(x+(fx_+9)*s*0.55,base-238*s),(x+(fx_+9)*s,base-8*s)], fill=(255,214,150,42), width=max(2,int(4*s)))
        d.ellipse([x-120*s,base-14*s,x+120*s,base+16*s], fill=(0,0,0,110))
        # arms by pose
        arm = (robe[0],robe[1],robe[2],255); lw = max(4,int(17*s))
        sh = (x, base-245*s) if pose=="stand" else (x, base-165*s)
        ends = {"stand":[(x-95*s,base-130*s),(x+95*s,base-130*s)],
                "raise":[(x-90*s,base-130*s),(x+120*s,base-360*s)],
                "write":[(x-70*s,base-140*s),(x+85*s,base-150*s)],
                "kneel":[(x-80*s,base-70*s),(x+95*s,base-95*s)],
                "sit":[(x-80*s,base-80*s),(x+80*s,base-80*s)],
                "walk":[(x-85*s,base-120*s),(x+90*s,base-165*s)],
                "cut":[(x-60*s,base-150*s),(x+110*s,base-190*s)],
                "hold":[(x-55*s,base-165*s),(x+55*s,base-165*s)]}.get(pose,[(x-90*s,base-130*s),(x+90*s,base-130*s)])
        for e in ends:
            d.line([sh,e], fill=arm, width=lw)
            d.ellipse([e[0]-11*s,e[1]-11*s,e[0]+11*s,e[1]+11*s], fill=(196,150,110,255))
        return x, base, s
    def candle(self, x, y, s=1.0):
        d = self.d
        d.rectangle([x-7*s,y,x+7*s,y+52*s], fill=(232,220,195,255))
        for rad,a in ((34,60),(20,110),(11,200)):
            d.ellipse([x-rad*s,y-rad*1.5*s,x+rad*s,y+rad*0.6*s], fill=(240,180,70,a))
        d.polygon([(x-6*s,y-2*s),(x+6*s,y-2*s),(x,y-26*s)], fill=(252,214,120,255))
    def chain(self, x1,y1,x2,y2,broken=False):
        d = self.d; n = 16
        for i in range(n):
            if broken and 6 < i < 10: continue
            t = i/(n-1); x = x1+(x2-x1)*t; y = y1+(y2-y1)*t + math.sin(t*math.pi)*46
            d.ellipse([x-13,y-9,x+13,y+9], outline=(226,178,80,255), width=5)
    def hourglass(self, x, y, s=1.0):
        d = self.d
        d.rectangle([x-62*s,y-105*s,x+62*s,y-88*s], fill=(70,45,24,255))
        d.rectangle([x-62*s,y+88*s,x+62*s,y+105*s], fill=(70,45,24,255))
        d.polygon([(x-52*s,y-88*s),(x+52*s,y-88*s),(x,y)], fill=(220,200,170,90))
        d.polygon([(x-52*s,y+88*s),(x+52*s,y+88*s),(x,y)], fill=(220,200,170,90))
        d.polygon([(x-40*s,y-84*s),(x+40*s,y-84*s),(x,y-6*s)], fill=(232,180,84,255))
        d.polygon([(x-34*s,y+84*s),(x+34*s,y+84*s),(x+8*s,y+34*s),(x-8*s,y+34*s)], fill=(232,180,84,255))
        d.line([(x,y-4*s),(x,y+40*s)], fill=(252,224,150,255), width=max(2,int(4*s)))
    def mirror(self, x, y, s=1.0, crack=True):
        d = self.d
        d.ellipse([x-95*s,y-150*s,x+95*s,y+150*s], fill=(150,160,175,255), outline=(196,148,58,255), width=max(4,int(14*s)))
        d.ellipse([x-40*s,y-95*s,x+40*s,y-15*s], fill=(120,95,80,200))
        d.polygon([(x-62*s,y+140*s),(x-30*s,y-5*s),(x+30*s,y-5*s),(x+62*s,y+140*s)], fill=(60,40,40,210))
        if crack:
            for ang in range(0,360,45):
                d.line([(x,y-20*s),(x+math.cos(math.radians(ang))*88*s,y-20*s+math.sin(math.radians(ang))*140*s)], fill=(240,245,250,220), width=3)
    def gate(self, x, s=1.0, open_=False, light=False):
        d, h = self.d, self.h; base = int(h*0.94); top = base-int(380*s)
        d.rectangle([x-int(150*s),top-int(40*s),x+int(150*s),base], fill=(26,18,14,255))
        if light: d.rectangle([x-int(105*s),top,x+int(105*s),base], fill=(246,198,96,255))
        if open_:
            d.polygon([(x-int(105*s),top),(x-int(190*s),top+int(40*s)),(x-int(190*s),base),(x-int(105*s),base)], fill=(84,54,30,255))
            d.rectangle([x,top,x+int(105*s),base], fill=(60,38,22,255))
        elif not light:
            d.rectangle([x-int(105*s),top,x+int(105*s),base], fill=(74,46,26,255))
            for i in range(-2,3): d.line([(x+i*42*s,top),(x+i*42*s,base)], fill=(40,24,14,255), width=5)
            d.ellipse([x+58*s,base-int(190*s),x+82*s,base-int(166*s)], outline=(226,178,80,255), width=6)
        d.arc([x-int(150*s),top-int(120*s),x+int(150*s),top+int(80*s)],180,360,fill=(90,64,36,255),width=max(4,int(16*s)))
    def river(self):
        d,w,h = self.d,self.w,self.h; y0=self.horizon
        d.polygon([(0,h),(0,y0),(int(w*0.4),y0),(int(w*0.16),h)], fill=(36,40,32,255))
        d.polygon([(w,h),(w,y0),(int(w*0.6),y0),(int(w*0.84),h)], fill=(30,34,28,255))
        d.polygon([(int(w*0.16),h),(int(w*0.4),y0),(int(w*0.6),y0),(int(w*0.84),h)], fill=(28,52,74,235))
        for i in range(26):
            y = self.rng.randint(y0+8,h-10); x = self.rng.randint(0,w); ln=self.rng.randint(30,130)
            d.line([(x,y),(x+ln,y)], fill=(170,200,225,self.rng.randint(60,170)), width=3)
    def crowd(self, n=14, y=None):
        r,d = self.rng,self.d; y = y or int(self.h*0.8)
        for i in range(n):
            x = int(self.w*(i+0.5)/n)+r.randint(-24,24); s=r.uniform(0.7,1.15)
            tone=r.randint(28,70)
            d.ellipse([x-26*s,y-120*s,x+26*s,y-68*s], fill=(tone+70,tone+38,tone+22,235))
            d.polygon([(x-52*s,y+90*s),(x-30*s,y-66*s),(x+30*s,y-66*s),(x+52*s,y+90*s)], fill=(tone,tone-6,tone,240))
    def table(self, x, y, s=1.0, chairs=4):
        d=self.d
        d.rectangle([x-260*s,y,x+260*s,y+22*s], fill=(86,56,30,255))
        for dx in (-230,230): d.rectangle([x+dx*s-12*s,y+22*s,x+dx*s+12*s,y+120*s], fill=(60,38,20,255))
        for i in range(chairs):
            cx = x + (i-(chairs-1)/2)*120*s
            d.rectangle([cx-34*s,y-95*s,cx+34*s,y-8*s], fill=(44,30,20,235))
            d.rectangle([cx-38*s,y-8*s,cx+38*s,y+8*s], fill=(70,46,26,255))
    def throne(self, x, s=1.0, gold=True):
        d,h=self.d,self.h; base=int(h*0.94)
        c=(196,148,58,255) if gold else (96,66,40,255)
        d.rectangle([x-70*s,base-330*s,x+70*s,base-60*s], fill=c)
        d.polygon([(x-70*s,base-330*s),(x,base-410*s),(x+70*s,base-330*s)], fill=c)
        d.rectangle([x-92*s,base-120*s,x+92*s,base-92*s], fill=c)
        d.rectangle([x-52*s,base-300*s,x+52*s,base-130*s], fill=(130,24,24,255) if gold else (70,48,30,255))
        if not gold:
            d.line([(x-50*s,base-330*s),(x+20*s,base-180*s),(x-10*s,base-70*s)], fill=(20,14,10,255), width=6)
    def storm(self):
        r,d,w = self.rng,self.d,self.w
        for i in range(16):
            x=r.randint(0,w); y=r.randint(10,int(self.h*0.3)); rad=r.randint(60,170)
            d.ellipse([x-rad,y-rad//2,x+rad,y+rad//2], fill=(42,44,60,r.randint(70,140)))
        for i in range(40):
            x=r.randint(0,w); y=r.randint(0,int(self.h*0.7))
            d.line([(x,y),(x-14,y+44)], fill=(180,200,230,110), width=2)
    def mountain(self):
        d,w,h=self.d,self.w,self.h
        d.polygon([(0,self.horizon),(int(w*0.34),int(h*0.16)),(int(w*0.58),self.horizon)], fill=(52,48,58,255))
        d.polygon([(int(w*0.4),self.horizon),(int(w*0.72),int(h*0.24)),(w,self.horizon)], fill=(40,38,50,255))
        d.polygon([(int(w*0.29),int(h*0.26)),(int(w*0.34),int(h*0.16)),(int(w*0.4),int(h*0.27)),(int(w*0.35),int(h*0.31))], fill=(235,238,244,255))
    def trees(self, n=9):
        r,d=self.rng,self.d
        for i in range(n):
            x=int(self.w*(i+0.5)/n)+r.randint(-30,30); base=int(self.h*0.96); th=r.randint(220,380)
            d.rectangle([x-9,base-th//2,x+9,base], fill=(26,18,12,255))
            for j in range(4):
                yy=base-th//2-j*th//7; ww=90-j*16
                d.polygon([(x-ww,yy),(x+ww,yy),(x,yy-th//4)], fill=(20,42,30,240))
    def book(self,x,y,s=1.0,open_=True):
        d=self.d
        if open_:
            d.polygon([(x,y),(x-150*s,y-26*s),(x-150*s,y+92*s),(x,y+118*s)], fill=(236,224,196,255))
            d.polygon([(x,y),(x+150*s,y-26*s),(x+150*s,y+92*s),(x,y+118*s)], fill=(226,212,180,255))
            for i in range(6):
                yy=y+8*s+i*16*s
                d.line([(x-128*s,yy-14*s),(x-18*s,yy)], fill=(90,70,50,200), width=3)
                d.line([(x+18*s,yy),(x+128*s,yy-14*s)], fill=(90,70,50,200), width=3)
        else:
            d.rectangle([x-110*s,y-30*s,x+110*s,y+70*s], fill=(96,30,28,255), outline=(212,164,64,255), width=5)
    def scroll(self,x,y,s=1.0):
        d=self.d
        d.rectangle([x-120*s,y-42*s,x+120*s,y+42*s], fill=(236,222,188,255))
        d.ellipse([x-140*s,y-42*s,x-100*s,y+42*s], fill=(214,194,152,255))
        d.ellipse([x+100*s,y-42*s,x+140*s,y+42*s], fill=(214,194,152,255))
        d.ellipse([x-24*s,y+18*s,x+24*s,y+62*s], fill=(150,28,24,255))
    def finish(self, label=""):
        img = self.img.filter(ImageFilter.GaussianBlur(0.7))
        # brush strokes
        ov = Image.new("RGBA", img.size, (0,0,0,0)); od = ImageDraw.Draw(ov)
        r = self.rng
        for _ in range(2800):
            x,y = r.randint(0,img.width), r.randint(0,img.height); ln=r.randint(14,64); ang=r.uniform(-0.5,0.5)
            base = img.getpixel((min(x,img.width-1),min(y,img.height-1)))
            c = tuple(max(0,min(255,base[i]+r.randint(-38,38))) for i in range(3))+(r.randint(40,115),)
            od.line([(x,y),(x+ln*math.cos(ang),y+ln*math.sin(ang))], fill=c, width=r.randint(4,11))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        noise = Image.effect_noise((img.width//3,img.height//3), 30).resize(img.size).convert("L")
        img = Image.blend(img, Image.merge("RGB",(noise,noise,noise)), 0.08)
        # vignette
        vg = Image.new("L", img.size, 0); vd = ImageDraw.Draw(vg)
        vd.ellipse([-img.width*0.25,-img.height*0.25,img.width*1.25,img.height*1.25], fill=255)
        vg = vg.resize((img.width//4,img.height//4)).filter(ImageFilter.GaussianBlur(24)).resize(img.size)
        img = Image.composite(img, Image.new("RGB",img.size,(8,5,6)), vg)
        if label:
            d = ImageDraw.Draw(img); w,h = img.size
            d.rectangle([0,0,w,int(h*0.15)], fill=(150,10,10))
            try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(w*0.052))
            except Exception: font = ImageFont.load_default()
            d.text((w//2,int(h*0.075)), label, fill=(255,255,255), anchor="mm", font=font)
        return img

def elements(desc):
    d = desc.lower(); els = []
    rules = [("pillar","pillars"),("hourglass","hourglass"),("mirror","mirror"),("crowd","crowd"),
      ("candle","candles"),("chain","chain"),("leash","chain"),("gate","gate"),("door","gate"),
      ("river","river"),("table","table"),("throne","thrones"),("storm","storm"),("lighthouse","lighthouse"),
      ("tablet","tablets"),("puppet","puppet"),("scales","scales"),("crown","crown"),("mask","mask"),
      ("road","road"),("wall","wall"),("ledger","book"),("journal","book"),("parchment","scroll"),
      ("scroll","scroll"),("letter","scroll"),("banner","banners"),("mountain","mountain"),("cliff","mountain"),
      ("theater","theater"),("coin","coins"),("chisel","stone"),("statue","statue"),("chess","chess"),
      ("window","window"),("dam","dam"),("orb","orbs"),("cairn","cairn"),("brain","brain"),
      ("campfire","campfire"),("dog","dog"),("cart","cart"),("bread","bread"),("lantern","lantern"),
      ("tent","tent"),("rome","city"),("forest","trees"),("shears","chain"),("court","court"),
      ("prison","prison"),("clapping","hands"),("workshop","workshop"),("magnifying","magnifier"),
      ("musician","lyre"),("lyre","lyre"),("map","map"),("collar","collar"),("ribbon","ribbon"),
      ("portrait","portraits"),("gallery","portraits"),("shadow","shadow"),("curtain","curtains"),
      ("sea","sea"),("snow","snow"),("workshop","workshop"),("hill","hill"),("valley","hill")]
    for k,v in rules:
        if k in d and v not in els: els.append(v)
    return els

def render(desc, w, h, label=""):
    sc = Scene(desc + label, w, h); d = sc.d; r = sc.rng
    els = elements(desc); dl = desc.lower()
    pose = "stand"
    for k,p in [("kneeling","kneel"),("sitting","sit"),("writing","write"),("walking","walk"),
                ("raised","raise"),("cutting","cut"),("holding","hold"),("meditating","sit"),
                ("training","raise"),("building","hold"),("carrying","hold")]:
        if k in dl: pose = p
    if any(k in dl for k in ("hall","palace","court","gallery","theater","columns","marble","steps","room","doorway","workshop","courtyard")):
        sc.arch()
    if "fog" in dl or "mist" in dl: sc.fog()
    if "storm" in els or "rain" in dl or "wind" in dl: sc.storm()
    if "mountain" in els: sc.mountain()
    if "trees" in els: sc.trees()
    if "river" in els or "sea" in els: sc.river()
    cx = int(w*r.uniform(0.34,0.66))
    # background elements
    if "pillars" in els:
        n = 5 if "five" in dl else 4
        for i in range(n):
            x = int(w*(i+0.5)/n); lit = "fully lit" in dl or i == n//2
            d.rectangle([x-44,int(h*0.2),x+44,sc.horizon+40], fill=(120,104,84,255) if lit else (58,50,44,255))
            d.rectangle([x-58,int(h*0.16),x+58,int(h*0.2)], fill=(150,128,96,255) if lit else (74,64,54,255))
            if "candle" in dl: sc.candle(x, int(h*0.52), 0.9)
    if "gate" in els: sc.gate(cx, 1.05, open_=("open" in dl), light=("light behind" in dl))
    if "window" in els:
        d.rectangle([int(w*0.62),int(h*0.14),int(w*0.9),int(h*0.66)], fill=(40,52,78,255), outline=(96,68,38,255), width=12)
        d.line([(int(w*0.76),int(h*0.14)),(int(w*0.76),int(h*0.66))], fill=(96,68,38,255), width=8)
    if "thrones" in els:
        sc.throne(int(w*0.36),1.0,True)
        if "two" in dl or "row" in dl: sc.throne(int(w*0.64),1.0,False)
    if "table" in els: sc.table(cx, int(h*0.66), 1.0, 6 if "long" in dl else 4)
    if "crowd" in els: sc.crowd(15)
    if "theater" in els:
        for row in range(4):
            for i in range(9):
                x=int(w*(i+0.5)/9); y=int(h*(0.55+0.11*row))
                d.rounded_rectangle([x-52,y,x+52,y+64],12,fill=(96,26,30,240))
        sc.candle(cx,int(h*0.42),1.3)
    if "court" in els:
        for row in range(3):
            d.rectangle([int(w*0.08),int(h*(0.5+0.13*row)),int(w*0.92),int(h*(0.56+0.13*row))], fill=(70,58,46,255))
    if "portraits" in els:
        for i in range(5):
            x=int(w*(i+0.5)/5); y=int(h*0.34)
            d.rectangle([x-78,y-118,x+78,y+118], fill=(52,38,30,255), outline=(196,148,58,255), width=8)
            d.ellipse([x-34,y-74,x+34,y-6], fill=(170+r.randint(-40,40),130,96,255))
            d.polygon([(x-52,y+112),(x-28,y+4),(x+28,y+4),(x+52,y+112)], fill=(r.randint(40,110),r.randint(24,60),r.randint(24,60),255))
    if "city" in els:
        for i in range(11):
            x=int(w*i/10); bh=r.randint(int(h*0.18),int(h*0.42))
            d.rectangle([x-52,sc.horizon-bh,x+52,sc.horizon], fill=(66,54,48,255))
            d.polygon([(x-60,sc.horizon-bh),(x,sc.horizon-bh-54),(x+60,sc.horizon-bh)], fill=(110,44,34,255))
            for _ in range(4):
                wx,wy=x+r.randint(-36,20),sc.horizon-bh+r.randint(16,max(17,bh-40)); d.rectangle([wx,wy,wx+12,wy+18], fill=(246,198,96,220))
    if "tent" in els:
        d.polygon([(int(w*0.2),sc.horizon+60),(cx,int(h*0.2)),(cx,sc.horizon+60)], fill=(116,90,62,255))
        d.polygon([(cx,int(h*0.2)),(int(w*0.8),sc.horizon+60),(cx,sc.horizon+60)], fill=(76,58,40,255))
        d.line([(cx,int(h*0.2)),(cx,int(h*0.13))], fill=(60,42,26,255), width=7)
        d.polygon([(cx-70,sc.horizon+60),(cx,int(h*0.42)),(cx+70,sc.horizon+60)], fill=(246,190,90,255))
    if "lighthouse" in els:
        x=int(w*0.72)
        d.polygon([(x-52,sc.horizon+40),(x-30,int(h*0.24)),(x+30,int(h*0.24)),(x+52,sc.horizon+40)], fill=(210,200,185,255))
        for i in range(3): d.rectangle([x-46+i*6,int(h*(0.36+0.14*i)),x+46-i*6,int(h*(0.43+0.14*i))], fill=(150,28,24,255))
        d.polygon([(x,int(h*0.2)),(0,int(h*0.06)),(0,int(h*0.4))], fill=(252,224,150,90))
        sc.candle(x,int(h*0.17),1.2)
    if "wall" in els and "gate" not in els:
        for row in range(6):
            for i in range(9):
                x=int(w*i/8)+ (40 if row%2 else 0); y=int(h*0.34)+row*56
                d.rectangle([x-86,y,x+86,y+50], fill=(86+r.randint(-18,18),74,62,255), outline=(40,32,26,255), width=3)
    if "prison" in els:
        for i in range(9):
            x=int(w*(0.2+0.6*i/8)); d.rectangle([x-8,int(h*0.16),x+8,int(h*0.9)], fill=(30,30,36,255))
        d.rectangle([int(w*0.16),int(h*0.16),int(w*0.84),int(h*0.2)], fill=(30,30,36,255))
    if "road" in els:
        d.polygon([(int(w*0.44),sc.horizon),(int(w*0.56),sc.horizon),(int(w*0.86),h),(int(w*0.14),h)], fill=(96,82,64,255))
        d.line([(cx,sc.horizon),(cx,h)], fill=(226,200,150,200), width=5)
    if "hill" in els:
        d.polygon([(0,h),(int(w*0.5),int(h*0.58)),(w,h)], fill=(44,52,40,255))
    if "banners" in els:
        for i in range(5):
            x=int(w*(0.24+0.13*i)); top=int(h*0.3)-abs(i-2)*-26
            d.line([(x,top),(x,int(h*0.78))], fill=(70,48,28,255), width=7)
            d.polygon([(x,top),(x+118,top+30),(x,top+66)], fill=[(150,28,24,255),(196,148,58,255),(44,60,96,255),(96,30,60,255),(150,28,24,255)][i])
    if "curtains" in els:
        for side in (0,1):
            x0 = 0 if side==0 else int(w*0.82)
            for i in range(6):
                d.polygon([(x0+i*26,0),(x0+i*26+30,0),(x0+i*26+54+ (30 if side else -6),h),(x0+i*26+8,h)], fill=(110+i*7,22,28,235))
    if "shadow" in els:
        sx=int(w*0.68)
        d.polygon([(sx-84,h),(sx-44,int(h*0.26)),(sx+64,int(h*0.26)),(sx+120,h)], fill=(12,10,14,165))
        d.ellipse([sx-50,int(h*0.1),sx+50,int(h*0.28)], fill=(12,10,14,165))
    # figure (most cues) unless explicitly empty/no figure
    has_fig = not any(k in dl for k in ("no figure","empty theater","hourglass with","five stone pillars","mirror cracking","coins spilling","scales of","four stone gates","clapping hands","thirty small","parchment on a desk","open ledger","ledger now","river dam","two roads","dawn over rome","five pillars again","sealed letter","chess board","bronze statue","painted map","painted brain","folded parchment"))
    fx = cx
    if has_fig:
        scale = 0.82 if ("small figure" in dl or "child" in dl) else r.uniform(0.95,1.18)
        fx, base, s = sc.figure(int(w*r.uniform(0.3,0.68)), scale, pose)
    # foreground elements
    if "hourglass" in els: sc.hourglass(cx if not has_fig else int(w*0.74), int(h*0.56), 1.25)
    if "mirror" in els: sc.mirror(cx if not has_fig else int(w*0.72), int(h*0.5), 1.15, crack=("crack" in dl or "warped" in dl))
    if "candles" in els and "pillars" not in els:
        n = 30 if "thirty" in dl else (3 if "three" in dl else 1)
        if n > 3:
            for i in range(n): sc.candle(int(w*(0.08+0.84*(i%15)/14)), int(h*(0.66 if i<15 else 0.82)), 1.0)
        else:
            for i in range(n): sc.candle(int(w*0.7)+ (i-1)*90, int(h*0.72), 1.1)
    if "tablets" in els:
        for i in range(3):
            x=int(w*(0.34+0.16*i)); y=int(h*0.62)
            d.rounded_rectangle([x-62,y-150,x+62,y+90],26,fill=(104,92,78,255),outline=(196,148,58,255),width=5)
            for j in range(5): d.line([(x-38,y-100+j*34),(x+38,y-100+j*34)], fill=(50,42,34,255), width=5)
    if "chain" in els:
        broken = any(k in dl for k in ("broken","cutting","discarded","cut "))
        sc.chain(int(w*0.16),int(h*0.3),fx+40,int(h*0.62),broken=broken)
        if "shears" in dl:
            d.line([(fx+70,int(h*0.56)),(fx+150,int(h*0.68))], fill=(200,205,215,255), width=8)
            d.line([(fx+70,int(h*0.68)),(fx+150,int(h*0.56))], fill=(200,205,215,255), width=8)
            for i in range(14):
                x,y=fx+110+r.randint(-40,60),int(h*0.62)+r.randint(-50,50)
                d.line([(x,y),(x+r.randint(-22,22),y+r.randint(-22,22))], fill=(252,214,120,255), width=3)
    if "puppet" in els:
        for i in range(6):
            x=fx+(i-2.5)*54
            d.line([(x,-10),(fx+(i-2.5)*22,int(h*0.6))], fill=(236,222,188,220), width=3)
        d.rectangle([fx-130,int(h*0.08),fx+130,int(h*0.11)], fill=(96,64,34,255))
    if "scales" in els:
        x,y=cx,int(h*0.34)
        d.line([(x,y),(x,int(h*0.8))], fill=(196,148,58,255), width=12)
        d.line([(x-240,y+30),(x+240,y+30)], fill=(196,148,58,255), width=10)
        for dx,load in ((-240,"feather"),(240,"stone")):
            d.line([(x+dx,y+30),(x+dx-70,y+190)], fill=(220,200,160,255), width=4)
            d.line([(x+dx,y+30),(x+dx+70,y+190)], fill=(220,200,160,255), width=4)
            d.arc([x+dx-84,y+150,x+dx+84,y+250],0,180,fill=(196,148,58,255),width=9)
            if load=="feather": d.polygon([(x+dx-8,y+190),(x+dx+44,y+96),(x+dx+8,y+196)], fill=(240,240,235,255))
            else: d.ellipse([x+dx-46,y+140,x+dx+46,y+200], fill=(92,86,80,255))
    if "crown" in els:
        x,y=fx,int(h*0.2)
        d.polygon([(x-86,y+52),(x-86,y-40),(x-42,y+8),(x,y-66),(x+42,y+8),(x+86,y-40),(x+86,y+52)], fill=(226,178,80,255), outline=(150,104,30,255))
    if "mask" in els:
        x,y=int(w*0.7),int(h*0.52)
        d.ellipse([x-72,y-104,x+72,y+104], fill=(240,232,214,255), outline=(150,120,70,255), width=6)
        d.arc([x-44,y-44,x-8,y-8],0,180,fill=(40,32,26,255),width=7)
        d.arc([x+8,y-44,x+44,y-8],0,180,fill=(40,32,26,255),width=7)
        d.arc([x-40,y+18,x+40,y+76],15,165,fill=(150,28,24,255),width=8)
    if "coins" in els:
        for i in range(46):
            x=cx+r.randint(-300,300); y=int(h*0.8)+r.randint(-30,90)-abs(x-cx)//6
            d.ellipse([x-26,y-10,x+26,y+10], fill=(226,178,80,255), outline=(150,104,30,255), width=3)
    if "stone" in els or "cairn" in els:
        x=cx
        for i in range(6):
            ww=150-i*20; y=int(h*0.86)-i*46
            d.rounded_rectangle([x-ww,y-42,x+ww,y],16,fill=(96-i*6,88-i*5,78-i*4,255),outline=(44,38,32,255),width=3)
        if "chisel" in dl:
            d.line([(x+60,int(h*0.5)),(x+170,int(h*0.34))], fill=(200,205,215,255), width=13)
            for i in range(16):
                sx,sy=x+40+r.randint(-30,50),int(h*0.54)+r.randint(-40,30)
                d.line([(sx,sy),(sx+r.randint(-26,26),sy+r.randint(-26,26))], fill=(252,214,120,255), width=3)
    if "statue" in els:
        x,y=cx,int(h*0.48)
        d.ellipse([x-110,y-190,x+110,y+90], fill=(140,104,62,255))
        d.polygon([(x+70,y-70),(x+150,y-16),(x+66,y+6)], fill=(140,104,62,255))
        d.ellipse([x+18,y-108,x+62,y-72], fill=(70,50,30,255))
        d.rectangle([x-150,y+90,x+150,y+220], fill=(96,74,48,255))
    if "chess" in els:
        x,y=cx,int(h*0.66); cell=54
        for rr in range(4):
            for cc in range(8):
                c=(232,220,196,255) if (rr+cc)%2 else (44,34,30,255)
                d.polygon([(x+(cc-4)*cell+rr*16,y+rr*34),(x+(cc-3)*cell+rr*16,y+rr*34),(x+(cc-3)*cell+(rr+1)*16,y+(rr+1)*34),(x+(cc-4)*cell+(rr+1)*16,y+(rr+1)*34)], fill=c)
        for dx,hh in ((-150,120),(-40,170),(90,140)):
            d.polygon([(x+dx-30,y+30),(x+dx,y-hh),(x+dx+30,y+30)], fill=(30,24,22,255))
            d.ellipse([x+dx-20,y-hh-34,x+dx+20,y-hh+6], fill=(30,24,22,255))
    if "book" in els:
        if not has_fig: sc.table(cx,int(h*0.76),1.15,0)
        sc.book(cx if not has_fig else int(w*0.72), int(h*0.68), 1.15, open_=("closing" not in dl))
    if "scroll" in els:
        if not has_fig: sc.table(cx,int(h*0.74),1.1,0)
        sc.scroll(cx if not has_fig else int(w*0.72), int(h*0.66), 1.1)
    if "map" in els:
        d.rectangle([int(w*0.14),int(h*0.18),int(w*0.86),int(h*0.78)], fill=(224,206,168,255), outline=(120,90,52,255), width=8)
        d.polygon([(int(w*0.14),int(h*0.18)),(int(w*0.5),int(h*0.18)),(int(w*0.44),int(h*0.78)),(int(w*0.14),int(h*0.78))], fill=(150,44,38,220))
        d.polygon([(int(w*0.5),int(h*0.18)),(int(w*0.86),int(h*0.18)),(int(w*0.86),int(h*0.78)),(int(w*0.44),int(h*0.78))], fill=(196,148,58,220))
        for i in range(8):
            x=r.randint(int(w*0.18),int(w*0.82)); y=r.randint(int(h*0.24),int(h*0.72))
            d.ellipse([x-8,y-8,x+8,y+8], fill=(60,44,30,255))
    if "orbs" in els:
        for i in range(9):
            x=int(w*(0.2+0.6*r.random())); y=int(h*(0.24+0.4*r.random())); rad=r.randint(22,58)
            d.ellipse([x-rad,y-rad,x+rad,y+rad], fill=(252,214,120,r.randint(70,170)))
    if "campfire" in els:
        x,y=cx,int(h*0.8)
        for i in range(7):
            d.line([(x-90+i*28,y+40),(x,y-30)], fill=(84,54,30,255), width=13)
        for rad,c in ((86,(220,90,30,190)),(58,(246,150,50,220)),(32,(252,214,120,255))):
            d.polygon([(x-rad,y+34),(x,y-rad*1.7),(x+rad,y+34)], fill=c)
        sc.crowd(7,int(h*0.72))
    if "dog" in els:
        x,y=int(w*0.72),int(h*0.82)
        d.ellipse([x-110,y-70,x+90,y+30], fill=(110,80,52,255))
        d.ellipse([x+64,y-128,x+152,y-40], fill=(126,94,60,255))
        d.polygon([(x+84,y-120),(x+66,y-176),(x+116,y-132)], fill=(90,64,40,255))
        for dx in (-76,-30,44,78): d.rectangle([x+dx-13,y+16,x+dx+13,y+96], fill=(96,70,46,255))
        d.line([(x-104,y-56),(x-168,y-116)], fill=(110,80,52,255), width=15)
    if "cart" in els:
        x,y=int(w*0.66),int(h*0.72)
        d.rectangle([x-170,y-150,x+170,y-30], fill=(104,70,40,255))
        for i in range(8): d.ellipse([x-150+i*40,y-196+r.randint(0,30),x-104+i*40,y-140+r.randint(0,20)], fill=(150,116,72,255))
        for dx in (-110,110):
            d.ellipse([x+dx-56,y-30,x+dx+56,y+82], outline=(70,46,26,255), width=13)
            d.line([(x+dx-52,y+26),(x+dx+52,y+26)], fill=(70,46,26,255), width=7)
            d.line([(x+dx,y-26),(x+dx,y+78)], fill=(70,46,26,255), width=7)
    if "bread" in els:
        x,y=cx,int(h*0.7)
        d.ellipse([x-170,y-72,x+170,y+72], fill=(196,138,72,255))
        for i in range(4): d.arc([x-120+i*62,y-52,x-40+i*62,y+8],200,330,fill=(140,92,44,255),width=8)
    if "lantern" in els:
        x,y=int(w*0.7),int(h*0.58)
        d.rectangle([x-52,y-92,x+52,y+92], outline=(40,34,30,255), width=10)
        d.rectangle([x-38,y-78,x+38,y+78], fill=(252,204,104,235))
        d.arc([x-38,y-150,x+38,y-72],180,360,fill=(40,34,30,255),width=8)
        sc.candle(x,y+30,0.9)
    if "dam" in els:
        d.rectangle([int(w*0.1),int(h*0.44),int(w*0.9),int(h*0.62)], fill=(96,88,80,255))
        for i in range(10): d.line([(int(w*(0.14+0.08*i)),int(h*0.44)),(int(w*(0.14+0.08*i)),int(h*0.62))], fill=(56,50,46,255), width=5)
        d.rectangle([0,int(h*0.34),w,int(h*0.44)], fill=(44,84,110,235))
    if "brain" in els:
        x,y=cx,int(h*0.46)
        for side in (-1,1):
            for i in range(9):
                ang=i/9*math.tau; bx=x+side*86+math.cos(ang)*62; by=y+math.sin(ang)*74
                d.ellipse([bx-64,by-50,bx+64,by+50], fill=(196,132,128,255), outline=(140,84,84,255), width=5)
        d.line([(x,y-128),(x,y+128)], fill=(120,66,66,255), width=7)
        sc.chain(x-220,y-140,x+220,y+120,broken=True)
    if "hands" in els:
        for i in range(8):
            x=int(w*(0.14+0.1*i)); y=int(h*0.94)- (0 if i%2 else 46)
            d.polygon([(x-30,y),(x-26,y-150),(x+26,y-150),(x+30,y)], fill=(176,132,96,245))
            d.ellipse([x-36,y-196,x+36,y-118], fill=(196,150,110,245))
            for f in range(4): d.line([(x-24+f*16,y-186),(x-30+f*20,y-252)], fill=(196,150,110,255), width=14)
    if "magnifier" in els:
        x,y=int(w*0.68),int(h*0.44)
        d.ellipse([x-130,y-130,x+130,y+130], fill=(190,210,225,90), outline=(196,148,58,255), width=16)
        d.line([(x+92,y+92),(x+230,y+250)], fill=(96,64,34,255), width=30)
        d.ellipse([x-46,y-70,x+46,y+22], fill=(196,150,110,230))
    if "lyre" in els:
        x,y=int(w*0.7),int(h*0.6)
        d.arc([x-92,y-130,x+92,y+130],300,240,fill=(196,148,58,255),width=15)
        d.line([(x-84,y-92),(x+84,y-92)], fill=(196,148,58,255), width=12)
        for i in range(5): d.line([(x-56+i*28,y-92),(x-40+i*20,y+96)], fill=(240,230,205,255), width=3)
    if "collar" in els:
        d.arc([fx-92,int(h*0.34),fx+92,int(h*0.56)],20,160,fill=(226,178,80,255),width=24)
    if "ribbon" in els:
        d.rectangle([fx-70,int(h*0.36),fx+70,int(h*0.41)], fill=(226,178,80,255))
        d.polygon([(fx+70,int(h*0.36)),(fx+170,int(h*0.3)),(fx+150,int(h*0.48)),(fx+70,int(h*0.41))], fill=(196,148,58,255))
    if "workshop" in els:
        sc.table(cx,int(h*0.7),1.1,0)
        for i,dx in enumerate((-200,-90,30,150)):
            d.line([(cx+dx,int(h*0.68)),(cx+dx+70,int(h*0.56))], fill=(190,195,205,255), width=10)
            d.ellipse([cx+dx+52,int(h*0.52),cx+dx+92,int(h*0.6)], fill=(120,84,48,255))
    if "snow" in els:
        for i in range(240):
            x,y=r.randint(0,w),r.randint(0,h); rad=r.randint(2,6)
            d.ellipse([x-rad,y-rad,x+rad,y+rad], fill=(245,248,252,r.randint(120,240)))
    if "sea" in els and "river" not in els: sc.river()
    return sc.finish(label), els

def main():
    cues = re.findall(r"\[STILL (\d+): ([^\]]+)\]", (H/"script.md").read_text())
    assert len(cues) == 84, len(cues)
    manifest, seen = [], []
    def ham(a,b): return bin(int(a,16)^int(b,16)).count("1")
    def unique(desc,w,h,label=""):
        for salt in range(60):
            img, els = render(desc if salt==0 else f"{desc} variant{salt}", w*2//3, h*2//3, label)
            img = img.resize((w, h), Image.LANCZOS)
            buf = io.BytesIO(); img.save(buf, format="JPEG", quality=90); buf.seek(0)
            ph = dhash(Image.open(buf))
            if all(ham(ph,x) > 10 for x in seen):
                seen.append(ph); return img, els, ph, salt
        raise SystemExit(f"SEND_BACK no unique still: {desc}")
    for num, desc in cues:
        img, els, ph, salt = unique(desc, 1920, 1080)
        f = OUT/f"still-{int(num):02d}.jpg"; img.save(f, quality=90)
        manifest.append({"id":f"still-{int(num):02d}","path":f"stills/{f.name}","cue":int(num),
          "desc":desc,"elements":els,"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),
          "phash":dhash(Image.open(f)),"placeholder":False,"style":"own-tool painted chiaroscuro, cue-specific scene, no name tag","salt":salt})
    for i,label in enumerate(["DO NOTHING FIRST","CUT THE LEASH","STAY QUIET. WIN."],1):
        desc = ["painted philosopher finger raised silent hall red banners",
                "gold chain cutting shears sparks dark palace",
                "quiet philosopher at table crowd turning away"][i-1]
        img, els, ph, salt = unique(desc, 1080, 1920, label)
        f = OUT/f"short-{i}-thumb.jpg"; img.save(f, quality=90)
        manifest.append({"id":f"short-{i}-thumb","path":f"stills/{f.name}","cue":f"short{i}",
          "desc":desc,"elements":els,"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),
          "phash":dhash(Image.open(f)),"placeholder":False,"style":"own-tool painted, lane red top-band command","salt":salt})
    (H/"manifest.json").write_text(json.dumps({"episode":"EP01-approval","assets":manifest,
      "captions":"owner law: 1 line bottom 60 word-for-word never ahead (lane phrase-chunk superseded)"},indent=2))
    # contact sheets 4x (21+ thumbs) for FIT inspection
    thumbs = [Image.open(H/m["path"]).resize((384,216)) if "short" not in m["id"] else Image.open(H/m["path"]).resize((216,384)) for m in manifest]
    for sheet in range(4):
        batch = thumbs[sheet*21:(sheet+1)*21]
        cs = Image.new("RGB",(384*3,216*7),(10,10,10))
        for j,t in enumerate(batch): cs.paste(t,((j%3)*384,(j//3)*216))
        cs.save(OUT/f"contact-{sheet+1}.jpg",quality=85)
    print(json.dumps({"stills":84,"short_thumbs":3,"unique_sha256":len({m['sha256'] for m in manifest}),
      "min_hamming":min(ham(a['phash'],b['phash']) for i,a in enumerate(manifest) for b in manifest[i+1:])}))
if __name__ == "__main__": main()
