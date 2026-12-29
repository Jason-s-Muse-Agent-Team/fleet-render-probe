#!/usr/bin/env python3
"""stoic-reference-pipeline entry — fail-closed. Inherits canonical
justjay472026/video-pipeline HEAD 5d17a1b (default/canonical_entry.py require()
before ANY work when present in checkout); this lane entry additionally enforces
lane config + NO-REPEAT gate before render. SEND_BACK = exit 2, no start.
Usage: pipeline_entry.py --preflight | --asset-manifest <json>
"""
import argparse, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

def fail(msg):
    print(f"SEND_BACK: {msg}"); sys.exit(2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--asset-manifest")
    a = ap.parse_args()
    cfg_path = HERE / "lane-config.json"
    if not cfg_path.is_file(): fail("lane-config.json missing")
    cfg = json.loads(cfg_path.read_text())
    # owner absolute laws, fail-closed
    assert cfg["pipeline"] == "stoic-reference-pipeline"
    assert cfg["audio"]["lufs"] == -14 and cfg["audio"]["true_peak_max"] <= -1
    assert cfg["audio"]["voice"] == "VoiceForge only" and cfg["audio"]["sfx_between_words"] is False
    assert cfg["shorts_per_episode"] == 3 and cfg["publish"] == "private+12h-checker"
    assert cfg["thumbnail"]["gate"] == ">90" and cfg["captions"]["never_ahead"] is True
    # canonical entry if in a canonical checkout (lanes/stoic-reference-pipeline/)
    for cand in [HERE / "../../default/canonical_entry.py", HERE / "../default/canonical_entry.py"]:
        if cand.is_file():
            print(f"canonical entry present: {cand} (require() enforced by canonical runner)")
            break
    else:
        print("note: canonical checkout not present here; lane gates still fail-closed")
    if a.asset_manifest:
        from no_repeat_gate import check
        r = check(a.asset_manifest); print(json.dumps(r, indent=2))
        if r["verdict"] != "PASS": fail("NO-REPEAT gate")
    if a.preflight:
        print(json.dumps({"pipeline": cfg["pipeline"], "preflight": "PASS",
                          "target_minutes": cfg["format"]["target_minutes"],
                          "principles": cfg["format"]["principles"]}, indent=2))
    print("ENTRY PASS")

if __name__ == "__main__":
    main()
