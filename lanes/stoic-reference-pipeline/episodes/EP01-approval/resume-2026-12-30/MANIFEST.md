# Stoic Reference EP01 — transcript retry 2026-12-30 (Tim Ferriss seat)
Write-probe: PASS (~/workspace/.../transcripts-retry-2026-12-30 writable; disk 84% used, 26G free at check).
Dedupe: local ~/workspace/stoic-reference-pipeline grep for 5 IDs = 0 hits, no local transcript artifacts. Canonical justjay472026/video-pipeline tree grep transcript/caption/5 IDs = caption-law/agent files only, 0 transcript artifacts for these IDs, 0 runnable transcript-fetch tool (gh code search "yt-dlp" = mentions in law/brains docs only; "youtube-transcript" search stream-cancelled, no result returned). Compute Jason-s-Muse-Agent-Team/fleet-render-probe tree grep = 0 hits. No dedupe-skips.
Tools used: python3 stdlib urllib (already installed) — GET https://www.youtube.com/api/timedtext?v=<ID>&type=list once per ID, sequential, 22s delay between IDs; track fetch would follow only if list non-empty (never reached). No secrets.
Tools NOT used + why: yt-dlp not installed (`command not found`); youtube-transcript-api not installed (import failed); no installs (heavy-package ban), no paid services, no GitHub push (Linus Torvalds seat owns push).

| ID | outcome | words | bytes | sha256 | timestamp ET | detail |
|---|---|---:|---:|---|---|---|
| FTYZ-mTKO_Q | no-captions-returned | 0 | 0 | — | 2026-12-30T04:05:45-05:00 | list HTTP 200, 0 bytes |
| 7m1HNsKSa1A | no-captions-returned | 0 | 0 | — | 2026-12-30T04:06:18-05:00 | list HTTP 200, 0 bytes |
| 7L8K3VqfmWU | no-captions-returned | 0 | 0 | — | 2026-12-30T04:06:47-05:00 | list HTTP 200, 0 bytes |
| H8-E6kf96RA | no-captions-returned | 0 | 0 | — | 2026-12-30T04:07:15-05:00 | list HTTP 200, 0 bytes (no 429 this run) |
| 9GTkRiNOvvA | sparse (prior kept) | prior 50 vs retry 0 | 0 | — | 2026-12-30T04:07:46-05:00 | list HTTP 200, 0 bytes; retry NOT fuller, prior 50w remains the fuller version, no file written |

Caveat: empty timedtext list is "no captions returned by this endpoint", NOT proof captions do not exist (9GTkRiNOvvA previously yielded 50w via another route). Exactly 1 attempt/ID used; no second method attempted per instruction.
Denominator: transcripts 20/25 before -> 20/25 after (0 new full; sparse 50w still not full).
Files: MANIFEST.md + results.json only; 0 <ID>.txt written (0 successes).
