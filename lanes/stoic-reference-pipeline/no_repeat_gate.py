#!/usr/bin/env python3
"""NO-REPEAT gate (owner 2026-12-29): no repeated footage/still/frame in same long.
Fail-closed: missing file/hash, exact sha256 dup, or perceptual near-match => SEND_BACK (exit 2).
Manifest JSON: {"assets":[{"id":..,"path":..,"sha256":opt,"phash":opt}], "branding_sha256":[...]}
Paths relative to manifest dir. Declared branding sha256s are the only exclusion.
"""
import hashlib, json, sys
from pathlib import Path

HAMMING_MAX = 6  # of 64 bits (~10%)

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def dhash(p: Path) -> str:
    from PIL import Image
    img = Image.open(p).convert("L").resize((9, 8))
    px = list(img.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return f"{bits:016x}"

def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")

def check(manifest_path) -> dict:
    mp = Path(manifest_path); base = mp.parent
    data = json.loads(mp.read_text())
    assets = data.get("assets")
    if not assets:
        return {"verdict": "SEND_BACK", "reason": "no assets in manifest (fail-closed)", "checked": 0}
    branding = set(data.get("branding_sha256", []))
    seen_sha, seen_ph, errors = {}, [], []
    for a in assets:
        aid, rel = a.get("id"), a.get("path")
        if not aid or not rel:
            errors.append(f"asset missing id/path: {a}"); continue
        p = base / rel
        if not p.is_file():
            errors.append(f"{aid}: missing file {rel}"); continue
        sha = sha256_file(p)
        if a.get("sha256") and a["sha256"] != sha:
            errors.append(f"{aid}: declared sha256 != actual"); continue
        if sha in branding:
            continue
        if sha in seen_sha:
            errors.append(f"{aid}: exact sha256 repeat of {seen_sha[sha]}"); continue
        try:
            ph = dhash(p)
        except Exception as e:
            errors.append(f"{aid}: perceptual hash failed ({e}) fail-closed"); continue
        if a.get("phash") and a["phash"] != ph:
            errors.append(f"{aid}: declared phash != actual"); continue
        for oid, oph in seen_ph:
            if hamming(ph, oph) <= HAMMING_MAX:
                errors.append(f"{aid}: perceptual near-repeat of {oid} (hamming {hamming(ph,oph)}/{64})")
        seen_sha[sha] = aid; seen_ph.append((aid, ph))
    verdict = "SEND_BACK" if errors else "PASS"
    return {"verdict": verdict, "checked": len(assets), "unique_sha256": len(seen_sha),
            "unique_phash": len(seen_ph), "errors": errors}

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: no_repeat_gate.py <asset-manifest.json>"); sys.exit(2)
    r = check(sys.argv[1]); print(json.dumps(r, indent=2))
    sys.exit(0 if r["verdict"] == "PASS" else 2)
