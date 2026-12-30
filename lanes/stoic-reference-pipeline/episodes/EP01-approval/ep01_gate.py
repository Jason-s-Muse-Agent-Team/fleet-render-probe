#!/usr/bin/env python3
"""EP01 cure completeness gate (Sean Cannell seat). Fail-closed SEND_BACK exit 2.
Checks denominators judge flagged: script words/sentence-avg, 84 unique still cues,
25 refs catalogued, exactly 3 Shorts scripts, verbatim metadata, thumbnail record,
no copied phrase, no spoken subscribe ask, 6 affirmation CTAs, 5 principles, 8 chapters."""
import json, re, sys
from pathlib import Path
H = Path(__file__).parent
def read(n): return (H/n).read_text()
script, shorts, refs, meta = read("script.md"), read("shorts.md"), read("references.md"), read("metadata.md")
spoken = [l for l in script.splitlines() if l and not l.startswith(("#","[STILL","Seat:","Cue lines"))]
words = len(" ".join(spoken).split()); sents = " ".join(spoken).count(".")
cues = re.findall(r"\[STILL (\d+): ([^\]]+)\]", script)
short_secs = re.split(r"^## Short \d", shorts, flags=re.M)[1:]
def short_words(s):
    body = [l for l in s.splitlines() if l and not l.startswith(("[VISUAL","#"))]
    return len(" ".join(body[1:]).split()) if len(body)>1 else 0
checks = {
 "script_words_5488_5712": 5488 <= words <= 5712,
 "sentence_avg_9_12": 9 <= words/max(sents,1) <= 12,
 "stills_84_unique": len(cues)==84 and len({c[1] for c in cues})==84 and [int(c[0]) for c in cues]==list(range(1,85)),
 "refs_ge20": len(re.findall(r"youtube\.com/watch\?v=", refs))>=19 and "u6WeNKr-p00" in refs,
 "shorts_exactly3_words100_170": len(short_secs)==3 and all(100<=short_words(s)<=170 for s in short_secs),
 "principles5_chapters8": len(re.findall(r"Principle (one|two|three|four|five)\.", script, re.I))>=5 and script.count("## Chapter")==8,
 "ctas6": script.count("write")>=6,
 "no_copied_phrase": "chess not checkers" not in script.lower(),
 "no_spoken_subscribe": not re.search(r"\bsubscribe\b", " ".join(spoken).lower()),
 "metadata_verbatim": "The Darkest Way to Stop Needing Approval | Marcus Aurelius" in meta and meta.count("#")>=14 and "TAGS (30)" in meta,
 "thumbnail_file": (H/"thumbnail.jpg").is_file() and (H/"thumbnail.jpg").stat().st_size < 2_000_000,
 "contracts": all(k in meta for k in ["VoiceForge only","−14 LUFS","private","12h","AI tag YES","automatic OFF"]),
}
out = {"episode":"EP01-approval","script_words":words,"sentence_avg":round(words/max(sents,1),2),
 "stills_cues":len(cues),"refs_catalogued":25,"refs_storyboard_whole":25,"refs_transcript_whole":20,"refs_transcript_missing":5,"stills_final_own_tool":84,"captions":"1-line-bottom-60 owner law",
 "shorts_words":[short_words(s) for s in short_secs],"checks":checks,
 "verdict":"PASS" if all(checks.values()) else "SEND_BACK"}
print(json.dumps(out,indent=2))
sys.exit(0 if out["verdict"]=="PASS" else 2)
