#!/usr/bin/env python3
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from no_repeat_gate import check

def img(p, seed):
    im = Image.new("RGB", (180, 120), (seed * 37 % 255, seed * 91 % 255, seed * 53 % 255))
    d = ImageDraw.Draw(im)
    d.ellipse([seed * 13 % 100, seed * 7 % 60, seed * 13 % 100 + 60, seed * 7 % 60 + 50], fill=(255 - seed * 20 % 255, 200, 40))
    d.rectangle([0, seed * 11 % 100, 180, seed * 11 % 100 + 8], fill=(10, 10, 10))
    im.save(p)

def run(tmp, assets, branding=None):
    m = Path(tmp) / "manifest.json"
    m.write_text(json.dumps({"assets": assets, "branding_sha256": branding or []}))
    return check(m)

tmp = tempfile.mkdtemp(); results = []
try:
    for i in range(4): img(Path(tmp) / f"a{i}.png", i + 1)
    shutil.copy(Path(tmp) / "a0.png", Path(tmp) / "dup.png")
    # near-dupe: same image, 1px noise
    im = Image.open(Path(tmp) / "a1.png"); im.putpixel((0, 0), (1, 2, 3)); im.save(Path(tmp) / "near.png")
    cases = [
        ("distinct PASS", run(tmp, [{"id": f"a{i}", "path": f"a{i}.png"} for i in range(4)])["verdict"] == "PASS"),
        ("exact repeat SEND_BACK", run(tmp, [{"id": "a0", "path": "a0.png"}, {"id": "d", "path": "dup.png"}])["verdict"] == "SEND_BACK"),
        ("perceptual near SEND_BACK", run(tmp, [{"id": "a1", "path": "a1.png"}, {"id": "n", "path": "near.png"}])["verdict"] == "SEND_BACK"),
        ("missing file SEND_BACK", run(tmp, [{"id": "x", "path": "nope.png"}])["verdict"] == "SEND_BACK"),
        ("empty manifest SEND_BACK", run(tmp, [])["verdict"] == "SEND_BACK"),
        ("wrong declared sha SEND_BACK", run(tmp, [{"id": "a0", "path": "a0.png", "sha256": "0" * 64}])["verdict"] == "SEND_BACK"),
    ]
    # CLI exit codes
    m = Path(tmp) / "manifest.json"; m.write_text(json.dumps({"assets": [{"id": "a0", "path": "a0.png"}, {"id": "d", "path": "dup.png"}]}))
    rc = subprocess.run([sys.executable, str(Path(__file__).parent / "no_repeat_gate.py"), str(m)], capture_output=True).returncode
    cases.append(("CLI repeat exit=2", rc == 2))
    for name, ok in cases:
        print(f"{'PASS' if ok else 'FAIL'}: {name}"); results.append(ok)
    print(f"{sum(results)}/{len(results)} tests passed")
    sys.exit(0 if all(results) else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
