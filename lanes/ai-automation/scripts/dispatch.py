#!/usr/bin/env python3
"""Dispatch E93/E96/E97/E121 only if packet gates PASS, else SEND_BACK
hold (no render, no upload). --check-only prints verdicts (scheduled
run); without it, PASS packets render+judge-wait locally/in Actions."""
import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import gates
EPISODES=["E93","E96","E97","E121"]
def main():
 base=Path(__file__).parent.parent
 ledger=json.loads((base/"registry/dedupe-ledger.json").read_text())
 check_only="--check-only" in sys.argv; results=[]
 for ep in EPISODES:
  pf=base/f"packets/{ep.lower()}.json"
  if not pf.exists():
   results.append({"episode_id":ep,"verdict":"SEND_BACK","failed":["packet_missing"]}); continue
  p=json.loads(pf.read_text()); v,res=gates.verdict(p,ledger)
  rec={"episode_id":ep,"verdict":v,"passed":sum(x["pass"] for x in res),"total":len(res),
   "failed":[x["gate"] for x in res if not x["pass"]]}
  if v=="PASS" and not check_only:
   r=subprocess.run([sys.executable,str(base/"scripts/render.py"),str(pf),str(base/f"out/{ep}")])
   rec["render_rc"]=r.returncode
   rec["next"]="fresh 3-judge >90 every part on final hash, then upload private+12h + Studio finish"
  elif v!="PASS":
   rec["next"]="SEND_BACK hold: fix failed gates, re-dispatch; no render/upload"
  results.append(rec); print(json.dumps(rec))
 print(json.dumps({"dispatch":"2026-12-30T03:05 America/New_York","episodes":results,
  "pass":sum(r["verdict"]=="PASS" for r in results),"total":len(results)}))
if __name__=="__main__": main()
