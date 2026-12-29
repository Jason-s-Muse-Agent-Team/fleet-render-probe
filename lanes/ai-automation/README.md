# AI Automation Pipeline (org) — real render workflow

Seat: Gene Dodaro (watchdog/render), 2026-12-29. Upgrades Sean Cannell
probe-grade scaffold same day: FIT insertion, TP verification, fresh
3-judge, dedupe ledger, standalone Shorts, dispatch. Host: Victor Locke.
Org home: `Jason-s-Muse-Agent-Team/fleet-render-probe`,
`lanes/ai-automation/` + `.github/workflows/ai-automation-render.yml`
(only org repo reachable via connector 2026-12-29; no new repo/account).

## Flow
Packet JSON -> `scripts/gates.py` (fail-closed SEND_BACK) ->
`scripts/render.py`: VoiceForge ONLY (pool least-used/fresh $0, rotate
429/403/402 inside VoiceForge, meta generic_voice must be False, pool
empty = SEND_BACK, never generic/edge/flite) -> FIT pieces fetched,
sha256-verified, trimmed exact start/stop, inserted cue order exact
3840x2160 (coverage < narration = SEND_BACK, no loop/reuse) ->
captions generated word-for-word, 1 line bottom FontSize 60 ->
narration-only audio (no SFX track at all), measured -14 LUFS ±0.5
and TP <= -1 or SEND_BACK -> exactly 3 standalone Shorts (own TTS +
own pieces, 1080x1920, captions middle-top 110) -> manifest.json
(final sha256) -> `scripts/judge.py` fresh 3 distinct judges, every
judge >90 every part, bound to final hash (rebuild invalidates) ->
`scripts/upload.py` PRIVATE publishAt +12h (12h checker), dedupe
ledger recorded, `studio-finish.json` for named Studio team
(thumbnail JPG<2MB, playlist, own chapters, tags, AI tag YES,
end screens; Facebook promo after public).

## Dispatch Dec 30 2026 03:05 ET
`scripts/dispatch.py` E93/E96/E97/E121: gates PASS -> render;
else SEND_BACK hold, no render/upload. GitHub schedule `5 8 30 12 *`
UTC with 2026-12-30 date guard + Muse cron runonce same time.
2026-12-29 verdicts: 0/4 PASS (FIT pieces unfetched all 4; E93
thumb cured but FIT 42; E96 no thumb/short Shorts; E97 thumb fail;
E121 refs 9-20 unpulled) — hold is the correct outcome until cured.

## Secrets (names only, render/upload modes)
`VOICEFORGE_REPO_TOKEN`, `VF_GEMINI_KEYS` (VoiceForge pool, written
runner-temp only), `YT_CLIENT_ID/SECRET/REFRESH_TOKEN`. Fail-closed
without them. No deletions/money/account changes in this workflow.
