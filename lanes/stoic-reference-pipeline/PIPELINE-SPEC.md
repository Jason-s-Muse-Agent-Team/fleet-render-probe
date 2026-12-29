# stoic-reference-pipeline — Lane Spec
Seat: Walter Murch (pipeline builder) | 2026-12-29
Canonical inheritance: `justjay472026/video-pipeline` HEAD `5d17a1bfee8fbaa4d14df20e8386890241d609f6`
Reference format: `REFERENCE-u6WeNKr-p00.md` (format only; original words/visuals, no copying)
Inheritance: `INHERITANCE-MANIFEST.md` (73/73 canonical stages, director cast 9/9, tool registry 42/42)

## Entry (fail-closed)
`pipeline_entry.py` → canonical `default/canonical_entry.py:require()` before ANY work in canonical
checkout; lane config + NO-REPEAT gate enforced here. SEND_BACK = exit 2, no start.
Path: `pre_scrape_queue -> main_assets -> pre_package -> pre_render -> render_pull1_evict` → full gate stack.

## Format (exactly reference)
- 42 min target, ~5,600 words @133 WPM, ~11-word sentences, second person, aphorism-heavy.
- Cold hook ≤30 s: aphorism reframe → stakes → enemy contrast → authority + thesis line. No greeting/logo.
- Hook/promise ~3 min (5 principles teased as open loops, CTA #1) → reframe ~4 min →
  5 numbered principles 4.5–6 min each → capstone psychology + transformation close ~7 min.
- Per-principle template: numbered name → most-people-wrong contrast → mechanism → scenarios →
  quotable line → comment-affirmation CTA (first-person identity statement) → practice drill → bridge.
- 6 comment-affirmation CTAs total; zero spoken subscribe/like/share asks (description only).
- No outro; ends on thesis aphorism. 8 native chapters matching beats.
- Title: `The Darkest Way to [Stoic pain point] | [Marcus Aurelius/Seneca/Epictetus]`.

## Visuals
AI oil-painting Renaissance/chiaroscuro, red/black/gold, philosopher figure large, face prominent,
symbolic scenes. Long-held stills, slow zoom/pan (Ken Burns), fade-through-dark transitions, ~0 hard cuts.
**NO-REPEAT LAW**: sha256 + perceptual (dHash, Hamming ≤6/64) dedupe across ALL footage/stills/frames
in the same long (`no_repeat_gate.py`); repeat or missing hash/file = SEND_BACK; declared branding only exclusion.

## Owner absolute laws (win all conflicts vs reference)
- Audio −14 LUFS, true peak ≤−1 dBTP (reference −16.2 LUFS does NOT win).
- VoiceForge only for TTS/cloned voice; never Gemini direct, never generic voices.
- Low continuous music bed; NO SFX between any spoken words/sentences/transitions.
- Thumbnail >90 both gates, thumbnail-first before script. This lane's locked style (owner: exactly
  like reference): 3-word command, white bold ALL CAPS top band, solid red field, painted figure
  direct gaze + gesture, 1280×720 JPG <2 MB. (GTA/owner-avatar lock does not apply to this lane.)
- Captions burned-in phrase chunks (white bold ALL CAPS, centered ~65% height, no box) AND
  word-for-word, never ahead of speech.
- Combined scriptwriting/sourcing team; 20 #1 competitor refs whole first; FIT>90/cue, no FIT=rewrite.
- Pre-render predict >90 all parts; 3-judge majority full-watch FINAL file, every part >90 separately,
  exactly 90 = SEND_BACK + defect list + prevention gate; rebuild invalidates QC.
- Exactly 3 standalone Shorts/episode (own script/sourcing/thumbnail, sentence-boundary audio, >90).
- Evergreen: private first + 12h checker, then public. Studio team ends pipeline; quota rotate $0.
- Scheduled autonomous run on GitHub: `Stoic Reference Pipeline — Scheduled Autonomous Run`,
  jobs prefixed `stoic-reference:` (see workflow file). Compute off agent machine.

## Files
`lane-config.json` · `pipeline_entry.py` · `no_repeat_gate.py` · `test_no_repeat_gate.py`
