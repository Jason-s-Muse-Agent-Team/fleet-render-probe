#!/usr/bin/env python3
"""Private + publishAt+12h checker upload, then Studio finish route.
Refuses unless: packet gates PASS, judge-verdict PASS bound to file
sha256, dedupe ledger has no video_id for episode/title/topic.
Records ledger entry after upload. Preflight: names only, no values."""
import hashlib,json,os,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import gates
REQUIRED=["YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN"]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def studio_packet(packet,video_id,publish_at):
 return {"route":"studio","team":"named Studio team","episode_id":packet["episode_id"],
  "video_id":video_id,"privacy":"private","publish_at":publish_at,
  "steps":["apply thumbnail JPG <2MB","playlist: "+str(packet["studio_finish"]["playlist"]),
   "own chapters, automatic OFF","tags","AI tag YES","end screens: "+str(packet["studio_finish"]["end_screens"])],
  "thumbnail":packet["thumbnail"],"chapters":packet["studio_finish"]["chapters"],
  "tags":packet["tags"],"facebook_promo_after_public":True}
def main():
 packet=json.loads(Path(sys.argv[1]).read_text()); video=sys.argv[2]
 ledger_path=Path(sys.argv[3]) if len(sys.argv)>3 else Path("registry/dedupe-ledger.json")
 ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {"entries":[]}
 publish_at=(datetime.now(timezone.utc)+timedelta(hours=12)).isoformat().replace("+00:00","Z")
 missing=[k for k in REQUIRED if not os.environ.get(k)]
 if "--preflight" in sys.argv:
  print(json.dumps({"mode":"preflight","upload":"skipped","privacy":"private","publish_after_hours":12,
   "missing_secrets":missing,"studio_finish":studio_packet(packet,None,publish_at)})); return
 v,res=gates.verdict(packet,ledger)
 if v!="PASS": sys.exit("SEND_BACK packet gates: "+",".join(x["gate"] for x in res if not x["pass"]))
 out=Path(video).parent; jv=json.loads((out/"judge-verdict.json").read_text())
 if jv.get("verdict")!="PASS" or jv.get("final_sha256")!=sha(video):
  sys.exit("SEND_BACK judge_not_pass_or_stale_hash")
 if missing: sys.exit(f"SEND_BACK missing secrets (names only): {missing}")
 from google.oauth2.credentials import Credentials
 from googleapiclient.discovery import build
 from googleapiclient.http import MediaFileUpload
 creds=Credentials(None,refresh_token=os.environ["YT_REFRESH_TOKEN"],client_id=os.environ["YT_CLIENT_ID"],
  client_secret=os.environ["YT_CLIENT_SECRET"],token_uri="https://oauth2.googleapis.com/token")
 yt=build("youtube","v3",credentials=creds)
 body={"snippet":{"title":packet["title"],"description":packet["description"],"tags":packet["tags"],"categoryId":"28"},
  "status":{"privacyStatus":"private","publishAt":publish_at,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
 resp=yt.videos().insert(part="snippet,status",body=body,media_body=MediaFileUpload(video,resumable=True)).execute()
 entry={"episode_id":packet["episode_id"],"title":packet["title"],"topic":packet["topic"],
  "video_id":resp["id"],"final_sha256":sha(video),
  "clip_hashes":[x["sha256"] for x in packet["fit_pieces"]],"publish_at":publish_at}
 ledger["entries"].append(entry); ledger_path.write_text(json.dumps(ledger,indent=1))
 sp=studio_packet(packet,resp["id"],publish_at)
 (out/"studio-finish.json").write_text(json.dumps(sp,indent=1))
 print(json.dumps({"video_id":resp["id"],"privacy":"private","publish_at":publish_at,
  "watch":f"https://youtu.be/{resp['id']}","studio_finish":"studio-finish.json","ledger_recorded":True}))
if __name__=="__main__": main()
