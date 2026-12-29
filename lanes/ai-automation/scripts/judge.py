#!/usr/bin/env python3
"""Fresh 3-judge gate bound to final file sha256. Rebuild = new hash =
old scores invalid. PASS only: 3 distinct judges, judged_at after
render manifest mtime, every judge >90 every part (90=SEND_BACK)."""
import hashlib,json,sys
from pathlib import Path
PARTS=["thumbnail","title","script","voice","visuals","captions","audio","edit","metadata","shorts","overall"]
def evaluate(manifest,judges):
 fails=[]
 final_sha=manifest.get("final_sha256")
 if judges.get("final_sha256")!=final_sha: fails.append("stale_hash_rebuild_invalidates_qc")
 if not judges.get("judged_at") or judges["judged_at"]<manifest.get("rendered_at",""):
  fails.append("judge_not_fresh_after_render")
 js=judges.get("judges",[])
 if len(js)!=3 or len({j.get("name") for j in js})!=3: fails.append("need_3_distinct_judges")
 for j in js:
  for part in PARTS:
   if (j.get("scores",{}).get(part) or 0)<=90:
    fails.append(f"{j.get('name')}:{part}={j.get('scores',{}).get(part)}")
 return ("PASS" if not fails else "SEND_BACK"),fails
def main():
 out=Path(sys.argv[1]); manifest=json.loads((out/"manifest.json").read_text())
 import datetime
 manifest.setdefault("rendered_at",datetime.datetime.fromtimestamp((out/"manifest.json").stat().st_mtime,datetime.timezone.utc).isoformat())
 judges=json.loads(Path(sys.argv[2]).read_text())
 v,fails=evaluate(manifest,judges)
 rec={"episode_id":manifest["episode_id"],"final_sha256":manifest["final_sha256"],"verdict":v,"fails":fails,"judges":[j.get("name") for j in judges.get("judges",[])]}
 (out/"judge-verdict.json").write_text(json.dumps(rec,indent=1)); print(json.dumps(rec))
 sys.exit(0 if v=="PASS" else 1)
if __name__=="__main__": main()
