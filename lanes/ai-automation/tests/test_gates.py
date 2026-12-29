import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/"scripts"))
import gates,judge
BASE=json.loads((Path(__file__).parent.parent/"packets/preflight-example.json").read_text())
LED={"entries":[]}
def v(p,led=None): return {x["gate"]:x["pass"] for x in gates.check(p,led or LED)}
class Gates(unittest.TestCase):
 def test_example_passes_all(self): self.assertTrue(all(v(BASE).values()),v(BASE))
 def test_thumb_90_fails(self):
  p=copy.deepcopy(BASE);p["thumbnail"]["score"]=90;self.assertFalse(v(p)["thumbnail_gt90"])
 def test_script_before_thumb_fails(self):
  p=copy.deepcopy(BASE);p["script_started_at"]="2026-12-29T09:00:00Z";self.assertFalse(v(p)["thumbnail_before_script"])
 def test_dedupe_title_fails(self):
  self.assertFalse(v(BASE,{"entries":[{"title":BASE["title"],"topic":"x","episode_id":"E1","video_id":"abc"}]})["dedupe_ledger_no_repeat"])
 def test_caption_mismatch_fails(self):
  p=copy.deepcopy(BASE);p["captions_text"]+=" extra";self.assertFalse(v(p)["captions_word_for_word"])
 def test_caption_size_fails(self):
  p=copy.deepcopy(BASE);p["captions"]["font_size"]=36;self.assertFalse(v(p)["captions_1line_bottom_60"])
 def test_direct_tts_and_generic_voice_fail(self):
  p=copy.deepcopy(BASE);p["tts_engine"]="gemini-direct";self.assertFalse(v(p)["tts_voiceforge_only"])
  p=copy.deepcopy(BASE);p["voice_id"]="generic";self.assertFalse(v(p)["voice_named_not_generic"])
 def test_paid_or_no_rotate_fails(self):
  p=copy.deepcopy(BASE);p["voiceforge"]["cost_usd"]=5;self.assertFalse(v(p)["voiceforge_rotate_least_used_0usd"])
 def test_sfx_fails(self):
  p=copy.deepcopy(BASE);p["sfx_between_words"]=[{"at_s":1}];self.assertFalse(v(p)["no_sfx_between_words"])
 def test_fit_missing_low_uncredited_reused_fail(self):
  p=copy.deepcopy(BASE);p["fit_pieces"]=[];self.assertFalse(v(p)["fit_pieces_exact_gt90_credited"])
  p=copy.deepcopy(BASE);p["fit_pieces"][0]["fit_score"]=90;self.assertFalse(v(p)["fit_pieces_exact_gt90_credited"])
  p=copy.deepcopy(BASE);p["fit_pieces"].append(dict(p["fit_pieces"][0]));self.assertFalse(v(p)["fit_no_reused_clip_hash"])
 def test_shorts_fail(self):
  p=copy.deepcopy(BASE);p["shorts"]=p["shorts"][:2];self.assertFalse(v(p)["exactly_3_standalone_shorts_sentence_boundaries"])
  p=copy.deepcopy(BASE);p["shorts"][0]["script"]="Too short.";self.assertFalse(v(p)["exactly_3_standalone_shorts_sentence_boundaries"])
 def test_gate90_90_fails(self):
  p=copy.deepcopy(BASE);p["gate90"]["voice"]=90;self.assertFalse(v(p)["gate90_every_part_gt90"])
 def test_not_4k_tp_fails(self):
  p=copy.deepcopy(BASE);p["render"]["width"]=1920;self.assertFalse(v(p)["exact_4k"])
  p=copy.deepcopy(BASE);p["render"]["target_tp"]=-0.5;self.assertFalse(v(p)["loudness_-14lufs_tp_le_-1"])
 def test_public_and_studio_fail(self):
  p=copy.deepcopy(BASE);p["upload"]["privacy"]="public";self.assertFalse(v(p)["upload_private_plus12h_checker"])
  p=copy.deepcopy(BASE);p["studio_finish"]["ai_tag"]=False;self.assertFalse(v(p)["studio_finish_packet"])
 def test_real_packets_send_back(self):
  for ep in ("e93","e96","e97","e121"):
   p=json.loads((Path(__file__).parent.parent/f"packets/{ep}.json").read_text())
   verdict,_=gates.verdict(p,LED);self.assertEqual(verdict,"SEND_BACK",ep)
class Judge(unittest.TestCase):
 def man(self): return {"episode_id":"E1","final_sha256":"a"*64,"rendered_at":"2026-12-30T08:00:00+00:00"}
 def judges(self,score=95,sha="a"*64):
  return {"final_sha256":sha,"judged_at":"2026-12-30T09:00:00+00:00",
   "judges":[{"name":n,"scores":{k:score for k in judge.PARTS}} for n in ("J1","J2","J3")]}
 def test_pass(self): self.assertEqual(judge.evaluate(self.man(),self.judges())[0],"PASS")
 def test_90_fails(self): self.assertEqual(judge.evaluate(self.man(),self.judges(90))[0],"SEND_BACK")
 def test_stale_hash_fails(self): self.assertEqual(judge.evaluate(self.man(),self.judges(sha="b"*64))[0],"SEND_BACK")
if __name__=="__main__": unittest.main()
