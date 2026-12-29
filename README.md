# fleet-render-probe (org execution repo)

Workflows only. Executes 14/25 ZapForge pipelines (627/1,255 load units)
assigned 2026-12-29; lentjay-AI-tech/fleet-render-probe executes the
other 11/25 (628 units). justjay472026 executes 0/25 (Actions
billing-blocked); lentjay-pipelines 0/25 (suspended).

Private canonical justjay472026/video-pipeline is the source of truth
and is NEVER mirrored/copied into this public repo. Workflows check it
out per-run at main HEAD (SHA recorded) via secret CANONICAL_READ_PAT
and fail closed if that secret is missing. dry_run=true validates only.

Secret NAMES required here (values owner-hands, never committed):
CANONICAL_READ_PAT, PIXABAY_API_KEY, PEXELS_API_KEY, COVERR_API_KEY,
GOOGLE_DRIVE_ACCESS_TOKEN, FLEET_PAT, GEMINI_API_KEY, GEMINI_KEY_1..8,
GEMINI_KEYS_ENV, YT_TOKEN_* (per channel), BUNDLE_KEY.

Routing/load-balance: ZapForge dispatch (Jason-s-Muse-Agent-Team/zapforge)
assigns per pipeline; a quota/billing block on one account auto-rotates
its pipelines to the least-loaded usable account, never justjay472026
or lentjay-pipelines.
